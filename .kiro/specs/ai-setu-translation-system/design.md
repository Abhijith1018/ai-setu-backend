# Design Document: AI-Setu Translation System

## Overview

AI-Setu is an airgapped real-time translation and AI-intervention system for Amazon Connect calls that enables seamless communication between callers speaking different languages (Hindi and Telugu). The system performs real-time audio transcription, translation, sentiment analysis, and audio synthesis while maintaining complete isolation from external networks. It leverages AWS services including Amazon Connect for telephony, Kinesis Video Streams for audio ingestion, Transcribe for speech-to-text, Bedrock for AI analysis, Translate for language conversion, and Polly for text-to-speech synthesis.

The system implements two critical AI intervention features: Shield (aggressive sentiment detection and call intervention) and Whisperer (market price negotiation detection and guidance). All processing occurs within a Python 3.10 Lambda function that orchestrates the entire translation pipeline with sub-second latency requirements.

The architecture is designed for production deployment with comprehensive error handling, IAM security boundaries, and AWS CDK infrastructure-as-code provisioning.

## Architecture

```mermaid
graph TB
    subgraph "Amazon Connect"
        CallerA[Caller A<br/>Hindi Speaker]
        CallerB[Caller B<br/>Telugu Speaker]
        ConnectCore[Connect Core<br/>Call Routing]
    end
    
    subgraph "Audio Ingestion Layer"
        KVSA[KVS Stream A<br/>Hindi Audio]
        KVSB[KVS Stream B<br/>Telugu Audio]
    end
    
    subgraph "Core Processing Lambda"
        StreamConsumer[KVS Stream Consumer]
        Transcriber[Transcribe Client<br/>Hindi → Text]
        AIAnalyzer[Bedrock Client<br/>Claude 3.5 Sonnet]
        Translator[Translate Client<br/>Hindi → Telugu]
        Synthesizer[Polly Client<br/>Text → Audio]
        AudioInjector[Connect API Client<br/>Audio Injection]
    end
    
    subgraph "AI Features"
        Shield[Shield Feature<br/>Aggression Detection]
        Whisperer[Whisperer Feature<br/>Price Negotiation]
    end
    
    CallerA -->|Audio Stream| ConnectCore
    CallerB -->|Audio Stream| ConnectCore
    ConnectCore -->|Stream| KVSA
    ConnectCore -->|Stream| KVSB
    
    KVSA -->|Consume| StreamConsumer
    StreamConsumer -->|Audio Chunks| Transcriber
    Transcriber -->|Hindi Text| AIAnalyzer
    AIAnalyzer -->|Analysis| Shield
    AIAnalyzer -->|Analysis| Whisperer
    AIAnalyzer -->|Processed Text| Translator
    Translator -->|Telugu Text| Synthesizer
    Synthesizer -->|Telugu Audio| AudioInjector
    AudioInjector -->|Inject| ConnectCore
    ConnectCore -->|Translated Audio| CallerB
```

## Main Processing Workflow

```mermaid
sequenceDiagram
    participant CA as Caller A (Hindi)
    participant AC as Amazon Connect
    participant KVS as Kinesis Video Stream
    participant Lambda as Processing Lambda
    participant Trans as Transcribe API
    participant Bedrock as Bedrock (Claude)
    participant Translate as Translate API
    participant Polly as Polly API
    participant CB as Caller B (Telugu)
    
    CA->>AC: Speak Hindi
    AC->>KVS: Stream audio chunks
    KVS->>Lambda: Consume stream
    Lambda->>Trans: Streaming transcription
    Trans-->>Lambda: Hindi text segments
    Lambda->>Bedrock: Analyze sentiment + context
    Bedrock-->>Lambda: Analysis result (Shield/Whisperer)
    
    alt Aggressive sentiment detected
        Lambda->>AC: Trigger intervention
        Lambda->>CB: Play warning message
    else Normal conversation
        Lambda->>Translate: Translate Hindi → Telugu
        Translate-->>Lambda: Telugu text
        Lambda->>Polly: Synthesize Telugu audio
        Polly-->>Lambda: Audio stream
        Lambda->>AC: Inject audio to contact
        AC->>CB: Play translated audio
    end
```

## Components and Interfaces

### Component 1: KVS Stream Consumer

**Purpose**: Consumes real-time audio streams from Amazon Kinesis Video Streams for both callers

