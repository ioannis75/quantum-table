"""The lab's equipment as an MCP server, for other people's AI assistants (Claude, ChatGPT, Gemini, local agents).

Endpoint: POST /mcp  (MCP "streamable HTTP" transport, JSON responses, no session state needed).
Who may do what is the same as on the site (auth.py): a Bearer token (personal API token or the team token)
or, without one, the guest's few free answers. Cards and simulators are free; model answers and
hardware runs are counted, and hardware needs a sign-in token and HARDWARE_ENABLED=true.
"""
import json

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse, Response

import auth
import engines
from engines import circuit as C, nmr_twin
import relay
from relay import hw as spinq
from professor import answer
from professor.plan import CARDS, SPEC_MAP, plan

EXPLAIN = relay.front_explain if relay.FRONT else answer.stream_explain
PROTOCOLS = ["2025-06-18", "2025-03-26", "2024-11-05"]
SERVER = {"name": "kathigitis-nmr-lab", "title": "NTUA two-qubit NMR lab (El Professor)", "version": "1.0"}
INSTRUCTIONS = (
    "A teaching lab for quantum computing at NTUA: a two-qubit NMR quantum computer (SpinQ Gemini Mini Pro; "
    "qubit 0 = 1H, qubit 1 = 31P), an ideal simulator, an NMR noise model, and 68 experiment cards with a local "
    "AI professor. Typical flow: find a card (list_cards / get_card / ask_professor), simulate the circuit, and only "
    "then send it to the real machine (submit_to_nmr, then get_nmr_job). The machine is an ensemble NMR device: "
    "it returns probabilities, not single shots, and entanglement on it is pseudo-pure (see each card's limit). "
    "Circuits: a list of gates such as {\"g\":\"H\",\"q\":0}, {\"g\":\"RY\",\"q\":1,\"theta\":1.5708}, "
    "{\"g\":\"CNOT\",\"c\":0,\"t\":1}; gates I X Y Z H S T RX RY RZ CNOT CZ SWAP. "
    "Hardware takes real machine time: send only circuits that simulated as intended, at most 10 two-qubit gates."
)

GATE = {"type": "object", "description": 'One gate, e.g. {"g":"H","q":0} or {"g":"CNOT","c":0,"t":1} or {"g":"RX","q":1,"theta":3.1416}',
        "properties": {"g": {"type": "string"}, "q": {"type": "integer"}, "c": {"type": "integer"}, "t": {"type": "integer"},
                       "theta": {"type": "number"}}, "required": ["g"]}
CIRCUIT = {"type": "array", "items": GATE, "description": "The circuit as a list of gates on qubits 0 and 1"}

