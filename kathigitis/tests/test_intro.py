"""The EEF intro animation (copy of the public bits-to-qubits page) and the references."""
from pathlib import Path

ST = Path(__file__).parent.parent / "static"


def test_intro_page_is_offline_and_has_embed_mode():
    s = (ST / "bits-to-qubits" / "index.html").read_text("utf-8")
    assert 'id="introCanvas"' in s and "embed" in s
    assert "googleapis" not in s and "gstatic" not in s and "<script src=" not in s and "<link rel=\"stylesheet\" href=\"http" not in s


def test_home_embeds_the_intro_and_links_the_public_page():
    h = (ST / "index.html").read_text("utf-8")
    assert "/static/bits-to-qubits/index.html?embed=1" in h
    assert "https://ioannis75.github.io/bits-to-qubits/" in h and "https://github.com/ioannis75/bits-to-qubits" in h


def test_served_by_the_app():
    from fastapi.testclient import TestClient
    import app
    c = TestClient(app.app)
    assert c.get("/static/bits-to-qubits/index.html").status_code == 200
