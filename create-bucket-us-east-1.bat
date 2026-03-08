@echo off
REM Create S3 bucket in us-east-1 for Transcribe

echo Creating S3 bucket in us-east-1...

REM Generate timestamp for unique bucket name
for /f "tokens=1-3 delims=/ " %%a in ('date /t') do set DATE=%%a%%b%%c
for /f "tokens=1-2 delims=: " %%a in ('time /t') do set TIME=%%a%%b
set TIMESTAMP=%DATE%%TIME%
set BUCKET_NAME=ai-setu-transcribe-us-east-1-%TIMESTAMP%

echo Bucket name: %BUCKET_NAME%

REM Create bucket in us-east-1 (no location constraint needed for us-east-1)
aws s3 mb s3://%BUCKET_NAME% --region us-east-1

if %errorlevel% equ 0 (
    echo [OK] Bucket created successfully!
    echo.
    echo Now update your .env file:
    echo S3_BUCKET_NAME=%BUCKET_NAME%
    echo.
    echo Run this command to update .env:
    echo.
    echo cd twilio-integration
    echo notepad .env
    echo.
    echo Change S3_BUCKET_NAME to: %BUCKET_NAME%
    echo.
) else (
    echo [ERROR] Failed to create bucket
)

pause
