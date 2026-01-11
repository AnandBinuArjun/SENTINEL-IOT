@echo off
echo [*] Starting SENTINEL-IOT SSH Sensor...
call venv\Scripts\activate
python sensor/services/ssh_emulator.py
pause
