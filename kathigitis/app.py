"""El Professor: intro site + professor for the 2-qubit NMR machine. Standalone app, separate from the game.
Runs on one LAN PC (DEPLOY=lan). No cloud model calls: Ollama on this PC or on OLLAMA_URL, then rules."""
import json
import os
from pathlib import Path


def _load_env(path):
    """Read KEY=VALUE lines from .env so start.bat needs nothing else (real environment wins)."""
    if path.exists():
        for line in path.read_text("utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_env(Path(__file__).parent / ".env")

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import auth
import engines
from engines import circuit as C, nmr_twin
import relay
from relay import hw as spinq   # the SpinQ portal here, or (on the public front) the lab PC through the link
from professor import answer, cache
from professor.plan import CARDS, NMR_BOX, SPEC_MAP, UNITS, plan

HERE = Path(__file__).parent
app = FastAPI(title="El Professor: NTUA two-qubit NMR lab", version="1.0",
              description="Experiment cards, simulators, a local AI professor and a real two-qubit NMR machine. See /api/agents.",
              servers=[{"url": os.environ["PUBLIC_URL"].rstrip("/")}] if os.environ.get("PUBLIC_URL") else None)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
NEW_SECRETS = auth.ensure_local_secrets(HERE / ".env")
COOKIE = {"httponly": True, "samesite": "lax", "secure": os.environ.get("PUBLIC_URL", "").startswith("https")}


@app.middleware("http")
async def guest_cookie(request: Request, call_next):
    """Give every browser a random id, so guests' free answers are counted per browser (and per address)."""
    resp = await call_next(request)
    if not request.cookies.get("kq_guest"):
        import secrets
        resp.set_cookie("kq_guest", secrets.token_urlsafe(12), max_age=365 * 86400, **COOKIE)
    return resp


# where model answers come from: Ollama here, or (on the public front) the lab PC's Ollama through the link
EXPLAIN = relay.front_explain if relay.FRONT else answer.stream_explain
EST = relay.front_estimate if relay.FRONT else answer.estimate


class Ask(BaseModel):
    message: str
    run: dict | None = None
    use_model: bool = True
    deep: bool = False          # the "better answer" button: bigger model
    prior: str | None = None    # the small model's answer, passed on to the bigger one


class Run(BaseModel):
    circuit: list
    engine: str = "aer"
    shots: int = 1024
    device: str = "pro"


@app.get("/")
def home():
    return FileResponse(HERE / "static" / "index.html")


@app.get("/api/health")
def health():
    return {"deploy": os.environ.get("DEPLOY", "lan"), "aer": engines.aer.AVAILABLE,
            "hardware": {"enabled": spinq.enabled(), **(spinq.info() if spinq.enabled() else {"ok": False})},
            "model": answer.diagnose()}


@app.post("/api/estimate")
def api_estimate(a: Ask):
    """Estimated seconds for an answer (quick or deep) from the measured speed of the model on this PC."""
    p = plan(a.message[:2000])
    mode = "deep" if a.deep else "quick"
    if cache.get(mode, p, a.message[:2000]):
        return {"available": True, "model": "saved", "seconds": 0, "first_words_s": 0, "loaded": True, "ahead": 0, "measured": True, "saved": True}
    return EST(mode, p, a.message[:2000], a.prior)


@app.get("/api/model-test")
def model_test():
    """One real explanation through the model, timed: first word and total."""
    import time
    t0, text = time.time(), []
    try:
        for piece in answer.stream_explain(plan("Πώς φτιάχνω κατάσταση Bell;"), "Πώς φτιάχνω κατάσταση Bell;"):
            text.append(piece)
        return {"ok": True, "model": answer.LAST.get("model"), "first_word_s": answer.LAST.get("first_token_s"),
                "total_s": round(time.time() - t0, 1), "words": len("".join(text).split()), "text": "".join(text)}
    except Exception as e:
        return {"ok": False, "error": str(e)[:300], "total_s": round(time.time() - t0, 1)}


@app.on_event("startup")
def _warm():
    import threading
    if not relay.FRONT:
        threading.Thread(target=answer.warm_up, daemon=True).start()
    relay.start_lab_link()


@app.get("/api/cards")
def cards():
    return {"cards": list(CARDS.values()), "units": UNITS, "labels": engines.LABELS, "nmr_box": NMR_BOX, "spec_map": SPEC_MAP}


@app.get("/api/questions")
def api_questions():
    """The public question bank (ranked), for the clickable cloud on the home page."""
    return json.loads((Path(__file__).parent / "cards" / "question_bank.json").read_text("utf-8"))


@app.post("/api/plan")
def api_plan(a: Ask):
    return plan(a.message)


@app.post("/api/ask")
def api_ask(a: Ask):
    """Instant answer from the cards (no model). The model's explanation comes from /api/explain."""
    return answer.ask(a.message[:2000], a.run, use_model=False)


@app.post("/api/explain")
def api_explain(a: Ask, request: Request):
    """The model's short explanation, streamed as plain text while it is written. Counts against the quota."""
    from fastapi.responses import StreamingResponse
    p = plan(a.message[:2000])
    mode = "deep" if a.deep else "quick"
    saved = cache.get(mode, p, a.message[:2000])
    if p["cards"] and not saved:          # a saved answer costs nothing: no model, no quota
        auth.charge(request, auth.DEEP_COST if a.deep else 1)

    def gen():
        if saved:
            yield saved
            answer.log({"msg": a.message[:2000], "mode": mode, "explain": saved, "model": "saved", "seconds": 0})
            return
        text = []
        try:
            for piece in EXPLAIN(p, a.message[:2000], mode=mode, prior=a.prior):
                text.append(piece)
                yield piece
        except Exception as e:
            yield "\u0000" + str(e)[:300]          # the page shows this as the reason, not as text
            text = []
        done = "".join(text)
        cache.put(mode, p, a.message[:2000], done, answer.LAST.get("model"))
        answer.log({"msg": a.message[:2000], "mode": mode, "explain": done, "model": answer.LAST.get("model"),
                    "seconds": answer.LAST.get("seconds"), "first_token_s": answer.LAST.get("first_token_s")})
    return StreamingResponse(gen(), media_type="text/plain; charset=utf-8", headers={"X-Accel-Buffering": "no", "X-Saved-Answer": "1" if saved else "0"})


@app.post("/api/run")
def api_run(r: Run):
    errs = C.validate(r.circuit)
    if errs:
        raise HTTPException(400, "; ".join(errs))
    if r.engine == "spinq":
        raise HTTPException(400, "use /api/hw for hardware jobs")
    try:
        if r.engine == "compare":  # ideal vs expected on a typical machine, with the report's D index
            ideal = engines.run("aer", r.circuit, 0)
            twin = nmr_twin.run(r.circuit, device=r.device)
            return {"ideal": ideal, "nmr_twin": twin, "D_twin": round(nmr_twin.tvd(ideal["probabilities"], twin["probabilities"]), 4)}
        return engines.run(r.engine, r.circuit, min(max(r.shots, 0), 100000), device=r.device) if r.engine == "nmr_twin" \
            else engines.run(r.engine, r.circuit, min(max(r.shots, 0), 100000))
    except (ValueError, RuntimeError, NotImplementedError) as e:
        raise HTTPException(400, str(e))


class Hw(BaseModel):
    circuit: list
    shots: int = 1024


@app.get("/api/hw")
def hw_status():
    """For the page: may the 'Send to SpinQ' button be enabled, and how long is the queue."""
    return {"enabled": spinq.enabled(), **(spinq.info() if spinq.enabled() else {"ok": False})}


@app.post("/api/hw")
def hw_submit(h: Hw, request: Request):
    """Queue a hardware job in the SpinQ portal. The page sends it only after a passing simulation. Signed-in only."""
    errs = C.validate(h.circuit)
    if errs or C.n_qubits(h.circuit) > 2:
        raise HTTPException(400, "; ".join(errs) or "the machine has 2 qubits")
    if spinq.enabled():
        auth.charge(request, auth.HW_COST, need_user=True)
    try:
        job = spinq.submit(h.circuit, h.shots)
    except (RuntimeError, ValueError) as e:
        raise HTTPException(503, str(e))
    if job["status"] == "done":
        job.update(_compare(h.circuit, job))
    return job


@app.get("/api/hw/{job_id}")
def hw_poll(job_id: str, circuit: str = ""):
    try:
        job = spinq.poll(job_id[:32], 20)
    except RuntimeError as e:
        raise HTTPException(503, str(e))
    if job["status"] == "done" and circuit:
        import json
        job.update(_compare(json.loads(circuit), job))
    return job


def _compare(circ, job):
    """The report's D index for measured vs ideal and nmr_twin vs ideal; flag recalibration (§11)."""
    ideal = engines.run("aer", circ, 0)["probabilities"]
    twin = nmr_twin.run(circ)["probabilities"]
    d_meas, d_twin = nmr_twin.tvd(ideal, job["probabilities"]), nmr_twin.tvd(ideal, twin)
    return {"D_measured": round(d_meas, 4), "D_twin": round(d_twin, 4),
            "recalibrate": d_meas > max(2 * d_twin, d_twin + 0.1)}


# ---------- who is asking: sign-in, quotas, tokens, the hidden demo page ----------

@app.get("/api/me")
def me(request: Request):
    st = auth.status(request)
    st.pop("ip", None)
    return {**st, "providers": auth.providers(), "free": auth.FREE(), "quota": auth.QUOTA(),
            "limits": auth.LIMITS(), "costs": {"answer": 1, "better_answer": auth.DEEP_COST, "hardware": auth.HW_COST}}


@app.get("/auth/login/{provider}")
def login(provider: str, request: Request):
    return RedirectResponse(auth.login_url(provider, request))


@app.get("/auth/{provider}/callback")
def callback(provider: str, request: Request, code: str = "", state: str = "", error: str = ""):
    if error or not code:
        return RedirectResponse("/#login")
    tok = auth.finish_login(provider, code, state, request)
    r = RedirectResponse("/#account")
    r.set_cookie("kq_session", tok, max_age=30 * 86400, **COOKIE)
    return r


@app.get("/auth/logout")
def logout(request: Request):
    if request.cookies.get("kq_session"):
        auth.end_session(request.cookies["kq_session"])
    r = RedirectResponse("/")
    r.delete_cookie("kq_session")
    r.delete_cookie("kq_demo")
    return r


def _user(request: Request):
    w = auth.who(request)
    if w["kind"] != "user" or w.get("via"):
        raise HTTPException(401, "Sign in on the site to manage API tokens.")
    return int(w["id"][1:])


class TokenReq(BaseModel):
    label: str = "agent"


@app.get("/api/tokens")
def tokens(request: Request):
    return auth.list_tokens(_user(request))


@app.post("/api/tokens")
def make_token(t: TokenReq, request: Request):
    """A personal API token for the user's own scripts or agents (shown once; same daily quota as the user)."""
    return {"token": auth.new_token(_user(request), "api", t.label, days=365), "note": "Shown once. Send it as: Authorization: Bearer <token>"}


@app.delete("/api/tokens/{tid}")
def drop_token(tid: str, request: Request):
    return {"deleted": auth.revoke_token(_user(request), tid[:10])}


@app.get("/u/{token}")
def personal_link(token: str):
    """A teacher's personal link: opening it sets a cookie that names this user in this browser. Wrong link = plain 404."""
    if not auth.link_valid(token):
        raise HTTPException(404, "Not Found")
    r = RedirectResponse("/#home")
    r.set_cookie("kq_session", token, max_age=365 * 86400, **COOKIE)
    return r


def _admin(request: Request):
    if auth.who(request)["kind"] != "team":
        raise HTTPException(401, "Send the team token as: Authorization: Bearer <TEAM_TOKEN>")


class LinkReq(BaseModel):
    name: str
    days: int = 0


@app.post("/api/admin/links")
def make_link(a: LinkReq, request: Request):
    """Make a personal link for a student or colleague (team token needed). The link is shown once."""
    _admin(request)
    tok, _ = auth.new_link(a.name.strip() or "student", max(0, min(a.days, 3650)))
    return {"url": f"{auth.public_url(request)}/u/{tok}", "note": "Shown once. Opening it sets a cookie in that person's browser."}


@app.get("/api/admin/links")
def links(request: Request):
    _admin(request)
    return auth.list_links()


@app.delete("/api/admin/links/{lid}")
def drop_link(lid: str, request: Request):
    _admin(request)
    return {"deleted": auth.revoke_link(lid[:10])}


@app.get("/demo/{key}")
def demo(key: str):
    """The hidden page for the lab team: no sign-in, no limits, in this browser. Wrong key = plain 404."""
    import hmac
    dk = auth.demo_key()
    if not dk or not hmac.compare_digest(key, dk):
        raise HTTPException(404, "Not Found")
    r = RedirectResponse("/#home")
    r.set_cookie("kq_demo", dk, max_age=90 * 86400, **COOKIE)
    return r


@app.api_route("/mcp", methods=["GET", "POST", "DELETE"])
async def mcp(request: Request):
    """The lab as an MCP server for other people's AI assistants (see AGENTS.md)."""
    import mcp_server
    return await mcp_server.endpoint(request, _compare)


@app.api_route("/mcp/k/{token}", methods=["GET", "POST", "DELETE"])
async def mcp_keyed(token: str, request: Request):
    """The same, with the token in the address, for assistants whose connector form has no header field.
    Treat that address like a password."""
    import mcp_server
    request.scope["headers"] = [(k, v) for k, v in request.scope["headers"] if k != b"authorization"] + \
        [(b"authorization", f"Bearer {token}".encode())]
    return await mcp_server.endpoint(Request(request.scope, request.receive), _compare)


@app.get("/llms.txt", response_class=PlainTextResponse)
@app.get("/api/agents", response_class=PlainTextResponse)
def agents_doc():
    """How an agent (a script, Claude, another LLM) uses the professor."""
    return (HERE / "AGENTS.md").read_text("utf-8")


@app.on_event("startup")
def _show_secrets():
    """Printed in the start.bat window only (never on a page): the team's private links."""
    port = os.environ.get("PORT", "8090")
    print("\n=== Private, for the lab team (saved in .env" + (", made now" if NEW_SECRETS else "") + ") ===")
    if auth.demo_key():
        print(f"Hidden demo page:  http://<this-PC>:{port}/demo/{auth.demo_key()}")
    if auth.team_tokens():
        print(f"Team token:        Authorization: Bearer {auth.team_tokens()[0]}")
    print("=" * 60 + "\n")


# ---------- the link between the public front and the lab PC (relay.py) ----------

@app.post("/lab/next")
def lab_next(request: Request, kind: str, beat: dict | None = None):
    if not relay.FRONT:
        raise HTTPException(404, "Not Found")
    job = relay.lab_next(request, "hw" if kind == "hw" else "explain", beat or {})
    from fastapi.responses import Response
    return job if job else Response(status_code=204)


@app.post("/lab/result/{jid}")
def lab_result(jid: str, request: Request, result: dict):
    if not relay.FRONT:
        raise HTTPException(404, "Not Found")
    return relay.lab_result(request, jid[:32], result)


# ---------- how other people's AI assistants find the lab ----------

@app.get("/.well-known/mcp.json")
@app.get("/.well-known/mcp/server-card.json")
def mcp_card(request: Request):
    """A machine-readable card: what this server is and where its MCP endpoint is."""
    import mcp_server
    base = auth.public_url(request)
    return {"name": "io.github.ioannis75/nmr-lab", "title": mcp_server.SERVER["title"], "version": mcp_server.SERVER["version"],
            "description": "Run quantum circuits on a real two-qubit NMR quantum computer (NTUA lab), with simulators, "
                           "68 experiment cards and a local AI professor.",
            "websiteUrl": base, "documentation": f"{base}/llms.txt",
            "remotes": [{"type": "streamable-http", "url": f"{base}/mcp"}],
            "authentication": {"required": False, "schemes": ["bearer"],
                               "note": "Without a token: free tools and a few model answers a day. "
                                       "Hardware needs a personal API token (sign in on the site)."},
            "tools": [{"name": t["name"], "description": t["description"]} for t in mcp_server.TOOLS]}


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    return "User-agent: *\nAllow: /\nDisallow: /demo/\nDisallow: /lab/\nDisallow: /auth/\n"
