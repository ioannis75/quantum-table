"""Who is asking, and how much they may still ask.

Four kinds of caller, checked in this order:
  team   Authorization: Bearer <TEAM_TOKEN>      unlimited (lab members' scripts, Claude and other agents of the team)
  demo   the hidden page /demo/<DEMO_KEY>         unlimited, no sign-in (sets a cookie for this browser)
  user   signed in (Google, GitHub, institution)  USER_DAILY_QUOTA model answers a day; may send to SpinQ;
         or Authorization: Bearer <personal API token, made on the account page> for their own agents
  link   a personal link /u/<token> made by a teacher (sets a cookie): a named user, no OAuth needed
  guest  anyone else                              FREE_QUESTIONS model answers a day per browser,
                                                  FREE_PER_ADDRESS per network address (a classroom shares one)

Card answers, plans and simulators stay free for everyone; only local-model answers and hardware runs count.
The quotas above apply only when LIMITS=on in .env. With LIMITS=off (default) uses are still counted, never refused.
All settings come from .env; nothing secret lives in the repository. Users and tokens live in out/users.db
(tokens are stored only as SHA-256 hashes).
"""
import hashlib
import hmac
import os
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, Request

HERE = Path(__file__).parent
DB = Path(os.environ.get("AUTH_DB", HERE / "out" / "users.db"))
_lock = threading.Lock()


def env_int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def LIMITS():
    """LIMITS=on brings back the daily quotas and the sign-in rule for the machine. Off (the default for now):
    everything is counted but nothing is refused."""
    return os.environ.get("LIMITS", "off").strip().lower() in ("on", "true", "1", "yes")


def FREE():
    return env_int("FREE_QUESTIONS", 5)


def FREE_ADDR():   # a whole classroom can share one address behind NAT: allow more per address
    return env_int("FREE_PER_ADDRESS", 40)


def QUOTA():
    return env_int("USER_DAILY_QUOTA", 60)


DEEP_COST = 3       # a "better answer" uses the big model: counts as 3
HW_COST = 5         # a hardware run takes real machine time


def h(tok):
    return hashlib.sha256(tok.encode()).hexdigest()


