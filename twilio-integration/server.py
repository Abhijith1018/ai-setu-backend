"""
AI-Setu Twilio Integration - Python FastAPI Version
Complete implementation with all AWS services
"""

import json
import base64
import asyncio
import audioop
import io
import os
from datetime import datetime
from typing import Dict, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import uvicorn
from twilio.rest import Client
import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ---------------- CONFIGURATION ----------------
# Twilio Configuration (load from environment variables)
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "your_auth_token_here")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "+1XXXXXXXXXX")
CALLER_A_PHONE = os.getenv("CALLER_A_PHONE", "+91XXXXXXXXXX")
CALLER_B_PHONE = os.getenv("CALLER_B_PHONE", "+91XXXXXXXXXX")

# IMPORTANT: Do not include https:// or wss:// here. Just the domain.
NGROK_DOMAIN = os.getenv("NGROK_DOMAIN", "your-domain.ngrok-free.app")

# AWS Configuration (loaded from .env file)
# boto3 will automatically use AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY from .env
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
BEDROCK_REGION = os.getenv("BEDROCK_REGION", "us-east-1")
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "ai-setu-transcribe-temp")

# Language Configuration
CALLER_A_LANGUAGE = "hi-IN"  # Hindi
CALLER_B_LANGUAGE = "te-IN"  # Telugu
CALLER_A_TRANSLATE = "hi"
CALLER_B_TRANSLATE = "te"

# -----------------------------------------------

app = FastAPI()

# Initialize AWS clients
transcribe_client = boto3.client('transcribe', region_name=AWS_REGION)
translate_client = boto3.client('translate', region_name=AWS_REGION)
polly_client = boto3.client('polly', region_name=AWS_REGION)
bedrock_client = boto3.client('bedrock-runtime', region_name=BEDROCK_REGION)
s3_client = boto3.client('s3', region_name=AWS_REGION)
sns_client = boto3.client('sns', region_name=AWS_REGION)

# Initialize Twilio client
twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

# Store active connections and conversation history
active_connections: Dict[str, Optional[WebSocket]] = {
    "caller_A": None,
    "caller_B": None
}

conversation_history: Dict[str, list] = {
    "caller_A": [],
    "caller_B": []
}

# Audio buffer for accumulating chunks
audio_buffers: Dict[str, bytearray] = {
    "caller_A": bytearray(),
    "caller_B": bytearray()
}


@app.get("/")
def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "AI-Setu Twilio Integration",
        "connections": {
            "caller_A": "connected" if active_connections["caller_A"] else "disconnected",
            "caller_B": "connected" if active_connections["caller_B"] else "disconnected"
        }
    }


@app.get("/start")
def start_both_calls():
    """Hit this URL in your browser to make both phones ring!"""
    print("🚀 Initiating calls to Caller A and Caller B...")
    
    # 1. Dial Caller A (Hindi speaker)
    twiml_a = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>Welcome to AI Setu. You are Caller A. Please speak in Hindi.</Say>
    <Connect>
        <Stream url="wss://{NGROK_DOMAIN}/stream/caller_A" />
    </Connect>
    <Pause length="14400"/>
</Response>"""
    
    call_a = twilio_client.calls.create(
        to=CALLER_A_PHONE,
        from_=TWILIO_PHONE_NUMBER,
        twiml=twiml_a
    )
    print(f"📞 Calling Caller A: {CALLER_A_PHONE} (Call SID: {call_a.sid})")
    
    # 2. Dial Caller B (Telugu speaker)
    twiml_b = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>Welcome to AI Setu. You are Caller B. Please speak in Telugu.</Say>
    <Connect>
        <Stream url="wss://{NGROK_DOMAIN}/stream/caller_B" />
    </Connect>
    <Pause length="14400"/>
</Response>"""
    
    call_b = twilio_client.calls.create(
        to=CALLER_B_PHONE,
        from_=TWILIO_PHONE_NUMBER,
        twiml=twiml_b
    )
    print(f"📞 Calling Caller B: {CALLER_B_PHONE} (Call SID: {call_b.sid})")
    
    return {
        "message": "Both phones are ringing now!",
        "caller_A": {"phone": CALLER_A_PHONE, "call_sid": call_a.sid},
        "caller_B": {"phone": CALLER_B_PHONE, "call_sid": call_b.sid}
    }


