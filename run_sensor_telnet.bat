@echo off
echo [*] Starting SENTINEL-IOT Telnet Sensor...
call venv\Scripts\activate
python sensor/services/telnet_emulator.py
pause
