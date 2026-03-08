/**
 * Twilio Integration Server for AI-Setu
 * Handles bidirectional translation with AWS services
 */

// Load environment variables from .env file
require('dotenv').config();

const WebSocket = require('ws');
const express = require('express');
const AWS = require('aws-sdk');
const { Transform } = require('stream');
const twilio = require('twilio');

// Google Cloud Text-to-Speech for Telugu support
let googleTtsClient = null;
try {
    const textToSpeech = require('@google-cloud/text-to-speech');
    googleTtsClient = new textToSpeech.TextToSpeechClient();
    console.log('✅ Google Cloud TTS initialized for Telugu support');
} catch (error) {
    console.log('⚠️  Google Cloud TTS not available - Telugu TTS will not work');
    console.log('   Run: npm install @google-cloud/text-to-speech');
}

// Twilio Configuration
const TWILIO_ACCOUNT_SID = process.env.TWILIO_ACCOUNT_SID || 'ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx';
const TWILIO_AUTH_TOKEN = process.env.TWILIO_AUTH_TOKEN || 'your_auth_token_here';
const TWILIO_PHONE_NUMBER = process.env.TWILIO_PHONE_NUMBER || '+1XXXXXXXXXX';
const CALLER_A_PHONE = process.env.CALLER_A_PHONE || '+91XXXXXXXXXX';
const CALLER_B_PHONE = process.env.CALLER_B_PHONE || '+91XXXXXXXXXX';
const NGROK_DOMAIN = process.env.NGROK_DOMAIN || 'your-domain.ngrok-free.app';

// Initialize Twilio client
const twilioClient = twilio(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN);

// AWS Configuration
const AWS_REGION = process.env.AWS_REGION || 'ap-south-1';
const BEDROCK_REGION = process.env.BEDROCK_REGION || 'us-east-1';

AWS.config.update({ region: AWS_REGION });

const transcribe = new AWS.TranscribeService({ region: AWS_REGION });
const translate = new AWS.Translate({ region: AWS_REGION });
const polly = new AWS.Polly({ region: AWS_REGION });
const bedrock = new AWS.BedrockRuntime({ region: BEDROCK_REGION });
const s3_client = new AWS.S3({ region: AWS_REGION });
const sns = new AWS.SNS({ region: AWS_REGION });

// S3 bucket for transcription files (MUST be in same region as Transcribe)
const S3_BUCKET_NAME = process.env.S3_BUCKET_NAME || 'ai-setu-transcribe-temp';

// Server setup
const app = express();
const PORT = process.env.PORT || 3000;

// Store active connections
const connections = {
    caller_A: null,
    caller_B: null
};

// Store active call SIDs for updating calls
const callSids = {
    caller_A: null,
    caller_B: null
};

// Store conversation history for Ledger-Lock
const conversationHistory = {
    caller_A: [],
    caller_B: []
};

// Audio buffers for accumulating chunks (need at least 0.5 seconds for Transcribe)
const audioBuffers = {
    caller_A: [],
    caller_B: []
};

// Minimum audio duration - set to 7 seconds for optimal transcription
// At 8kHz mu-law, 1 second = 8000 bytes, so 7 seconds = 56000 bytes
const MIN_AUDIO_BUFFER_SIZE = 56000; // 7 seconds of audio

// WebSocket Server
const wss = new WebSocket.Server({ noServer: true });

// HTTP Server
const server = app.listen(PORT, () => {
    console.log(`🚀 Twilio Integration Server running on port ${PORT}`);
    console.log(`📞 Caller A WebSocket: ws://localhost:${PORT}/respond/caller_A`);
    console.log(`📞 Caller B WebSocket: ws://localhost:${PORT}/respond/caller_B`);
    console.log(`🌍 AWS Region: ${AWS_REGION}`);
    console.log(`🤖 Bedrock Region: ${BEDROCK_REGION}`);
    console.log(`🪣 S3 Bucket: ${S3_BUCKET_NAME}`);
    console.log(``);
    console.log(`🎬 To start both calls, visit: http://localhost:${PORT}/start`);
});

// Health check endpoint
app.get('/', (req, res) => {
    res.json({
        status: 'healthy',
        service: 'AI-Setu Twilio Integration',
        connections: {
            caller_A: connections.caller_A ? 'connected' : 'disconnected',
            caller_B: connections.caller_B ? 'connected' : 'disconnected'
        }
    });
});