@app.websocket("/stream/{caller_id}")
async def websocket_endpoint(websocket: WebSocket, caller_id: str):
    """Catches the audio streams from whoever picks up the phone."""
    await websocket.accept()
    active_connections[caller_id] = websocket
    
    print(f"🟢 {caller_id} picked up and connected to AI-Setu!")
    
    # Determine languages for this caller
    if caller_id == "caller_A":
        source_lang = CALLER_A_LANGUAGE
        target_lang = CALLER_B_LANGUAGE
        translate_source = CALLER_A_TRANSLATE
        translate_target = CALLER_B_TRANSLATE
        other_caller = "caller_B"
    else:
        source_lang = CALLER_B_LANGUAGE
        target_lang = CALLER_A_LANGUAGE
        translate_source = CALLER_B_TRANSLATE
        translate_target = CALLER_A_TRANSLATE
        other_caller = "caller_A"
    
    print(f"🎤 {caller_id}: {source_lang} → {target_lang}")
    
    try:
        while True:
            message = await websocket.receive_text()
            data = json.loads(message)
            
            if data['event'] == 'start':
                print(f"🎬 {caller_id} call started")
                
            elif data['event'] == 'media':
                # Base64 audio payload from the phone (mu-law format)
                audio_payload = data['media']['payload']
                
                # Accumulate audio in buffer
                audio_buffers[caller_id].extend(base64.b64decode(audio_payload))
                
                # Process when we have enough audio (e.g., 1 second = 8000 bytes at 8kHz)
                if len(audio_buffers[caller_id]) >= 8000:
                    # Process the accumulated audio
                    await process_audio_chunk(
                        audio_buffers[caller_id],
                        caller_id,
                        other_caller,
                        source_lang,
                        target_lang,
                        translate_source,
                        translate_target,
                        websocket
                    )
                    
                    # Clear buffer
                    audio_buffers[caller_id] = bytearray()
                    
            elif data['event'] == 'stop':
                print(f"🛑 {caller_id} call ended")
                # Check for agreement in conversation
                await check_for_agreement(caller_id)
                
    except WebSocketDisconnect:
        print(f"🔴 {caller_id} disconnected")
    except Exception as e:
        print(f"🔴 {caller_id} error: {e}")
    finally:
        active_connections[caller_id] = None
        audio_buffers[caller_id] = bytearray()


async def process_audio_chunk(
    audio_data: bytearray,
    caller_id: str,
    other_caller: str,
    source_lang: str,
    target_lang: str,
    translate_source: str,
    translate_target: str,
    websocket: WebSocket
):
    """Process audio through the complete AWS pipeline"""
    try:
        print(f"🔄 Processing audio from {caller_id}")
        
        # Step 1: Convert mu-law to PCM
        pcm_audio = mulaw_to_pcm(bytes(audio_data))
        
        # Step 2: Transcribe with Amazon Transcribe
        transcribed_text = await transcribe_audio(pcm_audio, source_lang, caller_id)
        
        if not transcribed_text:
            print(f"⚠️ No speech detected from {caller_id}")
            return
        
        print(f"📝 {caller_id} said: {transcribed_text}")
        
        # Store in conversation history
        conversation_history[caller_id].append({
            "timestamp": datetime.utcnow().isoformat(),
            "text": transcribed_text,
            "language": source_lang
        })
        
        # Step 3: AI Analysis with Bedrock
        ai_analysis = await analyze_with_bedrock(transcribed_text, caller_id)
        
        # Step 4: Translate with Amazon Translate
        translated_text = await translate_text(
            transcribed_text,
            translate_source,
            translate_target
        )
        
        # Step 5: Apply AI interventions
        if ai_analysis.get('whisperer'):
            print(f"⚠️ Whisperer activated for {caller_id}")
            calming_message = get_calming_message(translate_target)
            translated_text = calming_message + " " + translated_text
        
        if ai_analysis.get('shield'):
            print(f"💰 Shield activated for {caller_id}")
            policy_message = get_policy_message(translate_target)
            translated_text = policy_message + " " + translated_text
        
        print(f"🔄 Translated: {translated_text}")
        
        # Step 6: Synthesize speech with Amazon Polly
        audio_response = await synthesize_speech(translated_text, target_lang)
        
        # Step 7: Convert PCM back to mu-law for Twilio
        mulaw_audio = pcm_to_mulaw(audio_response)
        
        # Step 8: Send to other caller
        await send_audio_to_caller(other_caller, mulaw_audio)
        
        print(f"✅ Audio sent to {other_caller}")
        
    except Exception as e:
        print(f"❌ Error in process_audio_chunk: {e}")


