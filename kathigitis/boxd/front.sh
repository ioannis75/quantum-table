#!/usr/bin/env bash
# The public front for AI assistants and the public site, on its own Boxd machine (not the game's).
# Run on the Boxd machine:   bash front.sh https://<this-machine>.boxd.sh
# Safe to run again: it updates the code and restarts, and keeps .env (tokens, sign-in keys).
#
# The front holds no SpinQ address, no SpinQ password and no model. The lab PC connects OUT to it
# (RELAY_URL + LAB_LINK_TOKEN in the lab PC's .env) and does the hardware runs and the model answers.
set -e
PUBLIC="${1:-}"
BRANCH="${BRANCH:-claude/project-thread-zyvxwm}"
DIR="${DIR:-$HOME/kathigitis-front}"
PORT="${PORT:-8080}"
if [ -z "$PUBLIC" ]; then echo "usage: bash front.sh https://<this-machine>.boxd.sh"; exit 1; fi

if [ -d "$DIR/.git" ]; then
  git -C "$DIR" fetch origin "$BRANCH" && git -C "$DIR" checkout -B "$BRANCH" FETCH_HEAD
else
  git clone --branch "$BRANCH" --single-branch https://github.com/ioannis75/quantum-table.git "$DIR"
fi
cd "$DIR/kathigitis"

[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip -q install "fastapi>=0.162.5" "uvicorn==0.54.0" "httpx>=0.28.1" "numpy>=2.2.6" "pydantic>=2"

if [ ! -f .env ]; then
  LINK=$(python3 -c "import secrets; print(secrets.token_urlsafe(36))")
  cat > .env <<EOF
# Public front (Boxd). Keep private.
DEPLOY=public
RELAY_ROLE=front
PUBLIC_URL=$PUBLIC
PORT=$PORT
# The lab PC puts the same value in its .env, with RELAY_URL=$PUBLIC
LAB_LINK_TOKEN=$LINK
FREE_QUESTIONS=5
FREE_PER_ADDRESS=40
USER_DAILY_QUOTA=60
# Sign-in (callbacks: $PUBLIC/auth/<github|google|institution>/callback)
# GITHUB_CLIENT_ID=
# GITHUB_CLIENT_SECRET=
# GOOGLE_CLIENT_ID=
# GOOGLE_CLIENT_SECRET=
# INSTITUTION_ISSUER=
# INSTITUTION_CLIENT_ID=
# INSTITUTION_CLIENT_SECRET=
EOF
fi

pkill -f "uvicorn app:app --host 0.0.0.0 --port $PORT" 2>/dev/null && sleep 1 || true
mkdir -p out
nohup .venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port "$PORT" --proxy-headers --forwarded-allow-ips '*' > out/server.log 2>&1 &
for i in $(seq 1 30); do curl -s -m 2 "localhost:$PORT/api/me" >/dev/null && break; sleep 1; done
sleep 1
echo
grep -A3 "Private, for the lab team" out/server.log || true
echo "Public site:   $PUBLIC"
echo "For AI:        $PUBLIC/mcp   (card: $PUBLIC/.well-known/mcp.json)"
echo
echo "Now on the lab PC, add these two lines to kathigitis\\.env and restart start.bat:"
echo "  RELAY_URL=$PUBLIC"
echo "  $(grep ^LAB_LINK_TOKEN .env)"
