@echo off
REM AI-Setu Fast AWS Setup Script for Windows
REM Run this to automatically configure all AWS services

setlocal enabledelayedexpansion

echo ================================================================
echo         AI-Setu Fast AWS Setup - 10 Minutes
echo ================================================================
echo.

REM Step 1: Verify AWS CLI
echo ================================================================
echo STEP 1: Verifying AWS CLI Configuration
echo ================================================================

where aws >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] AWS CLI not installed
    echo Please install AWS CLI first:
    echo   Download from: https://awscli.amazonaws.com/AWSCLIV2.msi
    pause
    exit /b 1
)

echo [OK] AWS CLI installed

REM Check if configured
aws sts get-caller-identity >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] AWS CLI not configured
    echo Please run: aws configure
    echo Then run this script again
    pause
    exit /b 1
)

for /f "tokens=*" %%a in ('aws sts get-caller-identity --query Account --output text') do set ACCOUNT_ID=%%a
for /f "tokens=2 delims=/" %%a in ('aws sts get-caller-identity --query Arn --output text') do set USERNAME=%%a

echo [OK] AWS CLI configured
echo    Account ID: %ACCOUNT_ID%
echo    Username: %USERNAME%
echo.

REM Step 2: Check Bedrock Access
echo ================================================================
echo STEP 2: Checking Bedrock Model Access
echo ================================================================

for /f "tokens=*" %%a in ('aws bedrock list-foundation-models --region us-east-1 --query "modelSummaries[?contains(modelId, 'claude-3-5-sonnet')].modelId" --output text 2^>nul') do set BEDROCK_MODEL=%%a

if "%BEDROCK_MODEL%"=="" (
    echo [WARNING] Bedrock Claude 3.5 not accessible
    echo.
    echo MANUAL ACTION REQUIRED:
    echo 1. Open: https://console.aws.amazon.com/bedrock/home?region=us-east-1#/modelaccess
    echo 2. Click 'Manage model access'
    echo 3. Check 'Claude 3.5 Sonnet v2' under Anthropic
    echo 4. Click 'Request model access'
    echo 5. Wait 2-5 minutes
    echo.
    pause
    
    REM Verify again
    for /f "tokens=*" %%a in ('aws bedrock list-foundation-models --region us-east-1 --query "modelSummaries[?contains(modelId, 'claude-3-5-sonnet')].modelId" --output text 2^>nul') do set BEDROCK_MODEL=%%a
    if "!BEDROCK_MODEL!"=="" (
        echo [ERROR] Still cannot access Bedrock
        echo Please enable it and run this script again
        pause
        exit /b 1
    )
)

echo [OK] Bedrock Claude 3.5 accessible
echo    Model: %BEDROCK_MODEL%
echo.

REM Step 3: Create S3 Bucket
echo ================================================================
echo STEP 3: Creating S3 Bucket for Receipts
echo ================================================================

REM Generate timestamp for unique bucket name
for /f "tokens=1-3 delims=/ " %%a in ('date /t') do set DATE=%%a%%b%%c
for /f "tokens=1-2 delims=: " %%a in ('time /t') do set TIME=%%a%%b
set TIMESTAMP=%DATE%%TIME%
set BUCKET_NAME=ai-setu-receipts-%TIMESTAMP%

echo Creating bucket: %BUCKET_NAME%

aws s3 mb s3://%BUCKET_NAME% --region ap-south-1 >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] S3 bucket created
    
    REM Set bucket policy
    echo {"Version":"2012-10-17","Statement":[{"Sid":"PublicReadGetObject","Effect":"Allow","Principal":"*","Action":"s3:GetObject","Resource":"arn:aws:s3:::%BUCKET_NAME%/*"}]} > %TEMP%\bucket-policy.json
    aws s3api put-bucket-policy --bucket %BUCKET_NAME% --policy file://%TEMP%\bucket-policy.json >nul 2>&1
    del %TEMP%\bucket-policy.json
    
    echo [OK] Bucket policy configured
) else (
    echo [ERROR] Failed to create S3 bucket
    pause
    exit /b 1
)
echo.