def mulaw_to_pcm(mulaw_data: bytes) -> bytes:
    """Convert mu-law audio to PCM (16-bit linear)"""
    # Python's audioop.ulaw2lin converts mu-law to 16-bit PCM
    pcm_data = audioop.ulaw2lin(mulaw_data, 2)  # 2 = 16-bit samples
    return pcm_data


def pcm_to_mulaw(pcm_data: bytes) -> bytes:
    """Convert PCM (16-bit linear) to mu-law"""
    # Python's audioop.lin2ulaw converts 16-bit PCM to mu-law
    mulaw_data = audioop.lin2ulaw(pcm_data, 2)  # 2 = 16-bit samples
    return mulaw_data


async def transcribe_audio(pcm_audio: bytes, language_code: str, caller_id: str) -> Optional[str]:
    """Transcribe audio using Amazon Transcribe"""
    try:
        print(f"🎤 Transcribing audio ({language_code})...")
        
        # Convert PCM to WAV format
        wav_audio = pcm_to_wav(pcm_audio)
        
        # Generate unique filename
        timestamp = int(datetime.utcnow().timestamp() * 1000)
        audio_key = f"transcribe-input/{caller_id}_{timestamp}.wav"
        
        # Upload to S3
        s3_client.put_object(
            Bucket=S3_BUCKET_NAME,
            Key=audio_key,
            Body=wav_audio,
            ContentType='audio/wav'
        )
        print(f"📤 Audio uploaded to S3: {audio_key}")
        
        # Start transcription job
        job_name = f"transcribe-job-{caller_id}-{timestamp}"
        transcribe_client.start_transcription_job(
            TranscriptionJobName=job_name,
            LanguageCode=language_code,
            MediaFormat='wav',
            Media={
                'MediaFileUri': f's3://{S3_BUCKET_NAME}/{audio_key}'
            },
            OutputBucketName=S3_BUCKET_NAME
        )
        print(f"🔄 Transcription job started: {job_name}")
        
        # Wait for job completion (with timeout)
        max_attempts = 30  # 30 seconds max
        for attempt in range(max_attempts):
            await asyncio.sleep(1)
            
            response = transcribe_client.get_transcription_job(
                TranscriptionJobName=job_name
            )
            
            status = response['TranscriptionJob']['TranscriptionJobStatus']
            
            if status == 'COMPLETED':
                # Get transcript from S3
                transcript_uri = response['TranscriptionJob']['Transcript']['TranscriptFileUri']
                transcript_key = transcript_uri.split('.com/')[1]
                
                transcript_obj = s3_client.get_object(
                    Bucket=S3_BUCKET_NAME,
                    Key=transcript_key
                )
                
                transcript_data = json.loads(transcript_obj['Body'].read())
                transcribed_text = transcript_data['results']['transcripts'][0]['transcript']
                
                print(f"✅ Transcription completed: {transcribed_text}")
                return transcribed_text
                
            elif status == 'FAILED':
                print(f"❌ Transcription job failed")
                return None
        
        print(f"⚠️ Transcription timeout")
        return None
        
    except Exception as e:
        print(f"❌ Transcribe error: {e}")
        return None


