"""The MCP server for other people's AI assistants: protocol, tools, and the same limits as the site."""
import json

from fastapi.testclient import TestClient

import app as appmod

TEAM = {"Authorization": "Bearer test-team-token-1234567890"}
BELL = [{"g": "H", "q": 0}, {"g": "CNOT", "c": 0, "t": 1}]


def rpc(c, method, params=None, i=1, headers=None):
    r = c.post("/mcp", json={"jsonrpc": "2.0", "id": i, "method": method, "params": params or {}}, headers=headers or {})
    assert r.status_code == 200, r.text
    return r.json()


def tool(c, name, args=None, headers=None):
    res = rpc(c, "tools/call", {"name": name, "arguments": args or {}}, headers=headers)["result"]
    return res["isError"], res["content"][0]["text"]


def test_handshake_and_tool_list():
    c = TestClient(appmod.app)
    init = rpc(c, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}})
    assert init["result"]["protocolVersion"] == "2025-06-18" and "tools" in init["result"]["capabilities"]
    assert "NMR" in init["result"]["instructions"]
    assert c.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"}).status_code == 202
    names = {t["name"] for t in rpc(c, "tools/list")["result"]["tools"]}
    assert names == {"list_cards", "get_card", "ask_professor", "simulate", "machine_status", "submit_to_nmr", "get_nmr_job", "my_quota"}
    assert c.get("/mcp").status_code == 405
    assert rpc(c, "nope")["error"]["code"] == -32601


def test_free_tools():
    c = TestClient(appmod.app)
    err, txt = tool(c, "list_cards", {"rung": "L1"})
    assert not err and any(x["id"] == "B01" for x in json.loads(txt))
    err, txt = tool(c, "get_card", {"id": "b01"})
    assert not err and json.loads(txt)["circuit"]
    err, txt = tool(c, "simulate", {"circuit": BELL})
    out = json.loads(txt)
    assert not err and abs(out["ideal"]["00"] - 0.5) < 1e-9 and 0 < out["D"] < 0.3
    err, txt = tool(c, "ask_professor", {"question": "Πώς φτιάχνω κατάσταση Bell;"})
    assert not err and "B01" in txt
    err, txt = tool(c, "simulate", {"circuit": [{"g": "BAD", "q": 0}]})
    assert err


def test_hardware_needs_a_token_and_the_switch(monkeypatch):
    c = TestClient(appmod.app)
    err, txt = tool(c, "submit_to_nmr", {"circuit": BELL})
    assert err and "switched off" in txt
    monkeypatch.setattr(appmod.spinq, "enabled", lambda: True)
    err, txt = tool(c, "submit_to_nmr", {"circuit": BELL})          # guest
    assert err and txt.startswith("401")
    monkeypatch.setattr(appmod.spinq, "submit", lambda circ, shots: {"job_id": "j1", "status": "queued"})
    err, txt = tool(c, "submit_to_nmr", {"circuit": BELL}, headers=TEAM)
    assert not err and json.loads(txt)["job_id"] == "j1"


def test_bad_token_is_refused_at_the_door():
    c = TestClient(appmod.app)
    r = c.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, headers={"Authorization": "Bearer wrong"})
    assert r.status_code == 401 and "Bearer" in r.headers["www-authenticate"]


def test_team_sees_itself():
    c = TestClient(appmod.app)
    err, txt = tool(c, "my_quota", headers=TEAM)
    assert json.loads(txt)["kind"] == "team"


def test_token_in_the_address():
    c = TestClient(appmod.app)
    r = c.post("/mcp/k/test-team-token-1234567890", json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                         "params": {"name": "my_quota", "arguments": {}}})
    assert json.loads(r.json()["result"]["content"][0]["text"])["kind"] == "team"
    assert c.post("/mcp/k/wrong", json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code == 401