// START ENDPOINT - Hit this URL to make both phones ring!
app.get('/start', async (req, res) => {
    try {
        console.log('🚀 Initiating calls to Caller A and Caller B...');
        
        // 1. Dial Caller A (Hindi speaker)
        const twimlA = `<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>Welcome to AI Setu. You are Caller A. Please speak in Hindi.</Say>
    <Connect>
        <Stream url="wss://${NGROK_DOMAIN}/stream/caller_A" />
    </Connect>
    <Pause length="14400"/>
</Response>`;
        
        const callA = await twilioClient.calls.create({
            to: CALLER_A_PHONE,
            from: TWILIO_PHONE_NUMBER,
            twiml: twimlA
        });
        
        console.log(`📞 Calling Caller A (Hindi): ${CALLER_A_PHONE} (Call SID: ${callA.sid})`);
        callSids.caller_A = callA.sid;  // Store call SID
        
        // 2. Dial Caller B (English speaker)
        const twimlB = `<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>Welcome to AI Setu. You are Caller B. Please speak in English.</Say>
    <Connect>
        <Stream url="wss://${NGROK_DOMAIN}/stream/caller_B" />
    </Connect>
    <Pause length="14400"/>
</Response>`;
        
        const callB = await twilioClient.calls.create({
            to: CALLER_B_PHONE,
            from: TWILIO_PHONE_NUMBER,
            twiml: twimlB
        });
        
        console.log(`📞 Calling Caller B (English): ${CALLER_B_PHONE} (Call SID: ${callB.sid})`);
        callSids.caller_B = callB.sid;  // Store call SID
        
        res.json({
            message: 'Both phones are ringing now!',
            caller_A: { phone: CALLER_A_PHONE, call_sid: callA.sid },
            caller_B: { phone: CALLER_B_PHONE, call_sid: callB.sid }
        });
        
    } catch (error) {
        console.error('❌ Error starting calls:', error);
        res.status(500).json({
            error: 'Failed to start calls',
            message: error.message
        });
    }
});

// Upgrade HTTP to WebSocket
server.on('upgrade', (request, socket, head) => {
    const pathname = request.url;
    
    // Support both /respond/ and /stream/ endpoints
    if (pathname.startsWith('/respond/') || pathname.startsWith('/stream/')) {
        wss.handleUpgrade(request, socket, head, (ws) => {
            wss.emit('connection', ws, request);
        });
    } else {
        socket.destroy();
    }
});

// WebSocket Connection Handler
wss.on('connection', (ws, request) => {
    const pathname = request.url;
    const callerId = pathname.split('/').pop(); // caller_A or caller_B
    
    console.log(`✅ ${callerId} connected (WebSocket)`);
    connections[callerId] = ws;
    
    // Determine languages
    const isCallerA = callerId === 'caller_A';
    const sourceLanguage = isCallerA ? 'hi-IN' : 'en-IN'; // Hindi or English
    const targetLanguage = isCallerA ? 'en-IN' : 'hi-IN'; // English or Hindi
    const translateSource = isCallerA ? 'hi' : 'en';
    const translateTarget = isCallerA ? 'en' : 'hi';
    
    console.log(`🎤 ${callerId}: ${sourceLanguage} → ${targetLanguage}`);
    
    // Handle incoming audio from Twilio
    ws.on('message', async (message) => {
        try {
            const data = JSON.parse(message);
            
            if (data.event === 'media') {
                // Twilio sends base64 encoded mu-law audio in small chunks
                const audioPayload = data.media.payload;
                
                // Decode base64 to binary BEFORE buffering
                const binaryChunk = Buffer.from(audioPayload, 'base64');
                
                // Add binary data to buffer (not base64 string!)
                audioBuffers[callerId].push(binaryChunk);
                
                // Calculate total buffered audio size
                const totalBufferSize = audioBuffers[callerId].reduce((sum, chunk) => {
                    return sum + chunk.length;
                }, 0);
                
                // Log buffer progress every 8000 bytes (1 second)
                if (totalBufferSize % 8000 < 160) { // Log roughly once per second
                    const seconds = (totalBufferSize / 8000).toFixed(1);
                    console.log(`🎙️  ${callerId} buffer: ${seconds}s (${totalBufferSize} bytes)`);
                }
                
                // Only process when we have enough audio (at least 4 seconds)
                if (totalBufferSize >= MIN_AUDIO_BUFFER_SIZE) {
                    console.log(`✅ ${callerId} buffer full (${(totalBufferSize/8000).toFixed(1)}s), processing...`);
                    
                    // Combine all buffered binary chunks
                    const combinedBinary = Buffer.concat(audioBuffers[callerId]);
                    
                    // Clear buffer
                    audioBuffers[callerId] = [];
                    
                    // Process the combined audio through AWS pipeline (pass binary directly)
                    await processAudio(
                        combinedBinary,
                        callerId,
                        sourceLanguage,
                        targetLanguage,
                        translateSource,
                        translateTarget
                    );
                }
            }
            
            if (data.event === 'start') {
                console.log(`🎬 ${callerId} call started`);
                // Clear any existing buffer
                audioBuffers[callerId] = [];
            }
            
            if (data.event === 'stop') {
                console.log(`🛑 ${callerId} call ended`);
                
                // Process any remaining buffered audio
                if (audioBuffers[callerId].length > 0) {
                    const combinedBinary = Buffer.concat(audioBuffers[callerId]);
                    audioBuffers[callerId] = [];
                    
                    await processAudio(
                        combinedBinary,
                        callerId,
                        sourceLanguage,
                        targetLanguage,
                        translateSource,
                        translateTarget
                    );
                }
                
                // Check for agreement in conversation
                await checkForAgreement(callerId);
            }
            
        } catch (error) {
            console.error(`❌ Error processing message from ${callerId}:`, error);
        }
    });
    
    ws.on('close', () => {
        console.log(`❌ ${callerId} disconnected`);
        connections[callerId] = null;
        audioBuffers[callerId] = []; // Clear buffer
    });
    
    ws.on('error', (error) => {
        console.error(`❌ WebSocket error for ${callerId}:`, error);
    });
});

