"""
Unit tests for Ledger-Lock feature
"""
import json
import pytest
from unittest.mock import Mock, patch, MagicMock, mock_open
import sys
import os

# Add lambda directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lambda'))

from ledger_lock import (
    extract_agreement_details,
    generate_pdf_receipt,
    upload_to_s3_and_get_url,
    send_sms_receipt,
    process_ledger_lock,
    lambda_handler_ledger_lock
)


class TestExtractAgreementDetails:
    """Test agreement extraction from transcripts"""
    
    @patch('ledger_lock.bedrock_runtime')
    def test_extract_agreement_positive(self, mock_bedrock):
        """Test successful agreement extraction"""
        mock_response = {
            'body': MagicMock()
        }
        mock_response['body'].read.return_value = json.dumps({
            'content': [{
                'text': json.dumps({
                    'agreement_reached': True,
                    'commodity': 'Cotton',
                    'quantity': '50kg',
                    'price': '5000 rupees',
                    'buyer_name': 'Amit',
                    'seller_name': 'Rajesh'
                })
            }]
        }).encode()
        
        mock_bedrock.invoke_model.return_value = mock_response
        
        transcript = "Deal! I will buy 50kg cotton for 5000 rupees."
        result = extract_agreement_details(transcript)
        
        assert result['agreement_reached'] is True
        assert result['commodity'] == 'Cotton'
        assert result['quantity'] == '50kg'
        assert result['price'] == '5000 rupees'
        assert result['buyer_name'] == 'Amit'
        assert result['seller_name'] == 'Rajesh'
    
    @patch('ledger_lock.bedrock_runtime')
    def test_extract_no_agreement(self, mock_bedrock):
        """Test when no agreement is detected"""
        mock_response = {
            'body': MagicMock()
        }
        mock_response['body'].read.return_value = json.dumps({
            'content': [{
                'text': json.dumps({
                    'agreement_reached': False,
                    'commodity': '',
                    'quantity': '',
                    'price': '',
                    'buyer_name': '',
                    'seller_name': ''
                })
            }]
        }).encode()
        
        mock_bedrock.invoke_model.return_value = mock_response
        
        transcript = "I am just inquiring about prices."
        result = extract_agreement_details(transcript)
        
        assert result['agreement_reached'] is False
    
    @patch('ledger_lock.bedrock_runtime')
    def test_extract_agreement_with_markdown(self, mock_bedrock):
        """Test extraction when Claude returns markdown-formatted JSON"""
        mock_response = {
            'body': MagicMock()
        }
        mock_response['body'].read.return_value = json.dumps({
            'content': [{
                'text': '```json\n{"agreement_reached": true, "commodity": "Rice", "quantity": "100kg", "price": "3000", "buyer_name": "John", "seller_name": "Smith"}\n```'
            }]
        }).encode()
        
        mock_bedrock.invoke_model.return_value = mock_response
        
        transcript = "Agreed on 100kg rice for 3000."
        result = extract_agreement_details(transcript)
        
        assert result['agreement_reached'] is True
        assert result['commodity'] == 'Rice'


class TestGeneratePDFReceipt:
    """Test PDF generation"""
    
    @patch('ledger_lock.FPDF')
    def test_generate_pdf_success(self, mock_fpdf):
        """Test successful PDF generation"""
        mock_pdf_instance = MagicMock()
        mock_fpdf.return_value = mock_pdf_instance
        
        agreement = {
            'commodity': 'Cotton',
            'quantity': '50kg',
            'price': '5000 rupees',
            'buyer_name': 'Amit',
            'seller_name': 'Rajesh'
        }
        
        result = generate_pdf_receipt(agreement, 'test_receipt.pdf')
        
        assert result == '/tmp/test_receipt.pdf'
        mock_pdf_instance.output.assert_called_once_with('/tmp/test_receipt.pdf')
    
    def test_generate_pdf_with_missing_fields(self):
        """Test PDF generation with missing agreement fields"""
        agreement = {
            'commodity': 'Cotton',
            'quantity': '',
            'price': '5000',
            'buyer_name': '',
            'seller_name': ''
        }
        
        # Should not raise exception
        try:
            result = generate_pdf_receipt(agreement, 'test_receipt.pdf')
            assert '/tmp/test_receipt.pdf' in result
        except Exception as e:
            pytest.fail(f"PDF generation failed with missing fields: {e}")


class TestUploadToS3:
    """Test S3 upload and presigned URL generation"""
    
    @patch('ledger_lock.s3_client')
    def test_upload_and_get_url_success(self, mock_s3):
        """Test successful S3 upload and URL generation"""
        mock_s3.generate_presigned_url.return_value = 'https://s3.amazonaws.com/bucket/file?signature=xyz'
        
        result = upload_to_s3_and_get_url(
            '/tmp/test.pdf',
            'test-bucket',
            'test.pdf'
        )
        
        assert result.startswith('https://')
        mock_s3.upload_file.assert_called_once()
        mock_s3.generate_presigned_url.assert_called_once()
    
    @patch('ledger_lock.s3_client')
    def test_upload_failure(self, mock_s3):
        """Test S3 upload failure"""
        from botocore.exceptions import ClientError
        
        mock_s3.upload_file.side_effect = ClientError(
            {'Error': {'Code': 'NoSuchBucket', 'Message': 'Bucket does not exist'}},
            'upload_file'
        )
        
        with pytest.raises(ClientError):
            upload_to_s3_and_get_url('/tmp/test.pdf', 'nonexistent-bucket', 'test.pdf')


