# AI-Setu: Real-Time Bidirectional Translation System

## Project Overview

AI-Setu is a real-time bidirectional translation system that enables seamless communication between speakers of different languages over phone calls. The system uses AWS services (Transcribe, Translate, Polly) and Twilio for voice communication.

## Current Implementation: Hindi ↔ English

- **Caller A**: Hindi speaker (+917207658298)
- **Caller B**: English speaker (+917989408248)
- **Real-time translation**: Both directions working
- **Audio buffer**: 7 seconds for optimal transcription quality

## System Architecture

### Components

1. **Twilio Integration** (`twilio-integration/server.js`)
   - WebSocket server for real-time audio streaming
   - Handles bidirectional audio processing
   - Manages call state and audio buffering

2. **AWS Services**
   - **Transcribe**: Speech-to-text (Hindi & English)
   - **Translate**: Text translation (Hindi ↔ English)
   - **Polly**: Text-to-speech (Hindi & English using Aditi voice)
   - **S3**: Audio file storage and Polly output hosting
   - **Bedrock**: AI analysis (currently disabled due to payment issue)

3. **Translation Pipeline**
   ```
   Audio Input → Buffer (7s) → Transcribe → Translate → Polly → S3 → Play in Call
   ```

## Key Features

### ✅ Working Features

1. **Bidirectional Translation**
   - Hindi → English: Fully functional
   - English → Hindi: Fully functional
   - Processing time: ~15 seconds per exchange

2. **Audio Processing**
   - Mu-law to PCM conversion
   - 7-second audio buffering for quality
   - WAV format conversion for AWS services

3. **Call Management**
   - Automatic dialing of both parties
   - WebSocket-based audio streaming
   - Call state tracking

4. **Performance Optimizations**
   - Faster Transcribe polling (0.5s intervals)
   - Skipped Bedrock analysis (saves 2-3s)
   - Detailed timing logs for debugging

### ⚠️ Pending Features (Bedrock Payment Issue)

1. **AI Whisperer**: Detects aggressive sentiment and adds calming messages
2. **AI Shield**: Detects price negotiation and enforces pricing policy
3. **Ledger-Lock**: Detects agreements, generates PDF receipts, sends SMS

## Setup Instructions

### Prerequisites

1. **Node.js** (v14 or higher)
2. **AWS Account** with services enabled:
   - Transcribe
   - Translate
   - Polly
   - S3
   - Bedrock (optional, for AI features)
3. **Twilio Account** with:
   - Phone number
   - Account SID and Auth Token
4. **ngrok** for webhook tunneling

### Installation

1. **Install dependencies**:
   ```bash
   cd twilio-integration
   npm install
   ```

2. **Configure environment** (`.env` file):
   ```env
   AWS_REGION=us-east-1
   AWS_ACCESS_KEY_ID=your_key
   AWS_SECRET_ACCESS_KEY=your_secret
   BEDROCK_REGION=us-east-1
   PORT=3000
   S3_BUCKET_NAME=your-bucket-name
   CALLER_A_LANGUAGE=hi-IN
   CALLER_B_LANGUAGE=en-IN
   ```

3. **Configure Twilio** (in `server.js`):
   ```javascript
   const TWILIO_ACCOUNT_SID = 'your_account_sid';
   const TWILIO_AUTH_TOKEN = 'your_auth_token';
   const TWILIO_PHONE_NUMBER = 'your_twilio_number';
   const CALLER_A_PHONE = '+917207658298';
   const CALLER_B_PHONE = '+917989408248';
   ```

4. **Setup S3 bucket**:
   ```bash
   # Run the bucket creation script
   create-bucket-us-east-1.bat
   
   # Enable public access for Polly audio
   fix-s3-public-access.bat
   ```

5. **Start ngrok**:
   ```bash
   ngrok http 3000
   ```
   Copy the ngrok URL and update `NGROK_DOMAIN` in `server.js`

### Running the System

1. **Start server**:
   ```bash
   cd twilio-integration
   node server.js
   ```

2. **Initiate calls**:
   - Open browser: `http://localhost:3000/start`
   - Both phones will ring
   - Answer both calls

3. **Demo conversation**:
   - Follow the script in `DEMO_SCRIPT_COMPLETE.md`
   - Speak for at least 7 seconds
   - Wait 15 seconds for translation

## File Structure

