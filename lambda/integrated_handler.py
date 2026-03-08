"""
Integrated AI-Setu Handler
Combines bidirectional translation with Ledger-Lock
"""
import json
import logging
from typing import Dict, Any
from app import process_audio_chunk
from ledger_lock import process_ledger_lock

logger = logging.getLogger()
logger.setLevel(logging.INFO)


class ConversationTracker:
    """Tracks full conversation for Ledger-Lock processing"""
    
    def __init__(self, contact_id: str):
        self.contact_id = contact_id
        self.transcript_segments = []
        
    def add_segment(self, speaker: str, text: str, language: str):
        """Add a transcript segment"""
        self.transcript_segments.append({
            'speaker': speaker,
            'text': text,
            'language': language
        })
        
    def get_full_transcript(self) -> str:
        """Get full conversation transcript"""
        transcript_lines = []
        for segment in self.transcript_segments:
            speaker_label = f"{segment['speaker']} ({segment['language']})"
            transcript_lines.append(f"{speaker_label}: {segment['text']}")
        return '\n'.join(transcript_lines)


def integrated_lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Integrated Lambda handler combining:
    1. Bidirectional translation (Whisperer + Shield)
    2. Ledger-Lock (Agreement tracking)
    
    Expected event structure:
    {
        "action": "process_segment" | "end_call",
        "contactId": "contact-id",
        "streamARN_A": "arn:aws:kinesisvideo:...",
        "streamARN_B": "arn:aws:kinesisvideo:...",
        "callerAContactId": "caller-a-id",
        "callerBContactId": "caller-b-id",
        "callerALanguage": "hi-IN",
        "callerBLanguage": "te-IN",
        "callerAPhone": "+919876543210",
        "callerBPhone": "+919876543211",
        "transcribedTextA": "...",  # For process_segment
        "transcribedTextB": "...",  # For process_segment
        "fullTranscript": "..."     # For end_call
    }
    """
    try:
        action = event.get('action', 'process_segment')
        contact_id = event['contactId']
        
        logger.info(f"Integrated handler - Action: {action}, Contact: {contact_id}")
        
        if action == 'process_segment':
            return handle_process_segment(event)
        elif action == 'end_call':
            return handle_end_call(event)
        else:
            raise ValueError(f"Unknown action: {action}")
            
    except Exception as e:
        logger.error(f"Integrated handler error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


def handle_process_segment(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle real-time segment processing
    - Transcribe audio
    - Analyze sentiment (Whisperer + Shield)
    - Translate
    - Synthesize and inject audio
    """
    contact_id = event['contactId']
    caller_a_contact_id = event['callerAContactId']
    caller_b_contact_id = event['callerBContactId']
    transcribed_text_a = event.get('transcribedTextA', '')
    transcribed_text_b = event.get('transcribedTextB', '')
    
    results = {
        'contact_id': contact_id,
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
        
        # Check for interventions
        if results['stream_a_to_b']['intervention_triggered']:
            logger.warning(f"Intervention triggered for Caller A: {results['stream_a_to_b']['analysis']}")
    
    # Process Caller B → Caller A (Telugu → Hindi)
    if transcribed_text_b:
        logger.info(f"Processing B→A: {transcribed_text_b}")
        results['stream_b_to_a'] = process_audio_chunk(
            transcribed_text_b,
            caller_a_contact_id,
            source_lang='te',
            target_lang='hi'
        )
        
        # Check for interventions
        if results['stream_b_to_a']['intervention_triggered']:
            logger.warning(f"Intervention triggered for Caller B: {results['stream_b_to_a']['analysis']}")
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'Segment processed successfully',
            'results': results
        })
    }


