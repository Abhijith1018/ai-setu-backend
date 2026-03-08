@echo off
echo ================================================================
echo Starting AI-Setu Complete System
echo ================================================================
echo.

echo Step 1: Installing Twilio package...
cd twilio-integration
call npm install twilio
echo.

echo Step 2: Starting server...
echo.
echo ================================================================
echo Server will start in 3 seconds...
echo.
echo Once started, open your browser and visit:
echo   http://localhost:3000/start
echo.
echo This will make BOTH phones ring automatically!
echo ================================================================
timeout /t 3
echo.

call npm start
