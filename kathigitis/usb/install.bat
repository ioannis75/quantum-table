@echo off
rem One-time setup of "El Professor" on the SpinQ portal PC. Works without internet:
rem the Python packages come from the "wheels" folder on this stick.
cd /d "%~dp0"

py -3.10 --version >nul 2>&1
if errorlevel 1 (
  echo Python 3.10 was not found. It is the same Python the SpinQ portal uses.
  echo Install the 64-bit Python 3.10.11 from python.org with the "py launcher", then run this again.
  pause
  exit /b 1
)

if not exist venv ( py -3.10 -m venv venv )
echo Installing packages from the wheels folder (no internet needed)...
venv\Scripts\python -m pip install --no-index --find-links wheels -r requirements-win.txt
if errorlevel 1 (
  echo Package install FAILED. Copy the red lines above and send them on.
  pause
  exit /b 1
)
if not exist .env copy env-usb.txt .env >nul

echo.
echo Opening port 8090 in the Windows firewall (works only if this window is run as administrator)...
netsh advfirewall firewall add rule name="El Professor" dir=in action=allow protocol=TCP localport=8090 >nul 2>&1
if errorlevel 1 echo   Not done. Right-click install.bat, "Run as administrator", or add the rule by hand.

echo.
venv\Scripts\python -c "import app; print('The app loads correctly.')"
echo.
echo Setup finished. Next: start the SpinQ portal as usual, then double-click start.bat.
echo Optional: install Ollama and a model for the professor's chat (see README.txt).
pause
