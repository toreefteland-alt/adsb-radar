@echo off
setlocal
rem ---------------------------------------------------------------------------
rem Windows installer helper / Installasjonshjelp for Windows
rem Checks Python, creates config.json, downloads map data, adds a desktop shortcut.
rem Sjekker Python, lager config.json, laster ned kartdata og legger snarvei paa skrivebordet.
rem ---------------------------------------------------------------------------
cd /d "%~dp0"
title ADS-B Radar installer

set PY=
where python >nul 2>&1 && python -c "import sys;sys.exit(0 if sys.version_info>=(3,8) else 1)" >nul 2>&1 && set PY=python
if not defined PY where py >nul 2>&1 && py -3 -c "import sys;sys.exit(0 if sys.version_info>=(3,8) else 1)" >nul 2>&1 && set PY=py -3
if not defined PY (
  echo.
  echo Python 3.8 or newer was not found. / Fant ikke Python 3.8 eller nyere.
  echo Install it from https://www.python.org/downloads/  ^(tick "Add Python to PATH"^),
  echo or run:  winget install Python.Python.3.12
  echo Then run this file again. / Kjor deretter denne filen paa nytt.
  echo.
  pause
  exit /b 1
)
echo Using Python: %PY%

set LANGCODE=en
set /p LANGCODE=Language / Sprak [en/no] (Enter = en):
if /i not "%LANGCODE%"=="no" set LANGCODE=en

if not exist config.json copy /y config.example.json config.json >nul
%PY% -c "import json;c=json.load(open('config.json',encoding='utf-8'));c['language']='%LANGCODE%';json.dump(c,open('config.json','w',encoding='utf-8'),indent=2)"

echo.
echo Receiver address / Mottakeradresse
echo   Same PC as dump1090:      http://localhost:8080
echo   Raspberry Pi i nettverket: http://^<pi-ip^>:8080
set RECV=http://localhost:8080
for /f "delims=" %%i in ('%PY% -c "import json;print(json.load(open('config.json',encoding='utf-8')).get('receiver_url','http://localhost:8080'))"') do set RECV=%%i
set /p RECV=Receiver URL [%RECV%]:
%PY% -c "import json;c=json.load(open('config.json',encoding='utf-8'));c['receiver_url']=r'%RECV%'.rstrip('/');json.dump(c,open('config.json','w',encoding='utf-8'),indent=2)"

echo.
echo Downloading map and aircraft data ^(about 20 MB, one time^) ...
%PY% setup.py
if errorlevel 1 (
  echo.
  echo Setup failed. Make sure the receiver is running ^(or set "home" in config.json^) and try again.
  echo Oppsettet feilet. Sjekk at mottakeren kjorer ^(eller sett "home" i config.json^) og prov igjen.
  pause
  exit /b 1
)

powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\ADS-B Radar.lnk'); $s.TargetPath='%~dp0start.bat'; $s.WorkingDirectory='%~dp0'; $s.Save()" >nul 2>&1 && echo Desktop shortcut created: ADS-B Radar / Snarvei lagt paa skrivebordet.

echo.
echo Done! Double-click "ADS-B Radar" on your desktop, or start.bat in this folder.
echo Ferdig! Dobbeltklikk "ADS-B Radar" paa skrivebordet, eller start.bat i denne mappen.
echo Edit config.json to change settings ^(airport, language, ...^). See README.md.
pause
