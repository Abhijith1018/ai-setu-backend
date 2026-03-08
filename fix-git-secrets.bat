@echo off
echo ========================================
echo Fixing Git Secrets Issue
echo ========================================
echo.

echo Step 1: Remove .env from git tracking...
git rm --cached twilio-integration/.env
git rm --cached -r twilio-integration/node_modules

echo.
echo Step 2: Add changes...
git add .gitignore
git add twilio-integration/.env.example
git add twilio-integration/.env.python.example
git add twilio-integration/server.js

echo.
echo Step 3: Commit changes...
git commit -m "Remove secrets and add .gitignore"

echo.
echo Step 4: Push to GitHub...
git push origin main

echo.
echo Done! If you still get errors, you may need to:
echo 1. Create a new repository
echo 2. Or use: git push origin main --force
echo.
pause
