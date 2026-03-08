"""
AI-Setu: Real-time Translation and AI Intervention Lambda
Processes audio streams from Amazon Connect via KVS
"""
import json
import os
import boto3
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from botocore.exceptions import ClientError

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
transcribe_client = boto3.client('transcribe')
translate_client = boto3.client('translate')
polly_client = boto3.client('polly')
bedrock_runtime = boto3.client('bedrock-runtime', region_name='us-east-1')
connect_client = boto3.client('connect')
kvs_client = boto3.client('kinesisvideo')

# Environment variables - Using Bedrock Inference Profile
BEDROCK_INFERENCE_PROFILE = os.environ.get(
    'BEDROCK_INFERENCE_PROFILE',
    'arn:aws:bedrock:us-east-1:465169795126:inference-profile/us.anthropic.claude-3-sonnet-20240229-v1:0'
)
CONNECT_INSTANCE_ID = os.environ.get('CONNECT_INSTANCE_ID')


class AudioProcessor:
    """Handles audio stream processing pipeline"""
    
    def __init__(self, contact_id: str, stream_arn: str):
        self.contact_id = contact_id
        self.stream_arn = stream_arn
        
    def get_kvs_stream_endpoint(self) -> str:
        """Get KVS data endpoint for stream"""
        try:
            response = kvs_client.get_data_endpoint(
                StreamARN=self.stream_arn,
                APIName='GET_MEDIA'
            )
            return response['DataEndpoint']
        except ClientError as e:
            logger.error(f"Error getting KVS endpoint: {e}")
            raise


class TranscriptionService:
    """Handles real-time transcription using Amazon Transcribe"""
    
    @staticmethod
    def start_stream_transcription(audio_stream, language_code: str = 'hi-IN'):
        """Start streaming transcription for Hindi audio"""
        try:
            response = transcribe_client.start_stream_transcription(
                LanguageCode=language_code,
                MediaSampleRateHertz=8000,
                MediaEncoding='pcm'
            )
            return response
        except ClientError as e:
            logger.error(f"Transcription error: {e}")
            raise


class SentimentAnalyzer:
    """Analyzes text using Amazon Bedrock (Claude)"""
    
    @staticmethod
    def analyze_sentiment(text: str) -> Dict[str, Any]:
        """
        Analyze text for aggressive sentiment and price negotiation
        Returns: {
            "is_aggressive": bool,
            "is_price_negotiation": bool,
            "intervention_needed": bool,
            "suggested_response": str
        }
        """
        prompt = f"""Analyze the following text from a phone conversation and respond in JSON format:

Text: {text}

Analyze for:
1. Aggressive sentiment (anger, hostility, threats)
2. Market price negotiation attempts
3. Whether AI intervention is needed

Respond with JSON only:
{{
    "is_aggressive": true/false,
    "is_price_negotiation": true/false,
    "intervention_needed": true/false,
    "confidence_score": 0.0-1.0,
    "suggested_response": "brief calming or informative message if intervention needed"
}}"""

        try:
            # Use Bedrock inference profile with messages format
            response = bedrock_runtime.invoke_model(
                modelId=BEDROCK_INFERENCE_PROFILE,
                contentType='application/json',
                accept='application/json',
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 500,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": prompt
                                }
                            ]
                        }
                    ],
                    "temperature": 0.3
                })
            )
            
            # Parse response body
            response_body = json.loads(response['body'].read())
            
            # Extract text from content array safely
            if 'content' in response_body and len(response_body['content']) > 0:
                content_text = response_body['content'][0].get('text', '{}')
            else:
                logger.error("Unexpected response format from Bedrock")
                return {
                    "is_aggressive": False,
                    "is_price_negotiation": False,
                    "intervention_needed": False,
                    "confidence_score": 0.0,
                    "suggested_response": ""
                }
            
            # Extract JSON from response (handle markdown formatting)
            if '```json' in content_text:
                content_text = content_text.split('```json')[1].split('```')[0].strip()
            elif '```' in content_text:
                content_text = content_text.split('```')[1].split('```')[0].strip()
            
            analysis = json.loads(content_text)
            logger.info(f"Sentiment analysis: {analysis}")
            return analysis
            
        except Exception as e:
            logger.error(f"Bedrock analysis error: {e}", exc_info=True)
            # Return safe fallback - never crash
            return {
                "is_aggressive": False,
                "is_price_negotiation": False,
                "intervention_needed": False,
                "confidence_score": 0.0,
                "suggested_response": ""
            }


