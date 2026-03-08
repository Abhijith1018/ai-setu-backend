#!/bin/bash

# AI-Setu AWS Setup Script
# This script automates the AWS setup process

set -e

echo "═══════════════════════════════════════════════════════"
echo "  AI-Setu AWS Setup Script"
echo "═══════════════════════════════════════════════════════"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
AWS_REGION=${AWS_REGION:-ap-south-1}
BEDROCK_REGION=${BEDROCK_REGION:-us-east-1}
S3_BUCKET_NAME=${S3_BUCKET_NAME:-ai-setu-transcribe-temp}
IAM_USER_NAME="ai-setu-twilio"
IAM_POLICY_NAME="AiSetuTwilioPolicy"

echo "Configuration:"
echo "  AWS Region: $AWS_REGION"
echo "  Bedrock Region: $BEDROCK_REGION"
echo "  S3 Bucket: $S3_BUCKET_NAME"
echo "  IAM User: $IAM_USER_NAME"
echo ""

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo -e "${RED}❌ AWS CLI not found${NC}"
    echo "   Install: https://aws.amazon.com/cli/"
    exit 1
fi

echo -e "${GREEN}✅ AWS CLI found${NC}"

# Check AWS credentials
echo ""
echo "Checking AWS credentials..."
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}❌ AWS credentials not configured${NC}"
    echo "   Run: aws configure"
    exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo -e "${GREEN}✅ AWS credentials valid${NC}"
echo "   Account ID: $ACCOUNT_ID"

# Step 1: Create S3 Bucket
echo ""
echo "═══════════════════════════════════════════════════════"
echo "Step 1: Creating S3 Bucket"
echo "═══════════════════════════════════════════════════════"

if aws s3 ls "s3://$S3_BUCKET_NAME" 2>&1 | grep -q 'NoSuchBucket'; then
    echo "Creating bucket: $S3_BUCKET_NAME"
    
    if [ "$AWS_REGION" = "us-east-1" ]; then
        aws s3 mb "s3://$S3_BUCKET_NAME"
    else
        aws s3 mb "s3://$S3_BUCKET_NAME" --region "$AWS_REGION"
    fi
    
    echo -e "${GREEN}✅ S3 bucket created${NC}"
else
    echo -e "${YELLOW}⚠️  S3 bucket already exists${NC}"
fi

# Enable versioning
echo "Enabling versioning..."
aws s3api put-bucket-versioning \
    --bucket "$S3_BUCKET_NAME" \
    --versioning-configuration Status=Enabled

echo -e "${GREEN}✅ Versioning enabled${NC}"

