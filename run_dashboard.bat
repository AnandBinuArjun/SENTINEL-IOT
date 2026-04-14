@echo off
echo [*] Starting SENTINEL-IOT Dashboard...
call venv\Scripts\activate
python dashboard/app.py
pause
