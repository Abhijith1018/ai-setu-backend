"""
Unit tests for AI-Setu Lambda function
"""
import json
import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add lambda directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lambda'))

from app import (
    SentimentAnalyzer,
    TranslationService,
    SpeechSynthesizer,
    process_audio_chunk,
    lambda_handler
)


class TestSentimentAnalyzer:
    """Test sentiment analysis functionality"""
    
    @patch('app.bedrock_runtime')
    def test_analyze_sentiment_aggressive(self, mock_bedrock):
        """Test detection of aggressive sentiment"""
        mock_response = {
            'body': MagicMock()
        }
        mock_response['body'].read.return_value = json.dumps({
            'content': [{
                'text': json.dumps({
                    'is_aggressive': True,
                    'is_price_negotiation': False,
                    'intervention_needed': True,
                    'confidence_score': 0.9,
                    'suggested_response': 'Please remain calm'
                })
            }]
        }).encode()
        
        mock_bedrock.invoke_model.return_value = mock_response
        
        result = SentimentAnalyzer.analyze_sentiment("I am very angry!")
        
        assert result['is_aggressive'] is True
        assert result['intervention_needed'] is True
        assert 'suggested_response' in result
        
    @patch('app.bedrock_runtime')
    def test_analyze_sentiment_price_negotiation(self, mock_bedrock):
        """Test detection of price negotiation"""
        mock_response = {
            'body': MagicMock()
        }
        mock_response['body'].read.return_value = json.dumps({
            'content': [{
                'text': json.dumps({
                    'is_aggressive': False,
                    'is_price_negotiation': True,
                    'intervention_needed': True,
                    'confidence_score': 0.85,
                    'suggested_response': 'Our prices are fixed'
                })
            }]
        }).encode()
        
        mock_bedrock.invoke_model.return_value = mock_response
        
        result = SentimentAnalyzer.analyze_sentiment("Can you give me a discount?")
        
        assert result['is_price_negotiation'] is True
        assert result['intervention_needed'] is True


class TestTranslationService:
    """Test translation functionality"""
    
    @patch('app.translate_client')
    def test_translate_hindi_to_telugu(self, mock_translate):
        """Test Hindi to Telugu translation"""
        mock_translate.translate_text.return_value = {
            'TranslatedText': 'నమస్కారం'
        }
        
        result = TranslationService.translate_text('नमस्ते', 'hi', 'te')
        
        assert result == 'నమస్కారం'
        mock_translate.translate_text.assert_called_once()


class TestSpeechSynthesizer:
    """Test speech synthesis functionality"""
    
    @patch('app.polly_client')
    def test_synthesize_speech(self, mock_polly):
        """Test text-to-speech synthesis"""
        mock_audio = b'audio_data_here'
        mock_response = {
            'AudioStream': MagicMock()
        }
        mock_response['AudioStream'].read.return_value = mock_audio
        
        mock_polly.synthesize_speech.return_value = mock_response
        
        result = SpeechSynthesizer.synthesize_speech('నమస్కారం', 'te-IN', 'Aditi')
        
        assert result == mock_audio
        mock_polly.synthesize_speech.assert_called_once()


class TestProcessAudioChunk:
    """Test main audio processing pipeline"""
    
    @patch('app.ConnectAudioInjector.inject_audio')
    @patch('app.SpeechSynthesizer.synthesize_speech')
    @patch('app.TranslationService.translate_text')
    @patch('app.SentimentAnalyzer.analyze_sentiment')
    def test_process_audio_chunk_no_intervention(
        self,
        mock_sentiment,
        mock_translate,
        mock_synthesize,
        mock_inject
    ):
        """Test processing without intervention"""
        mock_sentiment.return_value = {
            'is_aggressive': False,
            'is_price_negotiation': False,
            'intervention_needed': False,
            'confidence_score': 0.1
        }
        mock_translate.return_value = 'Translated text'
        mock_synthesize.return_value = b'audio'
        
        result = process_audio_chunk('Hello', 'contact-123')
        
        assert result['intervention_triggered'] is False
        assert result['translated_text'] == 'Translated text'
        
    @patch('app.ConnectAudioInjector.inject_audio')
    @patch('app.SpeechSynthesizer.synthesize_speech')
    @patch('app.TranslationService.translate_text')
    @patch('app.SentimentAnalyzer.analyze_sentiment')
    def test_process_audio_chunk_with_intervention(
        self,
        mock_sentiment,
        mock_translate,
        mock_synthesize,
        mock_inject
    ):
        """Test processing with intervention"""
        mock_sentiment.return_value = {
            'is_aggressive': True,
            'is_price_negotiation': False,
            'intervention_needed': True,
            'confidence_score': 0.9,
            'suggested_response': 'Please calm down'
        }
        mock_translate.return_value = 'Translated text'
        mock_synthesize.return_value = b'audio'
        
        result = process_audio_chunk('I am angry!', 'contact-123')
        
        assert result['intervention_triggered'] is True
        assert result['analysis']['is_aggressive'] is True


class TestLambdaHandler:
    """Test Lambda handler"""
    
    @patch('app.process_audio_chunk')
    @patch('app.AudioProcessor')
    def test_lambda_handler_success(self, mock_processor, mock_process):
        """Test successful Lambda invocation"""
        mock_processor_instance = Mock()
        mock_processor_instance.get_kvs_stream_endpoint.return_value = 'https://endpoint'
        mock_processor.return_value = mock_processor_instance
        
        mock_process.return_value = {
            'original_text': 'test',
            'translated_text': 'test_translated',
            'intervention_triggered': False
        }
        
        event = {
            'contactId': 'contact-123',
            'streamARN': 'arn:aws:kinesisvideo:us-east-1:123456789012:stream/test',
            'callerBContactId': 'contact-456',
            'transcribedText': 'Hello'
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert 'result' in body
        
    def test_lambda_handler_missing_params(self):
        """Test Lambda handler with missing parameters"""
        event = {
            'contactId': 'contact-123'
            # Missing required parameters
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 500


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