/**
 * Process audio through AWS services
 */
async function processAudio(
    muLawBinary,  // Now receives binary Buffer directly, not base64
    callerId,
    sourceLanguage,
    targetLanguage,
    translateSource,
    translateTarget
) {
    const startTime = Date.now();
    try {
        console.log(`🔄 Processing audio from ${callerId}`);
        
        // Step 1: Convert mu-law to PCM (muLawBinary is already a Buffer)
        const step1Start = Date.now();
        const pcmAudio = await convertMuLawToPCM(muLawBinary);
        console.log(`⏱️  Step 1 (mu-law→PCM): ${Date.now() - step1Start}ms`);
        
        // Check audio duration (8kHz sample rate, 16-bit = 2 bytes per sample)
        const durationSeconds = pcmAudio.length / (8000 * 2);
        console.log(`⏱️  Audio duration: ${durationSeconds.toFixed(2)} seconds`);
        
        // Skip if audio is too short (less than 1 second)
        if (durationSeconds < 1.0) {
            console.log(`⚠️  Audio too short (${durationSeconds.toFixed(2)}s), skipping transcription`);
            return;
        }
        
        // Step 2: Transcribe with Amazon Transcribe
        const step2Start = Date.now();
        const transcribedText = await transcribeAudio(pcmAudio, sourceLanguage, callerId);
        console.log(`⏱️  Step 2 (Transcribe): ${Date.now() - step2Start}ms`);
        
        if (!transcribedText) {
            console.log(`⚠️ No speech detected from ${callerId}`);
            return;
        }
        
        console.log(`📝 ${callerId} said: ${transcribedText}`);
        
        // Store in conversation history
        conversationHistory[callerId].push({
            timestamp: new Date().toISOString(),
            text: transcribedText,
            language: sourceLanguage
        });
        
        // Step 3: AI Analysis with Bedrock - SKIP for now (payment issue)
        // This saves 2-3 seconds per request
        const aiAnalysis = { whisperer: false, shield: false, agreement: false };
        
        // Step 4: Translate with Amazon Translate
        const step4Start = Date.now();
        let translatedText = await translateText(
            transcribedText,
            translateSource,
            translateTarget
        );
        console.log(`⏱️  Step 4 (Translate): ${Date.now() - step4Start}ms`);
        
        // Step 5: Apply AI interventions
        if (aiAnalysis.whisperer) {
            console.log(`⚠️ Whisperer activated for ${callerId}`);
            const calmingMessage = translateTarget === 'en' 
                ? 'Please stay calm. '
                : 'कृपया शांत रहें। ';
            translatedText = calmingMessage + translatedText;
        }
        
        if (aiAnalysis.shield) {
            console.log(`💰 Shield activated for ${callerId}`);
            const policyMessage = translateTarget === 'en'
                ? 'Our prices are fixed. '
                : 'हमारी कीमतें निश्चित हैं। ';
            translatedText = policyMessage + translatedText;
        }
        
        console.log(`🔄 Translated: ${translatedText}`);
        console.log(`📍 ${callerId} (${sourceLanguage}) → translating to ${targetLanguage}`);
        
        // Step 6: Synthesize speech with Amazon Polly
        const step6Start = Date.now();
        const pollyAudio = await synthesizeSpeech(translatedText, targetLanguage);
        console.log(`⏱️  Step 6 (Polly): ${Date.now() - step6Start}ms`);
        
        if (pollyAudio.length === 0) {
            console.log(`⚠️ Polly returned empty audio`);
            return;
        }
        
        // Step 7: Upload Polly audio to S3 and play in call
        // Send translated audio to the OTHER caller
        const step7Start = Date.now();
        const otherCaller = callerId === 'caller_A' ? 'caller_B' : 'caller_A';
        console.log(`🎯 Sending ${targetLanguage} audio to ${otherCaller}`);
        await playPollyAudioInCall(pollyAudio, otherCaller, targetLanguage);
        console.log(`⏱️  Step 7 (S3 + Play): ${Date.now() - step7Start}ms`);
        
        const totalTime = Date.now() - startTime;
        console.log(`✅ Translation pipeline completed: ${callerId} → ${otherCaller} (Total: ${totalTime}ms / ${(totalTime/1000).toFixed(1)}s)`);
        
    } catch (error) {
        console.error(`❌ Error in processAudio:`, error);
    }
}

/**
 * Convert mu-law to PCM
 */