**Interface**:
```python
class KVSStreamConsumer:
    def __init__(self, stream_arn: str, region: str):
        """Initialize KVS consumer with stream ARN and AWS region"""
        pass
    
    def get_media_stream(self) -> Iterator[bytes]:
        """
        Retrieve audio chunks from KVS stream
        
        Returns:
            Iterator yielding audio byte chunks (PCM format, 8kHz, 16-bit)
        """
        pass
    
    def close(self) -> None:
        """Close the stream connection and cleanup resources"""
        pass
```

**Responsibilities**:
- Establish connection to KVS stream using GetMedia API
- Parse MKV container format to extract audio fragments
- Buffer audio chunks for downstream processing
- Handle stream reconnection on transient failures
- Manage stream lifecycle and resource cleanup

**AWS API Calls**:
- `kinesisvideo:GetDataEndpoint` - Get streaming endpoint
- `kinesis-video-media:GetMedia` - Retrieve media stream


### Component 2: Transcription Engine

**Purpose**: Converts Hindi audio streams to text using Amazon Transcribe Streaming API

**Interface**:
```python
class TranscriptionEngine:
    def __init__(self, language_code: str = "hi-IN"):
        """Initialize transcription engine for specified language"""
        pass
    
    async def transcribe_stream(
        self, 
        audio_stream: AsyncIterator[bytes]
    ) -> AsyncIterator[TranscriptSegment]:
        """
        Transcribe audio stream in real-time
        
        Args:
            audio_stream: Async iterator of audio chunks
            
        Yields:
            TranscriptSegment objects with text, confidence, timestamps
        """
        pass
    
    def stop(self) -> None:
        """Stop transcription and cleanup"""
        pass
```

**Responsibilities**:
- Establish streaming transcription session with Amazon Transcribe
- Send audio chunks via HTTP/2 event stream
- Parse partial and final transcription results
- Handle speaker diarization if multiple speakers detected
- Manage session timeouts and reconnection logic

**AWS API Calls**:
- `transcribe:StartStreamTranscription` - Begin streaming session


### Component 3: AI Analyzer (Bedrock Integration)

**Purpose**: Analyzes transcribed text using Claude 3.5 Sonnet for sentiment detection and contextual understanding

**Interface**:
```python
class AIAnalyzer:
    def __init__(self, model_id: str = "anthropic.claude-3-5-sonnet-20241022-v2:0"):
        """Initialize Bedrock client with Claude model"""
        pass
    
    def analyze_sentiment(self, text: str, context: ConversationContext) -> SentimentAnalysis:
        """
        Analyze text for aggressive sentiment (Shield feature)
        
        Args:
            text: Transcribed text segment
            context: Conversation history and metadata
            
        Returns:
            SentimentAnalysis with aggression_score, intervention_required flag
        """
        pass
    
    def detect_negotiation(self, text: str, context: ConversationContext) -> NegotiationAnalysis:
        """
        Detect market price negotiation patterns (Whisperer feature)
        
        Args:
            text: Transcribed text segment
            context: Conversation history and metadata
            
        Returns:
            NegotiationAnalysis with price_mentioned, guidance_needed flag
        """
        pass
```

**Responsibilities**:
- Invoke Bedrock API with structured prompts for sentiment analysis
- Maintain conversation context window (last N messages)
- Calculate aggression scores based on language patterns
- Identify price negotiation keywords and patterns
- Generate intervention recommendations
- Handle API rate limits and retries

**AWS API Calls**:
- `bedrock-runtime:InvokeModel` - Invoke Claude for analysis


### Component 4: Translation Service

**Purpose**: Translates text between Hindi and Telugu using Amazon Translate

**Interface**:
```python
class TranslationService:
    def __init__(self):
        """Initialize Amazon Translate client"""
        pass
    
    def translate(
        self, 
        text: str, 
        source_lang: str = "hi", 
        target_lang: str = "te"
    ) -> TranslationResult:
        """
        Translate text from source to target language
        
        Args:
            text: Source text to translate
            source_lang: Source language code (hi for Hindi)
            target_lang: Target language code (te for Telugu)
            
        Returns:
            TranslationResult with translated_text and confidence
        """
        pass
    
    def batch_translate(self, texts: List[str], source_lang: str, target_lang: str) -> List[str]:
        """Translate multiple text segments efficiently"""
        pass
```