REM Step 4: Create IAM Policy
echo ================================================================
echo STEP 4: Creating IAM Policy
echo ================================================================

REM Check if policy already exists
for /f "tokens=*" %%a in ('aws iam list-policies --query "Policies[?PolicyName=='AiSetuFullAccessPolicy'].Arn" --output text 2^>nul') do set EXISTING_POLICY=%%a

if not "%EXISTING_POLICY%"=="" (
    echo [WARNING] Policy already exists: %EXISTING_POLICY%
    set POLICY_ARN=%EXISTING_POLICY%
) else (
    REM Create policy document
    (
        echo {
        echo   "Version": "2012-10-17",
        echo   "Statement": [
        echo     {
        echo       "Sid": "TranscribeAccess",
        echo       "Effect": "Allow",
        echo       "Action": [
        echo         "transcribe:StartStreamTranscription",
        echo         "transcribe:StartTranscriptionJob",
        echo         "transcribe:GetTranscriptionJob",
        echo         "transcribe:ListTranscriptionJobs"
        echo       ],
        echo       "Resource": "*"
        echo     },
        echo     {
        echo       "Sid": "BedrockAccess",
        echo       "Effect": "Allow",
        echo       "Action": [
        echo         "bedrock:InvokeModel",
        echo         "bedrock:InvokeModelWithResponseStream",
        echo         "bedrock:ListFoundationModels"
        echo       ],
        echo       "Resource": "*"
        echo     },
        echo     {
        echo       "Sid": "TranslateAccess",
        echo       "Effect": "Allow",
        echo       "Action": [
        echo         "translate:TranslateText"
        echo       ],
        echo       "Resource": "*"
        echo     },
        echo     {
        echo       "Sid": "PollyAccess",
        echo       "Effect": "Allow",
        echo       "Action": [
        echo         "polly:SynthesizeSpeech",
        echo         "polly:DescribeVoices"
        echo       ],
        echo       "Resource": "*"
        echo     },
        echo     {
        echo       "Sid": "S3Access",
        echo       "Effect": "Allow",
        echo       "Action": [
        echo         "s3:PutObject",
        echo         "s3:GetObject",
        echo         "s3:PutObjectAcl",
        echo         "s3:ListBucket"
        echo       ],
        echo       "Resource": [
        echo         "arn:aws:s3:::ai-setu-receipts-*",
        echo         "arn:aws:s3:::ai-setu-receipts-*/*"
        echo       ]
        echo     },
        echo     {
        echo       "Sid": "SNSAccess",
        echo       "Effect": "Allow",
        echo       "Action": [
        echo         "sns:Publish",
        echo         "sns:ListTopics",
        echo         "sns:GetSMSAttributes"
        echo       ],
        echo       "Resource": "*"
        echo     }
        echo   ]
        echo }
    ) > %TEMP%\ai-setu-policy.json
    
    REM Create policy
    for /f "tokens=*" %%a in ('aws iam create-policy --policy-name AiSetuFullAccessPolicy --policy-document file://%TEMP%\ai-setu-policy.json --description "Full access policy for AI-Setu" --query Policy.Arn --output text 2^>nul') do set POLICY_ARN=%%a
    del %TEMP%\ai-setu-policy.json
    
    if "%POLICY_ARN%"=="" (
        echo [ERROR] Failed to create IAM policy
        pause
        exit /b 1
    )
    
    echo [OK] IAM policy created
)

echo    Policy ARN: %POLICY_ARN%
echo.

REM Step 5: Attach Policy to User
echo ================================================================
echo STEP 5: Attaching Policy to User
echo ================================================================

aws iam attach-user-policy --user-name %USERNAME% --policy-arn %POLICY_ARN% >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Policy attached to user: %USERNAME%
) else (
    echo [WARNING] Policy may already be attached
)
echo.

