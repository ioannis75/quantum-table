# Ο Καθηγητής on a Windows LAN PC. Run in PowerShell from this folder:  .\run.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Get-Content .env | Where-Object { $_ -match '^\s*[A-Z_]+=' } | ForEach-Object {
  $k, $v = $_ -split '=', 2; [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), "Process") }
$port = if ($env:PORT) { $env:PORT } else { "8090" }
$model = if ($env:OLLAMA_MODEL) { $env:OLLAMA_MODEL } else { "qwen3.5:4b" }
if (-not (Test-Path .venv)) { py -3 -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
if (Get-Command ollama -ErrorAction SilentlyContinue) {
  if (-not (ollama list | Select-String -SimpleMatch $model)) { ollama pull $model }
} else { Write-Host "Ollama is not installed: the professor will answer without a model (rule-based). See README.md." }
$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.PrefixOrigin -in 'Dhcp','Manual' -and $_.IPAddress -notlike '169.*' } | Select-Object -First 1).IPAddress
Write-Host "Ο Καθηγητής: http://$($ip):$port  (students on the same network)"
& .\.venv\Scripts\python.exe -m uvicorn app:app --host 0.0.0.0 --port $port