async function convertMuLawToPCM(muLawBuffer) {
    // muLawBuffer is now already a binary Buffer, not base64
    console.log(`🔊 Mu-law buffer size: ${muLawBuffer.length} bytes`);
    
    // mu-law to PCM conversion (each mu-law byte becomes 2 PCM bytes)
    const pcmBuffer = Buffer.alloc(muLawBuffer.length * 2);
    
    for (let i = 0; i < muLawBuffer.length; i++) {
        const muLawByte = muLawBuffer[i];
        const pcmValue = muLawToPCM(muLawByte);
        pcmBuffer.writeInt16LE(pcmValue, i * 2);
    }
    
    console.log(`🔊 PCM buffer size: ${pcmBuffer.length} bytes`);
    
    return pcmBuffer;
}

/**
 * mu-law to PCM conversion
 */
function muLawToPCM(muLawByte) {
    const BIAS = 0x84;
    const CLIP = 32635;
    
    muLawByte = ~muLawByte;
    const sign = (muLawByte & 0x80);
    const exponent = (muLawByte >> 4) & 0x07;
    const mantissa = muLawByte & 0x0F;
    
    let sample = mantissa << (exponent + 3);
    sample += BIAS << exponent;
    
    if (sign !== 0) {
        sample = -sample;
    }
    
    return Math.max(-CLIP, Math.min(CLIP, sample));
}

/**
 * Transcribe audio with Amazon Transcribe
 * Using AWS SDK v2 TranscribeService for batch transcription
 */
async function transcribeAudio(audioBuffer, languageCode, callerId = 'unknown') {
    try {
        console.log(`🎤 Transcribing audio (${languageCode})...`);
        
        // For real-time transcription, we need to use AWS Transcribe Streaming
        // However, for simplicity in this demo, we'll use a batch approach:
        // 1. Save audio to S3
        // 2. Start transcription job
        // 3. Wait for completion
        // 4. Get results
        
        // Generate unique filename with caller ID
        const timestamp = Date.now();
        const audioKey = `transcribe-input/${callerId}_${timestamp}.wav`;
        
        // Convert PCM to WAV format for Transcribe
        const wavBuffer = await convertPCMToWAV(audioBuffer);
        
        // Upload to S3
        await s3_client.putObject({
            Bucket: S3_BUCKET_NAME,
            Key: audioKey,
            Body: wavBuffer,
            ContentType: 'audio/wav'
        }).promise();
        
        console.log(`📤 Audio uploaded to S3: ${audioKey}`);
        
        // Start transcription job
        const jobName = `transcribe-job-${callerId}-${timestamp}`;
        await transcribe.startTranscriptionJob({
            TranscriptionJobName: jobName,
            LanguageCode: languageCode,
            MediaFormat: 'wav',
            Media: {
                MediaFileUri: `s3://${S3_BUCKET_NAME}/${audioKey}`
            },
            OutputBucketName: S3_BUCKET_NAME,
            // Explicitly set region to match S3 bucket
            Settings: {
                ShowSpeakerLabels: false
            }
        }).promise();
        
        console.log(`🔄 Transcription job started: ${jobName}`);
        
        // Wait for job completion with faster polling (reduced from 1 second to 0.5 seconds)
        let attempts = 0;
        const maxAttempts = 60; // 30 seconds max (60 attempts x 0.5 seconds)
        
        while (attempts < maxAttempts) {
            const jobStatus = await transcribe.getTranscriptionJob({
                TranscriptionJobName: jobName
            }).promise();
            
            const status = jobStatus.TranscriptionJob.TranscriptionJobStatus;
            
            if (status === 'COMPLETED') {
                // Get transcript from S3
                const transcriptUri = jobStatus.TranscriptionJob.Transcript.TranscriptFileUri;
                console.log(`📥 Transcript URI: ${transcriptUri}`);
                
                // Parse S3 URI - format: https://s3.region.amazonaws.com/bucket/key
                let transcriptKey;
                if (transcriptUri.includes('.amazonaws.com/')) {
                    // Extract everything after .amazonaws.com/
                    const afterDomain = transcriptUri.split('.amazonaws.com/')[1];
                    // Remove bucket name from the beginning (format: bucket/key)
                    const parts = afterDomain.split('/');
                    // Skip first part (bucket name) and join the rest
                    transcriptKey = parts.slice(1).join('/');
                } else {
                    // Fallback: assume it's just the key
                    transcriptKey = transcriptUri.split('/').slice(-1)[0];
                }
                
                console.log(`📥 Transcript key: ${transcriptKey}`);
                
                try {
                    const transcriptData = await s3_client.getObject({
                        Bucket: S3_BUCKET_NAME,
                        Key: transcriptKey
                    }).promise();
                    
                    const transcript = JSON.parse(transcriptData.Body.toString());
                    const transcribedText = transcript.results.transcripts[0].transcript;
                    
                    console.log(`✅ Transcription completed: ${transcribedText}`);
                    return transcribedText;
                } catch (s3Error) {
                    console.error('❌ Error fetching transcript from S3:', s3Error.message);
                    console.error('   Bucket:', S3_BUCKET_NAME);
                    console.error('   Key:', transcriptKey);
                    return null;
                }
                
            } else if (status === 'FAILED') {
                const failureReason = jobStatus.TranscriptionJob.FailureReason || 'Unknown reason';
                console.error(`❌ Transcription job failed: ${failureReason}`);
                return null;
            }
            
            // Wait 0.5 seconds before checking again (reduced from 1 second)
            await new Promise(resolve => setTimeout(resolve, 500));
            attempts++;
        }
        
        console.warn('⚠️ Transcription timeout');
        return null;
        
    } catch (error) {
        console.error('Transcribe error:', error);
        return null;
    }
}