**Responsibilities**:
- Translate text segments with minimal latency
- Handle terminology customization for domain-specific terms
- Batch multiple short segments for efficiency
- Cache common phrases to reduce API calls
- Handle translation errors and fallback strategies

**AWS API Calls**:
- `translate:TranslateText` - Translate individual text


### Component 5: Speech Synthesizer

**Purpose**: Converts translated text to natural-sounding Telugu audio using Amazon Polly

**Interface**:
```python
class SpeechSynthesizer:
    def __init__(self, voice_id: str = "Aditi", engine: str = "neural"):
        """
        Initialize Polly client with voice configuration
        
        Args:
            voice_id: Polly voice ID for Telugu (Aditi supports Hindi/Telugu)
            engine: Speech engine (neural for higher quality)
        """
        pass
    
    def synthesize(self, text: str, output_format: str = "pcm") -> bytes:
        """
        Synthesize speech from text
        
        Args:
            text: Text to convert to speech
            output_format: Audio format (pcm for Connect compatibility)
            
        Returns:
            Audio bytes in specified format (8kHz, 16-bit PCM)
        """
        pass
    
    def synthesize_ssml(self, ssml: str) -> bytes:
        """Synthesize with SSML markup for prosody control"""
        pass
```

**Responsibilities**:
- Generate natural-sounding Telugu speech from translated text
- Apply SSML tags for emphasis, pauses, and prosody
- Optimize audio format for Amazon Connect (8kHz PCM)
- Handle text length limits (3000 characters per request)
- Cache synthesized audio for repeated phrases

**AWS API Calls**:
- `polly:SynthesizeSpeech` - Generate audio from text


### Component 6: Audio Injector

**Purpose**: Injects synthesized audio into Amazon Connect contact flow for the target caller

**Interface**:
```python
class AudioInjector:
    def __init__(self, instance_id: str):
        """Initialize Connect client with instance ID"""
        pass
    
    def inject_audio(
        self, 
        contact_id: str, 
        audio_data: bytes,
        participant_id: str
    ) -> InjectionResult:
        """
        Inject audio into active Connect contact
        
        Args:
            contact_id: Amazon Connect contact identifier
            audio_data: PCM audio bytes to inject
            participant_id: Target participant identifier
            
        Returns:
            InjectionResult with success status and latency metrics
        """
        pass
    
    def trigger_intervention(
        self, 
        contact_id: str, 
        intervention_type: str,
        message: str
    ) -> None:
        """Trigger Shield intervention (warning, call termination)"""
        pass
```

**Responsibilities**:
- Upload audio to S3 bucket for Connect access
- Invoke Connect API to play audio to specific participant
- Handle audio streaming with minimal latency
- Trigger contact flow interventions for Shield feature
- Monitor injection success and retry on failures

**AWS API Calls**:
- `connect:StartContactStreaming` - Enable streaming if not active
- `connect:UpdateContactAttributes` - Set attributes for intervention
- `s3:PutObject` - Upload audio for Connect playback


### Component 7: Orchestrator (Main Lambda Handler)

**Purpose**: Coordinates all components and manages the end-to-end translation pipeline

**Interface**:
```python
class TranslationOrchestrator:
    def __init__(self, config: SystemConfig):
        """Initialize all service clients and components"""
        pass
    
    async def process_call(self, event: ConnectEvent) -> None:
        """
        Main processing loop for active call
        
        Args:
            event: Lambda event from Amazon Connect trigger
        """
        pass
    
    async def handle_audio_stream(
        self, 
        stream_arn: str, 
        contact_id: str,
        source_lang: str,
        target_lang: str,
        target_participant_id: str
    ) -> None:
        """Process single audio stream through full pipeline"""
        pass
```

**Responsibilities**:
- Initialize all AWS service clients with proper configuration
- Manage concurrent processing of bidirectional audio streams
- Coordinate data flow between all components
- Implement circuit breaker patterns for fault tolerance
- Collect and emit CloudWatch metrics
- Handle Lambda lifecycle and graceful shutdown


## Data Models

### Model 1: ConnectEvent

```python
from dataclasses import dataclass
from typing import Dict, Optional

@dataclass
class ConnectEvent:
    """Lambda event triggered by Amazon Connect"""
    contact_id: str
    instance_id: str
    initial_contact_id: str
    participant_a: ParticipantInfo
    participant_b: ParticipantInfo
    stream_arn_a: str
    stream_arn_b: str
    attributes: Dict[str, str]
    timestamp: str
```

