"""
Ledger-Lock Feature for AI-Setu
Detects price agreements, generates PDF receipts, and sends SMS notifications
"""
import json
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import boto3
from botocore.exceptions import ClientError
from fpdf import FPDF

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
bedrock_runtime = boto3.client('bedrock-runtime', region_name='us-east-1')
s3_client = boto3.client('s3')
sns_client = boto3.client('sns')

# Environment variables - Using Bedrock Inference Profile
BEDROCK_INFERENCE_PROFILE = os.environ.get(
    'BEDROCK_INFERENCE_PROFILE',
    'arn:aws:bedrock:us-east-1:465169795126:inference-profile/us.anthropic.claude-3-sonnet-20240229-v1:0'
)
S3_BUCKET_NAME = os.environ.get('LEDGER_LOCK_BUCKET', 'ai-setu-ledger-lock-receipts')
PRESIGNED_URL_EXPIRATION = 604800  # 7 days in seconds


def extract_agreement_details(transcribed_text: str) -> Dict[str, Any]:
    """
    Extract agreement details from transcribed text using Bedrock Claude
    
    Args:
        transcribed_text: The transcribed conversation text
        
    Returns:
        Dictionary with agreement details:
        {
            "agreement_reached": bool,
            "commodity": str,
            "quantity": str,
            "price": str,
            "buyer_name": str,
            "seller_name": str
        }
    """
    try:
        system_prompt = """You are a contract extraction AI specialized in identifying verbal agreements from phone conversations.

Your task is to analyze conversation transcripts and detect if a clear price agreement has been reached between two parties.

Look for indicators such as:
- Explicit agreement phrases: "deal", "agreed", "okay", "yes", "confirmed", "I accept"
- Price mentions with quantities
- Commodity/product names
- Buyer and seller identification

You MUST respond with ONLY a valid JSON object in this exact format:
{
  "agreement_reached": true/false,
  "commodity": "name of product/commodity or empty string",
  "quantity": "quantity with unit or empty string",
  "price": "price with currency or empty string",
  "buyer_name": "buyer name or empty string",
  "seller_name": "seller name or empty string"
}

Rules:
- Set agreement_reached to true ONLY if there is clear mutual consent
- Extract exact values mentioned in the conversation
- If information is not available, use empty string ""
- Do not add any text outside the JSON object
- Be conservative - only mark as agreement if clearly stated"""

        user_prompt = f"""Analyze this conversation transcript and extract agreement details:

Transcript:
{transcribed_text}

Respond with the JSON object only."""

        # Use Bedrock inference profile with messages format
        response = bedrock_runtime.invoke_model(
            modelId=BEDROCK_INFERENCE_PROFILE,
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1000,
                "system": system_prompt,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": user_prompt
                            }
                        ]
                    }
                ],
                "temperature": 0.1  # Low temperature for consistent extraction
            })
        )
        
        # Parse response body
        response_body = json.loads(response['body'].read())
        
        # Extract text from content array safely
        if 'content' in response_body and len(response_body['content']) > 0:
            content = response_body['content'][0].get('text', '{}')
        else:
            logger.error("Unexpected response format from Bedrock")
            return {
                "agreement_reached": False,
                "commodity": "",
                "quantity": "",
                "price": "",
                "buyer_name": "",
                "seller_name": ""
            }
        
        # Extract JSON from response (handle markdown formatting)
        if '```json' in content:
            content = content.split('```json')[1].split('```')[0].strip()
        elif '```' in content:
            content = content.split('```')[1].split('```')[0].strip()
        
        agreement_details = json.loads(content)
        
        logger.info(f"Agreement extraction result: {agreement_details}")
        return agreement_details
        
    except Exception as e:
        logger.error(f"Error extracting agreement details: {e}", exc_info=True)
        # Return safe fallback - never crash
        return {
            "agreement_reached": False,
            "commodity": "",
            "quantity": "",
            "price": "",
            "buyer_name": "",
            "seller_name": ""
        }