TOOLS = [
    {"name": "list_cards", "title": "List experiment cards",
     "description": "The lab's experiment cards (id, title, rung L0-L4, whether it runs on the hardware). Free.",
     "inputSchema": {"type": "object", "properties": {"rung": {"type": "string", "description": "optional filter, e.g. L1"}}},
     "annotations": {"readOnlyHint": True}},
    {"name": "get_card", "title": "Get one experiment card",
     "description": "One card in full: explanation, circuit, ideal expected result, the NMR limit, a quote from the source report. Free.",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string", "description": "card id, e.g. B01"}}, "required": ["id"]},
     "annotations": {"readOnlyHint": True}},
    {"name": "ask_professor", "title": "Ask the professor",
     "description": "Ask a question about quantum computing or this machine (Greek or English). Returns the plan and the answer "
                    "from the cards (free). With explain=true the lab's local model also writes a short explanation (counts 1; "
                    "deep=true uses the bigger model, counts 3, can take minutes).",
     "inputSchema": {"type": "object", "properties": {"question": {"type": "string"}, "explain": {"type": "boolean", "default": False},
                                                      "deep": {"type": "boolean", "default": False}}, "required": ["question"]},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "simulate", "title": "Simulate a circuit",
     "description": "Run a circuit on the ideal simulator and on the NMR noise model of the machine, with D = total variation "
                    "distance between them. Free. Do this before submit_to_nmr.",
     "inputSchema": {"type": "object", "properties": {"circuit": CIRCUIT, "device": {"type": "string", "enum": ["pro", "mini"], "default": "pro"}},
                     "required": ["circuit"]},
     "annotations": {"readOnlyHint": True}},
    {"name": "machine_status", "title": "Real machine status",
     "description": "Whether the SpinQ NMR machine accepts jobs now, and the queue length. Free.",
     "inputSchema": {"type": "object", "properties": {}}, "annotations": {"readOnlyHint": True}},
    {"name": "submit_to_nmr", "title": "Run on the real NMR machine",
     "description": "Queue a two-qubit circuit on the real SpinQ NMR machine. Needs a signed-in user's API token or the team token; "
                    "counts 5. Returns a job id; then call get_nmr_job. The circuit is simulated first and refused if invalid.",
     "inputSchema": {"type": "object", "properties": {"circuit": CIRCUIT, "shots": {"type": "integer", "default": 1024}}, "required": ["circuit"]},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True}},
    {"name": "get_nmr_job", "title": "Get a machine job result",
     "description": "Status of a job from submit_to_nmr (waits up to 20 s). When done: measured probabilities and, if the circuit "
                    "is passed again, D_measured vs D_twin and whether the machine needs recalibration. Free.",
     "inputSchema": {"type": "object", "properties": {"job_id": {"type": "string"}, "circuit": CIRCUIT}, "required": ["job_id"]},
     "annotations": {"readOnlyHint": True}},
    {"name": "my_quota", "title": "My quota",
     "description": "Who the lab thinks you are (guest, user, team) and how many counted uses are left today. Free.",
     "inputSchema": {"type": "object", "properties": {}}, "annotations": {"readOnlyHint": True}},
]


def _card_brief(c):
    return {"id": c["id"], "title_en": c["title_en"], "title_el": c["title_el"], "rung": c["rung"], "mode": c["mode"],
            "mode_label": c.get("mode_label", c["mode"]), "pillar": c.get("pillar"), "spec_ids": c.get("spec_ids", []),
            "engines": c["engines"]}


def _circuit(a):
    circ = a.get("circuit")
    if isinstance(circ, str):
        circ = json.loads(circ)
    errs = C.validate(circ or [])
    if errs or not circ:
        raise ValueError("; ".join(errs) or "empty circuit")
    return circ


def _simulate(circ, device="pro"):
    ideal = engines.run("aer", circ, 0)
    out = {"ideal": ideal["probabilities"]}
    if C.n_qubits(circ) <= 2:
        twin = nmr_twin.run(circ, device=device)
        out.update(nmr_model=twin["probabilities"], D=round(nmr_twin.tvd(ideal["probabilities"], twin["probabilities"]), 4))
    else:
        out["note"] = "More than 2 qubits: ideal simulator only; the machine has 2 qubits."
    return out


def call(name, a, req: Request, compare):
    if name == "list_cards":
        return [_card_brief(c) for c in CARDS.values() if not a.get("rung") or c["rung"] == a["rung"]]
    if name == "get_card":
        cid = str(a.get("id", "")).upper()
        c = CARDS.get(cid) or CARDS.get((SPEC_MAP.get(cid) or [""])[0])      # a use-case library ID such as K02 also works
        if not c:
            raise ValueError("no such card; use list_cards")
        return {k: v for k, v in c.items() if k not in ("circuit_svg", "variants_svg")}
    if name == "ask_professor":
        q = str(a.get("question", ""))[:2000]
        out = answer.ask(q, None, use_model=False)
        if a.get("explain") or a.get("deep"):
            p = plan(q)
            if p["cards"]:
                deep = bool(a.get("deep"))
                auth.charge(req, auth.DEEP_COST if deep else 1)
                prior = "".join(EXPLAIN(p, q, mode="quick")) if deep else None
                try:
                    out["explanation"] = "".join(EXPLAIN(p, q, mode="deep" if deep else "quick", prior=prior))
                except Exception as e:
                    out["explanation_error"] = str(e)[:300]
        return out
    if name == "simulate":
        return _simulate(_circuit(a), a.get("device", "pro") if a.get("device") in ("pro", "mini") else "pro")
    if name == "machine_status":
        return {"enabled": spinq.enabled(), **(spinq.info() if spinq.enabled() else {"ok": False, "reason": "hardware switched off on this server"})}
    if name == "submit_to_nmr":
        circ = _circuit(a)
        if C.n_qubits(circ) > 2:
            raise ValueError("the machine has 2 qubits")
        if not spinq.enabled():
            raise ValueError("the real machine is switched off on this server (simulate instead)")
        auth.charge(req, auth.HW_COST, need_user=True)
        job = spinq.submit(circ, max(1, min(int(a.get("shots", 1024)), 8192)))
        if job["status"] == "done":
            job.update(compare(circ, job))
        job["simulation"] = _simulate(circ)
        return job
    if name == "get_nmr_job":
        job = spinq.poll(str(a.get("job_id", ""))[:32], 20)
        if job["status"] == "done" and a.get("circuit"):
            job.update(compare(_circuit(a), job))
        return job
    if name == "my_quota":
        st = auth.status(req)
        st.pop("ip", None)
        return st
    raise KeyError(name)