```
ai-setu-backend/
├── twilio-integration/
│   ├── server.js              # Main server (LATEST)
│   ├── .env                   # Configuration (LATEST)
│   ├── package.json           # Dependencies
│   └── polly-audio-test/      # Audio test files
├── cdk/                       # AWS CDK infrastructure
├── lambda/                    # Lambda functions
├── docs/                      # Architecture docs
├── DEMO_SCRIPT_COMPLETE.md    # Demo script (LATEST)
├── HINDI_ENGLISH_DEMO_READY.md # Setup guide (LATEST)
├── SPEED_OPTIMIZATION_DONE.md  # Performance notes (LATEST)
├── CRITICAL_TELUGU_TTS_ISSUE.md # Telugu limitation (LATEST)
├── AWS_COMPLETE_SETUP.md      # AWS setup guide
├── AWS_SERVICES_SETUP.md      # Service configuration
└── README.md                  # This file
```

## Performance Metrics

### Current Performance
- Audio buffering: 7 seconds
- Transcribe: 8-12 seconds (main bottleneck)
- Translate: 0.2 seconds
- Polly: 0.5 seconds
- S3 + Play: 0.3 seconds
- **Total: ~16-20 seconds per exchange**

### Bottleneck Analysis
The main delay is AWS Transcribe batch processing. For production, consider:
- AWS Transcribe Streaming API (< 1 second latency)
- Parallel processing
- Connection pooling

## Known Issues

1. **Telugu Not Supported**
   - AWS Polly doesn't support Telugu (te-IN)
   - Solution: Use Google Cloud TTS or switch to Hindi ↔ English
   - Current: Using Hindi ↔ English (all AWS)

2. **Bedrock Payment Issue**
   - Model access denied due to invalid payment instrument
   - Affects: AI Whisperer, Shield, and Ledger-Lock features
   - Solution: Enable Claude 3 Haiku in AWS Console

3. **Call Disconnection**
   - Calls may disconnect if audio playback fails
   - Solution: Ensure S3 bucket has public access policy

## Demo Script

See `DEMO_SCRIPT_COMPLETE.md` for detailed demo instructions including:
- Exact phrases to speak (Hindi & English)
- Timing for each exchange
- Pronunciation guides
- Quick reference cards

## AWS Services Configuration

### Region: us-east-1
All services must be in the same region for optimal performance.

### Required IAM Permissions
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "transcribe:*",
        "translate:*",
        "polly:*",
        "s3:*",
        "bedrock:InvokeModel"
      ],
      "Resource": "*"
    }
  ]
}
```

## Troubleshooting

### No translation heard
- Check: Did you speak for at least 7 seconds?
- Check: Did you wait 15 seconds?
- Solution: Speak slower and longer

### Call disconnects
- Reason: Audio playback failed or call ended
- Solution: Don't hang up too early, wait for audio

### Transcription wrong
- Reason: Background noise or unclear speech
- Solution: Speak clearly, reduce background noise

### S3 access denied
- Reason: Bucket policy not configured
- Solution: Run `fix-s3-public-access.bat`

## Future Enhancements

1. **Real-time Streaming**
   - Implement AWS Transcribe Streaming API
   - Reduce latency to < 3 seconds

2. **Multi-language Support**
   - Add Google Cloud TTS for Telugu
   - Support more language pairs

3. **AI Features**
   - Fix Bedrock payment issue
   - Enable Whisperer, Shield, Ledger-Lock

4. **Production Deployment**
   - Deploy to AWS Lambda
   - Use API Gateway for webhooks
   - Implement connection pooling

## Technical Details

### Audio Format
- Input: Mu-law (8kHz, 8-bit, mono)
- Processing: PCM (8kHz, 16-bit, mono)
- Output: WAV (8kHz, 16-bit, mono)

### Buffer Size
- 7 seconds = 56,000 bytes (mu-law)
- 7 seconds = 112,000 bytes (PCM)

### Polly Voice
- Hindi: Aditi (standard engine)
- English: Aditi (Indian English, standard engine)

## Credits

- **AWS Services**: Transcribe, Translate, Polly, S3, Bedrock
- **Twilio**: Voice communication and Media Streams
- **Node.js**: Server runtime
- **WebSocket**: Real-time audio streaming

## License

[Your License Here]

## Contact

[Your Contact Information]

---

**Last Updated**: March 8, 2026
**Version**: 1.0 (Hindi ↔ English)
**Status**: Demo Ready ✅