/**
 * Convert PCM to WAV format for Transcribe
 */
async function convertPCMToWAV(pcmBuffer) {
    // WAV header for 8kHz, 16-bit, mono PCM
    const sampleRate = 8000;
    const numChannels = 1;
    const bitsPerSample = 16;
    const byteRate = sampleRate * numChannels * bitsPerSample / 8;
    const blockAlign = numChannels * bitsPerSample / 8;
    const dataSize = pcmBuffer.length;
    
    const header = Buffer.alloc(44);
    
    // RIFF header
    header.write('RIFF', 0);
    header.writeUInt32LE(36 + dataSize, 4);
    header.write('WAVE', 8);
    
    // fmt chunk
    header.write('fmt ', 12);
    header.writeUInt32LE(16, 16); // fmt chunk size
    header.writeUInt16LE(1, 20); // audio format (1 = PCM)
    header.writeUInt16LE(numChannels, 22);
    header.writeUInt32LE(sampleRate, 24);
    header.writeUInt32LE(byteRate, 28);
    header.writeUInt16LE(blockAlign, 32);
    header.writeUInt16LE(bitsPerSample, 34);
    
    // data chunk
    header.write('data', 36);
    header.writeUInt32LE(dataSize, 40);
    
    return Buffer.concat([header, pcmBuffer]);
}

/**
 * Analyze text with Amazon Bedrock
 */
async function analyzeWithBedrock(text, callerId) {
    try {
        const prompt = `Analyze this conversation text for:
1. Aggressive sentiment (anger, hostility)
2. Price negotiation attempts
3. Agreement/confirmation

Text: "${text}"

Respond in JSON format:
{
  "whisperer": boolean,
  "shield": boolean,
  "agreement": boolean,
  "confidence": number
}`;

        const params = {
            modelId: 'anthropic.claude-3-haiku-20240307-v1:0',  // Direct model ID (no us. prefix)
            contentType: 'application/json',
            accept: 'application/json',
            body: JSON.stringify({
                anthropic_version: 'bedrock-2023-05-31',
                max_tokens: 500,
                messages: [{
                    role: 'user',
                    content: prompt
                }]
            })
        };
        
        const response = await bedrock.invokeModel(params).promise();
        const responseBody = JSON.parse(response.body.toString());
        const analysisText = responseBody.content[0].text;
        
        // Parse JSON from response
        const jsonMatch = analysisText.match(/\{[\s\S]*\}/);
        if (jsonMatch) {
            const analysis = JSON.parse(jsonMatch[0]);
            console.log(`🤖 Bedrock analysis for ${callerId}:`, analysis);
            return analysis;
        }
        
        return { whisperer: false, shield: false, agreement: false };
        
    } catch (error) {
        console.error('Bedrock error:', error);
        return { whisperer: false, shield: false, agreement: false };
    }
}

/**
 * Translate text with Amazon Translate
 */
async function translateText(text, sourceLanguage, targetLanguage) {
    try {
        const params = {
            Text: text,
            SourceLanguageCode: sourceLanguage,
            TargetLanguageCode: targetLanguage
        };
        
        const result = await translate.translateText(params).promise();
        return result.TranslatedText;
        
    } catch (error) {
        console.error('Translate error:', error);
        return text;
    }
}

/**
 * Synthesize speech with Amazon Polly
 */
/**
 * Synthesize speech with Amazon Polly or Google Cloud TTS
 */
