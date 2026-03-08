# AI-Setu: Real-time Bidirectional Translation and AI Intervention System

An airgapped real-time **bidirectional** translation system that enables seamless communication between speakers of different languages with AI-powered sentiment analysis and intervention.

---

## 🚀 QUICK DEMO (No Amazon Connect Needed)

**For immediate demonstration:**

```bash
# Open the WebRTC demo
open websocket-backend/webrtc-call-demo.html
```

**Read the quick guide:**
- **DEMO_WITHOUT_CONNECT.md** - 1-page quick reference
- **FINAL_DEMO_SOLUTION.md** - Complete solution guide
- **DEMO_MASTER_INDEX.md** - Index of all resources

---

## Key Features

✅ **Full Bidirectional Translation**
- Caller A (Hindi) ↔ Caller B (Telugu)
- Both directions processed concurrently in real-time
- Sub-second latency for natural conversation flow

✅ **AI Intervention - The Whisperer**
- Detects aggressive sentiment in conversations
- Provides calming interventions automatically
- Works in both directions (Hindi & Telugu)

✅ **AI Intervention - The Shield**
- Identifies price negotiation attempts
- Provides appropriate guidance
- Supports both callers equally

✅ **Ledger-Lock - Automated Agreement Tracking**
- AI-powered detection of verbal price agreements
- Automatic PDF receipt generation
- Secure S3 storage with 7-day presigned URLs
- Instant SMS notifications to both parties

✅ **Airgapped Architecture**
- All processing within AWS infrastructure
- No external network dependencies
- Complete data isolation

## Demo Options

### Option 1: WebRTC Demo (No Amazon Connect)
**Best for**: Quick demonstration, no AWS setup needed

```bash
open websocket-backend/webrtc-call-demo.html
```

- Two speakers with voice translation
- All 3 pillars demonstrated
- Works immediately in browser
- See: `DEMO_WITHOUT_CONNECT.md`

### Option 2: Voice Translation Demo
**Best for**: Single device demo

```bash
open websocket-backend/voice-translation-demo.html
```

- Speak in microphone, hear translation
- Real-time processing
- See: `VOICE_TRANSLATION_DEMO_GUIDE.md`

### Option 3: Text-Based Demo
**Best for**: Backup, no microphone needed

```bash
open websocket-backend/bilingual-demo.html
```

- Click buttons to simulate conversation
- Visual demonstration
- See: `BILINGUAL_DEMO_GUIDE.md`

### Option 4: Terminal Demo
**Best for**: Technical audience

```bash
python3 bilingual-demo.py
```

- Colored terminal output
- Step-by-step processing
- See: `BILINGUAL_DEMO_GUIDE.md`

---

## Architecture Overview

AI-Setu processes live audio streams from Amazon Connect calls **bidirectionally**, providing:
- Real-time speech-to-text transcription (Hindi ↔ Telugu)
- AI-powered sentiment analysis and intervention detection (both directions)
- Language translation (Hindi ↔ Telugu)
- Text-to-speech synthesis (both languages)
- Audio injection back into Amazon Connect (to both callers)

### Bidirectional Flow

```
Caller A (Hindi) ←→ [AI-Setu] ←→ Caller B (Telugu)

Stream A→B: Hindi → Transcribe → Bedrock → Translate → Polly → Telugu (to B)
Stream B→A: Telugu → Transcribe → Bedrock → Translate → Polly → Hindi (to A)
```

Both streams are processed **concurrently** using async processing.

## Components

### Lambda Function (`lambda/app.py`)
Core processing pipeline that:
1. Consumes audio from Kinesis Video Streams (KVS) - **both streams**
2. Transcribes audio using Amazon Transcribe - **Hindi & Telugu**
3. Analyzes sentiment using Amazon Bedrock (Claude 3.5 Sonnet) - **both directions**
4. Translates text using Amazon Translate - **bidirectional (Hi↔Te)**
5. Synthesizes speech using Amazon Polly - **both languages**
6. Injects audio into Amazon Connect contact - **to both callers**

### Bidirectional Orchestrator (`lambda/bidirectional_orchestrator.py`)
Manages concurrent processing of both audio streams:
- Stream A→B: Hindi → Telugu
- Stream B→A: Telugu → Hindi
- Async processing for minimal latency
- Independent error handling per stream

### Ledger-Lock Module (`lambda/ledger_lock.py`)
Automated agreement tracking system:
- AI-powered agreement detection (Bedrock)
- Professional PDF receipt generation (FPDF)
- Secure S3 storage with presigned URLs
- SMS notifications via AWS SNS

### CDK Infrastructure (`cdk/`)
AWS CDK stack that deploys:
- Lambda function with Python 3.10 runtime
- IAM roles with permissions for all required AWS services
- CloudWatch Logs configuration
- Environment variables and configuration

## Prerequisites

- AWS Account with appropriate permissions
- Python 3.10+
- AWS CDK CLI installed (`npm install -g aws-cdk`)
- AWS CLI configured with credentials

## Deployment

### 1. Install Dependencies

```bash
# Install CDK dependencies
cd cdk
pip install -r requirements.txt

# Install Lambda dependencies
cd ../lambda
pip install -r requirements.txt
```

### 2. Configure Environment

Set the Amazon Connect instance ID as an environment variable or update the CDK stack:

```python
# In cdk/ai_setu_stack.py, add to environment dict:
"CONNECT_INSTANCE_ID": "your-connect-instance-id"
```

