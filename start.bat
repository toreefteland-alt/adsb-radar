@echo off
rem Starts the radar (http://localhost:8090). Run setup.py once first. / Starter radaren. Kjør setup.py først.
cd /d "%~dp0"
if not exist data\map.json python setup.py
start "" /min cmd /c "ping -n 4 127.0.0.1 >nul & start http://localhost:8090"
python server.py
pause