class TranslationService:
    """Handles text translation using Amazon Translate"""
    
    @staticmethod
    def translate_text(text: str, source_lang: str = 'hi', target_lang: str = 'te') -> str:
        """Translate text from Hindi to Telugu"""
        try:
            response = translate_client.translate_text(
                Text=text,
                SourceLanguageCode=source_lang,
                TargetLanguageCode=target_lang
            )
            translated_text = response['TranslatedText']
            logger.info(f"Translated: {text} -> {translated_text}")
            return translated_text
        except ClientError as e:
            logger.error(f"Translation error: {e}")
            return text


class SpeechSynthesizer:
    """Handles text-to-speech using Amazon Polly"""
    
    @staticmethod
    def synthesize_speech(text: str, language_code: str = 'te-IN', voice_id: str = 'Aditi') -> bytes:
        """Convert Telugu text to audio using Polly"""
        try:
            response = polly_client.synthesize_speech(
                Text=text,
                OutputFormat='pcm',
                VoiceId=voice_id,
                LanguageCode=language_code,
                Engine='neural',
                SampleRate='8000'
            )
            
            audio_stream = response['AudioStream'].read()
            logger.info(f"Synthesized {len(audio_stream)} bytes of audio")
            return audio_stream
            
        except ClientError as e:
            logger.error(f"Polly synthesis error: {e}")
            raise


class ConnectAudioInjector:
    """Injects audio into Amazon Connect contact"""
    
    @staticmethod
    def inject_audio(contact_id: str, audio_data: bytes, instance_id: str):
        """Play audio prompt to caller in Connect"""
        try:
            # Note: This is a simplified version
            # In production, you'd need to upload audio to S3 and use Connect's prompt API
            response = connect_client.start_contact_streaming(
                InstanceId=instance_id,
                ContactId=contact_id,
                ChatStreamingConfiguration={
                    'StreamingEndpointArn': 'arn:aws:lambda:region:account:function:audio-injector'
                }
            )
            logger.info(f"Audio injected for contact {contact_id}")
            return response
        except ClientError as e:
            logger.error(f"Connect audio injection error: {e}")
            raise


