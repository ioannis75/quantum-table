#!/usr/bin/env bash
# Ο Καθηγητής on a Linux LAN PC. One command: venv, install, local model, start on 0.0.0.0:$PORT.
set -e
cd "$(dirname "$0")"
[ -f .env ] || cp .env.example .env
set -a; . ./.env; set +a
PORT="${PORT:-8090}"; MODEL="${OLLAMA_MODEL:-qwen3.5:4b}"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip -q install -r requirements.txt
if command -v ollama >/dev/null; then
  ollama list | grep -q "^${MODEL}" || ollama pull "$MODEL" || echo "Could not pull $MODEL: the professor will answer without a model until it is pulled."
else
  echo "Ollama is not installed: the professor will answer without a model (rule-based). See README.md."
fi
IP=$(hostname -I 2>/dev/null | awk '{print $1}')
echo "Ο Καθηγητής: http://${IP:-this-pc}:${PORT}  (students on the same network)"
exec python -m uvicorn app:app --host 0.0.0.0 --port "$PORT"