async function synthesizeSpeech(text, languageCode) {
    try {
        console.log(`🎵 Synthesizing "${text}" in ${languageCode}`);
        
        // Use Google Cloud TTS for Telugu (AWS Polly doesn't support it)
        if (languageCode === 'te-IN' && googleTtsClient) {
            console.log(`🗣️  Using Google Cloud TTS for Telugu`);
            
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
            const audioBuffer = Buffer.from(response.audioContent);
            
            console.log(`✅ Google TTS: Generated ${audioBuffer.length} bytes of audio for ${languageCode}`);
            
            // Save to local file for testing
            const fs = require('fs');
            const path = require('path');
            const testDir = path.join(__dirname, 'polly-audio-test');
            
            if (!fs.existsSync(testDir)) {
                fs.mkdirSync(testDir, { recursive: true });
            }
            
            const timestamp = Date.now();
            const filename = `google_${languageCode}_${timestamp}.pcm`;
            const filepath = path.join(testDir, filename);
            fs.writeFileSync(filepath, audioBuffer);
            console.log(`💾 Saved Google TTS audio: ${filepath}`);
            
            return audioBuffer;
        }
        
        // Use AWS Polly for Hindi and other supported languages
        console.log(`🗣️  Using AWS Polly for ${languageCode}`);
        
        let voiceId;
        if (languageCode.startsWith('hi')) {
            voiceId = 'Aditi';  // Hindi voice
        } else if (languageCode.startsWith('en')) {
            voiceId = 'Aditi';  // English (Indian) voice
        } else {
            voiceId = 'Aditi';  // Default
        }
        
        console.log(`🗣️  Using voice: ${voiceId} for ${languageCode}`);
        
        const params = {
            Text: text,
            OutputFormat: 'pcm',
            VoiceId: voiceId,
            LanguageCode: languageCode,
            Engine: 'standard',
            SampleRate: '8000'
        };
        
        const result = await polly.synthesizeSpeech(params).promise();
        console.log(`✅ Polly: Generated ${result.AudioStream.length} bytes of audio for ${languageCode}`);
        
        // Save to local file for testing
        const fs = require('fs');
        const path = require('path');
        const testDir = path.join(__dirname, 'polly-audio-test');
        
        if (!fs.existsSync(testDir)) {
            fs.mkdirSync(testDir, { recursive: true });
        }
        
        const timestamp = Date.now();
        const filename = `polly_${languageCode}_${timestamp}.pcm`;
        const filepath = path.join(testDir, filename);
        fs.writeFileSync(filepath, result.AudioStream);
        console.log(`💾 Saved Polly audio: ${filepath}`);
        
        return result.AudioStream;
        
    } catch (error) {
        console.error('❌ TTS error:', error.message);
        console.error('❌ TTS error details:', error);
        return Buffer.alloc(0);
    }
}

/**
 * Convert PCM to mu-law
 */
async function convertPCMToMuLaw(pcmBuffer) {
    const muLawBuffer = Buffer.alloc(pcmBuffer.length / 2);
    
    for (let i = 0; i < pcmBuffer.length; i += 2) {
        const pcmValue = pcmBuffer.readInt16LE(i);
        muLawBuffer[i / 2] = pcmToMuLaw(pcmValue);
    }
    
    return muLawBuffer.toString('base64');
}

/**
 * PCM to mu-law conversion
 */
function pcmToMuLaw(pcmValue) {
    const BIAS = 0x84;
    const CLIP = 32635;
    
    let sign = (pcmValue >> 8) & 0x80;
    if (sign !== 0) {
        pcmValue = -pcmValue;
    }
    
    if (pcmValue > CLIP) {
        pcmValue = CLIP;
    }
    
    pcmValue += BIAS;
    
    let exponent = 7;
    let expMask = 0x4000;
    
    while ((pcmValue & expMask) === 0 && exponent > 0) {
        exponent--;
        expMask >>= 1;
    }
    
    const mantissa = (pcmValue >> (exponent + 3)) & 0x0F;
    const muLawByte = ~(sign | (exponent << 4) | mantissa);
    
    return muLawByte & 0xFF;
}

/**
 * Play Polly audio in Twilio call
 * Takes PCM audio from Polly, converts to WAV, uploads to S3, and plays in call
 */
async function playPollyAudioInCall(pcmAudio, callerId, languageCode) {
    try {
        const callSid = callSids[callerId];
        
        console.log(`🎵 Attempting to play audio in ${callerId}'s call`);
        console.log(`   - Call SID: ${callSid || 'NOT FOUND'}`);
        console.log(`   - Language: ${languageCode}`);
        console.log(`   - Audio size: ${pcmAudio.length} bytes PCM`);
        
        if (!callSid) {
            console.log(`⚠️ ${callerId} - no call SID stored, cannot play audio`);
            console.log(`   Available call SIDs:`, callSids);
            return;
        }
        
        // 1. Convert Polly PCM (16-bit, 8kHz) to WAV
        const wavBuffer = convertPCMToWAVFile(pcmAudio);
        console.log(`   - WAV size: ${wavBuffer.length} bytes`);
        
        // 2. Save locally for testing
        const fs = require('fs');
        const path = require('path');
        const testDir = path.join(__dirname, 'polly-audio-test');
        if (!fs.existsSync(testDir)) {
            fs.mkdirSync(testDir, { recursive: true });
        }
        const timestamp = Date.now();
        const localFile = path.join(testDir, `${callerId}_${languageCode}_${timestamp}.wav`);
        fs.writeFileSync(localFile, wavBuffer);
        console.log(`💾 Saved locally: ${localFile}`);
        
        // 3. Upload to S3 with public access
        const s3Key = `polly-audio/${callerId}_${languageCode}_${timestamp}.wav`;
        await s3_client.putObject({
            Bucket: S3_BUCKET_NAME,
            Key: s3Key,
            Body: wavBuffer,
            ContentType: 'audio/wav'
            // Removed ACL - using bucket policy instead
        }).promise();
        
        const audioUrl = `https://${S3_BUCKET_NAME}.s3.${AWS_REGION}.amazonaws.com/${s3Key}`;
        console.log(`☁️  Uploaded to S3: ${audioUrl}`);
        
        // 4. Play audio in call using Twilio REST API
        console.log(`📞 Attempting to play audio in call ${callSid}...`);
        
        try {
            // Check call status first
            const call = await twilioClient.calls(callSid).fetch();
            console.log(`   Call status: ${call.status}`);
            
            if (call.status !== 'in-progress') {
                console.log(`⚠️ Call is ${call.status}, cannot play audio`);
                return;
            }
            
            // Redirect call to TwiML endpoint that will play audio and reconnect stream
            const playAudioUrl = `https://${NGROK_DOMAIN}/play-audio/${callerId}?url=${encodeURIComponent(audioUrl)}`;
            
            console.log(`   Redirecting to: ${playAudioUrl}`);
            
            await twilioClient.calls(callSid).update({
                url: playAudioUrl,
                method: 'POST'
            });
            
            console.log(`✅ Audio queued to play in ${callerId}'s call (${languageCode})`);
            
        } catch (callError) {
            console.error(`❌ Error updating call:`, callError.message);
        }
        
    } catch (error) {
        console.error(`❌ Error playing audio for ${callerId}:`, error.message);
        console.error(`   Full error:`, error);
    }
}

