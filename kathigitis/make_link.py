"""Make a personal link on the lab PC (no browser needed):   python make_link.py "Μαρία Κ." [days]
Prints the link once. Whoever opens it gets a cookie in their browser that names them. days=0 (default): no expiry."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).parent
env = HERE / ".env"
if env.exists():
    for line in env.read_text("utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())
import auth  # noqa: E402

if len(sys.argv) < 2:
    sys.exit('usage: python make_link.py "Name" [days]')
tok, _ = auth.new_link(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0)
base = os.environ.get("PUBLIC_URL", "").rstrip("/") or f"http://<this-PC>:{os.environ.get('PORT', '8090')}"
print(f"{base}/u/{tok}")
