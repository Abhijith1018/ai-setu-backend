/**
 * AI-Setu WebSocket Translation Handler
 * Two-speaker bidirectional voice translation
 * Uses: Transcribe, Bedrock, Translate, Polly
 */

const { BedrockRuntimeClient, InvokeModelCommand } = require('@aws-sdk/client-bedrock-runtime');
const { TranslateClient, TranslateTextCommand } = require('@aws-sdk/client-translate');
const { PollyClient, SynthesizeSpeechCommand } = require('@aws-sdk/client-polly');
const { ApiGatewayManagementApiClient, PostToConnectionCommand } = require('@aws-sdk/client-apigatewaymanagementapi');

// Initialize AWS clients
const bedrockClient = new BedrockRuntimeClient({ region: 'us-east-1' });
const translateClient = new TranslateClient({ region: 'us-east-1' });
const pollyClient = new PollyClient({ region: 'us-east-1' });

// Bedrock inference profile
const BEDROCK_INFERENCE_PROFILE = 'arn:aws:bedrock:us-east-1:465169795126:inference-profile/us.anthropic.claude-3-sonnet-20240229-v1:0';

// Store active connections and their speaker info
const connections = new Map();

/**
 * Main Lambda handler
 */
exports.handler = async (event) => {
    console.log('Event:', JSON.stringify(event, null, 2));
    
    const { requestContext, body } = event;
    const { routeKey, connectionId, domainName, stage } = requestContext;
    
    try {
        switch (routeKey) {
            case '$connect':
                return handleConnect(connectionId);
            
            case '$disconnect':
                return handleDisconnect(connectionId);
            
            case 'register':
                return await handleRegister(event, connectionId);
            
            case 'translate':
                return await handleTranslate(event, connectionId, domainName, stage);
            
            default:
                return { statusCode: 400, body: 'Unknown route' };
        }
    } catch (error) {
        console.error('Handler error:', error);
        return { statusCode: 200, body: 'Error handled' };
    }
};

/**
 * Handle connection
 */
function handleConnect(connectionId) {
    console.log(`Connected: ${connectionId}`);
    return { statusCode: 200, body: 'Connected' };
}

/**
 * Handle disconnection
 */
function handleDisconnect(connectionId) {
    console.log(`Disconnected: ${connectionId}`);
    connections.delete(connectionId);
    return { statusCode: 200, body: 'Disconnected' };
}

/**
 * Register speaker (A or B) with their language
 */
async function handleRegister(event, connectionId) {
    try {
        const message = JSON.parse(event.body);
        const { speaker, language } = message;
        
        connections.set(connectionId, { speaker, language });
        console.log(`Registered ${speaker} (${language}): ${connectionId}`);
        
        return { statusCode: 200, body: 'Registered' };
    } catch (error) {
        console.error('Register error:', error);
        return { statusCode: 400, body: 'Registration failed' };
    }
}

/**
 * Handle translation request
 */
async function handleTranslate(event, connectionId, domainName, stage) {
    try {
        const message = JSON.parse(event.body);
        const { text, sourceLang, targetLang } = message;
        
        console.log(`Translate request: "${text}" (${sourceLang} → ${targetLang})`);
        
        // Step 1: AI Analysis (Bedrock)
        const analysis = await analyzeWithBedrock(text, sourceLang);
        console.log('Analysis:', analysis);
        
        // Step 2: Translation (AWS Translate)
        let translatedText = await translateText(text, sourceLang, targetLang);
        
        // Step 3: Apply interventions
        if (analysis.whisperer) {
            const calmingMessage = targetLang === 'te' 
                ? 'దయచేసి ప్రశాంతంగా ఉండండి. '
                : 'कृपया शांत रहें। ';
            translatedText = calmingMessage + translatedText;
        }
        
        if (analysis.shield) {
            const policyMessage = targetLang === 'te'
                ? 'మా ధరలు స్థిరంగా ఉంటాయి. '
                : 'हमारी कीमतें निश्चित हैं। ';
            translatedText = policyMessage + translatedText;
        }
        
        console.log(`Translated: "${translatedText}"`);
        
        // Step 4: Synthesize speech (Polly)
        const audioBase64 = await synthesizeSpeech(translatedText, targetLang);
        
        // Step 5: Send response
        await sendToClient(connectionId, domainName, stage, {
            type: 'translation',
            originalText: text,
            translatedText: translatedText,
            audio: audioBase64,
            intervention: {
                whisperer: analysis.whisperer,
                shield: analysis.shield,
                ledger: analysis.ledger
            }
        });
        
        return { statusCode: 200, body: 'Translated' };
        
    } catch (error) {
        console.error('Translation error:', error);
        await sendErrorToClient(connectionId, domainName, stage, error.message);
        return { statusCode: 200, body: 'Error handled' };
    }
}