/**
 * Convert Polly PCM to WAV file
 * Polly gives us: 16-bit PCM, 8kHz, mono
 */
function convertPCMToWAVFile(pcmBuffer) {
    const sampleRate = 8000;
    const numChannels = 1;
    const bitsPerSample = 16;
    const byteRate = sampleRate * numChannels * bitsPerSample / 8;
    const blockAlign = numChannels * bitsPerSample / 8;
    const dataSize = pcmBuffer.length;
    
    const header = Buffer.alloc(44);
    
    // RIFF header
    header.write('RIFF', 0);
    header.writeUInt32LE(36 + dataSize, 4);
    header.write('WAVE', 8);
    
    // fmt chunk
    header.write('fmt ', 12);
    header.writeUInt32LE(16, 16);
    header.writeUInt16LE(1, 20);  // PCM format
    header.writeUInt16LE(numChannels, 22);
    header.writeUInt32LE(sampleRate, 24);
    header.writeUInt32LE(byteRate, 28);
    header.writeUInt16LE(blockAlign, 32);
    header.writeUInt16LE(bitsPerSample, 34);
    
    // data chunk
    header.write('data', 36);
    header.writeUInt32LE(dataSize, 40);
    
    return Buffer.concat([header, pcmBuffer]);
}

/**
 * Check for agreement and trigger Ledger-Lock
 */
async function checkForAgreement(callerId) {
    try {
        // Combine conversation from both callers
        const fullConversation = [
            ...conversationHistory.caller_A,
            ...conversationHistory.caller_B
        ].sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));
        
        const conversationText = fullConversation
            .map(msg => msg.text)
            .join('\n');
        
        console.log('🔍 Checking for agreement in conversation...');
        
        // Use Bedrock to extract agreement details
        const agreementDetails = await extractAgreementDetails(conversationText);
        
        if (agreementDetails.hasAgreement) {
            console.log('🔒 LEDGER-LOCK ACTIVATED!');
            console.log('Agreement details:', agreementDetails);
            
            // Generate PDF receipt
            const receiptUrl = await generateReceipt(agreementDetails);
            
            // Send SMS to both parties
            await sendSMS(agreementDetails, receiptUrl);
        }
        
    } catch (error) {
        console.error('Error checking for agreement:', error);
    }
}

/**
 * Extract agreement details with Bedrock
 */
async function extractAgreementDetails(conversationText) {
    try {
        const prompt = `Analyze this conversation and extract agreement details if present:

${conversationText}

Extract:
- Commodity/item
- Quantity
- Price
- Buyer name
- Seller name
- Is there a confirmed agreement?

Respond in JSON format:
{
  "hasAgreement": boolean,
  "commodity": string,
  "quantity": string,
  "price": string,
  "buyerName": string,
  "sellerName": string
}`;

        const params = {
            modelId: 'anthropic.claude-3-haiku-20240307-v1:0',  // Direct model ID (no us. prefix)
            contentType: 'application/json',
            accept: 'application/json',
            body: JSON.stringify({
                anthropic_version: 'bedrock-2023-05-31',
                max_tokens: 1000,
                messages: [{
                    role: 'user',
                    content: prompt
                }]
            })
        };
        
        const response = await bedrock.invokeModel(params).promise();
        const responseBody = JSON.parse(response.body.toString());
        const analysisText = responseBody.content[0].text;
        
        const jsonMatch = analysisText.match(/\{[\s\S]*\}/);
        if (jsonMatch) {
            return JSON.parse(jsonMatch[0]);
        }
        
        return { hasAgreement: false };
        
    } catch (error) {
        console.error('Error extracting agreement:', error);
        return { hasAgreement: false };
    }
}

/**
 * Generate PDF receipt using PDFKit
 */
