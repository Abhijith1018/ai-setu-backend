@echo off
echo ================================================================
echo Testing Amazon Translate
echo ================================================================
echo.

echo Testing Translate in us-east-1...
aws translate translate-text --text "Hello" --source-language-code en --target-language-code hi --region us-east-1

if %errorlevel% equ 0 (
    echo.
    echo [OK] Translate is working in us-east-1!
) else (
    echo.
    echo [FAIL] Translate failed in us-east-1
    echo.
    echo Trying to activate Translate by making a real translation...
    aws translate translate-text --text "नमस्ते" --source-language-code hi --target-language-code te --region us-east-1
)

echo.
echo ================================================================
echo Test Complete
echo ================================================================
pause