**Validation Rules**:
- `contact_id` must be valid UUID format
- `stream_arn_a` and `stream_arn_b` must be valid ARN format
- `participant_a` and `participant_b` must have different IDs
- `timestamp` must be ISO 8601 format

### Model 2: ParticipantInfo

```python
@dataclass
class ParticipantInfo:
    """Information about call participant"""
    participant_id: str
    language: str  # "hi" or "te"
    phone_number: Optional[str]
    participant_role: str  # "CUSTOMER" or "AGENT"
```

**Validation Rules**:
- `language` must be one of: "hi", "te"
- `participant_role` must be one of: "CUSTOMER", "AGENT"
- `phone_number` must match E.164 format if provided


### Model 3: TranscriptSegment

```python
@dataclass
class TranscriptSegment:
    """Transcribed text segment from Transcribe API"""
    text: str
    confidence: float
    start_time: float
    end_time: float
    is_partial: bool
    speaker_label: Optional[str]
```

**Validation Rules**:
- `confidence` must be between 0.0 and 1.0
- `start_time` must be less than `end_time`
- `text` must not be empty string
- `is_partial` indicates if segment is finalized

### Model 4: SentimentAnalysis

```python
@dataclass
class SentimentAnalysis:
    """AI analysis result for Shield feature"""
    aggression_score: float  # 0.0 to 1.0
    intervention_required: bool
    detected_patterns: List[str]
    confidence: float
    reasoning: str
```

**Validation Rules**:
- `aggression_score` must be between 0.0 and 1.0
- `intervention_required` is True if `aggression_score` > 0.7
- `detected_patterns` contains matched aggressive language patterns
- `confidence` must be between 0.0 and 1.0


### Model 5: NegotiationAnalysis

```python
@dataclass
class NegotiationAnalysis:
    """AI analysis result for Whisperer feature"""
    price_mentioned: bool
    extracted_price: Optional[float]
    negotiation_stage: str  # "initial", "counter", "final"
    guidance_needed: bool
    suggested_response: Optional[str]
```

**Validation Rules**:
- `negotiation_stage` must be one of: "initial", "counter", "final", "none"
- `extracted_price` must be positive number if present
- `guidance_needed` is True if negotiation detected and guidance available
- `suggested_response` provided only when `guidance_needed` is True

### Model 6: TranslationResult

```python
@dataclass
class TranslationResult:
    """Result from translation service"""
    translated_text: str
    source_language: str
    target_language: str
    confidence: float
    applied_terminology: List[str]
```

**Validation Rules**:
- `translated_text` must not be empty
- `source_language` and `target_language` must be valid ISO 639-1 codes
- `confidence` must be between 0.0 and 1.0
- `applied_terminology` lists custom terms used in translation


### Model 7: SystemConfig

```python
@dataclass
class SystemConfig:
    """System-wide configuration"""
    aws_region: str
    connect_instance_id: str
    audio_bucket_name: str
    bedrock_model_id: str
    transcribe_language_code: str
    polly_voice_id: str
    shield_threshold: float  # Aggression score threshold
    whisperer_enabled: bool
    max_context_messages: int  # Conversation history size
    audio_chunk_size: int  # Bytes per chunk
    retry_config: RetryConfig
```

**Validation Rules**:
- `aws_region` must be valid AWS region code
- `shield_threshold` must be between 0.0 and 1.0
- `max_context_messages` must be positive integer (recommended: 10-20)
- `audio_chunk_size` must be multiple of 320 (for 8kHz PCM)

### Model 8: ConversationContext

```python
@dataclass
class ConversationContext:
    """Maintains conversation state for AI analysis"""
    contact_id: str
    messages: List[Message]
    participant_a_language: str
    participant_b_language: str
    call_start_time: str
    metadata: Dict[str, Any]
```

**Validation Rules**:
- `messages` limited to `max_context_messages` from config
- Messages ordered chronologically
- Each message includes speaker, text, timestamp


## Algorithmic Pseudocode

### Main Processing Algorithm

