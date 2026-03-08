@echo off
REM Test Polly Audio Files
REM This script helps you play the downloaded Polly audio files

echo ================================================================
echo           Polly Audio Test Files
echo ================================================================
echo.

cd polly-audio-test 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] No polly-audio-test folder found
    echo Please run the server and make some calls first
    pause
    exit /b 1
)

echo Audio files in polly-audio-test folder:
echo.
dir /b *.wav 2>nul
dir /b *.pcm 2>nul

echo.
echo ================================================================
echo How to Play These Files:
echo ================================================================
echo.
echo WAV files (.wav):
echo   - Can be played directly in Windows Media Player
echo   - Double-click any .wav file to play
echo.
echo PCM files (.pcm):
echo   - Raw audio data from Polly
echo   - Need to be converted to WAV first
echo   - Use: ffmpeg -f mulaw -ar 8000 -ac 1 -i file.pcm output.wav
echo.
echo ================================================================
echo File Naming:
echo ================================================================
echo.
echo Format: caller_X_timestamp.wav or polly_language_timestamp.pcm
echo   - caller_A = Hindi speaker
echo   - caller_B = Telugu speaker
echo   - hi-IN = Hindi audio
echo   - te-IN = Telugu audio
echo.
echo ================================================================

pause