def process_audio_chunk(
    transcribed_text: str, 
    target_contact_id: str,
    source_lang: str = 'hi',
    target_lang: str = 'te'
) -> Dict[str, Any]:
    """
    Main processing pipeline for a chunk of transcribed audio
    
    Args:
        transcribed_text: The transcribed text to process
        target_contact_id: Contact ID of the recipient
        source_lang: Source language code (hi or te)
        target_lang: Target language code (te or hi)
    """
    result = {
        "original_text": transcribed_text,
        "source_language": source_lang,
        "target_language": target_lang,
        "intervention_triggered": False,
        "translated_text": "",
        "analysis": {}
    }
    
    # Step 1: Analyze sentiment with Bedrock
    analysis = SentimentAnalyzer.analyze_sentiment(transcribed_text)
    result["analysis"] = analysis
    
    # Step 2: Translate to target language
    translated_text = TranslationService.translate_text(
        transcribed_text, 
        source_lang=source_lang, 
        target_lang=target_lang
    )
    result["translated_text"] = translated_text
    
    # Step 3: If intervention needed, modify the message
    if analysis.get("intervention_needed", False):
        result["intervention_triggered"] = True
        intervention_text = analysis.get("suggested_response", "")
        if intervention_text:
            # Translate intervention message too
            intervention_translated = TranslationService.translate_text(
                intervention_text,
                source_lang='en',
                target_lang=target_lang
            )
            translated_text = f"{intervention_translated}. {translated_text}"
    
    # Step 4: Synthesize speech in target language
    voice_id = 'Aditi' if target_lang == 'te' else 'Aditi'  # Aditi supports both Hindi and Telugu
    language_code = 'te-IN' if target_lang == 'te' else 'hi-IN'
    
    audio_data = SpeechSynthesizer.synthesize_speech(
        translated_text,
        language_code=language_code,
        voice_id=voice_id
    )
    
    # Step 5: Inject audio into Connect
    if CONNECT_INSTANCE_ID:
        ConnectAudioInjector.inject_audio(
            target_contact_id,
            audio_data,
            CONNECT_INSTANCE_ID
        )
    
    return result


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for processing KVS audio streams - BIDIRECTIONAL
    
    Expected event structure:
    {
        "contactId": "contact-id",
        "streamARN_A": "arn:aws:kinesisvideo:...",  # Caller A stream
        "streamARN_B": "arn:aws:kinesisvideo:...",  # Caller B stream
        "callerAContactId": "caller-a-id",
        "callerBContactId": "caller-b-id",
        "callerALanguage": "hi-IN",  # Hindi
        "callerBLanguage": "te-IN"   # Telugu
    }
    """
    try:
        logger.info(f"Processing event: {json.dumps(event)}")
        
        contact_id = event.get('contactId')
        stream_arn_a = event.get('streamARN_A')
        stream_arn_b = event.get('streamARN_B')
        caller_a_contact_id = event.get('callerAContactId')
        caller_b_contact_id = event.get('callerBContactId')
        caller_a_language = event.get('callerALanguage', 'hi-IN')
        caller_b_language = event.get('callerBLanguage', 'te-IN')
        
        if not all([contact_id, stream_arn_a, stream_arn_b, caller_a_contact_id, caller_b_contact_id]):
            raise ValueError("Missing required parameters for bidirectional translation")
        
        # Initialize audio processors for both streams
        processor_a = AudioProcessor(contact_id, stream_arn_a)
        processor_b = AudioProcessor(contact_id, stream_arn_b)
        
        # Get KVS endpoints
        kvs_endpoint_a = processor_a.get_kvs_stream_endpoint()
        kvs_endpoint_b = processor_b.get_kvs_stream_endpoint()
        logger.info(f"KVS endpoints - A: {kvs_endpoint_a}, B: {kvs_endpoint_b}")
        
        # Process transcribed text (this would be from streaming transcription)
        # In a real implementation, this would be event-driven from Transcribe
        transcribed_text_a = event.get('transcribedTextA', '')
        transcribed_text_b = event.get('transcribedTextB', '')
        
        results = {
            'stream_a_to_b': None,
            'stream_b_to_a': None
        }
        
        # Process Caller A → Caller B (Hindi → Telugu)
        if transcribed_text_a:
            logger.info(f"Processing A→B: {transcribed_text_a}")
            results['stream_a_to_b'] = process_audio_chunk(
                transcribed_text_a, 
                caller_b_contact_id,
                source_lang='hi',
                target_lang='te'
            )
        
        # Process Caller B → Caller A (Telugu → Hindi)
        if transcribed_text_b:
            logger.info(f"Processing B→A: {transcribed_text_b}")
            results['stream_b_to_a'] = process_audio_chunk(
                transcribed_text_b,
                caller_a_contact_id,
                source_lang='te',
                target_lang='hi'
            )
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Bidirectional audio processed successfully',
                'results': results
            })
        }
        
    except Exception as e:
        logger.error(f"Error processing audio: {str(e)}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e)
            })
        }
