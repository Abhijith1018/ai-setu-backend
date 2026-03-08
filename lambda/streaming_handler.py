"""
Enhanced streaming handler for real-time audio processing
Handles WebSocket connections for Transcribe streaming
"""
import asyncio
import json
import logging
from typing import AsyncIterator
import boto3
from amazon_transcribe.client import TranscribeStreamingClient
from amazon_transcribe.handlers import TranscriptResultStreamHandler
from amazon_transcribe.model import TranscriptEvent

logger = logging.getLogger()


class TranscriptEventHandler(TranscriptResultStreamHandler):
    """Custom handler for Transcribe streaming events"""
    
    def __init__(self, output_stream, callback):
        super().__init__(output_stream)
        self.callback = callback
        
    async def handle_transcript_event(self, transcript_event: TranscriptEvent):
        """Process each transcript event"""
        results = transcript_event.transcript.results
        
        for result in results:
            if not result.is_partial:
                # Only process complete transcripts
                for alt in result.alternatives:
                    transcript = alt.transcript
                    logger.info(f"Transcript: {transcript}")
                    
                    # Trigger callback with transcribed text
                    if self.callback:
                        await self.callback(transcript)


class StreamingAudioProcessor:
    """Handles real-time audio stream processing"""
    
    def __init__(self, region: str = "us-east-1"):
        self.region = region
        self.client = TranscribeStreamingClient(region=region)
        
    async def process_audio_stream(
        self,
        audio_stream: AsyncIterator[bytes],
        language_code: str = "hi-IN",
        callback=None
    ):
        """
        Process audio stream with real-time transcription
        
        Args:
            audio_stream: Async iterator yielding audio chunks
            language_code: Language code for transcription
            callback: Async function to call with transcribed text
        """
        try:
            stream = await self.client.start_stream_transcription(
                language_code=language_code,
                media_sample_rate_hz=8000,
                media_encoding="pcm",
            )
            
            # Create handler
            handler = TranscriptEventHandler(stream.output_stream, callback)
            
            # Start processing in parallel
            await asyncio.gather(
                self._write_audio_chunks(stream, audio_stream),
                handler.handle_events()
            )
            
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            raise
            
    async def _write_audio_chunks(self, stream, audio_stream):
        """Write audio chunks to transcription stream"""
        async for chunk in audio_stream:
            await stream.input_stream.send_audio_event(audio_chunk=chunk)
        await stream.input_stream.end_stream()


async def kvs_audio_generator(stream_arn: str, fragment_number: str = None) -> AsyncIterator[bytes]:
    """
    Generate audio chunks from KVS stream
    
    Args:
        stream_arn: KVS stream ARN
        fragment_number: Optional starting fragment number
        
    Yields:
        Audio chunks as bytes
    """
    kvs_client = boto3.client('kinesisvideo')
    
    # Get data endpoint
    response = kvs_client.get_data_endpoint(
        StreamARN=stream_arn,
        APIName='GET_MEDIA'
    )
    endpoint = response['DataEndpoint']
    
    # Create media client
    kvs_media = boto3.client('kinesis-video-media', endpoint_url=endpoint)
    
    # Get media stream
    stream_params = {'StreamARN': stream_arn, 'StartSelector': {'StartSelectorType': 'NOW'}}
    if fragment_number:
        stream_params['StartSelector'] = {
            'StartSelectorType': 'FRAGMENT_NUMBER',
            'AfterFragmentNumber': fragment_number
        }
    
    response = kvs_media.get_media(**stream_params)
    
    # Stream audio chunks
    chunk_size = 1024 * 8  # 8KB chunks
    for chunk in response['Payload'].iter_chunks(chunk_size=chunk_size):
        if chunk:
            yield chunk


async def process_call_audio(
    stream_arn: str,
    caller_b_contact_id: str,
    source_lang: str = "hi-IN",
    target_lang: str = "te-IN"
):
    """
    Main async function to process call audio end-to-end
    
    Args:
        stream_arn: KVS stream ARN for caller A
        caller_b_contact_id: Contact ID for caller B
        source_lang: Source language code
        target_lang: Target language code
    """
    from app import process_audio_chunk
    
    async def on_transcript(text: str):
        """Callback when transcript is ready"""
        logger.info(f"Processing transcript: {text}")
        result = process_audio_chunk(text, caller_b_contact_id)
        logger.info(f"Processing result: {result}")
    
    # Create audio generator
    audio_gen = kvs_audio_generator(stream_arn)
    
    # Process stream
    processor = StreamingAudioProcessor()
    await processor.process_audio_stream(
        audio_gen,
        language_code=source_lang,
        callback=on_transcript
    )


def lambda_handler_streaming(event, context):
    """
    Lambda handler for streaming audio processing
    Uses asyncio for real-time processing
    """
    try:
        stream_arn = event['streamARN']
        caller_b_contact_id = event['callerBContactId']
        source_lang = event.get('sourceLanguage', 'hi-IN')
        target_lang = event.get('targetLanguage', 'te-IN')
        
        # Run async processing
        asyncio.run(process_call_audio(
            stream_arn,
            caller_b_contact_id,
            source_lang,
            target_lang
        ))
        
        return {
            'statusCode': 200,
            'body': json.dumps({'message': 'Streaming processing completed'})
        }
        
    except Exception as e:
        logger.error(f"Streaming handler error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
