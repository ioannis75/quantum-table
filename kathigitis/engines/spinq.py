"""SpinQ Gemini Mini Pro through the lab's existing SpinQ portal (spinq-portal, FastAPI on the portal PC).

This app never talks to the machine or to SpinQit directly: it submits jobs to the portal's queue
(POST /api/jobs, GET /api/jobs/{id}?wait=..) as user "kathigitis", so the portal keeps doing the
fair queue, the gate limits, the timeouts and the reverse_bits correction. The portal is unchanged.

Settings (.env): SPINQ_PORTAL_URL (e.g. http://<lab-pc-address>:8000), optional SPINQ_PORTAL_TOKEN
(only if the portal's config.json has "tokens"), HARDWARE_ENABLED=true to allow hardware jobs.
"""
import os

import httpx

from . import circuit as C

LABEL = "SpinQ Gemini Mini Pro (hardware, ensemble NMR)"
USER = "kathigitis"
UNAVAILABLE = "Το μηχάνημα NMR δεν είναι διαθέσιμο αυτή τη στιγμή"


def url():
    return os.environ.get("SPINQ_PORTAL_URL", "").strip().rstrip("/")


def enabled():
    return os.environ.get("HARDWARE_ENABLED", "false").lower() == "true" and bool(url())


def _headers():
    h = {"X-User": USER}
    if os.environ.get("SPINQ_PORTAL_TOKEN"):
        h["X-Token"] = os.environ["SPINQ_PORTAL_TOKEN"]
    return h


def to_portal(circ) -> dict:
    """Our gate list -> portal JSON. Both write bitstrings q0 first (q0 = 1H). SWAP becomes 3 CNOTs."""
    gates = []
    for g in circ:
        n = g["g"].upper()
        if n == "I":
            continue
        if n in {"RX", "RY", "RZ"}:
            gates.append({"name": n.lower(), "qubits": [g.get("q", 0)], "params": [float(g["theta"])]})
        elif n in C.ONE:
            gates.append({"name": n.lower(), "qubits": [g.get("q", 0)]})
        elif n == "CNOT":
            c = g.get("c", 0)
            gates.append({"name": "cx", "qubits": [c, g.get("t", 1 - c)]})
        elif n == "CZ":
            gates.append({"name": "cz", "qubits": [0, 1]})
        elif n == "SWAP":
            gates += [{"name": "cx", "qubits": [0, 1]}, {"name": "cx", "qubits": [1, 0]}, {"name": "cx", "qubits": [0, 1]}]
        else:
            raise ValueError(f"{n} cannot run on the 2-qubit machine")
    return {"qubits": 2, "gates": gates}


def info(timeout=3.0) -> dict:
    """Portal status: is the machine there, queue length, seconds per job, gate limits."""
    if not url():
        return {"ok": False, "reason": "SPINQ_PORTAL_URL is not set"}
    try:
        i = httpx.get(f"{url()}/api/info", timeout=timeout).json()
    except Exception as e:
        return {"ok": False, "reason": f"portal not reachable: {type(e).__name__}"}
    hw = i.get("hardware") or {}
    return {"ok": "spinq" in (i.get("backends") or []), "queue_length": i.get("queue_length"),
            "seconds_per_job": i.get("seconds_per_job"), "estimated_wait_seconds": i.get("estimated_wait_seconds"),
            "limits": i.get("limits"), "hardware": hw, "needs_token": i.get("needs_token")}


def _result(job) -> dict:
    out = {"engine": LABEL, "engine_id": "spinq", "version": "spinq-portal", "job_id": job["id"], "status": job["status"]}
    if job["status"] == "done" and job.get("result"):
        r = job["result"]
        out["probabilities"] = {k: float(v) for k, v in r["probabilities"].items()}
        if r.get("counts"):
            out["counts"] = r["counts"]
        out["seconds"] = r.get("seconds")
    if job.get("error"):
        out["error"] = job["error"]
    return out


def submit(circ, shots=1024) -> dict:
    """Queue a hardware job; returns at once with the job id and the queue position."""
    if not enabled():
        raise RuntimeError(UNAVAILABLE)
    st = info()
    if not st["ok"]:
        raise RuntimeError(UNAVAILABLE)
    r = httpx.post(f"{url()}/api/jobs", headers=_headers(), timeout=10,
                   json={"circuit": to_portal(circ), "backend": "spinq", "shots": int(shots or 1024)})
    if r.status_code >= 400:
        raise RuntimeError(r.json().get("detail", r.text))
    out = _result(r.json())
    out["queue_length"] = st.get("queue_length")
    out["estimated_wait_seconds"] = st.get("estimated_wait_seconds")
    return out


def poll(job_id: str, wait: float = 20) -> dict:
    if not url():
        raise RuntimeError(UNAVAILABLE)
    r = httpx.get(f"{url()}/api/jobs/{job_id}", params={"wait": wait}, timeout=wait + 10)
    if r.status_code >= 400:
        raise RuntimeError(r.json().get("detail", r.text))
    return _result(r.json())


def run(circ, shots=1024, timeout=300) -> dict:
    """Blocking interface like the other engines (used by scripts, not by the web page)."""
    import time
    job = submit(circ, shots)
    t0 = time.time()
    while job["status"] in ("queued", "running") and time.time() - t0 < timeout:
        job = poll(job["job_id"], 20)
    return job
