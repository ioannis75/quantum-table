@echo off
rem Quick check of the local model for El Professor. Double-click; read the lines below.
cd /d "%~dp0"
echo === 1. Is Ollama installed? ===
where ollama
if errorlevel 1 echo    NO: install Ollama from https://ollama.com/download , then run this again.
echo.
echo === 2. Is Ollama running on 127.0.0.1:11434 ? ===
curl.exe -s -m 5 http://127.0.0.1:11434/
echo.
echo    (should print: Ollama is running. If not: start Ollama from the Start menu.)
echo.
echo === 3. Which models are installed? ===
ollama list
echo    (needs one of: qwen3:1.7b (default), qwen3:0.6b, qwen3:4b ... If empty:  ollama pull qwen3:1.7b )
echo.
echo === 4. What the professor sees (start.bat must be running) ===
curl.exe -s -m 10 http://127.0.0.1:8090/api/health
echo.
echo.
echo === 5. The SpinQ portal and the machine (portal start.bat must be running) ===
curl.exe -s -m 10 http://127.0.0.1:8000/api/info
echo.
echo    (no answer = the portal is not running or port 8000 is blocked. An answer with "hardware" ready false = the portal
echo     cannot reach the NMR machine: see "last_error" in it and the portal console.)
echo.
echo === 6. One real question, timed (can take 1-3 minutes the first time) ===
curl.exe -s -m 300 http://127.0.0.1:8090/api/model-test
echo.
pause
