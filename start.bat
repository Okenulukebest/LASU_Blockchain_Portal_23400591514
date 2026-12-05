@echo off
title LASU-Blockchain_Portal - Okenu Lukebest Chimnoya 23400591514
cd /d "%~dp0"
color 0A

echo ==================================================
echo  LASU-Blockchain_Portal
echo  Lagos State University
echo  Blockchain Certificate Verification Portal
echo  Okenu Lukebest Chimnoya - 23400591514
echo  Computer Science
echo ==================================================
echo.

echo [1/4] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is NOT installed!
    echo Install from https://www.python.org/downloads/
    echo Tick "Add python.exe to PATH" then run again.
    pause
    exit
)
python --version

echo.
echo [2/4] Creating folders...
if not exist "templates" mkdir templates
if not exist "static\qr" mkdir "static\qr"
if not exist "uploads" mkdir uploads
if not exist "lasu_certs.json" echo {} > lasu_certs.json

echo.
echo [3/4] Setting up environment...
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)
call .venv\Scripts\activate.bat
echo Installing Flask + qrcode + Pillow...
python -m pip install --upgrade pip
python -m pip install --upgrade flask qrcode pillow
if errorlevel 1 (
    echo.
    echo [ERROR] Install failed. Trying without cache...
    python -m pip install --no-cache-dir flask qrcode pillow
)

echo.
echo [4/4] Starting server...
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:5000"
echo.
echo Server running at http://127.0.0.1:5000
echo DO NOT CLOSE THIS WINDOW while using the system
echo.
python app.py
pause