REM Step 6: Test All Services
echo ================================================================
echo STEP 6: Testing All AWS Services
echo ================================================================

echo Testing Transcribe...
aws transcribe list-transcription-jobs --region us-east-1 --max-results 1 >nul 2>&1
if %errorlevel% equ 0 (echo [OK]) else (echo [FAIL])

echo Testing Bedrock...
aws bedrock list-foundation-models --region us-east-1 >nul 2>&1
if %errorlevel% equ 0 (echo [OK]) else (echo [FAIL])

echo Testing Translate...
aws translate translate-text --text "Hello" --source-language-code en --target-language-code hi --region us-east-1 >nul 2>&1
if %errorlevel% equ 0 (echo [OK]) else (echo [FAIL])

echo Testing Polly...
aws polly describe-voices --region us-east-1 --language-code hi-IN >nul 2>&1
if %errorlevel% equ 0 (echo [OK]) else (echo [FAIL])

echo Testing S3...
aws s3 ls >nul 2>&1
if %errorlevel% equ 0 (echo [OK]) else (echo [FAIL])

echo Testing SNS...
aws sns list-topics --region us-east-1 >nul 2>&1
if %errorlevel% equ 0 (echo [OK]) else (echo [FAIL])

echo.

REM Step 7: Create .env File
echo ================================================================
echo STEP 7: Creating .env File
echo ================================================================

REM Get AWS credentials
for /f "tokens=*" %%a in ('aws configure get aws_access_key_id') do set AWS_ACCESS_KEY=%%a
for /f "tokens=*" %%a in ('aws configure get aws_secret_access_key') do set AWS_SECRET_KEY=%%a
for /f "tokens=*" %%a in ('aws configure get region') do set AWS_REGION=%%a

if "%AWS_REGION%"=="" set AWS_REGION=us-east-1

REM Create .env file
(
    echo # AWS Configuration
    echo AWS_REGION=%AWS_REGION%
    echo AWS_ACCESS_KEY_ID=%AWS_ACCESS_KEY%
    echo AWS_SECRET_ACCESS_KEY=%AWS_SECRET_KEY%
    echo.
    echo # Bedrock Configuration ^(different region!^)
    echo BEDROCK_REGION=us-east-1
    echo BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
    echo.
    echo # Server Configuration
    echo PORT=3000
    echo.
    echo # Phone Numbers for SMS ^(REPLACE WITH ACTUAL NUMBERS^)
    echo BUYER_PHONE=+91XXXXXXXXXX
    echo SELLER_PHONE=+91YYYYYYYYYY
    echo.
    echo # S3 Bucket for Receipts
    echo S3_BUCKET_NAME=%BUCKET_NAME%
) > twilio-integration\.env

echo [OK] .env file created at twilio-integration\.env
echo.

REM Final Summary
echo ================================================================
echo                  SETUP COMPLETE!
echo ================================================================
echo.
echo All AWS services activated and configured!
echo.
echo NEXT STEPS:
echo.
echo 1. Edit phone numbers in .env file:
echo    notepad twilio-integration\.env
echo    ^(Replace +91XXXXXXXXXX with actual phone numbers^)
echo.
echo 2. Install dependencies:
echo    cd twilio-integration
echo    npm install
echo    npm install pdfkit
echo.
echo 3. Start server:
echo    npm start
echo.
echo 4. In another terminal, expose with ngrok:
echo    ngrok http 3000
echo.
echo 5. Update Twilio webhooks with ngrok URL
echo.
echo 6. Make test calls!
echo.
echo ================================================================
echo Configuration Summary:
echo ================================================================
echo AWS Account: %ACCOUNT_ID%
echo IAM User: %USERNAME%
echo S3 Bucket: %BUCKET_NAME%
echo Bedrock Model: %BEDROCK_MODEL%
echo Policy ARN: %POLICY_ARN%
echo ================================================================
echo.
echo Your system is ready!
echo.
pause