def generate_pdf_receipt(agreement_json: Dict[str, Any], filename: str) -> str:
    """
    Generate a professional PDF receipt from agreement details
    
    Args:
        agreement_json: Dictionary containing agreement details
        filename: Name for the PDF file (without path)
        
    Returns:
        Full path to the generated PDF file in /tmp/
    """
    try:
        # Create PDF object
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        
        # Header
        pdf.set_fill_color(41, 128, 185)  # Blue background
        pdf.rect(0, 0, 210, 40, 'F')
        
        pdf.set_text_color(255, 255, 255)  # White text
        pdf.set_font('Arial', 'B', 24)
        pdf.cell(0, 20, '', 0, 1)  # Spacing
        pdf.cell(0, 10, 'AI-Setu: Secure Ledger-Lock Receipt', 0, 1, 'C')
        
        # Reset text color
        pdf.set_text_color(0, 0, 0)
        pdf.ln(10)
        
        # Timestamp
        pdf.set_font('Arial', 'I', 10)
        timestamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')
        pdf.cell(0, 10, f'Generated: {timestamp}', 0, 1, 'R')
        pdf.ln(5)
        
        # Agreement Status
        pdf.set_font('Arial', 'B', 14)
        pdf.set_fill_color(46, 204, 113)  # Green background
        pdf.cell(0, 12, 'AGREEMENT CONFIRMED', 0, 1, 'C', True)
        pdf.ln(10)
        
        # Agreement Details Section
        pdf.set_font('Arial', 'B', 16)
        pdf.cell(0, 10, 'Agreement Details', 0, 1)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)
        
        # Details table
        pdf.set_font('Arial', '', 12)
        
        details = [
            ('Commodity:', agreement_json.get('commodity', 'N/A')),
            ('Quantity:', agreement_json.get('quantity', 'N/A')),
            ('Price:', agreement_json.get('price', 'N/A')),
            ('Buyer:', agreement_json.get('buyer_name', 'N/A')),
            ('Seller:', agreement_json.get('seller_name', 'N/A'))
        ]
        
        for label, value in details:
            pdf.set_font('Arial', 'B', 12)
            pdf.cell(50, 10, label, 0, 0)
            pdf.set_font('Arial', '', 12)
            pdf.cell(0, 10, str(value), 0, 1)
            pdf.ln(2)
        
        pdf.ln(10)
        
        # Important Notice
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 10, 'Important Notice:', 0, 1)
        pdf.set_font('Arial', '', 10)
        pdf.multi_cell(0, 6, 
            'This receipt is generated automatically by AI-Setu based on verbal agreement '
            'detected during the phone conversation. This document serves as a record of '
            'the agreement and should be verified by both parties. For legal purposes, '
            'please ensure all details are accurate and obtain written confirmation if required.')
        
        pdf.ln(10)
        
        # Footer
        pdf.set_y(-30)
        pdf.set_font('Arial', 'I', 8)
        pdf.set_text_color(128, 128, 128)
        pdf.cell(0, 10, 'Powered by AI-Setu - Secure Real-time Translation & Agreement Tracking', 0, 1, 'C')
        pdf.cell(0, 5, 'This is a digitally generated receipt. No signature required.', 0, 1, 'C')
        
        # Save to /tmp/ directory (Lambda writable directory)
        file_path = f'/tmp/{filename}'
        pdf.output(file_path)
        
        logger.info(f"PDF receipt generated: {file_path}")
        return file_path
        
    except Exception as e:
        logger.error(f"Error generating PDF receipt: {e}", exc_info=True)
        raise


def upload_to_s3_and_get_url(file_path: str, bucket_name: str, object_name: str) -> str:
    """
    Upload PDF to S3 and generate a presigned URL
    
    Args:
        file_path: Local path to the PDF file
        bucket_name: S3 bucket name
        object_name: S3 object key (filename in bucket)
        
    Returns:
        Presigned URL valid for 7 days
    """
    try:
        # Upload file to S3
        s3_client.upload_file(
            file_path,
            bucket_name,
            object_name,
            ExtraArgs={
                'ContentType': 'application/pdf',
                'ContentDisposition': f'attachment; filename="{object_name}"'
            }
        )
        
        logger.info(f"File uploaded to S3: s3://{bucket_name}/{object_name}")
        
        # Generate presigned URL (7 days expiration)
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': bucket_name,
                'Key': object_name
            },
            ExpiresIn=PRESIGNED_URL_EXPIRATION
        )
        
        logger.info(f"Presigned URL generated (expires in 7 days)")
        return presigned_url
        
    except ClientError as e:
        logger.error(f"Error uploading to S3: {e}", exc_info=True)
        raise
    except Exception as e:
        logger.error(f"Unexpected error in S3 upload: {e}", exc_info=True)
        raise


def send_sms_receipt(phone_number: str, presigned_url: str) -> Dict[str, Any]:
    """
    Send SMS notification with receipt URL via AWS SNS
    
    Args:
        phone_number: Recipient phone number in E.164 format (e.g., +919876543210)
        presigned_url: Presigned URL to the PDF receipt
        
    Returns:
        SNS response dictionary
    """
    try:
        # Shorten URL for SMS (optional - you could use a URL shortener service)
        message = (
            f"AI-Setu: Your verbal agreement has been secured via Ledger-Lock. "
            f"View your digital receipt here: {presigned_url}"
        )
        
        # Send SMS via SNS
        response = sns_client.publish(
            PhoneNumber=phone_number,
            Message=message,
            MessageAttributes={
                'AWS.SNS.SMS.SMSType': {
                    'DataType': 'String',
                    'StringValue': 'Transactional'  # Transactional SMS for important notifications
                }
            }
        )
        
        logger.info(f"SMS sent to {phone_number}, MessageId: {response['MessageId']}")
        return response
        
    except ClientError as e:
        logger.error(f"Error sending SMS: {e}", exc_info=True)
        raise
    except Exception as e:
        logger.error(f"Unexpected error sending SMS: {e}", exc_info=True)
        raise