def _ok(i, result):
    return {"jsonrpc": "2.0", "id": i, "result": result}


def _err(i, code, msg):
    return {"jsonrpc": "2.0", "id": i, "error": {"code": code, "message": msg}}


def handle(msg, req: Request, compare):
    """One JSON-RPC message -> a response dict, or None for a notification."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or "method" not in msg:
        return _err(msg.get("id") if isinstance(msg, dict) else None, -32600, "invalid request")
    i, m, p = msg.get("id"), msg["method"], msg.get("params") or {}
    if i is None:                       # notifications (initialized, cancelled...) need no answer
        return None
    if m == "initialize":
        v = p.get("protocolVersion")
        return _ok(i, {"protocolVersion": v if v in PROTOCOLS else PROTOCOLS[0], "serverInfo": SERVER,
                       "capabilities": {"tools": {"listChanged": False}}, "instructions": INSTRUCTIONS})
    if m == "ping":
        return _ok(i, {})
    if m == "tools/list":
        return _ok(i, {"tools": TOOLS})
    if m in ("resources/list", "prompts/list"):
        return _ok(i, {m.split("/")[0]: []})
    if m == "tools/call":
        name, args = p.get("name"), p.get("arguments") or {}
        if name not in {t["name"] for t in TOOLS}:
            return _err(i, -32602, f"unknown tool {name}")
        try:
            res = call(name, args, req, compare)
            text = json.dumps(res, ensure_ascii=False, indent=1)
            return _ok(i, {"content": [{"type": "text", "text": text}], "isError": False})
        except HTTPException as e:        # 401 sign in / 429 quota: a tool error the assistant can explain
            return _ok(i, {"content": [{"type": "text", "text": f"{e.status_code}: {e.detail}"}], "isError": True})
        except (ValueError, RuntimeError, KeyError, TypeError, json.JSONDecodeError) as e:
            return _ok(i, {"content": [{"type": "text", "text": f"Error: {str(e)[:400]}"}], "isError": True})
    return _err(i, -32601, f"method not found: {m}")


async def endpoint(req: Request, compare):
    if req.method == "GET":                 # no server-initiated stream
        return Response(status_code=405, headers={"Allow": "POST"})
    if req.method == "DELETE":
        return Response(status_code=405)
    try:
        body = await req.json()
    except Exception:
        return JSONResponse(_err(None, -32700, "parse error"), status_code=400)
    # a bad token is refused at the door (so clients can show "authentication failed")
    try:
        auth.who(req)
    except HTTPException as e:
        return JSONResponse({"error": "invalid_token", "detail": e.detail}, status_code=401,
                            headers={"WWW-Authenticate": 'Bearer error="invalid_token"'})
    from starlette.concurrency import run_in_threadpool
    if isinstance(body, list):
        out = [r for r in [await run_in_threadpool(handle, m, req, compare) for m in body] if r]
        return JSONResponse(out) if out else Response(status_code=202)
    r = await run_in_threadpool(handle, body, req, compare)
    return JSONResponse(r) if r else Response(status_code=202)
