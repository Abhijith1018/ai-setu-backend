#!/bin/bash

# Fix S3 Bucket Region Issue
# This script creates a new S3 bucket in us-east-1 for Transcribe

echo "=== Fixing S3 Bucket Region Issue ==="
echo ""

# Check current bucket
CURRENT_BUCKET="ai-setu-receipts-08-03-20261135"
echo "Checking current bucket: $CURRENT_BUCKET"

# Get bucket region
BUCKET_REGION=$(aws s3api get-bucket-location --bucket $CURRENT_BUCKET --query 'LocationConstraint' --output text 2>/dev/null || echo "not-found")

if [ "$BUCKET_REGION" = "not-found" ]; then
    echo "❌ Bucket does not exist"
elif [ "$BUCKET_REGION" = "None" ] || [ "$BUCKET_REGION" = "null" ]; then
    echo "✅ Bucket is in us-east-1 (default region)"
    echo "No changes needed!"
    exit 0
elif [ "$BUCKET_REGION" = "ap-south-1" ]; then
    echo "⚠️  Bucket is in ap-south-1, but Transcribe needs us-east-1"
    echo "Creating new bucket in us-east-1..."
else
    echo "⚠️  Bucket is in $BUCKET_REGION, but Transcribe needs us-east-1"
    echo "Creating new bucket in us-east-1..."
fi

# Create new bucket in us-east-1
NEW_BUCKET="ai-setu-transcribe-us-east-1-$(date +%s)"
echo ""
echo "Creating new bucket: $NEW_BUCKET"

# For us-east-1, don't specify LocationConstraint
aws s3api create-bucket --bucket $NEW_BUCKET --region us-east-1

if [ $? -eq 0 ]; then
    echo "✅ Bucket created successfully"
    
    # Set bucket policy for public read
    cat > /tmp/bucket-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "PublicReadGetObject",
    "Effect": "Allow",
    "Principal": "*",
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::$NEW_BUCKET/*"
  }]
}
EOF
    
    aws s3api put-bucket-policy --bucket $NEW_BUCKET --policy file:///tmp/bucket-policy.json
    rm /tmp/bucket-policy.json
    
    echo "✅ Bucket policy configured"
    echo ""
    echo "Update your .env file:"
    echo "S3_BUCKET_NAME=$NEW_BUCKET"
    echo ""
    echo "Or run this command:"
    echo "sed -i 's/S3_BUCKET_NAME=.*/S3_BUCKET_NAME=$NEW_BUCKET/' twilio-integration/.env"
else
    echo "❌ Failed to create bucket"
    exit 1
fi