def handle_end_call(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle end of call
    - Trigger Ledger-Lock for agreement detection
    - Generate PDF receipt if agreement found
    - Send SMS notifications
    """
    contact_id = event['contactId']
    full_transcript = event.get('fullTranscript', '')
    caller_a_phone = event.get('callerAPhone')
    caller_b_phone = event.get('callerBPhone')
    
    logger.info(f"Call ended - Contact: {contact_id}")
    
    # Trigger Ledger-Lock
    ledger_result = process_ledger_lock(
        transcribed_text=full_transcript,
        contact_id=contact_id,
        buyer_phone=caller_a_phone,
        seller_phone=caller_b_phone
    )
    
    response = {
        'contact_id': contact_id,
        'call_ended': True,
        'ledger_lock': ledger_result
    }
    
    # Log results
    if ledger_result['ledger_lock_triggered']:
        logger.info(f"✅ Agreement detected and secured!")
        logger.info(f"Receipt URL: {ledger_result['receipt_url']}")
        logger.info(f"SMS sent to {len(ledger_result['sms_sent'])} parties")
    else:
        logger.info("No agreement detected in conversation")
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'Call ended and processed',
            'results': response
        })
    }


# Example usage scenarios

def example_real_time_processing():
    """Example: Process segments in real-time during call"""
    
    # Segment 1: Initial greeting
    event1 = {
        'action': 'process_segment',
        'contactId': 'contact-123',
        'callerAContactId': 'caller-a',
        'callerBContactId': 'caller-b',
        'transcribedTextA': 'नमस्ते, मुझे कपास चाहिए',  # Hello, I need cotton
        'transcribedTextB': ''
    }
    result1 = integrated_lambda_handler(event1, None)
    print("Segment 1:", result1)
    
    # Segment 2: Price discussion
    event2 = {
        'action': 'process_segment',
        'contactId': 'contact-123',
        'callerAContactId': 'caller-a',
        'callerBContactId': 'caller-b',
        'transcribedTextA': '',
        'transcribedTextB': 'నేను 50 కిలోలు 5000 రూపాయలకు ఇవ్వగలను'  # I can give 50kg for 5000 rupees
    }
    result2 = integrated_lambda_handler(event2, None)
    print("Segment 2:", result2)
    
    # Segment 3: Agreement
    event3 = {
        'action': 'process_segment',
        'contactId': 'contact-123',
        'callerAContactId': 'caller-a',
        'callerBContactId': 'caller-b',
        'transcribedTextA': 'ठीक है! मैं 50 किलो कपास 5000 रुपये में खरीदूंगा',  # OK! I'll buy 50kg cotton for 5000 rupees
        'transcribedTextB': ''
    }
    result3 = integrated_lambda_handler(event3, None)
    print("Segment 3:", result3)
    
    # End call: Trigger Ledger-Lock
    event_end = {
        'action': 'end_call',
        'contactId': 'contact-123',
        'callerAPhone': '+919876543210',
        'callerBPhone': '+919876543211',
        'fullTranscript': '''
        Caller A (hi-IN): नमस्ते, मुझे कपास चाहिए
        Caller B (te-IN): నేను 50 కిలోలు 5000 రూపాయలకు ఇవ్వగలను
        Caller A (hi-IN): ठीक है! मैं 50 किलो कपास 5000 रुपये में खरीदूंगा
        Caller B (te-IN): నిర్ధారించబడింది!
        '''
    }
    result_end = integrated_lambda_handler(event_end, None)
    print("Call End:", result_end)


def example_batch_processing():
    """Example: Process entire call at once (post-call)"""
    
    event = {
        'action': 'end_call',
        'contactId': 'contact-456',
        'callerAPhone': '+919876543210',
        'callerBPhone': '+919876543211',
        'fullTranscript': '''
        Buyer: Hello, I am interested in buying cotton.
        Seller: Sure, what quantity do you need?
        Buyer: I need 50 kilograms.
        Seller: I can offer you 50kg for 5000 rupees.
        Buyer: That sounds good. Deal! I will buy 50kg cotton for 5000 rupees.
        Seller: Great! Confirmed. I am Rajesh, the seller.
        Buyer: And I am Amit, the buyer.
        '''
    }
    
    result = integrated_lambda_handler(event, None)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    print("=== Example 1: Real-time Processing ===")
    example_real_time_processing()
    
    print("\n=== Example 2: Batch Processing ===")
    example_batch_processing()
