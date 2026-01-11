@echo off
echo [*] Setting up SENTINEL-IOT Virtual Environment...

REM Create venv if not exists
if not exist "venv" (
    echo [*] Creating virtual environment...
    python -m venv venv
)

REM Activate and install
echo [*] Installing dependencies into venv...
call venv\Scripts\activate
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [!] Installation failed. Retrying with --user as fallback is not recommended in venv.
    echo [!] Check permissions or Anti-Virus.
    exit /b %errorlevel%
)

echo [*] Setup Complete.
echo [*] To run services:
echo     venv\Scripts\python sensor\services\telnet_emulator.py
echo     venv\Scripts\python backend\api.py
pause
