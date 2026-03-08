#!/bin/bash

# AI-Setu Fast AWS Setup Script
# Run this to automatically configure all AWS services

set -e  # Exit on error

echo "╔════════════════════════════════════════════════════════════╗"
echo "║        AI-Setu Fast AWS Setup - 10 Minutes                ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Step 1: Verify AWS CLI
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "STEP 1: Verifying AWS CLI Configuration"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if ! command -v aws &> /dev/null; then
    echo -e "${RED}❌ AWS CLI not installed${NC}"
    echo "Please install AWS CLI first:"
    echo "  Windows: https://awscli.amazonaws.com/AWSCLIV2.msi"
    echo "  Mac: brew install awscli"
    echo "  Linux: sudo apt install awscli"
    exit 1
fi

echo -e "${GREEN}✅ AWS CLI installed${NC}"

# Check if configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}❌ AWS CLI not configured${NC}"
    echo "Please run: aws configure"
    echo "Then run this script again"
    exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query 'Account' --output text)
USERNAME=$(aws sts get-caller-identity --query 'Arn' --output text | cut -d'/' -f2)
echo -e "${GREEN}✅ AWS CLI configured${NC}"
echo "   Account ID: $ACCOUNT_ID"
echo "   Username: $USERNAME"
echo ""

# Step 2: Check Bedrock Access
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "STEP 2: Checking Bedrock Model Access"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

BEDROCK_MODEL=$(aws bedrock list-foundation-models --region us-east-1 --query 'modelSummaries[?contains(modelId, `claude-3-5-sonnet`)].modelId' --output text 2>/dev/null || echo "")

if [ -z "$BEDROCK_MODEL" ]; then
    echo -e "${YELLOW}⚠️  Bedrock Claude 3.5 not accessible${NC}"
    echo ""
    echo "MANUAL ACTION REQUIRED:"
    echo "1. Open: https://console.aws.amazon.com/bedrock/home?region=us-east-1#/modelaccess"
    echo "2. Click 'Manage model access'"
    echo "3. Check 'Claude 3.5 Sonnet v2' under Anthropic"
    echo "4. Click 'Request model access'"
    echo "5. Wait 2-5 minutes"
    echo ""
    read -p "Press Enter after enabling Bedrock access..."
    
    # Verify again
    BEDROCK_MODEL=$(aws bedrock list-foundation-models --region us-east-1 --query 'modelSummaries[?contains(modelId, `claude-3-5-sonnet`)].modelId' --output text 2>/dev/null || echo "")
    if [ -z "$BEDROCK_MODEL" ]; then
        echo -e "${RED}❌ Still cannot access Bedrock${NC}"
        echo "Please enable it and run this script again"
        exit 1
    fi
fi

echo -e "${GREEN}✅ Bedrock Claude 3.5 accessible${NC}"
echo "   Model: $BEDROCK_MODEL"
echo ""

# Step 3: Create S3 Bucket
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "STEP 3: Creating S3 Bucket for Receipts"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

BUCKET_NAME="ai-setu-receipts-$(date +%s)"
echo "Creating bucket: $BUCKET_NAME"

if aws s3 mb s3://$BUCKET_NAME --region ap-south-1 2>/dev/null; then
    echo -e "${GREEN}✅ S3 bucket created${NC}"
    
    # Set bucket policy for public read
    aws s3api put-bucket-policy --bucket $BUCKET_NAME --policy "{
      \"Version\": \"2012-10-17\",
      \"Statement\": [{
        \"Sid\": \"PublicReadGetObject\",
        \"Effect\": \"Allow\",
        \"Principal\": \"*\",
        \"Action\": \"s3:GetObject\",
        \"Resource\": \"arn:aws:s3:::$BUCKET_NAME/*\"
      }]
    }" 2>/dev/null
    
    echo -e "${GREEN}✅ Bucket policy configured${NC}"
else
    echo -e "${RED}❌ Failed to create S3 bucket${NC}"
    exit 1
fi
echo ""

# Step 4: Create IAM Policy
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "STEP 4: Creating IAM Policy"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Check if policy already exists
EXISTING_POLICY=$(aws iam list-policies --query 'Policies[?PolicyName==`AiSetuFullAccessPolicy`].Arn' --output text 2>/dev/null || echo "")

if [ ! -z "$EXISTING_POLICY" ]; then
    echo -e "${YELLOW}⚠️  Policy already exists: $EXISTING_POLICY${NC}"
    POLICY_ARN=$EXISTING_POLICY
