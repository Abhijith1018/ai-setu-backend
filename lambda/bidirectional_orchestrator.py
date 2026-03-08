"""
Bidirectional Translation Orchestrator
Manages concurrent processing of both audio streams
"""
import asyncio
import logging
from typing import Dict, Any
from streaming_handler import process_call_audio

logger = logging.getLogger()
logger.setLevel(logging.INFO)


class BidirectionalOrchestrator:
    """Orchestrates bidirectional translation between two callers"""
    
    def __init__(self, event: Dict[str, Any]):
        """
        Initialize orchestrator with event data
        
        Expected event structure:
        {
            "contactId": "contact-id",
            "streamARN_A": "arn:aws:kinesisvideo:...",
            "streamARN_B": "arn:aws:kinesisvideo:...",
            "callerAContactId": "caller-a-id",
            "callerBContactId": "caller-b-id",
            "callerALanguage": "hi-IN",
            "callerBLanguage": "te-IN"
        }
        """
        self.contact_id = event['contactId']
        self.stream_arn_a = event['streamARN_A']
        self.stream_arn_b = event['streamARN_B']
        self.caller_a_contact_id = event['callerAContactId']
        self.caller_b_contact_id = event['callerBContactId']
        self.caller_a_language = event.get('callerALanguage', 'hi-IN')
        self.caller_b_language = event.get('callerBLanguage', 'te-IN')
        
    async def process_both_streams(self):
        """
        Process both audio streams concurrently
        
        Stream A (Caller A): Hindi → Telugu → Caller B
        Stream B (Caller B): Telugu → Hindi → Caller A
        """
        logger.info(f"Starting bidirectional processing for contact {self.contact_id}")
        
        # Create tasks for both directions
        task_a_to_b = asyncio.create_task(
            self._process_stream_a_to_b()
        )
        
        task_b_to_a = asyncio.create_task(
            self._process_stream_b_to_a()
        )
        
        # Wait for both streams to complete
        try:
            results = await asyncio.gather(
                task_a_to_b,
                task_b_to_a,
                return_exceptions=True
            )
            
            logger.info(f"Bidirectional processing completed: {results}")
            return {
                'stream_a_to_b': results[0] if not isinstance(results[0], Exception) else str(results[0]),
                'stream_b_to_a': results[1] if not isinstance(results[1], Exception) else str(results[1])
            }
            
        except Exception as e:
            logger.error(f"Error in bidirectional processing: {e}", exc_info=True)
            raise
    
    async def _process_stream_a_to_b(self):
        """
        Process Stream A: Caller A (Hindi) → Caller B (Telugu)
        """
        logger.info(f"Processing Stream A→B: {self.caller_a_language} → {self.caller_b_language}")
        
        # Extract language codes (remove region)
        source_lang = self.caller_a_language.split('-')[0]  # hi-IN → hi
        target_lang = self.caller_b_language.split('-')[0]  # te-IN → te
        
        await process_call_audio(
            stream_arn=self.stream_arn_a,
            caller_b_contact_id=self.caller_b_contact_id,
            source_lang=self.caller_a_language,
            target_lang=self.caller_b_language
        )
        
        return f"Stream A→B processed: {source_lang} → {target_lang}"
    
    async def _process_stream_b_to_a(self):
        """
        Process Stream B: Caller B (Telugu) → Caller A (Hindi)
        """
        logger.info(f"Processing Stream B→A: {self.caller_b_language} → {self.caller_a_language}")
        
        # Extract language codes (remove region)
        source_lang = self.caller_b_language.split('-')[0]  # te-IN → te
        target_lang = self.caller_a_language.split('-')[0]  # hi-IN → hi
        
        await process_call_audio(
            stream_arn=self.stream_arn_b,
            caller_b_contact_id=self.caller_a_contact_id,  # Note: B→A, so target is A
            source_lang=self.caller_b_language,
            target_lang=self.caller_a_language
        )
        
        return f"Stream B→A processed: {source_lang} → {target_lang}"


def lambda_handler_bidirectional(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for bidirectional translation
    
    This handler processes both audio streams concurrently:
    - Caller A (Hindi) → Translated → Caller B (Telugu)
    - Caller B (Telugu) → Translated → Caller A (Hindi)
    """
    try:
        logger.info(f"Bidirectional handler invoked: {event}")
        
        # Validate required parameters
        required_params = [
            'contactId', 'streamARN_A', 'streamARN_B',
            'callerAContactId', 'callerBContactId'
        ]
        
        missing = [p for p in required_params if p not in event]
        if missing:
            raise ValueError(f"Missing required parameters: {missing}")
        
        # Create orchestrator
        orchestrator = BidirectionalOrchestrator(event)
        
        # Process both streams
        results = asyncio.run(orchestrator.process_both_streams())
        
        return {
            'statusCode': 200,
            'body': {
                'message': 'Bidirectional translation completed',
                'results': results
            }
        }
        
    except Exception as e:
        logger.error(f"Bidirectional handler error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': {
                'error': str(e)
            }
        }


# Example usage
if __name__ == '__main__':
    # Test event
    test_event = {
        'contactId': 'test-contact-123',
        'streamARN_A': 'arn:aws:kinesisvideo:us-east-1:123456789012:stream/caller-a',
        'streamARN_B': 'arn:aws:kinesisvideo:us-east-1:123456789012:stream/caller-b',
        'callerAContactId': 'caller-a-contact-id',
        'callerBContactId': 'caller-b-contact-id',
        'callerALanguage': 'hi-IN',
        'callerBLanguage': 'te-IN'
    }
    
    result = lambda_handler_bidirectional(test_event, None)
    print(result)