```python
async def process_call(event: ConnectEvent) -> None:
    """
    Main algorithm for processing bidirectional translation call
    
    Preconditions:
    - event contains valid contact_id and stream ARNs
    - Both participants have valid language assignments
    - AWS service clients are initialized
    
    Postconditions:
    - Both audio streams processed concurrently
    - All translations delivered with < 2 second latency
    - Interventions triggered when aggression detected
    - Resources cleaned up on completion
    
    Loop Invariants:
    - Both processing tasks remain active until call ends
    - Conversation context stays synchronized
    - No audio segments dropped or duplicated
    """
    
    # Initialize conversation context
    context = ConversationContext(
        contact_id=event.contact_id,
        messages=[],
        participant_a_language=event.participant_a.language,
        participant_b_language=event.participant_b.language,
        call_start_time=event.timestamp,
        metadata={}
    )
    
    # Create concurrent tasks for bidirectional processing
    task_a_to_b = asyncio.create_task(
        handle_audio_stream(
            stream_arn=event.stream_arn_a,
            contact_id=event.contact_id,
            source_lang=event.participant_a.language,
            target_lang=event.participant_b.language,
            target_participant_id=event.participant_b.participant_id,
            context=context
        )
    )
    
    task_b_to_a = asyncio.create_task(
        handle_audio_stream(
            stream_arn=event.stream_arn_b,
            contact_id=event.contact_id,
            source_lang=event.participant_b.language,
            target_lang=event.participant_a.language,
            target_participant_id=event.participant_a.participant_id,
            context=context
        )
    )
    
    # Wait for both streams to complete or error
    try:
        await asyncio.gather(task_a_to_b, task_b_to_a)
    except Exception as e:
        logger.error(f"Stream processing error: {e}")
        # Cleanup and emit metrics
        await cleanup_resources(context)
        raise
    finally:
        # Ensure resources released
        await cleanup_resources(context)
```


### Audio Stream Processing Algorithm

```python
async def handle_audio_stream(
    stream_arn: str,
    contact_id: str,
    source_lang: str,
    target_lang: str,
    target_participant_id: str,
    context: ConversationContext
) -> None:
    """
    Process single audio stream through full translation pipeline
    
    Preconditions:
    - stream_arn is valid and accessible
    - source_lang and target_lang are supported languages
    - target_participant_id exists in active contact
    - context is initialized and thread-safe
    
    Postconditions:
    - All audio segments transcribed and translated
    - Translated audio injected to target participant
    - Context updated with all messages
    - Stream resources released
    
    Loop Invariants:
    - Audio chunks processed in chronological order
    - No segments skipped or reordered
    - Context remains consistent across iterations
    - Latency stays below threshold for each segment
    """
    
    # Initialize stream consumer
    consumer = KVSStreamConsumer(stream_arn=stream_arn, region=config.aws_region)
    transcriber = TranscriptionEngine(language_code=source_lang)
    
    try:
        # Get audio stream iterator
        audio_stream = consumer.get_media_stream()
        
        # Start transcription stream
        transcript_stream = transcriber.transcribe_stream(audio_stream)
        
        # Process each transcript segment
        async for segment in transcript_stream:
            # Skip partial results for latency optimization
            if segment.is_partial:
                continue
            
            # Add to conversation context
            context.messages.append(Message(
                speaker=source_lang,
                text=segment.text,
                timestamp=segment.start_time
            ))
            
            # Trim context to max size
            if len(context.messages) > config.max_context_messages:
                context.messages = context.messages[-config.max_context_messages:]
            
            # AI Analysis (Shield + Whisperer)
            sentiment = await ai_analyzer.analyze_sentiment(segment.text, context)
            negotiation = await ai_analyzer.detect_negotiation(segment.text, context)
            
            # Shield intervention check
            if sentiment.intervention_required:
                await audio_injector.trigger_intervention(
                    contact_id=contact_id,
                    intervention_type="aggression_warning",
                    message="Please maintain respectful communication"
                )
                # Log intervention
                logger.warning(f"Shield intervention triggered: {sentiment.reasoning}")
                continue  # Skip translation for aggressive content
            
            # Whisperer guidance check
            if negotiation.guidance_needed and negotiation.suggested_response:
                # Inject guidance to agent (if target is agent)
                await inject_guidance_message(
                    contact_id=contact_id,
                    participant_id=target_participant_id,
                    guidance=negotiation.suggested_response
                )
            
            # Translate text
            translation = await translator.translate(
                text=segment.text,
                source_lang=source_lang,
                target_lang=target_lang
            )
            
            # Synthesize audio
            audio_data = await synthesizer.synthesize(
                text=translation.translated_text,
                output_format="pcm"
            )
            
            # Inject audio to target participant
            result = await audio_injector.inject_audio(
                contact_id=contact_id,
                audio_data=audio_data,
                participant_id=target_participant_id
            )
            
            # Emit latency metric
            latency = time.time() - segment.end_time
            emit_metric("TranslationLatency", latency, "Seconds")
            
    except Exception as e:
        logger.error(f"Stream processing error: {e}")
        raise
    finally:
        # Cleanup resources
        consumer.close()
        transcriber.stop()
```


