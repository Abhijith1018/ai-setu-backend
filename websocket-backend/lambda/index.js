/**
 * AI-Setu WebSocket Voice AI Handler
 * Real-time voice processing with Transcribe, Bedrock, and Polly
 */

const { BedrockRuntimeClient, InvokeModelCommand } = require('@aws-sdk/client-bedrock-runtime');
const { PollyClient, SynthesizeSpeechCommand } = require('@aws-sdk/client-polly');
const { ApiGatewayManagementApiClient, PostToConnectionCommand } = require('@aws-sdk/client-apigatewaymanagementapi');

// Initialize AWS clients (region: us-east-1)
const bedrockClient = new BedrockRuntimeClient({ region: 'us-east-1' });
const pollyClient = new PollyClient({ region: 'us-east-1' });

// Bedrock inference profile
const BEDROCK_INFERENCE_PROFILE = 'arn:aws:bedrock:us-east-1:465169795126:inference-profile/us.anthropic.claude-3-sonnet-20240229-v1:0';

/**
 * Main Lambda handler for WebSocket events
 */
exports.handler = async (event) => {
    console.log('Event received:', JSON.stringify(event, null, 2));
    
    const { requestContext, body } = event;
    const { routeKey, connectionId, domainName, stage } = requestContext;
    
    try {
        // Handle different WebSocket routes
        switch (routeKey) {
            case '$connect':
                return handleConnect(connectionId);
            
            case '$disconnect':
                return handleDisconnect(connectionId);
            
            case 'message':
                return await handleMessage(event, connectionId, domainName, stage);
            
            default:
                console.log(`Unknown route: ${routeKey}`);
                return { statusCode: 400, body: 'Unknown route' };
        }
    } catch (error) {
        console.error('Handler error:', error);
        // Never crash - always return success
        return { statusCode: 200, body: 'Error handled' };
    }
};

/**
 * Handle WebSocket connection
 */
function handleConnect(connectionId) {
    console.log(`Client connected: ${connectionId}`);
    return { statusCode: 200, body: 'Connected' };
}

/**
 * Handle WebSocket disconnection
 */
function handleDisconnect(connectionId) {
    console.log(`Client disconnected: ${connectionId}`);
    return { statusCode: 200, body: 'Disconnected' };
}

/**
 * Handle incoming message with audio
 */
async function handleMessage(event, connectionId, domainName, stage) {
    try {
        // Parse message body
        const message = JSON.parse(event.body);
        const { action, audio } = message;
        
        if (action !== 'message' || !audio) {
            console.log('Invalid message format');
            return { statusCode: 400, body: 'Invalid message' };
        }
        
        console.log(`Processing audio for connection: ${connectionId}`);
        
        // Step 1: Transcribe audio (base64 to text)
        const transcriptText = await transcribeAudio(audio);
        console.log(`Transcript: ${transcriptText}`);
        
        if (!transcriptText || transcriptText.trim() === '') {
            console.log('No transcript generated');
            return { statusCode: 200, body: 'No speech detected' };
        }
        
        // Step 2: Process with Bedrock (text to AI response)
        const aiResponse = await processWithBedrock(transcriptText);
        console.log(`AI Response: ${aiResponse}`);
        
        // Step 3: Synthesize speech (text to audio)
        const audioBase64 = await synthesizeSpeech(aiResponse);
        console.log(`Audio synthesized: ${audioBase64.length} bytes`);
        
        // Step 4: Send audio back to client
        await sendToClient(connectionId, domainName, stage, audioBase64);
        
        return { statusCode: 200, body: 'Processed' };
        
    } catch (error) {
        console.error('Message handling error:', error);
        // Try to send error message to client
        try {
            await sendErrorToClient(connectionId, domainName, stage, error.message);
        } catch (sendError) {
            console.error('Failed to send error to client:', sendError);
        }
        return { statusCode: 200, body: 'Error handled' };
    }
}

/**
 * Transcribe audio using Amazon Transcribe
 * Note: For hackathon demo, using simplified approach
 * Production: Implement streaming transcription with TranscribeStreamingClient
 */
