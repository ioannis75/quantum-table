"""The public front (Boxd) and the lab PC, linked without opening the lab's network.

    AI assistants / browsers ──https──▶ public front (Boxd)  ◀──https, outgoing only── lab PC ──▶ SpinQ portal ──▶ machine
                                        job queue                  asks "any work?"       (LAN)          (password stays here)

Front  (.env: RELAY_ROLE=front, LAB_LINK_TOKEN=...): keeps a queue of hardware jobs and model answers.
       It has no SpinQ address, no SpinQ password and no model of its own.
Lab PC (.env: RELAY_URL=https://<front>, LAB_LINK_TOKEN=... the same): two small workers ask the front
       for work every few seconds (long poll), run it here (portal, Ollama) and send the result back.
       Nothing on the LAN is reachable from outside; if the lab PC is off, the front says "machine offline".
Without either setting the app works alone, as before.
"""
import hmac
import json
import os
import secrets
import sqlite3
import threading
import time
from pathlib import Path

import httpx
from fastapi import HTTPException, Request

from engines import spinq as local_spinq

HERE = Path(__file__).parent
DB = Path(os.environ.get("RELAY_DB", HERE / "out" / "relay.db"))
FRONT = os.environ.get("RELAY_ROLE", "").lower() == "front"
LAB_SEEN = {"t": 0.0, "hw": {}, "model": {}}     # the lab's last heartbeat
_lock = threading.Lock()
_new = threading.Condition()
HW_TIMEOUT = 20 * 60          # a hardware job not finished in 20 min is reported as failed
EXPLAIN_WAIT = {"quick": 240, "deep": 900}


def _token():
    t = os.environ.get("LAB_LINK_TOKEN", "").strip()
    return t if len(t) >= 24 else None


def _db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, kind TEXT, payload TEXT, status TEXT,
                 result TEXT, created REAL, taken REAL)""")
    return c


def lab_online():
    return time.time() - LAB_SEEN["t"] < 75


# ---------------- front side ----------------

def _enqueue(kind, payload):
    jid = secrets.token_hex(8)
    with _lock, _db() as c:
        c.execute("INSERT INTO jobs VALUES (?, ?, ?, 'queued', NULL, ?, NULL)", (jid, kind, json.dumps(payload), time.time()))
    with _new:
        _new.notify_all()
    return jid


def _get(jid):
    with _lock, _db() as c:
        r = c.execute("SELECT * FROM jobs WHERE id = ?", (jid,)).fetchone()
        if r and r["status"] in ("queued", "taken") and time.time() - r["created"] > HW_TIMEOUT:
            c.execute("UPDATE jobs SET status = 'error', result = ? WHERE id = ?",
                      (json.dumps({"error": "the lab did not finish this job in time"}), jid))
            r = c.execute("SELECT * FROM jobs WHERE id = ?", (jid,)).fetchone()
    return dict(r) if r else None


def _queued(kind):
    with _lock, _db() as c:
        return c.execute("SELECT COUNT(*) FROM jobs WHERE kind = ? AND status IN ('queued', 'taken')", (kind,)).fetchone()[0]


class FrontHW:
    """Same calls as engines.spinq, but the work is done by the lab PC."""
    LABEL = local_spinq.LABEL
    UNAVAILABLE = local_spinq.UNAVAILABLE

    @staticmethod
    def enabled():
        return bool(_token())

    @staticmethod
    def info(timeout=3.0):
        if not lab_online():
            return {"ok": False, "reason": "the lab is offline right now (the lab PC is not connected)"}
        hw = dict(LAB_SEEN["hw"])
        hw["queue_length"] = (hw.get("queue_length") or 0) + _queued("hw")
        return hw

    @staticmethod
    def submit(circ, shots=1024):
        st = FrontHW.info()
        if not st.get("ok"):
            raise RuntimeError(st.get("reason") or local_spinq.UNAVAILABLE)
        jid = _enqueue("hw", {"circuit": circ, "shots": int(shots or 1024)})
        return {"engine": local_spinq.LABEL, "engine_id": "spinq", "job_id": jid, "status": "queued",
                "queue_length": st.get("queue_length"), "estimated_wait_seconds": st.get("estimated_wait_seconds")}

    @staticmethod
    def poll(job_id, wait=20):
        t0 = time.time()
        while True:
            j = _get(job_id)
            if not j:
                raise RuntimeError("no such job")
            if j["status"] in ("done", "error") or time.time() - t0 >= wait:
                break
            with _new:
                _new.wait(min(2.0, wait))
        out = {"engine": local_spinq.LABEL, "engine_id": "spinq", "job_id": job_id,
               "status": {"taken": "running"}.get(j["status"], j["status"])}
        if j["result"]:
            res = json.loads(j["result"])
            out.update({k: v for k, v in res.items() if k not in ("job_id",)})
            if j["status"] == "error":
                out["status"] = "error"
        return out


def front_explain(p, msg, timeout=None, mode="quick", prior=None):
    """Front: ask the lab PC's model; yields the whole text once it is written (no streaming over the link)."""
    if not p["cards"]:
        return
    if not lab_online():
        raise RuntimeError("the lab's model is offline right now; the card answer above still holds")
    jid = _enqueue("explain", {"message": msg, "mode": mode, "prior": prior})
    t0 = time.time()
    while time.time() - t0 < EXPLAIN_WAIT.get(mode, 240):
        j = _get(jid)
        if j and j["status"] in ("done", "error"):
            res = json.loads(j["result"] or "{}")
            if j["status"] == "error" or res.get("error"):
                raise RuntimeError(res.get("error") or "the lab's model failed")
            yield res.get("text", "")
            return
        with _new:
            _new.wait(2.0)
    raise RuntimeError("the lab's model did not answer in time")