### Shield Sentiment Analysis Algorithm

```python
def analyze_sentiment(text: str, context: ConversationContext) -> SentimentAnalysis:
    """
    Analyze text for aggressive sentiment using Bedrock Claude
    
    Preconditions:
    - text is non-empty string
    - context contains recent conversation history
    - Bedrock client is initialized
    
    Postconditions:
    - Returns SentimentAnalysis with valid aggression_score (0.0-1.0)
    - intervention_required flag set correctly based on threshold
    - detected_patterns list populated with matched patterns
    
    Loop Invariants: N/A (no loops)
    """
    
    # Build prompt with conversation context
    context_messages = "\n".join([
        f"{msg.speaker}: {msg.text}" 
        for msg in context.messages[-5:]  # Last 5 messages
    ])
    
    prompt = f"""Analyze the following text for aggressive or threatening language.
Consider the conversation context and cultural nuances for {context.participant_a_language} language.

Conversation context:
{context_messages}

Current message to analyze:
{text}

Provide analysis in JSON format:
{{
  "aggression_score": <float 0.0-1.0>,
  "detected_patterns": [<list of aggressive patterns found>],
  "confidence": <float 0.0-1.0>,
  "reasoning": "<brief explanation>"
}}

Scoring guide:
- 0.0-0.3: Normal conversation
- 0.3-0.5: Mildly tense
- 0.5-0.7: Elevated tension
- 0.7-1.0: Aggressive/threatening (intervention required)
"""
    
    # Invoke Bedrock
    response = bedrock_client.invoke_model(
        modelId=config.bedrock_model_id,
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 500,
            "messages": [{"role": "user", "content": prompt}]
        })
    )
    
    # Parse response
    result = json.loads(response['body'].read())
    analysis_json = json.loads(result['content'][0]['text'])
    
    # Create SentimentAnalysis object
    analysis = SentimentAnalysis(
        aggression_score=analysis_json['aggression_score'],
        intervention_required=analysis_json['aggression_score'] > config.shield_threshold,
        detected_patterns=analysis_json['detected_patterns'],
        confidence=analysis_json['confidence'],
        reasoning=analysis_json['reasoning']
    )
    
    return analysis
```


### Whisperer Negotiation Detection Algorithm

```python
def detect_negotiation(text: str, context: ConversationContext) -> NegotiationAnalysis:
    """
    Detect price negotiation patterns and provide guidance
    
    Preconditions:
    - text is non-empty string
    - context contains conversation history
    - Whisperer feature is enabled in config
    
    Postconditions:
    - Returns NegotiationAnalysis with price detection results
    - guidance_needed flag set when negotiation detected
    - suggested_response provided when guidance available
    
    Loop Invariants: N/A (no loops)
    """
    
    # Build context for negotiation analysis
    context_messages = "\n".join([
        f"{msg.speaker}: {msg.text}" 
        for msg in context.messages[-10:]  # Last 10 messages for negotiation context
    ])
    
    prompt = f"""Analyze the following conversation for price negotiation patterns.
Identify if prices are being discussed and provide guidance for the agent.

Conversation context:
{context_messages}

Current message:
{text}

Provide analysis in JSON format:
{{
  "price_mentioned": <boolean>,
  "extracted_price": <float or null>,
  "negotiation_stage": "<initial|counter|final|none>",
  "guidance_needed": <boolean>,
  "suggested_response": "<guidance for agent or null>"
}}

Guidelines:
- Detect explicit price mentions (numbers with currency)
- Identify negotiation stage based on conversation flow
- Provide tactical guidance for agent if negotiation detected
- Consider cultural negotiation patterns for Indian languages
"""
    
    # Invoke Bedrock
    response = bedrock_client.invoke_model(
        modelId=config.bedrock_model_id,
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 500,
            "messages": [{"role": "user", "content": prompt}]
        })
    )
    
    # Parse response
    result = json.loads(response['body'].read())
    analysis_json = json.loads(result['content'][0]['text'])
    
    # Create NegotiationAnalysis object
    analysis = NegotiationAnalysis(
        price_mentioned=analysis_json['price_mentioned'],
        extracted_price=analysis_json.get('extracted_price'),
        negotiation_stage=analysis_json['negotiation_stage'],
        guidance_needed=analysis_json['guidance_needed'],
        suggested_response=analysis_json.get('suggested_response')
    )
    
    return analysis
```