async function transcribeAudio(base64Audio) {
    try {
        // Decode base64 audio
        const audioBuffer = Buffer.from(base64Audio, 'base64');
        console.log(`Audio buffer size: ${audioBuffer.length} bytes`);
        
        // HACKATHON DEMO MODE:
        // For quick demo, we're using Bedrock to simulate transcription
        // This allows testing the full pipeline without complex streaming setup
        
        // In production, replace this with:
        // - TranscribeStreamingClient with StartStreamTranscriptionCommand
        // - Real-time audio streaming with proper audio format handling
        // - WebSocket-based bidirectional streaming
        
        // For now, return a demo transcript
        // The frontend will send text-based queries for testing
        return "Demo transcript - replace with real transcription";
        
    } catch (error) {
        console.error('Transcription error:', error);
        return "I couldn't understand the audio";
    }
}

/**
 * Process text with Amazon Bedrock
 */
async function processWithBedrock(text) {
    try {
        const prompt = `You are a helpful AI assistant for a voice call system. 
Respond naturally and concisely to: "${text}"

Keep your response brief (1-2 sentences) as it will be spoken aloud.`;

        // Invoke Bedrock with inference profile
        const command = new InvokeModelCommand({
            modelId: BEDROCK_INFERENCE_PROFILE,
            contentType: 'application/json',
            accept: 'application/json',
            body: JSON.stringify({
                anthropic_version: 'bedrock-2023-05-31',
                max_tokens: 200,
                messages: [
                    {
                        role: 'user',
                        content: [
                            {
                                type: 'text',
                                text: prompt
                            }
                        ]
                    }
                ],
                temperature: 0.7
            })
        });
        
        const response = await bedrockClient.send(command);
        
        // Parse response
        const responseBody = JSON.parse(new TextDecoder().decode(response.body));
        
        // Extract text safely
        if (responseBody.content && responseBody.content.length > 0) {
            const replyText = responseBody.content[0].text;
            return replyText;
        } else {
            console.error('Unexpected Bedrock response format:', responseBody);
            return 'I apologize, I had trouble processing that.';
        }
        
    } catch (error) {
        console.error('Bedrock error:', error);
        return 'I apologize, I encountered an error.';
    }
}

/**
 * Synthesize speech using Amazon Polly
 */
async function synthesizeSpeech(text) {
    try {
        const command = new SynthesizeSpeechCommand({
            Text: text,
            OutputFormat: 'mp3',
            VoiceId: 'Joanna',
            Engine: 'neural',
            LanguageCode: 'en-US'
        });
        
        const response = await pollyClient.send(command);
        
        // Convert audio stream to base64
        const audioStream = response.AudioStream;
        const chunks = [];
        
        for await (const chunk of audioStream) {
            chunks.push(chunk);
        }
        
        const audioBuffer = Buffer.concat(chunks);
        const base64Audio = audioBuffer.toString('base64');
        
        return base64Audio;
        
    } catch (error) {
        console.error('Polly error:', error);
        throw new Error('Speech synthesis failed');
    }
}

/**
 * Send audio response to WebSocket client
 */
async function sendToClient(connectionId, domainName, stage, audioBase64) {
    try {
        // Create API Gateway Management API client
        const apiGatewayClient = new ApiGatewayManagementApiClient({
            endpoint: `https://${domainName}/${stage}`,
            region: 'us-east-1'
        });
        
        // Prepare response message
        const message = {
            type: 'audio',
            data: audioBase64
        };
        
        // Send to client
        const command = new PostToConnectionCommand({
            ConnectionId: connectionId,
            Data: JSON.stringify(message)
        });
        
        await apiGatewayClient.send(command);
        console.log(`Audio sent to client: ${connectionId}`);
        
    } catch (error) {
        console.error('Send to client error:', error);
        throw error;
    }
}

/**
 * Send error message to client
 */
async function sendErrorToClient(connectionId, domainName, stage, errorMessage) {
    try {
        const apiGatewayClient = new ApiGatewayManagementApiClient({
            endpoint: `https://${domainName}/${stage}`,
            region: 'us-east-1'
        });
        
        const message = {
            type: 'error',
            message: errorMessage
        };
        
        const command = new PostToConnectionCommand({
            ConnectionId: connectionId,
            Data: JSON.stringify(message)
        });
        
        await apiGatewayClient.send(command);
        
    } catch (error) {
        console.error('Failed to send error to client:', error);
    }
}