def process_ledger_lock(
    transcribed_text: str,
    contact_id: str,
    buyer_phone: Optional[str] = None,
    seller_phone: Optional[str] = None
) -> Dict[str, Any]:
    """
    Main Ledger-Lock processing function
    
    Args:
        transcribed_text: Full conversation transcript
        contact_id: Amazon Connect contact ID
        buyer_phone: Buyer's phone number (optional)
        seller_phone: Seller's phone number (optional)
        
    Returns:
        Dictionary with processing results
    """
    result = {
        "ledger_lock_triggered": False,
        "agreement_details": {},
        "receipt_url": None,
        "sms_sent": [],
        "errors": []
    }
    
    try:
        # Step 1: Extract agreement details using Bedrock
        logger.info("Step 1: Extracting agreement details...")
        agreement_details = extract_agreement_details(transcribed_text)
        result["agreement_details"] = agreement_details
        
        # Check if agreement was reached
        if not agreement_details.get("agreement_reached", False):
            logger.info("No agreement detected in conversation")
            return result
        
        result["ledger_lock_triggered"] = True
        logger.info("Agreement detected! Proceeding with Ledger-Lock...")
        
        # Step 2: Generate PDF receipt
        logger.info("Step 2: Generating PDF receipt...")
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        filename = f"ledger_lock_receipt_{contact_id}_{timestamp}.pdf"
        
        pdf_path = generate_pdf_receipt(agreement_details, filename)
        
        # Step 3: Upload to S3 and get presigned URL
        logger.info("Step 3: Uploading to S3...")
        presigned_url = upload_to_s3_and_get_url(
            pdf_path,
            S3_BUCKET_NAME,
            filename
        )
        result["receipt_url"] = presigned_url
        
        # Step 4: Send SMS notifications
        logger.info("Step 4: Sending SMS notifications...")
        
        if buyer_phone:
            try:
                sms_response = send_sms_receipt(buyer_phone, presigned_url)
                result["sms_sent"].append({
                    "recipient": "buyer",
                    "phone": buyer_phone,
                    "message_id": sms_response['MessageId']
                })
            except Exception as e:
                result["errors"].append(f"Failed to send SMS to buyer: {str(e)}")
        
        if seller_phone:
            try:
                sms_response = send_sms_receipt(seller_phone, presigned_url)
                result["sms_sent"].append({
                    "recipient": "seller",
                    "phone": seller_phone,
                    "message_id": sms_response['MessageId']
                })
            except Exception as e:
                result["errors"].append(f"Failed to send SMS to seller: {str(e)}")
        
        logger.info(f"Ledger-Lock processing completed successfully: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Error in Ledger-Lock processing: {e}", exc_info=True)
        result["errors"].append(str(e))
        return result


def lambda_handler_ledger_lock(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for Ledger-Lock feature
    
    Expected event structure:
    {
        "transcribed_text": "full conversation transcript",
        "contact_id": "connect-contact-id",
        "buyer_phone": "+919876543210",
        "seller_phone": "+919876543211"
    }
    """
    try:
        logger.info(f"Ledger-Lock handler invoked: {json.dumps(event)}")
        
        # Extract parameters
        transcribed_text = event.get('transcribed_text', '')
        contact_id = event.get('contact_id', 'unknown')
        buyer_phone = event.get('buyer_phone')
        seller_phone = event.get('seller_phone')
        
        if not transcribed_text:
            raise ValueError("transcribed_text is required")
        
        # Process Ledger-Lock
        result = process_ledger_lock(
            transcribed_text,
            contact_id,
            buyer_phone,
            seller_phone
        )
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Ledger-Lock processing completed',
                'result': result
            })
        }
        
    except Exception as e:
        logger.error(f"Ledger-Lock handler error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e)
            })
        }


# Example usage
if __name__ == '__main__':
    # Test event
    test_event = {
        'transcribed_text': '''
        Buyer: Hello, I am interested in buying cotton.
        Seller: Sure, what quantity do you need?
        Buyer: I need 50 kilograms.
        Seller: I can offer you 50kg for 5000 rupees.
        Buyer: That sounds good. Deal! I will buy 50kg cotton for 5000 rupees.
        Seller: Great! Confirmed. I am Rajesh, the seller.
        Buyer: And I am Amit, the buyer.
        ''',
        'contact_id': 'test-contact-123',
        'buyer_phone': '+919876543210',
        'seller_phone': '+919876543211'
    }
    
    result = lambda_handler_ledger_lock(test_event, None)
    print(json.dumps(result, indent=2))
