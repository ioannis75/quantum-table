"""Sign-in, quotas, API tokens, the hidden demo page and the team token."""
import pytest
from fastapi.testclient import TestClient

import app as appmod
import auth

Q = {"message": "Πώς φτιάχνω κατάσταση Bell;"}


def client():
    return TestClient(appmod.app)


def test_cards_and_simulators_stay_free():
    c = client()
    for _ in range(5):
        assert c.post("/api/ask", json=Q).status_code == 200
        assert c.post("/api/plan", json=Q).status_code == 200


def test_guest_gets_free_answers_then_must_sign_in():
    c = client()
    c.get("/")                                   # gets its guest cookie
    assert c.get("/api/me").json()["left"] == 2
    assert c.post("/api/explain", json=Q).status_code == 200
    assert c.post("/api/explain", json=Q).status_code == 200
    r = c.post("/api/explain", json=Q)
    assert r.status_code == 401 and "Sign in" in r.json()["detail"]
    # a better answer costs 3, more than a guest has
    c2 = client(); c2.get("/")
    assert c2.post("/api/explain", json=dict(Q, deep=True)).status_code == 401


def test_one_address_has_a_ceiling_for_guests(monkeypatch):
    monkeypatch.setenv("FREE_PER_ADDRESS", "1")      # (already passed by the tests above on this address)
    c = client(); c.get("/")
    assert c.post("/api/explain", json=Q).status_code == 401


def test_team_token_and_demo_page_are_unlimited():
    c = client()
    hdr = {"Authorization": "Bearer test-team-token-1234567890"}
    for _ in range(6):
        assert c.post("/api/explain", json=dict(Q, deep=True), headers=hdr).status_code == 200
    assert c.get("/api/me", headers=hdr).json()["kind"] == "team"
    d = client()
    assert d.get("/demo/wrong-key-000000", follow_redirects=False).status_code == 404
    r = d.get("/demo/test-demo-key-123456", follow_redirects=False)
    assert r.status_code in (302, 307) and "kq_demo" in r.headers["set-cookie"]
    for _ in range(6):
        assert d.post("/api/explain", json=Q).status_code == 200
    assert d.get("/api/me").json()["kind"] == "demo"


def test_bad_bearer_is_refused():
    assert client().post("/api/explain", json=Q, headers={"Authorization": "Bearer nope"}).status_code == 401


class FakeResp:
    def __init__(self, j):
        self._j = j

    def json(self):
        return self._j


def test_github_sign_in_quota_and_api_tokens(monkeypatch):
    monkeypatch.setattr(auth.httpx, "post", lambda *a, **k: FakeResp({"access_token": "gho_x"}))
    monkeypatch.setattr(auth.httpx, "get", lambda *a, **k: FakeResp({"id": 42, "login": "student", "name": "Μαθήτρια"}))
    c = client()
    assert [p["id"] for p in c.get("/api/me").json()["providers"]] == ["github"]
    r = c.get("/auth/login/github", follow_redirects=False)
    loc = r.headers["location"]
    assert loc.startswith("https://github.com/login/oauth/authorize") and "client_id=gh-id" in loc
    state = loc.split("state=")[1].split("&")[0]
    assert c.get("/auth/github/callback?code=c&state=bad", follow_redirects=False).status_code == 400
    r = c.get(f"/auth/github/callback?code=c&state={state}", follow_redirects=False)
    assert "kq_session" in r.headers["set-cookie"]
    c.cookies.set("kq_session", r.cookies["kq_session"])
    me = c.get("/api/me").json()
    assert me["kind"] == "user" and me["name"] == "Μαθήτρια" and me["limit"] == 4
    # a personal API token for an agent shares the user's quota
    tok = c.post("/api/tokens", json={"label": "my-agent"}).json()["token"]
    assert tok.startswith("kq_") and c.get("/api/tokens").json()[0]["label"] == "my-agent"
    agent = client()
    hdr = {"Authorization": f"Bearer {tok}"}
    assert agent.post("/api/explain", json=dict(Q, deep=True), headers=hdr).status_code == 200   # 3 of 4
    assert c.post("/api/explain", json=Q).status_code == 200                                     # 4 of 4
    assert agent.post("/api/explain", json=Q, headers=hdr).status_code == 429
    # an API token cannot make more tokens; deleting it stops it
    assert agent.post("/api/tokens", json={"label": "x"}, headers=hdr).status_code == 401
    tid = c.get("/api/tokens").json()[0]["id"]
    assert c.delete(f"/api/tokens/{tid}").json()["deleted"] == 1
    assert agent.get("/api/me", headers=hdr).status_code == 401


def test_tokens_are_stored_hashed():
    uid = auth.upsert_user("github", "7", "x", "")
    tok = auth.new_token(uid, "api", "t")
    with auth.db() as c:
        rows = [r["hash"] for r in c.execute("SELECT hash FROM tokens")]
    assert tok not in rows and auth.h(tok) in rows


def test_hardware_needs_sign_in(monkeypatch):
    monkeypatch.setattr(appmod.spinq, "enabled", lambda: True)
    c = client(); c.get("/")
    r = c.post("/api/hw", json={"circuit": [{"g": "H", "q": 0}]})
    assert r.status_code == 401


# ---------- LIMITS=off (the default in real use) and personal links ----------

def test_with_limits_off_nobody_is_refused_but_uses_are_counted(monkeypatch):
    monkeypatch.setenv("LIMITS", "off")
    c = client(); c.get("/")
    me = c.get("/api/me").json()
    assert me["limits"] is False and me["limit"] is None and me["left"] is None
    for _ in range(6):                                           # more than FREE_QUESTIONS=2
        assert c.post("/api/explain", json=Q).status_code == 200
    assert c.post("/api/explain", json=dict(Q, deep=True)).status_code == 200
    assert c.get("/api/me").json()["used"] >= 6                  # still counted
    monkeypatch.setattr(appmod.spinq, "enabled", lambda: True)
    monkeypatch.setattr(appmod.spinq, "submit", lambda circ, shots: {"status": "queued", "job_id": "x"})
    r = c.post("/api/hw", json={"circuit": [{"g": "H", "q": 0}]})
    assert r.status_code == 200                                  # a guest may send to the machine when limits are off


def test_personal_link_sets_a_cookie_that_names_the_user():
    adm = {"Authorization": "Bearer test-team-token-1234567890"}
    c = client()
    assert c.post("/api/admin/links", json={"name": "Μαρία"}).status_code == 401          # no team token
    r = c.post("/api/admin/links", json={"name": "Μαρία", "days": 30}, headers=adm)
    assert r.status_code == 200
    url = r.json()["url"]
    path = "/u/" + url.rsplit("/u/", 1)[1]
    u = client()
    assert u.get("/api/me").json()["kind"] == "guest"
    assert u.get(path, follow_redirects=False).status_code in (302, 307)
    me = u.get("/api/me").json()
    assert me["kind"] == "user" and me["name"] == "Μαρία" and me["provider"] == "link"
    assert client().get("/u/not-a-real-link", follow_redirects=False).status_code == 404
    lst = c.get("/api/admin/links", headers=adm).json()
    assert any(x["name"] == "Μαρία" for x in lst) and "token" not in lst[0]
    assert c.delete("/api/admin/links/" + [x for x in lst if x["name"] == "Μαρία"][0]["id"], headers=adm).json()["deleted"] == 1
    assert u.get("/api/me").json()["kind"] == "guest"                                      # a revoked link stops working