def pcm_to_wav(pcm_data: bytes, sample_rate: int = 8000, channels: int = 1, bits_per_sample: int = 16) -> bytes:
    """Convert PCM to WAV format"""
    import struct
    
    byte_rate = sample_rate * channels * bits_per_sample // 8
    block_align = channels * bits_per_sample // 8
    data_size = len(pcm_data)
    
    # WAV header
    header = bytearray()
    header.extend(b'RIFF')
    header.extend(struct.pack('<I', 36 + data_size))
    header.extend(b'WAVE')
    header.extend(b'fmt ')
    header.extend(struct.pack('<I', 16))  # fmt chunk size
    header.extend(struct.pack('<H', 1))   # audio format (PCM)
    header.extend(struct.pack('<H', channels))
    header.extend(struct.pack('<I', sample_rate))
    header.extend(struct.pack('<I', byte_rate))
    header.extend(struct.pack('<H', block_align))
    header.extend(struct.pack('<H', bits_per_sample))
    header.extend(b'data')
    header.extend(struct.pack('<I', data_size))
    
    return bytes(header) + pcm_data


async def analyze_with_bedrock(text: str, caller_id: str) -> dict:
    """Analyze text with Amazon Bedrock Claude 3.5"""
    try:
        prompt = f"""Analyze this conversation text for:
1. Aggressive sentiment (anger, hostility)
2. Price negotiation attempts
3. Agreement/confirmation

Text: "{text}"

Respond in JSON format:
{{
  "whisperer": boolean,
  "shield": boolean,
  "agreement": boolean,
  "confidence": number
}}"""

        response = bedrock_client.invoke_model(
            modelId='anthropic.claude-3-haiku-20240307-v1:0',  # Changed to Claude 3 Haiku
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                'anthropic_version': 'bedrock-2023-05-31',
                'max_tokens': 500,
                'messages': [{
                    'role': 'user',
                    'content': prompt
                }]
            })
        )
        
        response_body = json.loads(response['body'].read())
        analysis_text = response_body['content'][0]['text']
        
        # Parse JSON from response
        import re
        json_match = re.search(r'\{[\s\S]*\}', analysis_text)
        if json_match:
            analysis = json.loads(json_match.group(0))
            print(f"🤖 Bedrock analysis for {caller_id}: {analysis}")
            return analysis
        
        return {'whisperer': False, 'shield': False, 'agreement': False}
        
    except Exception as e:
        print(f"❌ Bedrock error: {e}")
        return {'whisperer': False, 'shield': False, 'agreement': False}


async def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    """Translate text with Amazon Translate"""
    try:
        response = translate_client.translate_text(
            Text=text,
            SourceLanguageCode=source_lang,
            TargetLanguageCode=target_lang
        )
        return response['TranslatedText']
    except Exception as e:
        print(f"❌ Translate error: {e}")
        return text


async def synthesize_speech(text: str, language_code: str) -> bytes:
    """Synthesize speech with Amazon Polly"""
    try:
        voice_id = 'Aditi'  # Aditi supports both Hindi and Telugu
        
        response = polly_client.synthesize_speech(
            Text=text,
            OutputFormat='pcm',
            VoiceId=voice_id,
            LanguageCode=language_code,
            Engine='neural',
            SampleRate='8000'
        )
        
        return response['AudioStream'].read()
        
    except Exception as e:
        print(f"❌ Polly error: {e}")
        return b''


async def send_audio_to_caller(caller_id: str, mulaw_audio: bytes):
    """Send audio to Twilio caller via WebSocket"""
    ws = active_connections.get(caller_id)
    
    if not ws:
        print(f"⚠️ {caller_id} not connected")
        return
    
    # Encode to base64
    audio_base64 = base64.b64encode(mulaw_audio).decode('utf-8')
    
    # Send in Twilio media format
    message = json.dumps({
        'event': 'media',
        'media': {
            'payload': audio_base64
        }
    })
    
    try:
        await ws.send_text(message)
    except Exception as e:
        print(f"❌ Error sending audio to {caller_id}: {e}")


def get_calming_message(language: str) -> str:
    """Get calming message in target language"""
    messages = {
        'te': 'దయచేసి ప్రశాంతంగా ఉండండి.',
        'hi': 'कृपया शांत रहें।'
    }
    return messages.get(language, 'Please stay calm.')


