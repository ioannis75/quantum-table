import json
from pathlib import Path

from professor.plan import plan
from professor.answer import ask

CASES = json.loads((Path(__file__).parent / "professor_cases.json").read_text("utf-8"))


def test_plan_gets_at_least_18_of_20():
    ok = []
    for c in CASES:
        p = plan(c["q"])
        good = (p["cards"][:1] and p["cards"][0] in c["cards"]
                and sorted(w["engine"] for w in p["where_to_run"]) == sorted(c["engines"]))
        ok.append(good or print("MISS", c["q"], p["cards"], [w["engine"] for w in p["where_to_run"]]))
    assert sum(bool(x) for x in ok) >= 18, sum(bool(x) for x in ok)


def test_language():
    assert plan("Τι είναι το qubit;")["language"] == "el"
    assert plan("What is a qubit?")["language"] == "en"


def test_three_qubits_never_hardware():
    for q in ["Θέλω Toffoli τριών qubit", "Run a 3-qubit GHZ on the SpinQ", "Can I do Shor's algorithm?"]:
        p = plan(q)
        assert p["cards"][0].startswith("L4") and all(w["engine"] != "spinq" for w in p["where_to_run"]), p


def test_no_card_gives_closest_three_without_model():
    out = ask("Ποια είναι η πρωτεύουσα της Γαλλίας;", use_model=False)
    assert out["plan"]["cards"] == [] and len(out["plan"]["closest"]) == 3
    assert out["answer"]["summary"].startswith("Δεν το καλύπτω")


def test_rule_based_when_model_off():
    out = ask("How do I entangle two qubits?", use_model=False)
    assert out["label"] == "answer without a model" and out["answer"]["steps"][0]["card"] == "B01"


def test_no_cloud_clients():
    src = "\n".join(p.read_text("utf-8") for p in Path(__file__).parent.parent.rglob("*.py") if "tests" not in p.parts)
    for bad in ["anthropic", "openai", "oumi"]:
        assert bad not in src.lower(), bad


def test_every_card_answers_its_own_question():
    """Each card's own student question (Greek and English) routes back to that card: at least 90%."""
    from professor.plan import CARDS
    hits, total, miss = 0, 0, []
    for cid, c in CARDS.items():
        for q in (c["question_el"], c["question_en"]):
            total += 1
            got = plan(q)["cards"][:1]
            hits += got == [cid]
            if got != [cid]:
                miss.append((cid, q, got))
    assert hits / total >= 0.9, miss
