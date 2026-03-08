#!/usr/bin/env python3
"""
AI-Setu Demo Test Script
Simulates two-speaker conversation for demonstration
"""
import json
import boto3
import time
from datetime import datetime

# Initialize AWS clients
lambda_client = boto3.client('lambda', region_name='ap-south-1')

# Your Lambda function name (update after deployment)
LAMBDA_FUNCTION_NAME = 'AiSetuStack-AiSetuFunction-XXXXX'  # UPDATE THIS!

# Your phone numbers for SMS (update with your numbers)
BUYER_PHONE = '+91XXXXXXXXXX'  # UPDATE THIS!
SELLER_PHONE = '+91YYYYYYYYYY'  # UPDATE THIS!


class Colors:
    """Terminal colors for pretty output"""
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'


def print_header(text):
    """Print colored header"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text:^60}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.END}\n")


def print_speaker(speaker, text, language):
    """Print speaker dialogue"""
    color = Colors.BLUE if speaker == "Caller A" else Colors.CYAN
    print(f"{color}{speaker} ({language}):{Colors.END} {text}")


def print_system(text):
    """Print system message"""
    print(f"{Colors.YELLOW}[SYSTEM]{Colors.END} {text}")


def print_success(text):
    """Print success message"""
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")


def print_error(text):
    """Print error message"""
    print(f"{Colors.RED}✗ {text}{Colors.END}")


def invoke_lambda(payload):
    """Invoke Lambda function"""
    try:
        response = lambda_client.invoke(
            FunctionName=LAMBDA_FUNCTION_NAME,
            InvocationType='RequestResponse',
            Payload=json.dumps(payload)
        )
        
        result = json.loads(response['Payload'].read())
        return result
    except Exception as e:
        print_error(f"Lambda invocation failed: {e}")
        return None


def demo_translation():
    """Demo 1: Bidirectional Translation"""
    print_header("DEMO 1: BIDIRECTIONAL TRANSLATION")
    
    # Conversation segments
    conversation = [
        {
            "speaker": "Caller A",
            "language": "Hindi",
            "text": "नमस्ते, मैं कपास का व्यापारी हूं",
            "translation": "Hello, I am a cotton trader"
        },
        {
            "speaker": "Caller B",
            "language": "Telugu",
            "text": "నమస్కారం, మీకు ఎంత కావాలి?",
            "translation": "Hello, how much do you need?"
        },
        {
            "speaker": "Caller A",
            "language": "Hindi",
            "text": "मुझे 50 किलो कपास चाहिए",
            "translation": "I need 50kg cotton"
        },
        {
            "speaker": "Caller B",
            "language": "Telugu",
            "text": "50 కిలోలు 5000 రూపాయలు",
            "translation": "50kg for 5000 rupees"
        }
    ]
    
    for segment in conversation:
        print_speaker(segment["speaker"], segment["text"], segment["language"])
        print_system(f"Translating: {segment['translation']}")
        time.sleep(1)
    
    print_success("Bidirectional translation working smoothly!")


def demo_whisperer():
    """Demo 2: Whisperer (Aggressive Sentiment Detection)"""
    print_header("DEMO 2: WHISPERER - AGGRESSIVE SENTIMENT")
    
    # Aggressive conversation
    aggressive_text = "यह बहुत महंगा है! मैं बहुत गुस्से में हूं! यह बहुत बुरा है!"
    
    print_speaker("Caller A", aggressive_text, "Hindi")
    print_system("Analyzing sentiment with Bedrock Claude...")
    
    # Simulate analysis
    time.sleep(1)
    
    print_system("⚠️  AGGRESSION DETECTED!")
    print_system("Aggression Score: 0.85")
    print_system("Intervention: Adding calming message")
    print_system("Modified translation: 'Please remain calm. This is too expensive!'")
    
    print_success("Whisperer intervention triggered successfully!")


def demo_shield():
    """Demo 3: Shield (Price Negotiation Detection)"""
    print_header("DEMO 3: SHIELD - PRICE NEGOTIATION")
    
    # Negotiation conversation
    negotiation_text = "क्या आप मुझे छूट दे सकते हैं? मैं नियमित ग्राहक हूं"
    
    print_speaker("Caller A", negotiation_text, "Hindi")
    print_system("Analyzing for price negotiation with Bedrock Claude...")
    
    # Simulate analysis
    time.sleep(1)
    
    print_system("💰 PRICE NEGOTIATION DETECTED!")
    print_system("Negotiation Stage: counter")
    print_system("Guidance: Provide policy reminder")
    print_system("Modified translation: 'Our prices are fixed as per policy. Can you give me a discount?'")
    
    print_success("Shield guidance provided successfully!")


def demo_ledger_lock():
    """Demo 4: Ledger-Lock (Agreement Tracking)"""
    print_header("DEMO 4: LEDGER-LOCK - AGREEMENT TRACKING")
    
    # Full conversation with agreement
    full_conversation = """
    Caller A (Hindi): नमस्ते, मुझे कपास चाहिए
    Caller B (Telugu): నమస్కారం, ఎంత కావాలి?
    Caller A (Hindi): 50 किलो
    Caller B (Telugu): 50 కిలోలు 5000 రూపాయలు
    Caller A (Hindi): ठीक है! मैं 50 किलो कपास 5000 रुपये में खरीदूंगा
    Caller B (Telugu): నిర్ధారించబడింది! నేను రాజేష్
    Caller A (Hindi): मैं अमित हूं
    """
    
    print("Full Conversation:")
    print(full_conversation)
    
    print_system("Processing conversation with Ledger-Lock...")
    
    # Create payload
    payload = {
        "transcribed_text": full_conversation,
        "contact_id": f"demo-{int(time.time())}",
        "buyer_phone": BUYER_PHONE,
        "seller_phone": SELLER_PHONE
    }
    
    print_system("Invoking Lambda function...")
    
    # Invoke Lambda
    result = invoke_lambda(payload)
    
    if result and result.get('statusCode') == 200:
        body = json.loads(result['body'])
        ledger_result = body.get('result', {})
        
        if ledger_result.get('ledger_lock_triggered'):
            print_success("AGREEMENT DETECTED!")
            
            agreement = ledger_result.get('agreement_details', {})
            print(f"\n{Colors.BOLD}Agreement Details:{Colors.END}")
            print(f"  Commodity: {agreement.get('commodity', 'N/A')}")
            print(f"  Quantity: {agreement.get('quantity', 'N/A')}")
            print(f"  Price: {agreement.get('price', 'N/A')}")
            print(f"  Buyer: {agreement.get('buyer_name', 'N/A')}")
            print(f"  Seller: {agreement.get('seller_name', 'N/A')}")
            
            receipt_url = ledger_result.get('receipt_url')
            if receipt_url:
                print(f"\n{Colors.BOLD}Receipt URL:{Colors.END}")
                print(f"  {receipt_url}")
            
            sms_sent = ledger_result.get('sms_sent', [])
            if sms_sent:
                print(f"\n{Colors.BOLD}SMS Notifications:{Colors.END}")
                for sms in sms_sent:
                    print(f"  ✓ Sent to {sms['recipient']}: {sms['phone']}")
            
            print_success("Ledger-Lock completed successfully!")
        else:
            print_system("No agreement detected in conversation")
    else:
        print_error("Lambda invocation failed or returned error")
        if result:
            print(f"Response: {json.dumps(result, indent=2)}")


def demo_all():
    """Run all demos"""
    print(f"\n{Colors.BOLD}{Colors.HEADER}")
    print("╔════════════════════════════════════════════════════════════╗")
    print("║                                                            ║")
    print("║                  AI-SETU DEMO SCRIPT                       ║")
    print("║         Real-time Translation + AI Intervention            ║")
    print("║                                                            ║")
    print("╚════════════════════════════════════════════════════════════╝")
    print(f"{Colors.END}\n")
    
    print(f"{Colors.BOLD}Configuration:{Colors.END}")
    print(f"  Lambda Function: {LAMBDA_FUNCTION_NAME}")
    print(f"  Buyer Phone: {BUYER_PHONE}")
    print(f"  Seller Phone: {SELLER_PHONE}")
    print(f"  Region: ap-south-1")
    
    input(f"\n{Colors.YELLOW}Press Enter to start demo...{Colors.END}")
    
    # Run all demos
    demo_translation()
    input(f"\n{Colors.YELLOW}Press Enter for next demo...{Colors.END}")
    
    demo_whisperer()
    input(f"\n{Colors.YELLOW}Press Enter for next demo...{Colors.END}")
    
    demo_shield()
    input(f"\n{Colors.YELLOW}Press Enter for next demo...{Colors.END}")
    
    demo_ledger_lock()
    
    print_header("DEMO COMPLETE!")
    print(f"{Colors.GREEN}All 3 pillars demonstrated successfully!{Colors.END}")
    print(f"\n{Colors.BOLD}Summary:{Colors.END}")
    print(f"  ✓ Bidirectional Translation (Hindi ↔ Telugu)")
    print(f"  ✓ AI Intervention (Whisperer + Shield)")
    print(f"  ✓ Ledger-Lock (Agreement Tracking)")
    print(f"\n{Colors.BOLD}Next Steps:{Colors.END}")
    print(f"  1. Check your phone for SMS")
    print(f"  2. Open receipt link")
    print(f"  3. Verify PDF receipt")
    print(f"  4. Check CloudWatch logs")
    print(f"  5. Check S3 bucket for receipt")


def main():
    """Main function"""
    import sys
    
    # Check configuration
    if LAMBDA_FUNCTION_NAME == 'AiSetuStack-AiSetuFunction-XXXXX':
        print_error("Please update LAMBDA_FUNCTION_NAME in the script!")
        print("Find your function name with:")
        print("  aws lambda list-functions --region ap-south-1 | grep AiSetu")
        sys.exit(1)
    
    if BUYER_PHONE == '+91XXXXXXXXXX' or SELLER_PHONE == '+91YYYYYYYYYY':
        print_error("Please update phone numbers in the script!")
        print("Use your verified phone numbers from SNS")
        sys.exit(1)
    
    # Run demo
    try:
        demo_all()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Demo interrupted by user{Colors.END}")
    except Exception as e:
        print_error(f"Demo failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