# Create bucket policy
echo "Creating bucket policy..."
cat > /tmp/bucket-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "TranscribeAccess",
      "Effect": "Allow",
      "Principal": {
        "Service": "transcribe.amazonaws.com"
      },
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::$S3_BUCKET_NAME/*"
    }
  ]
}
EOF

aws s3api put-bucket-policy \
    --bucket "$S3_BUCKET_NAME" \
    --policy file:///tmp/bucket-policy.json

echo -e "${GREEN}✅ Bucket policy applied${NC}"

# Step 2: Create IAM Policy
echo ""
echo "═══════════════════════════════════════════════════════"
echo "Step 2: Creating IAM Policy"
echo "═══════════════════════════════════════════════════════"

cat > /tmp/iam-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "transcribe:StartTranscriptionJob",
        "transcribe:GetTranscriptionJob",
        "transcribe:ListTranscriptionJobs"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "translate:TranslateText"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "polly:SynthesizeSpeech"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel"
      ],
      "Resource": "arn:aws:bedrock:$BEDROCK_REGION::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::$S3_BUCKET_NAME",
        "arn:aws:s3:::$S3_BUCKET_NAME/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "sns:Publish",
        "sns:GetSMSAttributes"
      ],
      "Resource": "*"
    }
  ]
}
EOF

# Check if policy exists
POLICY_ARN="arn:aws:iam::$ACCOUNT_ID:policy/$IAM_POLICY_NAME"

if aws iam get-policy --policy-arn "$POLICY_ARN" &> /dev/null; then
    echo -e "${YELLOW}⚠️  IAM policy already exists${NC}"
    echo "   Updating policy..."
    
    # Create new version
    aws iam create-policy-version \
        --policy-arn "$POLICY_ARN" \
        --policy-document file:///tmp/iam-policy.json \
        --set-as-default
    
    echo -e "${GREEN}✅ IAM policy updated${NC}"
else
    echo "Creating IAM policy..."
    aws iam create-policy \
        --policy-name "$IAM_POLICY_NAME" \
        --policy-document file:///tmp/iam-policy.json
    
    echo -e "${GREEN}✅ IAM policy created${NC}"
fi

# Step 3: Create IAM User
echo ""
echo "═══════════════════════════════════════════════════════"
echo "Step 3: Creating IAM User"
echo "═══════════════════════════════════════════════════════"

if aws iam get-user --user-name "$IAM_USER_NAME" &> /dev/null; then
    echo -e "${YELLOW}⚠️  IAM user already exists${NC}"
else
    echo "Creating IAM user..."
    aws iam create-user --user-name "$IAM_USER_NAME"
    echo -e "${GREEN}✅ IAM user created${NC}"
fi

# Attach policy to user
echo "Attaching policy to user..."
aws iam attach-user-policy \
    --user-name "$IAM_USER_NAME" \
    --policy-arn "$POLICY_ARN"

echo -e "${GREEN}✅ Policy attached${NC}"

# Step 4: Create Access Keys
echo ""
echo "═══════════════════════════════════════════════════════"
echo "Step 4: Creating Access Keys"
echo "═══════════════════════════════════════════════════════"

echo -e "${YELLOW}⚠️  Creating new access keys...${NC}"
echo "   (Old keys will remain active)"

ACCESS_KEY_OUTPUT=$(aws iam create-access-key --user-name "$IAM_USER_NAME")

ACCESS_KEY_ID=$(echo "$ACCESS_KEY_OUTPUT" | grep -o '"AccessKeyId": "[^"]*' | cut -d'"' -f4)
SECRET_ACCESS_KEY=$(echo "$ACCESS_KEY_OUTPUT" | grep -o '"SecretAccessKey": "[^"]*' | cut -d'"' -f4)

echo -e "${GREEN}✅ Access keys created${NC}"

# Step 5: Configure SNS
echo ""
echo "═══════════════════════════════════════════════════════"
echo "Step 5: Configuring SNS for SMS"
echo "═══════════════════════════════════════════════════════"

echo "Setting SMS type to Transactional..."
aws sns set-sms-attributes \
    --attributes DefaultSMSType=Transactional

echo -e "${GREEN}✅ SNS configured${NC}"

# Summary
echo ""
echo "═══════════════════════════════════════════════════════"
echo "  Setup Complete!"
echo "═══════════════════════════════════════════════════════"
echo ""
echo "📋 Summary:"
echo "  ✅ S3 bucket created: $S3_BUCKET_NAME"
echo "  ✅ IAM policy created: $IAM_POLICY_NAME"
echo "  ✅ IAM user created: $IAM_USER_NAME"
echo "  ✅ Access keys generated"
echo "  ✅ SNS configured"
echo ""
echo "🔑 Your AWS Credentials:"
echo "  AWS_ACCESS_KEY_ID=$ACCESS_KEY_ID"
echo "  AWS_SECRET_ACCESS_KEY=$SECRET_ACCESS_KEY"
echo ""
echo "⚠️  IMPORTANT: Save these credentials securely!"
echo "   They will not be shown again."
echo ""
echo "📝 Next Steps:"
echo "  1. Copy credentials to .env file:"
echo "     cp .env.example .env"
echo "     nano .env"
echo ""
echo "  2. Add these values to .env:"
echo "     AWS_REGION=$AWS_REGION"
echo "     AWS_ACCESS_KEY_ID=$ACCESS_KEY_ID"
echo "     AWS_SECRET_ACCESS_KEY=$SECRET_ACCESS_KEY"
echo "     BEDROCK_REGION=$BEDROCK_REGION"
echo "     S3_BUCKET_NAME=$S3_BUCKET_NAME"
echo ""
echo "  3. Enable Bedrock model access:"
echo "     - Go to AWS Console → Bedrock → Model access"
echo "     - Enable Claude 3.5 Sonnet"
echo "     - Wait 5-10 minutes"
echo ""
echo "  4. Test the setup:"
echo "     npm test"
echo ""
echo "  5. Start the server:"
echo "     npm start"
echo ""
echo "═══════════════════════════════════════════════════════"

# Save credentials to file
cat > /tmp/aws-credentials.txt <<EOF
AWS_REGION=$AWS_REGION
AWS_ACCESS_KEY_ID=$ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY=$SECRET_ACCESS_KEY
BEDROCK_REGION=$BEDROCK_REGION
S3_BUCKET_NAME=$S3_BUCKET_NAME
EOF

echo ""
echo "💾 Credentials saved to: /tmp/aws-credentials.txt"
echo "   (This file will be deleted on reboot)"
echo ""
