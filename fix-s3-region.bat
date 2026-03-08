@echo off
REM Fix S3 Bucket Region Issue for Windows
REM This script creates a new S3 bucket in us-east-1 for Transcribe

echo ================================================================
echo         Fixing S3 Bucket Region Issue
echo ================================================================
echo.

set CURRENT_BUCKET=ai-setu-receipts-08-03-20261135
echo Checking current bucket: %CURRENT_BUCKET%

REM Check if bucket exists and get region
for /f "tokens=*" %%a in ('aws s3api get-bucket-location --bucket %CURRENT_BUCKET% --query LocationConstraint --output text 2^>nul') do set BUCKET_REGION=%%a

if "%BUCKET_REGION%"=="" (
    echo [ERROR] Bucket does not exist or cannot access
    goto create_new
)

if "%BUCKET_REGION%"=="None" (
    echo [OK] Bucket is already in us-east-1
    echo No changes needed!
    pause
    exit /b 0
)

if "%BUCKET_REGION%"=="null" (
    echo [OK] Bucket is already in us-east-1
    echo No changes needed!
    pause
    exit /b 0
)

echo [WARNING] Bucket is in %BUCKET_REGION%, but Transcribe needs us-east-1
echo Creating new bucket in us-east-1...

:create_new
echo.

REM Generate timestamp for unique bucket name
for /f "tokens=1-3 delims=/ " %%a in ('date /t') do set DATE=%%a%%b%%c
for /f "tokens=1-2 delims=: " %%a in ('time /t') do set TIME=%%a%%b
set TIMESTAMP=%DATE%%TIME%
set NEW_BUCKET=ai-setu-transcribe-us-east-1-%TIMESTAMP%

echo Creating new bucket: %NEW_BUCKET%

REM Create bucket in us-east-1 (no LocationConstraint needed for us-east-1)
aws s3api create-bucket --bucket %NEW_BUCKET% --region us-east-1

if %errorlevel% equ 0 (
    echo [OK] Bucket created successfully
    
    REM Set bucket policy
    (
        echo {
        echo   "Version": "2012-10-17",
        echo   "Statement": [{
        echo     "Sid": "PublicReadGetObject",
        echo     "Effect": "Allow",
        echo     "Principal": "*",
        echo     "Action": "s3:GetObject",
        echo     "Resource": "arn:aws:s3:::%NEW_BUCKET%/*"
        echo   }]
        echo }
    ) > %TEMP%\bucket-policy.json
    
    aws s3api put-bucket-policy --bucket %NEW_BUCKET% --policy file://%TEMP%\bucket-policy.json
    del %TEMP%\bucket-policy.json
    
    echo [OK] Bucket policy configured
    echo.
    echo ================================================================
    echo Update your .env file with:
    echo S3_BUCKET_NAME=%NEW_BUCKET%
    echo ================================================================
    echo.
    echo Opening .env file for editing...
    notepad twilio-integration\.env
    echo.
    echo After updating .env, restart your server:
    echo   cd twilio-integration
    echo   npm start
    echo.
) else (
    echo [ERROR] Failed to create bucket
    pause
    exit /b 1
)

pause
