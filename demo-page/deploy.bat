@echo off
echo ========================================
echo AI-Setu Demo Page Deployment
echo ========================================
echo.

echo Installing dependencies...
call npm install

echo.
echo Starting demo server...
echo.
echo Demo page will be available at:
echo http://localhost:8080
echo.
echo Press Ctrl+C to stop the server
echo.

node server.js

pause