async function generateReceipt(agreementDetails) {
    try {
        console.log('📄 Generating PDF receipt...');
        
        const PDFDocument = require('pdfkit');
        const fs = require('fs');
        
        // Create PDF document
        const doc = new PDFDocument();
        const timestamp = Date.now();
        const filename = `receipt_${timestamp}.pdf`;
        const filepath = `/tmp/${filename}`;
        
        // Pipe to file
        const stream = fs.createWriteStream(filepath);
        doc.pipe(stream);
        
        // Header
        doc.fillColor('#2980b9')
           .rect(0, 0, 612, 100)
           .fill();
        
        doc.fillColor('#ffffff')
           .fontSize(24)
           .text('AI-Setu: Ledger-Lock Receipt', 50, 40, { align: 'center' });
        
        // Reset color
        doc.fillColor('#000000');
        
        // Timestamp
        doc.fontSize(10)
           .text(`Generated: ${new Date().toISOString()}`, 50, 120, { align: 'right' });
        
        // Agreement status
        doc.fontSize(16)
           .fillColor('#2ecc71')
           .text('AGREEMENT CONFIRMED', 50, 160, { align: 'center' });
        
        // Details
        doc.fillColor('#000000')
           .fontSize(14)
           .text('Agreement Details', 50, 200);
        
        doc.moveTo(50, 220)
           .lineTo(550, 220)
           .stroke();
        
        const details = [
            ['Commodity:', agreementDetails.commodity || 'N/A'],
            ['Quantity:', agreementDetails.quantity || 'N/A'],
            ['Price:', agreementDetails.price || 'N/A'],
            ['Buyer:', agreementDetails.buyerName || 'N/A'],
            ['Seller:', agreementDetails.sellerName || 'N/A']
        ];
        
        let yPos = 240;
        details.forEach(([label, value]) => {
            doc.fontSize(12)
               .font('Helvetica-Bold')
               .text(label, 50, yPos);
            doc.font('Helvetica')
               .text(value, 200, yPos);
            yPos += 30;
        });
        
        // Notice
        doc.fontSize(12)
           .font('Helvetica-Bold')
           .text('Important Notice:', 50, yPos + 20);
        
        doc.fontSize(10)
           .font('Helvetica')
           .text(
               'This receipt is generated automatically by AI-Setu based on verbal agreement ' +
               'detected during the phone conversation. This document serves as a record of ' +
               'the agreement and should be verified by both parties.',
               50, yPos + 40,
               { width: 500, align: 'justify' }
           );
        
        // Footer
        doc.fontSize(8)
           .fillColor('#808080')
           .text('Powered by AI-Setu - Secure Real-time Translation & Agreement Tracking', 50, 700, { align: 'center' });
        
        // Finalize PDF
        doc.end();
        
        // Wait for stream to finish
        await new Promise((resolve, reject) => {
            stream.on('finish', resolve);
            stream.on('error', reject);
        });
        
        console.log(`✅ PDF generated: ${filepath}`);
        
        // Upload to S3
        const fileContent = fs.readFileSync(filepath);
        await s3_client.putObject({
            Bucket: S3_BUCKET_NAME,
            Key: `receipts/${filename}`,
            Body: fileContent,
            ContentType: 'application/pdf'
        }).promise();
        
        // Generate presigned URL (7 days)
        const presignedUrl = s3_client.getSignedUrl('getObject', {
            Bucket: S3_BUCKET_NAME,
            Key: `receipts/${filename}`,
            Expires: 604800 // 7 days
        });
        
        console.log(`✅ Receipt uploaded to S3: ${presignedUrl}`);
        
        return presignedUrl;
        
    } catch (error) {
        console.error('Error generating receipt:', error);
        return 'https://example.com/receipt.pdf';
    }
}

/**
 * Send SMS notifications
 */
async function sendSMS(agreementDetails, receiptUrl) {
    try {
        const message = `Agreement confirmed!
Commodity: ${agreementDetails.commodity}
Quantity: ${agreementDetails.quantity}
Price: ${agreementDetails.price}
Receipt: ${receiptUrl}`;

        // TODO: Add actual phone numbers
        const phoneNumbers = ['+91XXXXXXXXXX', '+91YYYYYYYYYY'];
        
        for (const phoneNumber of phoneNumbers) {
            await sns.publish({
                PhoneNumber: phoneNumber,
                Message: message
            }).promise();
            
            console.log(`📱 SMS sent to ${phoneNumber}`);
        }
        
    } catch (error) {
        console.error('Error sending SMS:', error);
    }
}

// TwiML endpoint for playing audio
app.post('/play-audio/:callerId', (req, res) => {
    const callerId = req.params.callerId;
    const audioUrl = req.query.url;
    
    console.log(`🎵 TwiML request to play audio for ${callerId}`);
    console.log(`   Audio URL: ${audioUrl}`);
    
    // Return TwiML that plays the audio and then reconnects to stream
    const twiml = `<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Play>${audioUrl}</Play>
    <Connect>
        <Stream url="wss://${NGROK_DOMAIN}/stream/${callerId}" />
    </Connect>
    <Pause length="14400"/>
</Response>`;
    
    res.type('text/xml');
    res.send(twiml);
});

// Health check endpoint
app.get('/health', (req, res) => {
    res.json({
        status: 'healthy',
        connections: {
            caller_A: connections.caller_A ? 'connected' : 'disconnected',
            caller_B: connections.caller_B ? 'connected' : 'disconnected'
        }
    });
});

console.log('🎉 AI-Setu Twilio Integration Server ready!');
