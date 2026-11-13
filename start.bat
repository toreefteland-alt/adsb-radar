@echo off
rem Starts the radar (http://localhost:8090). Run install-windows.bat (or setup.py) once first.
rem Starter radaren. Kjor install-windows.bat (eller setup.py) foerst.
cd /d "%~dp0"
set PY=python
where python >nul 2>&1 || set PY=py -3
if not exist data\map.json %PY% setup.py
start "" /min cmd /c "ping -n 4 127.0.0.1 >nul & start http://localhost:8090"
%PY% server.py
pause
