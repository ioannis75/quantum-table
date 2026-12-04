"""Public front + lab PC, end to end, in separate processes: the lab dials out, the front never reaches the LAN."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
LINK = "link-token-for-tests-0123456789abcdef"
TEAM = "team-token-for-front-0123456789"
BELL = [{"g": "H", "q": 0}, {"g": "CNOT", "c": 0, "t": 1}]

FAKE_PORTAL = textwrap.dedent('''
    import time
    from fastapi import FastAPI
    app = FastAPI(); JOBS = {}
    @app.get("/api/info")
    def info(): return {"backends": ["spinq"], "queue_length": 0, "seconds_per_job": 30, "estimated_wait_seconds": 0}
    @app.post("/api/jobs")
    def sub(j: dict):
        JOBS["1"] = time.time(); return {"id": "1", "status": "queued"}
    @app.get("/api/jobs/{i}")
    def get(i: str, wait: float = 0):
        time.sleep(0.5)
        return {"id": i, "status": "done", "result": {"probabilities": {"00": 0.49, "01": 0.01, "10": 0.02, "11": 0.48}, "seconds": 30}}
''')

FAKE_OLLAMA = textwrap.dedent('''
    import json
    from fastapi import FastAPI
    from fastapi.responses import StreamingResponse
    app = FastAPI()
    @app.get("/api/tags")
    def tags(): return {"models": [{"name": "qwen3:1.7b"}, {"name": "qwen3:4b"}]}
    @app.get("/api/ps")
    def ps(): return {"models": [{"name": "qwen3:1.7b"}]}
    @app.post("/api/chat")
    def chat(r: dict):
        def g():
            for w in ["Η ", "H ", "και ", "η ", "CNOT."]:
                yield json.dumps({"message": {"content": w}}) + "\\n"
            yield json.dumps({"done": True, "eval_count": 5, "eval_duration": 1e9}) + "\\n"
        return StreamingResponse(g())
''')


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def serve(cwd, module, port, env):
    e = dict(os.environ, **env)
    for k in ("DEMO_KEY", "TEAM_TOKEN", "FREE_QUESTIONS", "USER_DAILY_QUOTA", "GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET", "OLLAMA_URL"):
        if k not in env:
            e.pop(k, None)
    return subprocess.Popen([sys.executable, "-m", "uvicorn", module, "--port", str(port)], cwd=cwd, env=e,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wait_up(url):
    for _ in range(100):
        try:
            httpx.get(url, timeout=1); return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError(url)


@pytest.fixture(scope="module")
def lab():
    d = Path(tempfile.mkdtemp())
    (d / "portal.py").write_text(FAKE_PORTAL); (d / "ollama.py").write_text(FAKE_OLLAMA)
    pp, op, fp, lp = free_port(), free_port(), free_port(), free_port()
    base = {"AUTH_DB": str(d / "a.db"), "OLLAMA_TIMEOUT": "20"}
    procs = [serve(d, "portal:app", pp, {}), serve(d, "ollama:app", op, {})]
    procs.append(serve(ROOT, "app:app", fp, dict(base, RELAY_ROLE="front", LAB_LINK_TOKEN=LINK, TEAM_TOKEN=TEAM,
                                                  DEMO_KEY="front-demo-key-000", RELAY_DB=str(d / "front.db"), AUTH_DB=str(d / "f.db"))))
    wait_up(f"http://127.0.0.1:{pp}/api/info"); wait_up(f"http://127.0.0.1:{fp}/api/me")
    procs.append(serve(ROOT, "app:app", lp, dict(base, RELAY_URL=f"http://127.0.0.1:{fp}", LAB_LINK_TOKEN=LINK,
                                                  SPINQ_PORTAL_URL=f"http://127.0.0.1:{pp}", HARDWARE_ENABLED="true",
                                                  OLLAMA_URL=f"http://127.0.0.1:{op}", TEAM_TOKEN="lab-team-token-0123456789",
                                                  DEMO_KEY="lab-demo-key-0000", RELAY_DB=str(d / "lab.db"))))
    front = f"http://127.0.0.1:{fp}"
    for _ in range(100):                       # until the lab has said hello
        if httpx.get(f"{front}/api/hw", timeout=5).json().get("ok"):
            break
        time.sleep(0.2)
    yield front
    for p in procs:
        p.terminate()


H = {"Authorization": f"Bearer {TEAM}"}


def test_lab_endpoints_are_hidden_without_the_link_token(lab):
    assert httpx.post(f"{lab}/lab/next?kind=hw", json={}).status_code == 404
    assert httpx.post(f"{lab}/lab/next?kind=hw", json={}, headers={"Authorization": "Bearer wrong"}).status_code == 404


def test_hardware_job_goes_through_the_lab(lab):
    st = httpx.get(f"{lab}/api/hw", timeout=5).json()
    assert st["enabled"] and st["ok"]
    j = httpx.post(f"{lab}/api/hw", json={"circuit": BELL}, headers=H, timeout=10).json()
    for _ in range(30):
        if j["status"] == "done":
            break
        j = httpx.get(f"{lab}/api/hw/{j['job_id']}", params={"circuit": json.dumps(BELL)}, headers=H, timeout=40).json()
    assert j["status"] == "done" and abs(j["probabilities"]["00"] - 0.49) < 1e-9 and "D_measured" in j


def test_model_answer_comes_from_the_lab(lab):
    r = httpx.post(f"{lab}/api/explain", json={"message": "Πώς φτιάχνω κατάσταση Bell;"}, headers=H, timeout=60)
    assert r.text == "Η H και η CNOT."
    est = httpx.post(f"{lab}/api/estimate", json={"message": "Bell", "deep": True}, timeout=10).json()
    assert est["available"] and est["model"] == "qwen3:4b"


def test_mcp_on_the_front(lab):
    r = httpx.post(f"{lab}/mcp", headers=H, timeout=60, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": "machine_status", "arguments": {}}}).json()
    assert json.loads(r["result"]["content"][0]["text"])["ok"]
