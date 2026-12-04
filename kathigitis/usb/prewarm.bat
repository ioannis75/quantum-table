@echo off
rem Saves the model's answers to the suggested questions (see prewarm.py). Run once, leave it, run again to continue.
cd /d "%~dp0"
venv\Scripts\python prewarm.py %*
pause