## Key Functions with Formal Specifications

### Function 1: lambda_handler()

```python
def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda entry point for Connect event processing
    
    Args:
        event: Connect event with contact and stream information
        context: Lambda context object
        
    Returns:
        Response dict with statusCode and processing results
    """
```

**Preconditions:**
- `event` contains required fields: contact_id, stream_arn_a, stream_arn_b
- Lambda has IAM permissions for all required AWS services
- Environment variables configured (AWS_REGION, CONNECT_INSTANCE_ID, etc.)

**Postconditions:**
- Returns HTTP 200 status code on success
- Returns HTTP 500 status code on unrecoverable errors
- All AWS resources cleaned up before return
- CloudWatch logs contain detailed execution trace

**Loop Invariants:** N/A (no loops in handler)

### Function 2: consume_kvs_stream()

```python
def consume_kvs_stream(stream_arn: str) -> Iterator[bytes]:
    """
    Consume audio chunks from Kinesis Video Stream
    
    Args:
        stream_arn: ARN of the KVS stream
        
    Yields:
        Audio byte chunks in PCM format (8kHz, 16-bit)
    """
```

**Preconditions:**
- `stream_arn` is valid ARN format
- KVS stream exists and is active
- Lambda has kinesisvideo:GetDataEndpoint and GetMedia permissions
- Stream contains audio data in supported format

**Postconditions:**
- Yields audio chunks in chronological order
- No chunks skipped or duplicated
- Stream connection closed on iterator exhaustion
- Raises exception on stream errors

**Loop Invariants:**
- All yielded chunks are valid PCM audio data
- Chunks maintain temporal ordering
- Connection remains active while iterating


### Function 3: transcribe_audio_stream()

```python
async def transcribe_audio_stream(
    audio_stream: AsyncIterator[bytes],
    language_code: str
) -> AsyncIterator[TranscriptSegment]:
    """
    Transcribe audio stream using Amazon Transcribe
    
    Args:
        audio_stream: Async iterator of audio chunks
        language_code: Language code (hi-IN or te-IN)
        
    Yields:
        TranscriptSegment objects with transcribed text
    """
```

**Preconditions:**
- `audio_stream` yields valid PCM audio chunks
- `language_code` is supported by Transcribe (hi-IN, te-IN)
- Lambda has transcribe:StartStreamTranscription permission
- Audio format is 8kHz, 16-bit PCM

**Postconditions:**
- Yields TranscriptSegment objects in temporal order
- Each segment has confidence score >= 0.0 and <= 1.0
- Partial results marked with is_partial=True
- Final results marked with is_partial=False
- Stream closed on completion or error

**Loop Invariants:**
- All yielded segments have valid timestamps (start_time < end_time)
- Segments do not overlap in time
- Confidence scores remain in valid range [0.0, 1.0]
- Text field never empty for final segments

### Function 4: inject_audio_to_contact()

```python
async def inject_audio_to_contact(
    contact_id: str,
    participant_id: str,
    audio_data: bytes
) -> InjectionResult:
    """
    Inject synthesized audio into Amazon Connect contact
    
    Args:
        contact_id: Connect contact identifier
        participant_id: Target participant identifier
        audio_data: PCM audio bytes to inject
        
    Returns:
        InjectionResult with success status and metrics
    """
```

**Preconditions:**
- `contact_id` corresponds to active Connect contact
- `participant_id` exists in the contact
- `audio_data` is valid PCM format (8kHz, 16-bit)
- Lambda has connect:UpdateContactAttributes and s3:PutObject permissions
- S3 bucket for audio storage exists and is accessible

**Postconditions:**
- Audio uploaded to S3 with unique key
- Connect contact attributes updated with audio S3 URI
- Returns InjectionResult with success=True on successful injection
- Returns InjectionResult with success=False on failure
- Latency metric emitted to CloudWatch
- S3 object has lifecycle policy for automatic deletion

**Loop Invariants:** N/A (no loops)