def get_policy_message(language: str) -> str:
    """Get policy message in target language"""
    messages = {
        'te': 'మా ధరలు స్థిరంగా ఉంటాయి.',
        'hi': 'हमारी कीमतें निश्चित हैं।'
    }
    return messages.get(language, 'Our prices are fixed.')


async def check_for_agreement(caller_id: str):
    """Check for agreement and trigger Ledger-Lock"""
    try:
        # Combine conversation from both callers
        full_conversation = []
        for cid in ['caller_A', 'caller_B']:
            for msg in conversation_history[cid]:
                full_conversation.append(msg)
        
        # Sort by timestamp
        full_conversation.sort(key=lambda x: x['timestamp'])
        
        conversation_text = '\n'.join([
            f"{msg['language']}: {msg['text']}"
            for msg in full_conversation
        ])
        
        print('🔍 Checking for agreement in conversation...')
        
        # Use Bedrock to extract agreement details
        agreement_details = await extract_agreement_details(conversation_text)
        
        if agreement_details.get('hasAgreement'):
            print('🔒 LEDGER-LOCK ACTIVATED!')
            print(f'Agreement details: {agreement_details}')
            
            # Generate PDF receipt (simplified for now)
            receipt_url = await generate_receipt(agreement_details)
            
            # Send SMS to both parties
            await send_sms_notifications(agreement_details, receipt_url)
        
    except Exception as e:
        print(f"❌ Error checking for agreement: {e}")


async def extract_agreement_details(conversation_text: str) -> dict:
    """Extract agreement details with Bedrock"""
    try:
        prompt = f"""Analyze this conversation and extract agreement details if present:

{conversation_text}

Extract:
- Commodity/item
- Quantity
- Price
- Buyer name
- Seller name
- Is there a confirmed agreement?

Respond in JSON format:
{{
  "hasAgreement": boolean,
  "commodity": string,
  "quantity": string,
  "price": string,
  "buyerName": string,
  "sellerName": string
}}"""

        response = bedrock_client.invoke_model(
            modelId='anthropic.claude-3-haiku-20240307-v1:0',  # Changed to Claude 3 Haiku
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                'anthropic_version': 'bedrock-2023-05-31',
                'max_tokens': 1000,
                'messages': [{
                    'role': 'user',
                    'content': prompt
                }]
            })
        )
        
        response_body = json.loads(response['body'].read())
        analysis_text = response_body['content'][0]['text']
        
        import re
        json_match = re.search(r'\{[\s\S]*\}', analysis_text)
        if json_match:
            return json.loads(json_match.group(0))
        
        return {'hasAgreement': False}
        
    except Exception as e:
        print(f"❌ Error extracting agreement: {e}")
        return {'hasAgreement': False}


async def generate_receipt(agreement_details: dict) -> str:
    """Generate PDF receipt and upload to S3"""
    # Simplified - just return a placeholder URL
    # In production, use reportlab or similar to generate PDF
    print('📄 Generating PDF receipt...')
    return 'https://example.com/receipt.pdf'


async def send_sms_notifications(agreement_details: dict, receipt_url: str):
    """Send SMS notifications via SNS"""
    try:
        message = f"""Agreement confirmed!
Commodity: {agreement_details.get('commodity', 'N/A')}
Quantity: {agreement_details.get('quantity', 'N/A')}
Price: {agreement_details.get('price', 'N/A')}
Receipt: {receipt_url}"""

        phone_numbers = [CALLER_A_PHONE, CALLER_B_PHONE]
        
        for phone_number in phone_numbers:
            sns_client.publish(
                PhoneNumber=phone_number,
                Message=message
            )
            print(f"📱 SMS sent to {phone_number}")
            
    except Exception as e:
        print(f"❌ Error sending SMS: {e}")


if __name__ == "__main__":
    print("🎉 AI-Setu Twilio Integration Server (Python) starting...")
    print(f"📞 Caller A (Hindi): {CALLER_A_PHONE}")
    print(f"📞 Caller B (Telugu): {CALLER_B_PHONE}")
    print(f"🌐 ngrok domain: {NGROK_DOMAIN}")
    print(f"🚀 Server starting on http://0.0.0.0:8000")
    print(f"📋 Visit http://localhost:8000/start to initiate calls")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