### 3. Deploy with CDK

```bash
cd cdk

# Bootstrap CDK (first time only)
cdk bootstrap

# Deploy the stack
cdk deploy
```

### 4. Configure Amazon Connect

1. Create a contact flow in Amazon Connect
2. Enable Kinesis Video Streams for the contact flow
3. Configure the Lambda function as an integration
4. Set up the contact attributes to pass:
   - `contactId`
   - `streamARN`
   - `callerAContactId`
   - `callerBContactId`

## Usage

The Lambda function is triggered by Amazon Connect events. Expected event structure for **bidirectional translation**:

```json
{
  "contactId": "contact-id",
  "streamARN_A": "arn:aws:kinesisvideo:region:account:stream/caller-a",
  "streamARN_B": "arn:aws:kinesisvideo:region:account:stream/caller-b",
  "callerAContactId": "caller-a-id",
  "callerBContactId": "caller-b-id",
  "callerALanguage": "hi-IN",
  "callerBLanguage": "te-IN"
}
```

### Processing Flow

**Caller A speaks Hindi:**
1. Audio captured in KVS Stream A
2. Transcribed to Hindi text
3. Analyzed by Bedrock (sentiment + negotiation)
4. Translated to Telugu
5. Synthesized as Telugu audio
6. Played to Caller B

**Caller B speaks Telugu:**
1. Audio captured in KVS Stream B
2. Transcribed to Telugu text
3. Analyzed by Bedrock (sentiment + negotiation)
4. Translated to Hindi
5. Synthesized as Hindi audio
6. Played to Caller A

**Both processes run concurrently in real-time.**

## AI Intervention Features

### The Whisperer (Aggressive Sentiment Detection)
Detects aggressive sentiment in conversations and provides calming interventions.

**Works in both directions:**
- If Caller A (Hindi) becomes aggressive → Intervention message added to Telugu translation for Caller B
- If Caller B (Telugu) becomes aggressive → Intervention message added to Hindi translation for Caller A

**Example:**
- Original: "मैं बहुत गुस्से में हूं!" (I am very angry!)
- Detected: Aggression score 0.85
- Modified: "Please remain calm. I am very angry." → Translated to target language

### The Shield (Price Negotiation Detection)
Identifies price negotiation attempts and provides appropriate guidance.

**Works in both directions:**
- Detects price mentions in Hindi or Telugu
- Provides context-aware guidance
- Helps maintain pricing policies

**Example:**
- Original: "क्या आप मुझे छूट दे सकते हैं?" (Can you give me a discount?)
- Detected: Price negotiation
- Guidance: "Our prices are fixed as per policy" → Added to translation

## Permissions

The Lambda function requires permissions for:
- Amazon Transcribe (streaming transcription)
- Amazon Translate (text translation)
- Amazon Polly (speech synthesis)
- Amazon Bedrock (Claude model invocation)
- Kinesis Video Streams (audio stream access)
- Amazon Connect (contact streaming and attributes)
- CloudWatch Logs (logging)

## Monitoring

CloudWatch Logs are automatically configured with 7-day retention. Monitor:
- Lambda execution logs
- Transcription results
- Sentiment analysis outputs
- Translation results
- Error rates and latency

## Cost Considerations

This solution uses several AWS services with usage-based pricing:
- Amazon Transcribe: Per second of audio
- Amazon Translate: Per character
- Amazon Polly: Per character
- Amazon Bedrock: Per token
- Lambda: Per invocation and duration
- Kinesis Video Streams: Per GB ingested

## Limitations

1. Current implementation is simplified for audio injection
2. Real-time streaming requires WebSocket connections
3. Latency depends on network and service response times
4. Language support limited to Hindi and Telugu (configurable)

## Future Enhancements

- Support for additional language pairs
- Enhanced intervention strategies
- Real-time analytics dashboard
- Call recording and playback
- Multi-party conference support

## License

MIT License

---

## 📚 Documentation Index

### Quick Start:
- **DEMO_MASTER_INDEX.md** - Master index of all resources
- **DEMO_WITHOUT_CONNECT.md** - Quick reference (1 page)
- **FINAL_DEMO_SOLUTION.md** - Complete solution guide

### Demo Guides:
- **NO_CONNECT_DEMO_GUIDE.md** - Detailed guide without Connect
- **BILINGUAL_DEMO_COMPLETE.md** - All demo options
- **VOICE_TRANSLATION_DEMO_GUIDE.md** - Voice demo details
- **DEMO_QUICK_REFERENCE.md** - 5-minute demo script

### Technical Documentation:
- **docs/ARCHITECTURE.md** - System architecture
- **docs/BIDIRECTIONAL_FLOW.md** - Bidirectional processing
- **docs/LEDGER_LOCK.md** - Agreement tracking details

---

## 🎯 The 3 Pillars

### Pillar 1: Bidirectional Translation
Real-time voice translation in both directions (Hindi ↔ Telugu)

### Pillar 2: AI Intervention
- **Whisperer**: Detects aggression, adds calming messages
- **Shield**: Detects negotiation, provides policy guidance

### Pillar 3: Ledger-Lock
Automatic agreement detection and documentation with PDF receipts and SMS

---

## 🎊 Ready to Demo!

**Start here:**
```bash
open websocket-backend/webrtc-call-demo.html
cat DEMO_WITHOUT_CONNECT.md
```

**You have everything you need!** 🚀
