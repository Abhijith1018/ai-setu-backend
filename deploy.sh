#!/bin/bash
# Deployment script for AI-Setu

set -e

echo "=== AI-Setu Deployment Script ==="

# Check prerequisites
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is required but not installed. Aborting." >&2; exit 1; }
command -v npm >/dev/null 2>&1 || { echo "npm is required but not installed. Aborting." >&2; exit 1; }
command -v cdk >/dev/null 2>&1 || { echo "AWS CDK is required. Install with: npm install -g aws-cdk" >&2; exit 1; }

# Install Lambda dependencies
echo "Installing Lambda dependencies..."
cd lambda
pip install -r requirements.txt -t .
cd ..

# Install CDK dependencies
echo "Installing CDK dependencies..."
cd cdk
pip install -r requirements.txt
cd ..

# Bootstrap CDK (if needed)
echo "Checking CDK bootstrap..."
cd cdk
cdk bootstrap || echo "CDK already bootstrapped or bootstrap failed"

# Deploy stack
echo "Deploying AI-Setu stack..."
cdk deploy --require-approval never

echo "=== Deployment Complete ==="
echo "Check the outputs for Lambda function ARN and name"
