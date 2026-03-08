# CRITICAL: Telugu TTS Not Supported by AWS Polly

## Problem
AWS Polly **DOES NOT support Telugu (te-IN)** language for text-to-speech synthesis.

### Supported Indian Languages in AWS Polly:
- ✅ English (Indian) - `en-IN`
- ✅ Hindi - `hi-IN`
- ❌ Telugu - `te-IN` - **NOT SUPPORTED**

Source: [AWS Polly Supported Languages](https://docs.aws.amazon.com/polly/latest/dg/supported-languages.html)

## Current Impact
- Hindi → Telugu translation works (Transcribe + Translate)
- But Polly cannot generate Telugu speech
- This is why Telugu audio files show 0 seconds duration
- The error "Call is not in-progress" happens because we're trying to play empty/invalid audio

## Solutions

### Option 1: Use Google Cloud Text-to-Speech (Recommended)
Google Cloud TTS supports Telugu with multiple voices:
- Language code: `te-IN`
- Voices: `te-IN-Standard-A`, `te-IN-Standard-B`
- [Google Cloud TTS Supported Languages](https://cloud.google.com/text-to-speech/docs/voices)

**Pros:**
- Native Telugu support
- High quality voices
- Similar API to AWS Polly

**Cons:**
- Need Google Cloud account
- Additional service to manage
- Mixed cloud providers

### Option 2: Use Azure Cognitive Services Speech
Azure supports Telugu:
- Language code: `te-IN`
- Voices: `te-IN-ShrutiNeural`, `te-IN-MohanNeural`
- [Azure TTS Supported Languages](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support)

**Pros:**
- Native Telugu support
- Neural voices available

**Cons:**
- Need Azure account
- Additional service to manage

### Option 3: Use Amazon Translate + English Voice (Workaround)
Translate Telugu text to English, then use Polly English voice:
- Translate: Hindi → Telugu (for display/SMS)
- TTS: Hindi → English → Polly English voice

**Pros:**
- Stay within AWS ecosystem
- No additional accounts needed

**Cons:**
- Not true Telugu speech
- User hears English, not Telugu
- Defeats the purpose of multilingual support

### Option 4: Use Open Source TTS (gTTS, Coqui TTS)
Use open-source TTS libraries:
- gTTS (Google Text-to-Speech) - free but limited
- Coqui TTS - self-hosted, supports multiple languages

**Pros:**
- Free or low cost
- Can be self-hosted

**Cons:**
- Lower quality than commercial services
- Need to manage infrastructure
- May have latency issues

## Recommended Immediate Action

**Use Google Cloud Text-to-Speech for Telugu**

1. **Setup Google Cloud Account**:
   ```bash
   # Install Google Cloud TTS SDK
   npm install @google-cloud/text-to-speech
   ```

2. **Get API Credentials**:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or use existing
   - Enable Cloud Text-to-Speech API
   - Create service account and download JSON key

3. **Update Code**:
   ```javascript
   const textToSpeech = require('@google-cloud/text-to-speech');
   const googleTtsClient = new textToSpeech.TextToSpeechClient({
       keyFilename: 'path/to/service-account-key.json'
   });
   
   async function synthesizeSpeech(text, languageCode) {
       if (languageCode === 'te-IN') {
           // Use Google Cloud TTS for Telugu
           const request = {
               input: { text: text },
               voice: { 
                   languageCode: 'te-IN',
                   name: 'te-IN-Standard-A'
               },
               audioConfig: { 
                   audioEncoding: 'LINEAR16',
                   sampleRateHertz: 8000
               }
           };
           
           const [response] = await googleTtsClient.synthesizeSpeech(request);
           return response.audioContent;
       } else {
           // Use AWS Polly for Hindi
           // ... existing Polly code
       }
   }
   ```

4. **Environment Variables**:
   ```bash
   GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account-key.json
   ```

## Alternative: Change Demo Languages

If you want to stay within AWS ecosystem only, change the demo to use:
- **Caller A**: Hindi (hi-IN) - Polly voice: Aditi
- **Caller B**: English (en-IN) - Polly voice: Aditi or Raveena

Both are fully supported by AWS Polly.

## Next Steps

1. **Decide on solution** - Google Cloud TTS or change languages?
2. **If Google Cloud**: Set up account and get credentials
3. **If change languages**: Update `.env` file and server.js language codes
4. **Test**: Verify audio generation works for both languages

## Current Error Explanation

The errors you're seeing:
```
❌ Error playing audio for caller_B: Call is not in-progress. Cannot redirect.
```

This happens because:
1. Polly tries to generate Telugu audio but fails silently (unsupported language)
2. Returns empty or invalid audio (0 seconds duration)
3. We try to play this invalid audio in the call
4. Twilio rejects it or call state changes
5. Error occurs

Once we use a TTS service that supports Telugu, this error will be resolved.