def front_estimate(mode, p, msg, prior=None):
    est = (LAB_SEEN["model"] or {}).get(mode)
    if not lab_online() or not est or not est.get("available"):
        return {"available": False, "reason": "the lab's model is offline right now"}
    ahead = _queued("explain")
    return dict(est, seconds=round(est["seconds"] * (1 + ahead)), ahead=ahead)


def _lab_auth(req: Request):
    t, b = _token(), req.headers.get("authorization", "")
    if not t or not b.lower().startswith("bearer ") or not hmac.compare_digest(b[7:].strip(), t):
        raise HTTPException(404, "Not Found")


def lab_next(req: Request, kind: str, beat: dict):
    """The lab PC asks for work (long poll up to 25 s) and reports its status."""
    _lab_auth(req)
    LAB_SEEN.update(t=time.time())
    if beat.get("hw") is not None:
        LAB_SEEN["hw"] = beat["hw"]
    if beat.get("model") is not None:
        LAB_SEEN["model"] = beat["model"]
    t0 = time.time()
    while time.time() - t0 < 25:
        with _lock, _db() as c:
            # a job taken by a lab worker that died is handed out again after 5 min (model) / 20 min (hardware)
            stale = time.time() - (HW_TIMEOUT if kind == "hw" else 300)
            r = c.execute("SELECT * FROM jobs WHERE kind = ? AND (status = 'queued' OR (status = 'taken' AND taken < ?)) "
                          "ORDER BY created LIMIT 1", (kind, stale)).fetchone()
            if r:
                c.execute("UPDATE jobs SET status = 'taken', taken = ? WHERE id = ?", (time.time(), r["id"]))
                return {"id": r["id"], "kind": kind, "payload": json.loads(r["payload"])}
        with _new:
            _new.wait(2.0)
        LAB_SEEN.update(t=time.time())
    return None


def lab_result(req: Request, jid: str, result: dict):
    _lab_auth(req)
    st = "error" if result.get("error") and not result.get("probabilities") and not result.get("text") else "done"
    if result.get("status") in ("queued", "running"):      # progress report from the lab
        with _lock, _db() as c:
            c.execute("UPDATE jobs SET result = ? WHERE id = ?", (json.dumps(result), jid))
        return {"ok": True}
    with _lock, _db() as c:
        c.execute("UPDATE jobs SET status = ?, result = ? WHERE id = ?", (st, json.dumps(result)[:200000], jid))
    with _new:
        _new.notify_all()
    return {"ok": True}


# ---------------- lab side ----------------

def _lab_heartbeat(kind):
    if kind == "hw":
        return {"hw": local_spinq.info() if local_spinq.enabled() else {"ok": False, "reason": "hardware switched off in the lab"}}
    from professor import answer
    from professor.plan import plan
    p = plan("Τι είναι η κατάσταση Bell;")
    try:
        return {"model": {m: answer.estimate(m, p, "Τι είναι η κατάσταση Bell;") for m in ("quick", "deep")}}
    except Exception:
        return {"model": {}}


def _do(job):
    pl = job["payload"]
    if job["kind"] == "hw":
        from engines import circuit as C
        if C.validate(pl["circuit"]) or C.n_qubits(pl["circuit"]) > 2:
            return {"error": "invalid circuit"}
        j = local_spinq.submit(pl["circuit"], pl.get("shots", 1024))
        t0 = time.time()
        while j["status"] in ("queued", "running") and time.time() - t0 < HW_TIMEOUT - 60:
            j = local_spinq.poll(j["job_id"], 20)
        j.pop("job_id", None)
        return j
    from professor import answer
    from professor.plan import plan
    text = "".join(answer.stream_explain(plan(pl["message"][:2000]), pl["message"][:2000],
                                         mode="deep" if pl.get("mode") == "deep" else "quick", prior=pl.get("prior")))
    return {"text": text, "model": answer.LAST.get("model"), "seconds": answer.LAST.get("seconds")}


def _worker(kind, base, tok, stop):
    h = {"Authorization": f"Bearer {tok}"}
    wait = 2
    while not stop.is_set():
        try:
            r = httpx.post(f"{base}/lab/next", params={"kind": kind}, json=_lab_heartbeat(kind), headers=h, timeout=40)
            if r.status_code == 204:
                wait = 2
                continue
            r.raise_for_status()
            job = r.json()
            try:
                res = _do(job)
            except Exception as e:
                res = {"error": str(e)[:300]}
            httpx.post(f"{base}/lab/result/{job['id']}", json=res, headers=h, timeout=30)
            wait = 2
        except Exception:
            stop.wait(wait)
            wait = min(wait * 2, 60)


def start_lab_link():
    """On the lab PC: connect out to the public front, if RELAY_URL and LAB_LINK_TOKEN are set."""
    base, tok = os.environ.get("RELAY_URL", "").rstrip("/"), _token()
    if FRONT or not base or not tok:
        return None
    stop = threading.Event()
    for kind in ("hw", "explain"):
        threading.Thread(target=_worker, args=(kind, base, tok, stop), daemon=True, name=f"lab-link-{kind}").start()
    return stop


hw = FrontHW if FRONT else local_spinq
