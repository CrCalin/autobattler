@echo off
setlocal
cd /d "%~dp0" || exit /b 1
call ".venv\Scripts\activate.bat" || exit /b 1

netstat -an | findstr /R /C:":8765 .*LISTENING" >nul
if not errorlevel 1 (
    echo Port 8765 is already in use. Close the running server before launching a fresh demo.
    pause
    exit /b 1
)

start "Autobattler server" python main.py server
timeout /t 2 /nobreak >nul
start "Autobattler client 1" pythonw main.py client
start "Autobattler client 2" pythonw main.py client