class TestSendSMS:
    """Test SMS sending via SNS"""
    
    @patch('ledger_lock.sns_client')
    def test_send_sms_success(self, mock_sns):
        """Test successful SMS sending"""
        mock_sns.publish.return_value = {
            'MessageId': 'msg-12345'
        }
        
        result = send_sms_receipt('+919876543210', 'https://example.com/receipt.pdf')
        
        assert result['MessageId'] == 'msg-12345'
        mock_sns.publish.assert_called_once()
        
        # Verify SMS attributes
        call_args = mock_sns.publish.call_args
        assert call_args[1]['PhoneNumber'] == '+919876543210'
        assert 'AI-Setu' in call_args[1]['Message']
        assert 'Ledger-Lock' in call_args[1]['Message']
    
    @patch('ledger_lock.sns_client')
    def test_send_sms_failure(self, mock_sns):
        """Test SMS sending failure"""
        from botocore.exceptions import ClientError
        
        mock_sns.publish.side_effect = ClientError(
            {'Error': {'Code': 'InvalidParameter', 'Message': 'Invalid phone number'}},
            'publish'
        )
        
        with pytest.raises(ClientError):
            send_sms_receipt('invalid-phone', 'https://example.com/receipt.pdf')


class TestProcessLedgerLock:
    """Test main Ledger-Lock processing"""
    
    @patch('ledger_lock.send_sms_receipt')
    @patch('ledger_lock.upload_to_s3_and_get_url')
    @patch('ledger_lock.generate_pdf_receipt')
    @patch('ledger_lock.extract_agreement_details')
    def test_process_ledger_lock_full_flow(
        self,
        mock_extract,
        mock_generate_pdf,
        mock_upload,
        mock_send_sms
    ):
        """Test complete Ledger-Lock flow"""
        # Mock agreement detection
        mock_extract.return_value = {
            'agreement_reached': True,
            'commodity': 'Cotton',
            'quantity': '50kg',
            'price': '5000 rupees',
            'buyer_name': 'Amit',
            'seller_name': 'Rajesh'
        }
        
        # Mock PDF generation
        mock_generate_pdf.return_value = '/tmp/receipt.pdf'
        
        # Mock S3 upload
        mock_upload.return_value = 'https://s3.amazonaws.com/bucket/receipt.pdf?sig=xyz'
        
        # Mock SMS sending
        mock_send_sms.return_value = {'MessageId': 'msg-123'}
        
        # Process
        result = process_ledger_lock(
            'Deal! 50kg cotton for 5000 rupees.',
            'contact-123',
            '+919876543210',
            '+919876543211'
        )
        
        assert result['ledger_lock_triggered'] is True
        assert result['agreement_details']['agreement_reached'] is True
        assert result['receipt_url'] is not None
        assert len(result['sms_sent']) == 2
        assert result['errors'] == []
    
    @patch('ledger_lock.extract_agreement_details')
    def test_process_ledger_lock_no_agreement(self, mock_extract):
        """Test when no agreement is detected"""
        mock_extract.return_value = {
            'agreement_reached': False,
            'commodity': '',
            'quantity': '',
            'price': '',
            'buyer_name': '',
            'seller_name': ''
        }
        
        result = process_ledger_lock(
            'Just inquiring about prices.',
            'contact-123'
        )
        
        assert result['ledger_lock_triggered'] is False
        assert result['receipt_url'] is None
        assert result['sms_sent'] == []


class TestLambdaHandler:
    """Test Lambda handler"""
    
    @patch('ledger_lock.process_ledger_lock')
    def test_lambda_handler_success(self, mock_process):
        """Test successful Lambda invocation"""
        mock_process.return_value = {
            'ledger_lock_triggered': True,
            'agreement_details': {'agreement_reached': True},
            'receipt_url': 'https://example.com/receipt.pdf',
            'sms_sent': [{'recipient': 'buyer', 'message_id': 'msg-123'}],
            'errors': []
        }
        
        event = {
            'transcribed_text': 'Deal! 50kg cotton for 5000.',
            'contact_id': 'contact-123',
            'buyer_phone': '+919876543210',
            'seller_phone': '+919876543211'
        }
        
        response = lambda_handler_ledger_lock(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['result']['ledger_lock_triggered'] is True
    
    def test_lambda_handler_missing_text(self):
        """Test Lambda handler with missing transcript"""
        event = {
            'contact_id': 'contact-123'
        }
        
        response = lambda_handler_ledger_lock(event, None)
        
        assert response['statusCode'] == 500


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
