/**
 * Test script for AI-Setu Twilio Integration
 * Tests individual components without requiring Twilio
 */

const AWS = require('aws-sdk');
require('dotenv').config();

// AWS Configuration
AWS.config.update({ region: process.env.AWS_REGION || 'ap-south-1' });

const translate = new AWS.Translate();
const polly = new AWS.Polly();
const bedrock = new AWS.BedrockRuntime({ region: process.env.BEDROCK_REGION || 'us-east-1' });
const s3 = new AWS.S3();
const sns = new AWS.SNS();

console.log('🧪 AI-Setu Component Test Suite\n');

// Test 1: AWS Credentials
async function testAWSCredentials() {
    console.log('Test 1: AWS Credentials');
    try {
        const sts = new AWS.STS();
        const identity = await sts.getCallerIdentity().promise();
        console.log('✅ AWS credentials valid');
        console.log(`   Account: ${identity.Account}`);
        console.log(`   User: ${identity.Arn}\n`);
        return true;
    } catch (error) {
        console.error('❌ AWS credentials invalid:', error.message);
        console.log('   Fix: Check your .env file\n');
        return false;
    }
}

// Test 2: S3 Bucket Access
async function testS3Access() {
    console.log('Test 2: S3 Bucket Access');
    const bucketName = process.env.S3_BUCKET_NAME || 'ai-setu-transcribe-temp';
    
    try {
        await s3.headBucket({ Bucket: bucketName }).promise();
        console.log(`✅ S3 bucket accessible: ${bucketName}\n`);
        return true;
    } catch (error) {
        if (error.code === 'NotFound') {
            console.error(`❌ S3 bucket not found: ${bucketName}`);
            console.log(`   Fix: Create bucket with: aws s3 mb s3://${bucketName}\n`);
        } else {
            console.error('❌ S3 access error:', error.message);
            console.log('   Fix: Check IAM permissions\n');
        }
        return false;
    }
}

// Test 3: Amazon Translate
async function testTranslate() {
    console.log('Test 3: Amazon Translate');
    try {
        const result = await translate.translateText({
            Text: 'नमस्ते, मैं अमित हूं',
            SourceLanguageCode: 'hi',
            TargetLanguageCode: 'te'
        }).promise();
        
        console.log('✅ Translation working');
        console.log(`   Hindi: नमस्ते, मैं अमित हूं`);
        console.log(`   Telugu: ${result.TranslatedText}\n`);
        return true;
    } catch (error) {
        console.error('❌ Translation failed:', error.message);
        console.log('   Fix: Check IAM permissions for translate:TranslateText\n');
        return false;
    }
}

// Test 4: Amazon Polly
async function testPolly() {
    console.log('Test 4: Amazon Polly');
    try {
        const result = await polly.synthesizeSpeech({
            Text: 'నమస్కారం',
            OutputFormat: 'pcm',
            VoiceId: 'Aditi',
            LanguageCode: 'te-IN',
            Engine: 'neural',
            SampleRate: '8000'
        }).promise();
        
        console.log('✅ Speech synthesis working');
        console.log(`   Voice: Aditi (Telugu)`);
        console.log(`   Audio size: ${result.AudioStream.length} bytes\n`);
        return true;
    } catch (error) {
        console.error('❌ Speech synthesis failed:', error.message);
        console.log('   Fix: Check IAM permissions for polly:SynthesizeSpeech\n');
        return false;
    }
}

// Test 5: Amazon Bedrock
async function testBedrock() {
    console.log('Test 5: Amazon Bedrock (Claude 3.5)');
    try {
        const response = await bedrock.invokeModel({
            modelId: 'anthropic.claude-3-5-sonnet-20241022-v2:0',
            contentType: 'application/json',
            accept: 'application/json',
            body: JSON.stringify({
                anthropic_version: 'bedrock-2023-05-31',
                max_tokens: 100,
                messages: [{
                    role: 'user',
                    content: 'Respond with just "Hello from Claude 3.5!"'
                }]
            })
        }).promise();
        
        const responseBody = JSON.parse(response.body.toString());
        const text = responseBody.content[0].text;
        
        console.log('✅ Bedrock working');
        console.log(`   Model: Claude 3.5 Sonnet`);
        console.log(`   Response: ${text}\n`);
        return true;
    } catch (error) {
        console.error('❌ Bedrock failed:', error.message);
        if (error.message.includes('access')) {
            console.log('   Fix: Enable Claude 3.5 in Bedrock console → Model access\n');
        } else {
            console.log('   Fix: Check IAM permissions for bedrock:InvokeModel\n');
        }
        return false;
    }
}

