@echo off
echo [*] Starting SENTINEL-IOT Backend API...
call venv\Scripts\activate
python backend/api.py
pause
