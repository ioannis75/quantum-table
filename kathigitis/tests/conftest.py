import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# The app reads these at import: keep tests away from the real .env, users.db and keys.
import os, tempfile
_tmp = tempfile.mkdtemp()
os.environ["AUTH_DB"] = os.path.join(_tmp, "users.db")
os.environ["DEMO_KEY"] = "test-demo-key-123456"
os.environ["TEAM_TOKEN"] = "test-team-token-1234567890"
os.environ["LIMITS"] = "on"      # the tests of the quota rules; the default in real use is off
os.environ["FREE_QUESTIONS"] = "2"
os.environ["USER_DAILY_QUOTA"] = "4"
os.environ["GITHUB_CLIENT_ID"] = "gh-id"
os.environ["GITHUB_CLIENT_SECRET"] = "gh-secret"
os.environ["OLLAMA_URL"] = "http://127.0.0.1:9"     # nothing listens: no model in tests