// Test 6: Amazon Transcribe
async function testTranscribe() {
    console.log('Test 6: Amazon Transcribe');
    try {
        const transcribe = new AWS.TranscribeService();
        await transcribe.listTranscriptionJobs({ MaxResults: 1 }).promise();
        
        console.log('✅ Transcribe accessible');
        console.log('   Note: Full test requires audio file\n');
        return true;
    } catch (error) {
        console.error('❌ Transcribe failed:', error.message);
        console.log('   Fix: Check IAM permissions for transcribe:ListTranscriptionJobs\n');
        return false;
    }
}

// Test 7: Amazon SNS (SMS)
async function testSNS() {
    console.log('Test 7: Amazon SNS (SMS)');
    try {
        const attributes = await sns.getSMSAttributes().promise();
        
        console.log('✅ SNS accessible');
        console.log(`   SMS Type: ${attributes.attributes.DefaultSMSType || 'Not set'}`);
        console.log('   Note: SMS sending requires verified phone numbers\n');
        return true;
    } catch (error) {
        console.error('❌ SNS failed:', error.message);
        console.log('   Fix: Check IAM permissions for sns:GetSMSAttributes\n');
        return false;
    }
}

// Test 8: Audio Format Conversion
function testAudioConversion() {
    console.log('Test 8: Audio Format Conversion');
    try {
        // Test mu-law to PCM conversion
        const testMuLaw = Buffer.from([0xFF, 0x00, 0x80, 0x7F]);
        const pcmBuffer = Buffer.alloc(testMuLaw.length * 2);
        
        for (let i = 0; i < testMuLaw.length; i++) {
            const muLawByte = testMuLaw[i];
            const pcmValue = muLawToPCM(muLawByte);
            pcmBuffer.writeInt16LE(pcmValue, i * 2);
        }
        
        console.log('✅ Audio conversion working');
        console.log(`   mu-law → PCM: ${testMuLaw.length} bytes → ${pcmBuffer.length} bytes\n`);
        return true;
    } catch (error) {
        console.error('❌ Audio conversion failed:', error.message);
        return false;
    }
}

// Helper: mu-law to PCM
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

// Test 9: Environment Variables
function testEnvironmentVariables() {
    console.log('Test 9: Environment Variables');
    
    const required = [
        'AWS_REGION',
        'AWS_ACCESS_KEY_ID',
        'AWS_SECRET_ACCESS_KEY',
        'BEDROCK_REGION',
        'S3_BUCKET_NAME'
    ];
    
    const missing = required.filter(key => !process.env[key]);
    
    if (missing.length === 0) {
        console.log('✅ All required environment variables set\n');
        return true;
    } else {
        console.error('❌ Missing environment variables:');
        missing.forEach(key => console.log(`   - ${key}`));
        console.log('   Fix: Check your .env file\n');
        return false;
    }
}

// Test 10: PDFKit
function testPDFKit() {
    console.log('Test 10: PDFKit (PDF Generation)');
    try {
        const PDFDocument = require('pdfkit');
        console.log('✅ PDFKit installed and ready\n');
        return true;
    } catch (error) {
        console.error('❌ PDFKit not found');
        console.log('   Fix: npm install pdfkit\n');
        return false;
    }
}

// Run all tests
async function runAllTests() {
    console.log('═══════════════════════════════════════════════════════\n');
    
    const results = {
        'Environment Variables': testEnvironmentVariables(),
        'Audio Conversion': testAudioConversion(),
        'PDFKit': testPDFKit(),
        'AWS Credentials': await testAWSCredentials(),
        'S3 Bucket': await testS3Access(),
        'Amazon Translate': await testTranslate(),
        'Amazon Polly': await testPolly(),
        'Amazon Bedrock': await testBedrock(),
        'Amazon Transcribe': await testTranscribe(),
        'Amazon SNS': await testSNS()
    };
    
    console.log('═══════════════════════════════════════════════════════');
    console.log('📊 Test Results Summary\n');
    
    let passed = 0;
    let failed = 0;
    
    Object.entries(results).forEach(([test, result]) => {
        const status = result ? '✅' : '❌';
        console.log(`${status} ${test}`);
        if (result) passed++;
        else failed++;
    });
    
    console.log('\n═══════════════════════════════════════════════════════');
    console.log(`Total: ${passed + failed} tests`);
    console.log(`Passed: ${passed}`);
    console.log(`Failed: ${failed}`);
    
    if (failed === 0) {
        console.log('\n🎉 All tests passed! Your system is ready to use.');
        console.log('   Run: npm start');
    } else {
        console.log('\n⚠️  Some tests failed. Please fix the issues above.');
        console.log('   See SETUP_GUIDE.md for detailed instructions.');
    }
    
    console.log('═══════════════════════════════════════════════════════\n');
}

// Run tests
runAllTests().catch(error => {
    console.error('Fatal error:', error);
    process.exit(1);
});
