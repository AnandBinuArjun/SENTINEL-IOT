@echo off
echo [*] Starting ALL Components...

start "SENTINEL-Backend" run_backend.bat
timeout /t 2 >nul
start "SENTINEL-Dashboard" run_dashboard.bat
timeout /t 2 >nul
start "SENTINEL-Telnet" run_sensor_telnet.bat
start "SENTINEL-SSH" run_sensor_ssh.bat

echo [*] All systems go!
pause
