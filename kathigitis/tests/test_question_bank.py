"""The public question bank: ranked, bilingual, every answer links to a real card, and Ask can find the card."""
import json
from pathlib import Path

from professor.plan import CARDS, plan

BANK = json.loads((Path(__file__).parent.parent / "cards" / "question_bank.json").read_text("utf-8"))["questions"]


def test_bank_is_complete_and_ranked():
    assert len(BANK) >= 40
    assert [r["rank"] for r in BANK] == list(range(1, len(BANK) + 1))
    vols = [r["volume"] for r in BANK if r["volume"] is not None]
    assert vols == sorted(vols, reverse=True)
    for r in BANK:
        for k in ("q_en", "q_el", "a_en", "a_el"):
            assert r[k].strip(), (r["id"], k)
        assert len(r["a_en"]) < 330 and len(r["a_el"]) < 380, r["id"]
        assert r["cards"] and all(c in CARDS for c in r["cards"]), r["id"]
        assert (r["volume"] is not None) == (r["evidence"] == "volume"), r["id"]


def test_ask_finds_a_linked_card_for_nearly_every_question():
    ok = sum(bool(set(plan(r["q_" + lg])["cards"]) & set(r["cards"])) for r in BANK for lg in ("el", "en"))
    assert ok / (2 * len(BANK)) >= 0.9


def test_public_cards_have_both_languages():
    for c in CARDS.values():
        if c.get("public"):
            for k in ("title_el", "title_en", "question_el", "question_en", "explain_el", "explain_en", "check_el", "check_en"):
                assert c[k], (c["id"], k)
