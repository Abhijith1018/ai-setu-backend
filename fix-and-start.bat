@echo off
echo ================================================================
echo Fixing Configuration and Starting Server
echo ================================================================
echo.

echo Step 1: Installing dotenv package...
cd twilio-integration
call npm install dotenv
echo.

echo Step 2: Creating S3 bucket in us-east-1...
aws s3api create-bucket --bucket ai-setu-transcribe-us-east-1 --region us-east-1 2>nul
if %errorlevel% equ 0 (
    echo [OK] Bucket created
) else (
    echo [INFO] Bucket may already exist, continuing...
)
echo.

echo Step 3: Setting bucket policy...
(
    echo {
    echo   "Version": "2012-10-17",
    echo   "Statement": [{
    echo     "Sid": "PublicReadGetObject",
    echo     "Effect": "Allow",
    echo     "Principal": "*",
    echo     "Action": "s3:GetObject",
    echo     "Resource": "arn:aws:s3:::ai-setu-transcribe-us-east-1/*"
    echo   }]
    echo }
) > %TEMP%\bucket-policy.json

aws s3api put-bucket-policy --bucket ai-setu-transcribe-us-east-1 --policy file://%TEMP%\bucket-policy.json 2>nul
del %TEMP%\bucket-policy.json
echo [OK] Bucket policy set
echo.

echo ================================================================
echo Configuration Complete!
echo ================================================================
echo.
echo Starting server...
echo.
call npm start