def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, provider TEXT, subject TEXT, name TEXT, email TEXT,
        created REAL, UNIQUE(provider, subject));
    CREATE TABLE IF NOT EXISTS tokens (hash TEXT PRIMARY KEY, user_id INTEGER, kind TEXT, label TEXT,
        created REAL, expires REAL, last_used REAL);
    CREATE TABLE IF NOT EXISTS usage (who TEXT, day TEXT, n INTEGER, PRIMARY KEY(who, day));
    """)
    return c


# ---------- secrets created on first start (kept in .env, shown once in the console) ----------

def ensure_local_secrets(env_path):
    """Give a fresh install its own demo key and team token, so nobody has to invent them."""
    made = {}
    for k in ("DEMO_KEY", "TEAM_TOKEN"):
        if not os.environ.get(k):
            made[k] = secrets.token_urlsafe(18 if k == "DEMO_KEY" else 32)
            os.environ[k] = made[k]
    if made:
        try:
            with open(env_path, "a", encoding="utf-8") as f:
                f.write("\n# made automatically on first start: keep private\n")
                for k, v in made.items():
                    f.write(f"{k}={v}\n")
        except OSError:
            pass
    return made


def team_tokens():
    return [t.strip() for t in os.environ.get("TEAM_TOKEN", "").split(",") if len(t.strip()) >= 16]


def demo_key():
    k = os.environ.get("DEMO_KEY", "").strip()
    return k if len(k) >= 12 else None


# ---------- identifying the caller ----------

def _bearer(req: Request):
    a = req.headers.get("authorization", "")
    return a[7:].strip() if a.lower().startswith("bearer ") else None


def _token_user(tok, kind):
    with _lock, db() as c:
        r = c.execute("SELECT u.*, t.expires FROM tokens t JOIN users u ON u.id = t.user_id WHERE t.hash = ? AND t.kind = ?",
                      (h(tok), kind)).fetchone()
        if r and (not r["expires"] or r["expires"] > time.time()):
            c.execute("UPDATE tokens SET last_used = ? WHERE hash = ?", (time.time(), h(tok)))
            return dict(r)
    return None


def who(req: Request):
    b = _bearer(req)
    if b:
        if any(hmac.compare_digest(b, t) for t in team_tokens()):
            return {"kind": "team", "id": "team", "name": "team"}
        u = _token_user(b, "api")
        if u:
            return {"kind": "user", "id": f"u{u['id']}", "name": u["name"], "provider": u["provider"], "via": "api token"}
        raise HTTPException(401, "Unknown or expired token.")
    dk, ck = demo_key(), req.cookies.get("kq_demo", "")
    if dk and ck and hmac.compare_digest(ck, dk):
        return {"kind": "demo", "id": "demo", "name": "demo"}
    s = req.cookies.get("kq_session")
    if s:
        u = _token_user(s, "session") or _token_user(s, "link")
        if u:
            return {"kind": "user", "id": f"u{u['id']}", "name": u["name"], "provider": u["provider"]}
    # guests: the browser's own random id and its address, whichever has used more
    ip = req.client.host if req.client else "?"
    if os.environ.get("TRUST_PROXY", "").lower() == "true":      # only behind a reverse proxy you run
        ip = req.headers.get("x-forwarded-for", ip).split(",")[0].strip()
    gid = req.cookies.get("kq_guest", "")[:40]
    return {"kind": "guest", "id": f"g:{gid}" if gid else f"g:ip:{ip}", "ip": f"ip:{ip}", "name": "guest"}


def _used(c, key, day):
    r = c.execute("SELECT n FROM usage WHERE who = ? AND day = ?", (key, day)).fetchone()
    return r["n"] if r else 0


def status(req: Request):
    w = who(req)
    day = time.strftime("%Y-%m-%d")
    if w["kind"] in ("team", "demo"):
        return dict(w, limit=None, used=0, left=None)
    with _lock, db() as c:
        if not LIMITS():
            return dict(w, limit=None, used=_used(c, w["id"], day), left=None)
        if w["kind"] == "user":
            used, limit = _used(c, w["id"], day), QUOTA()
        else:
            used, limit = _used(c, w["id"], day), FREE()
            if _used(c, w["ip"], day) >= FREE_ADDR():
                used = limit
    return dict(w, limit=limit, used=used, left=max(0, limit - used))


def charge(req: Request, cost=1, need_user=False):
    """Count one use, or refuse with 401 (sign in) / 429 (quota spent)."""
    w = who(req)
    if w["kind"] in ("team", "demo"):
        return w
    if need_user and w["kind"] != "user" and LIMITS():
        raise HTTPException(401, "Sign in to send circuits to the real machine.")
    day = time.strftime("%Y-%m-%d")
    with _lock, db() as c:
        keys = [w["id"]] if w["kind"] == "user" else [w["id"], w["ip"]]
        used = _used(c, w["id"], day)
        limit = QUOTA() if w["kind"] == "user" else FREE()
        if LIMITS() and (used + cost > limit or (w["kind"] == "guest" and _used(c, w["ip"], day) + cost > FREE_ADDR())):
            if w["kind"] == "guest":
                raise HTTPException(401, f"The {limit} free answers for today are used up. Sign in to keep asking.")
            raise HTTPException(429, f"Today's {limit} answers are used up. More tomorrow.")
        for k in keys:
            c.execute("INSERT INTO usage VALUES (?, ?, ?) ON CONFLICT(who, day) DO UPDATE SET n = n + ?", (k, day, cost, cost))
    return w


# ---------- users, sessions, API tokens ----------

def upsert_user(provider, subject, name, email):
    with _lock, db() as c:
        c.execute("INSERT INTO users (provider, subject, name, email, created) VALUES (?, ?, ?, ?, ?) "
                  "ON CONFLICT(provider, subject) DO UPDATE SET name = excluded.name, email = excluded.email",
                  (provider, str(subject), name, email, time.time()))
        return c.execute("SELECT id FROM users WHERE provider = ? AND subject = ?", (provider, str(subject))).fetchone()["id"]


def new_token(user_id, kind, label="", days=30):
    tok = ("kq_" if kind == "api" else "") + secrets.token_urlsafe(32)
    with _lock, db() as c:
        c.execute("INSERT INTO tokens VALUES (?, ?, ?, ?, ?, ?, NULL)",
                  (h(tok), user_id, kind, label[:60], time.time(), time.time() + days * 86400 if days else None))
    return tok


def list_tokens(user_id):
    with _lock, db() as c:
        return [dict(r) for r in c.execute("SELECT substr(hash, 1, 10) AS id, label, created, last_used FROM tokens "
                                           "WHERE user_id = ? AND kind = 'api' ORDER BY created", (user_id,))]


def revoke_token(user_id, prefix):
    with _lock, db() as c:
        return c.execute("DELETE FROM tokens WHERE user_id = ? AND kind = 'api' AND substr(hash, 1, 10) = ?",
                         (user_id, prefix)).rowcount


# ---------- personal links: a teacher makes /u/<token>; opening it sets a cookie that names the user ----------

def new_link(name, days=0):
    """A named user with a long-lived link token. days=0: no expiry. The token is shown once; only its hash is kept."""
    with _lock, db() as c:
        uid = c.execute("INSERT INTO users (provider, subject, name, email, created) VALUES ('link', ?, ?, '', ?)",
                        (secrets.token_hex(8), name[:60] or "student", time.time())).lastrowid
    return new_token(uid, "link", name, days=days), uid


def link_valid(tok):
    return _token_user(tok, "link") is not None


def list_links():
    day = time.strftime("%Y-%m-%d")
    with _lock, db() as c:
        rows = c.execute("SELECT substr(t.hash, 1, 10) AS id, u.name, t.created, t.last_used, t.expires, u.id AS uid "
                         "FROM tokens t JOIN users u ON u.id = t.user_id WHERE t.kind = 'link' ORDER BY t.created DESC").fetchall()
        return [dict(r, used_today=_used(c, f"u{r['uid']}", day)) for r in rows]


def revoke_link(prefix):
    with _lock, db() as c:
        return c.execute("DELETE FROM tokens WHERE kind = 'link' AND substr(hash, 1, 10) = ?", (prefix,)).rowcount


def end_session(tok):
    with _lock, db() as c:
        c.execute("DELETE FROM tokens WHERE hash = ? AND kind = 'session'", (h(tok),))


# ---------- sign-in providers (OAuth 2 / OpenID Connect) ----------
# Each one is switched on only when its client id and secret are in .env.
# "institution" is any OpenID Connect provider: NTUA's SSO, or an eduGAIN gateway
# (e.g. a Keycloak or SATOSA proxy, eduTEAMS) that lets every eduroam/eduGAIN university sign in.

PROVIDERS = {
    "google": {"label": "Google", "auth": "https://accounts.google.com/o/oauth2/v2/auth",
               "token": "https://oauth2.googleapis.com/token", "userinfo": "https://openidconnect.googleapis.com/v1/userinfo",
               "scope": "openid email profile"},
    "github": {"label": "GitHub", "auth": "https://github.com/login/oauth/authorize",
               "token": "https://github.com/login/oauth/access_token", "userinfo": "https://api.github.com/user",
               "scope": "read:user"},
    "institution": {"label": "ΕΜΠ / eduGAIN", "scope": "openid email profile"},
}
_states = {}


def _cfg(p):
    pre = p.upper()
    cid, sec = os.environ.get(f"{pre}_CLIENT_ID"), os.environ.get(f"{pre}_CLIENT_SECRET")
    if not (cid and sec):
        return None
    conf = dict(PROVIDERS[p], id=cid, secret=sec)
    if p == "institution":
        iss = os.environ.get("INSTITUTION_ISSUER", "").rstrip("/")
        if not iss:
            return None
        conf["label"] = os.environ.get("INSTITUTION_LABEL", conf["label"])
        try:
            d = httpx.get(f"{iss}/.well-known/openid-configuration", timeout=8).json()
            conf.update(auth=d["authorization_endpoint"], token=d["token_endpoint"], userinfo=d["userinfo_endpoint"])
        except Exception:
            return None
    return conf


def providers():
    """The sign-in buttons to show (only configured ones; institution is listed without contacting it)."""
    out = []
    for p in PROVIDERS:
        pre = p.upper()
        if os.environ.get(f"{pre}_CLIENT_ID") and os.environ.get(f"{pre}_CLIENT_SECRET") and (
                p != "institution" or os.environ.get("INSTITUTION_ISSUER")):
            out.append({"id": p, "label": os.environ.get("INSTITUTION_LABEL", PROVIDERS[p]["label"]) if p == "institution" else PROVIDERS[p]["label"]})
    return out


def public_url(req: Request):
    return os.environ.get("PUBLIC_URL", str(req.base_url)).rstrip("/")


def login_url(p, req: Request):
    conf = _cfg(p) if p in PROVIDERS else None
    if not conf:
        raise HTTPException(404, "This sign-in is not set up on this server.")
    st = secrets.token_urlsafe(16)
    now = time.time()
    for k in [k for k, v in _states.items() if v[1] < now - 600]:
        _states.pop(k, None)
    _states[st] = (p, now)
    q = {"client_id": conf["id"], "redirect_uri": f"{public_url(req)}/auth/{p}/callback", "scope": conf["scope"],
         "state": st, "response_type": "code"}
    return f"{conf['auth']}?{urlencode(q)}"


def finish_login(p, code, state, req: Request):
    got = _states.pop(state or "", None)
    if not got or got[0] != p or got[1] < time.time() - 600:
        raise HTTPException(400, "The sign-in took too long or was not started here. Try again.")
    conf = _cfg(p)
    tok = httpx.post(conf["token"], timeout=15, headers={"Accept": "application/json"}, data={
        "client_id": conf["id"], "client_secret": conf["secret"], "code": code, "grant_type": "authorization_code",
        "redirect_uri": f"{public_url(req)}/auth/{p}/callback"}).json()
    at = tok.get("access_token")
    if not at:
        raise HTTPException(400, f"Sign-in refused: {tok.get('error_description') or tok.get('error') or 'no token'}")
    info = httpx.get(conf["userinfo"], timeout=15, headers={"Authorization": f"Bearer {at}", "Accept": "application/json"}).json()
    subject = info.get("sub") or info.get("id")
    if not subject:
        raise HTTPException(400, "The provider did not say who you are.")
    name = info.get("name") or info.get("login") or info.get("preferred_username") or "user"
    uid = upsert_user(p, subject, name, info.get("email") or "")
    return new_token(uid, "session", p, days=30)