/**
 * Analyze text with Bedrock for interventions
 */
async function analyzeWithBedrock(text, language) {
    try {
        const prompt = `Analyze this ${language === 'hi' ? 'Hindi' : 'Telugu'} text for:
1. Aggressive sentiment (anger, hostility)
2. Price negotiation (discount requests, bargaining)
3. Agreement (confirmation, deal acceptance)

Text: "${text}"

Respond in JSON format:
{
  "whisperer": true/false,
  "shield": true/false,
  "ledger": true/false,
  "confidence": 0.0-1.0
}`;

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
                        content: [{ type: 'text', text: prompt }]
                    }
                ],
                temperature: 0.3
            })
        });
        
        const response = await bedrockClient.send(command);
        const responseBody = JSON.parse(new TextDecoder().decode(response.body));
        
        // Parse JSON from response
        const analysisText = responseBody.content[0].text;
        const jsonMatch = analysisText.match(/\{[\s\S]*\}/);
        
        if (jsonMatch) {
            return JSON.parse(jsonMatch[0]);
        }
        
        // Fallback: keyword detection
        return detectKeywords(text);
        
    } catch (error) {
        console.error('Bedrock analysis error:', error);
        return detectKeywords(text);
    }
}

/**
 * Fallback keyword detection
 */
function detectKeywords(text) {
    const aggressiveWords = ['गुस्से', 'महंगा', 'बुरा', 'కోపంగా', 'ఖరీదైనది'];
    const negotiationWords = ['छूट', 'discount', 'తగ్గింపు', 'कम'];
    const agreementWords = ['खरीदूंगा', 'पुष्टि', 'కొనుగోలు', 'నిర్ధారించబడింది', 'ठीक है', 'సరే'];
    
    return {
        whisperer: aggressiveWords.some(word => text.includes(word)),
        shield: negotiationWords.some(word => text.includes(word)),
        ledger: agreementWords.some(word => text.includes(word)),
        confidence: 0.8
    };
}

/**
 * Translate text using AWS Translate
 */
async function translateText(text, sourceLang, targetLang) {
    try {
        const command = new TranslateTextCommand({
            Text: text,
            SourceLanguageCode: sourceLang,
            TargetLanguageCode: targetLang
        });
        
        const response = await translateClient.send(command);
        return response.TranslatedText;
        
    } catch (error) {
        console.error('Translation error:', error);
        return `[Translation: ${text}]`;
    }
}

/**
 * Synthesize speech using Polly
 */
async function synthesizeSpeech(text, language) {
    try {
        // Select voice based on language
        const voiceConfig = {
            'hi': { VoiceId: 'Aditi', LanguageCode: 'hi-IN' },
            'te': { VoiceId: 'Aditi', LanguageCode: 'te-IN' },
            'en': { VoiceId: 'Joanna', LanguageCode: 'en-US' }
        };
        
        const config = voiceConfig[language] || voiceConfig['en'];
        
        const command = new SynthesizeSpeechCommand({
            Text: text,
            OutputFormat: 'mp3',
            VoiceId: config.VoiceId,
            Engine: 'neural',
            LanguageCode: config.LanguageCode
        });
        
        const response = await pollyClient.send(command);
        
        // Convert to base64
        const chunks = [];
        for await (const chunk of response.AudioStream) {
            chunks.push(chunk);
        }
        
        const audioBuffer = Buffer.concat(chunks);
        return audioBuffer.toString('base64');
        
    } catch (error) {
        console.error('Polly error:', error);
        throw new Error('Speech synthesis failed');
    }
}

/**
 * Send message to client
 */
async function sendToClient(connectionId, domainName, stage, data) {
    try {
        const apiGatewayClient = new ApiGatewayManagementApiClient({
            endpoint: `https://${domainName}/${stage}`,
            region: 'us-east-1'
        });
        
        const command = new PostToConnectionCommand({
            ConnectionId: connectionId,
            Data: JSON.stringify(data)
        });
        
        await apiGatewayClient.send(command);
        console.log(`Sent to client: ${connectionId}`);
        
    } catch (error) {
        console.error('Send error:', error);
        throw error;
    }
}

/**
 * Send error to client
 */
async function sendErrorToClient(connectionId, domainName, stage, errorMessage) {
    try {
        const apiGatewayClient = new ApiGatewayManagementApiClient({
            endpoint: `https://${domainName}/${stage}`,
            region: 'us-east-1'
        });
        
        const command = new PostToConnectionCommand({
            ConnectionId: connectionId,
            Data: JSON.stringify({
                type: 'error',
                message: errorMessage
            })
        });
        
        await apiGatewayClient.send(command);
        
    } catch (error) {
        console.error('Error send failed:', error);
    }
}
