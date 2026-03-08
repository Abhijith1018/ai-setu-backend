@echo off
REM Fix S3 Bucket Public Access for Polly Audio

echo ================================================================
echo         Fixing S3 Public Access for Audio Files
echo ================================================================
echo.

REM Get bucket name from .env file
for /f "tokens=2 delims==" %%a in ('findstr "S3_BUCKET_NAME" twilio-integration\.env') do set BUCKET_NAME=%%a

if "%BUCKET_NAME%"=="" (
    echo [ERROR] Could not find S3_BUCKET_NAME in .env file
    pause
    exit /b 1
)

echo Bucket: %BUCKET_NAME%
echo.

echo Step 1: Disable Block Public Access...
aws s3api put-public-access-block --bucket %BUCKET_NAME% --public-access-block-configuration "BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false"

if %errorlevel% equ 0 (
    echo [OK] Block Public Access disabled
) else (
    echo [ERROR] Failed to disable Block Public Access
    pause
    exit /b 1
)

echo.
echo Step 2: Adding Bucket Policy for Public Read...

REM Create bucket policy JSON
(
echo {
echo   "Version": "2012-10-17",
echo   "Statement": [
echo     {
echo       "Sid": "PublicReadGetObject",
echo       "Effect": "Allow",
echo       "Principal": "*",
echo       "Action": "s3:GetObject",
echo       "Resource": "arn:aws:s3:::%BUCKET_NAME%/polly-audio/*"
echo     }
echo   ]
echo }
) > %TEMP%\s3-policy.json

aws s3api put-bucket-policy --bucket %BUCKET_NAME% --policy file://%TEMP%\s3-policy.json

if %errorlevel% equ 0 (
    echo [OK] Bucket policy applied
) else (
    echo [ERROR] Failed to apply bucket policy
    del %TEMP%\s3-policy.json
    pause
    exit /b 1
)

del %TEMP%\s3-policy.json

echo.
echo ================================================================
echo                  SUCCESS!
echo ================================================================
echo.
echo S3 bucket %BUCKET_NAME% is now configured for public access
echo.
echo Audio files in polly-audio/ folder will be publicly accessible
echo.
echo You can now restart your server and test!
echo.
pause