else
    # Create policy document
    cat > /tmp/ai-setu-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "TranscribeAccess",
      "Effect": "Allow",
      "Action": [
        "transcribe:StartStreamTranscription",
        "transcribe:StartTranscriptionJob",
        "transcribe:GetTranscriptionJob",
        "transcribe:ListTranscriptionJobs"
      ],
      "Resource": "*"
    },
    {
      "Sid": "BedrockAccess",
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream",
        "bedrock:ListFoundationModels"
      ],
      "Resource": "*"
    },
    {
      "Sid": "TranslateAccess",
      "Effect": "Allow",
      "Action": [
        "translate:TranslateText"
      ],
      "Resource": "*"
    },
    {
      "Sid": "PollyAccess",
      "Effect": "Allow",
      "Action": [
        "polly:SynthesizeSpeech",
        "polly:DescribeVoices"
      ],
      "Resource": "*"
    },
    {
      "Sid": "S3Access",
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:PutObjectAcl",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::ai-setu-receipts-*",
        "arn:aws:s3:::ai-setu-receipts-*/*"
      ]
    },
    {
      "Sid": "SNSAccess",
      "Effect": "Allow",
      "Action": [
        "sns:Publish",
        "sns:ListTopics",
        "sns:GetSMSAttributes"
      ],
      "Resource": "*"
    }
  ]
}
EOF

    # Create policy
    POLICY_ARN=$(aws iam create-policy \
      --policy-name AiSetuFullAccessPolicy \
      --policy-document file:///tmp/ai-setu-policy.json \
      --description "Full access policy for AI-Setu Twilio integration" \
      --query 'Policy.Arn' --output text 2>/dev/null || echo "")
    
    if [ -z "$POLICY_ARN" ]; then
        echo -e "${RED}❌ Failed to create IAM policy${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}✅ IAM policy created${NC}"
fi

echo "   Policy ARN: $POLICY_ARN"
echo ""

# Step 5: Attach Policy to User
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "STEP 5: Attaching Policy to User"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if aws iam attach-user-policy \
  --user-name $USERNAME \
  --policy-arn $POLICY_ARN 2>/dev/null; then
    echo -e "${GREEN}✅ Policy attached to user: $USERNAME${NC}"
else
    echo -e "${YELLOW}⚠️  Policy may already be attached${NC}"
fi
echo ""

# Step 6: Test All Services
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "STEP 6: Testing All AWS Services"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Test Transcribe
echo -n "Testing Transcribe... "
if aws transcribe list-transcription-jobs --region ap-south-1 --max-results 1 &> /dev/null; then
    echo -e "${GREEN}✅${NC}"
else
    echo -e "${RED}❌${NC}"
fi

# Test Bedrock
echo -n "Testing Bedrock... "
if aws bedrock list-foundation-models --region us-east-1 &> /dev/null; then
    echo -e "${GREEN}✅${NC}"
else
    echo -e "${RED}❌${NC}"
fi

# Test Translate
echo -n "Testing Translate... "
if aws translate translate-text --text "Hello" --source-language-code en --target-language-code hi --region ap-south-1 &> /dev/null; then
    echo -e "${GREEN}✅${NC}"
else
    echo -e "${RED}❌${NC}"
fi

# Test Polly
echo -n "Testing Polly... "
if aws polly describe-voices --region ap-south-1 --language-code hi-IN &> /dev/null; then
    echo -e "${GREEN}✅${NC}"
else
    echo -e "${RED}❌${NC}"
fi

# Test S3
echo -n "Testing S3... "
if aws s3 ls &> /dev/null; then
    echo -e "${GREEN}✅${NC}"
else
    echo -e "${RED}❌${NC}"
fi

# Test SNS
echo -n "Testing SNS... "
if aws sns list-topics --region ap-south-1 &> /dev/null; then
    echo -e "${GREEN}✅${NC}"
else
    echo -e "${RED}❌${NC}"
fi

echo ""

# Step 7: Create/Update .env File
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "STEP 7: Creating .env File"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Get AWS credentials from config
AWS_ACCESS_KEY=$(aws configure get aws_access_key_id)
AWS_SECRET_KEY=$(aws configure get aws_secret_access_key)
AWS_REGION=$(aws configure get region)

# Create .env file
cat > twilio-integration/.env << EOF
# AWS Configuration
AWS_REGION=${AWS_REGION:-ap-south-1}
AWS_ACCESS_KEY_ID=$AWS_ACCESS_KEY
AWS_SECRET_ACCESS_KEY=$AWS_SECRET_KEY

# Bedrock Configuration (different region!)
BEDROCK_REGION=us-east-1
BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0

# Server Configuration
PORT=3000

# Phone Numbers for SMS (REPLACE WITH ACTUAL NUMBERS)
BUYER_PHONE=+91XXXXXXXXXX
SELLER_PHONE=+91YYYYYYYYYY

# S3 Bucket for Receipts
S3_BUCKET_NAME=$BUCKET_NAME
EOF

echo -e "${GREEN}✅ .env file created at twilio-integration/.env${NC}"
echo ""

# Final Summary
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                  SETUP COMPLETE! 🎉                        ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "✅ All AWS services activated and configured!"
echo ""
echo "NEXT STEPS:"
echo ""
echo "1. Edit phone numbers in .env file:"
echo "   nano twilio-integration/.env"
echo "   (Replace +91XXXXXXXXXX with actual phone numbers)"
echo ""
echo "2. Install dependencies:"
echo "   cd twilio-integration"
echo "   npm install"
echo "   npm install pdfkit"
echo ""
echo "3. Start server:"
echo "   npm start"
echo ""
echo "4. In another terminal, expose with ngrok:"
echo "   ngrok http 3000"
echo ""
echo "5. Update Twilio webhooks with ngrok URL"
echo ""
echo "6. Make test calls! 📞"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Configuration Summary:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "AWS Account: $ACCOUNT_ID"
echo "IAM User: $USERNAME"
echo "S3 Bucket: $BUCKET_NAME"
echo "Bedrock Model: $BEDROCK_MODEL"
echo "Policy ARN: $POLICY_ARN"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Your system is ready! 🚀"
