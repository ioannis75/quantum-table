@echo off
cd /d "%~dp0"
title El Professor
echo Address for students (same network):
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do echo    http://%%a:8090
echo The SpinQ portal must also be running (its own start.bat, port 8000).
echo.
:loop
venv\Scripts\python -m uvicorn app:app --host 0.0.0.0 --port 8090
echo Stopped. Restarting in 5 seconds (close this window to stop)...
timeout /t 5 >nul
goto loop
