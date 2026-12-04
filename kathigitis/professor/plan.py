"""Deterministic front end: every student message becomes a plan object before any model sees it."""
import json
import math
import re
import unicodedata
from pathlib import Path

_DATA = json.loads((Path(__file__).parent.parent / "cards" / "cards.json").read_text("utf-8"))
CARDS = {c["id"]: c for c in _DATA["cards"]}
_PUB = Path(__file__).parent.parent / "cards" / "public_cards.json"     # plain-language cards for the public question bank
if _PUB.exists():
    CARDS.update({c["id"]: c for c in json.loads(_PUB.read_text("utf-8"))["cards"]})
UNITS = _DATA.get("units", [])
NMR_BOX = _DATA.get("nmr_box", {"el": "", "en": ""})   # verbatim text for every entanglement card
SPEC_MAP = _DATA.get("spec_map", {})   # use-case library ID -> the card(s) that answer it
RUNGS = ["L0", "L1", "L2", "L3", "L4"]
GATE_BUDGET_CNOT = 4          # placeholder until the unit's budget is measured (open item)
ADVANCED = ["hamiltonian", "χαμιλτον", "fidelity", "πιστότητ", "πίνακα πυκνότητας", "density matrix", "unitary", "μοναδιακ",
            "eigen", "ιδιοτιμ", "tomograph", "τομογραφ", "t2*", "decoher", "αποσυνοχ", "pseudo-pure", "ψευδοκαθαρ", "kickback",
            "oracle", "μαντείο", "rz(", "rx(", "ry(", "⟩", "|0>", "expectation", "αναμενόμενη τιμή", "bloch"]
LOST = ["δεν καταλαβαίνω", "χάθηκα", "μπερδε", "πιο απλά", "don't understand", "dont understand", "confused", "lost", "simpler"]
READY = ["κατάλαβα", "επόμενο", "πιο δύσκολο", "got it", "next", "harder", "advanced"]
STEPS = {  # composite requests -> ordered cards
    "vqe": ["B00", "B01", "N01"], "αλγόριθμ": ["P01", "C01", "C02"], "algorithm": ["P01", "C01", "C02"],
    "από την αρχή": ["B00", "B07", "B01"], "from the start": ["B00", "B07", "B01"], "from scratch": ["B00", "B07", "B01"],
}
ENGINE_NAMES = {"aer": "simulator", "nmr_twin": "NMR simulation with noise", "spinq": "hardware"}


def fold(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def language(msg: str) -> str:
    greek = sum(1 for ch in msg if "Ͱ" <= ch <= "Ͽ" or "ἀ" <= ch <= "῿")
    latin = sum(1 for ch in msg if ch.isascii() and ch.isalpha())
    return "el" if greek >= latin * 0.3 and greek > 0 else "en"


def level(msg: str) -> str:
    m = fold(msg)
    return "advanced" if any(fold(k) in m for k in ADVANCED) else "basic"


def _score(card, words, m):
    sc = 0.0
    for k in card["keywords"]:
        fk = fold(k)
        if " " in fk or len(fk) > 4:
            if fk in m:
                sc += 2 if len(fk) > 5 else 1.5
        elif fk in words:
            sc += 1.5
    for nm in card.get("names", []):
        w = 8 if nm.startswith("!") else 4     # "!" = the card's own subject (an algorithm, a named effect)
        fn = fold(nm.lstrip("!"))
        if (fn in words) if (fn.isalnum() and len(fn) <= 4) else (fn in m):
            sc += w
    if fold(card["id"]).lower() in words:
        sc += 3
    return sc


STOP = set("""πως πώς τι τη το τα της του των την στο στη στην στα στις στους και η ο οι ενα ένα μια μία με για που είναι ειναι αν
δεν μπορω μπορώ θα να απο από ποια ποιο ποιες ποιος οταν όταν γιατι γιατί μου σε σου αυτο αυτό ηδη ήδη
how what why can does do the and for with which when that this are is was into from have has not one two its it you your""".split())


def stems(text):
    """Crude, language-neutral stems: accent-free lowercase tokens cut to 5 letters (Greek endings vary a lot)."""
    return [w[:5] for w in re.findall(r"[^\W\d_]+|\d+", fold(text)) if len(w) > 2 and w not in STOP]


def _doc(c):
    return " ".join([c["title_el"], c["title_en"], c["question_el"], c["question_en"], " ".join(c["keywords"]),
                     " ".join(n.lstrip("!") for n in c.get("names", [])), c.get("explain_el", ""), c.get("explain_en", "")])


def _tfidf():
    docs = {cid: stems(_doc(c)) for cid, c in CARDS.items()}
    df = {}
    for toks in docs.values():
        for t in set(toks):
            df[t] = df.get(t, 0) + 1
    n = len(docs)
    idf = {t: math.log((n + 1) / (d + 0.5)) for t, d in df.items()}
    vecs = {}
    for cid, toks in docs.items():
        v = {}
        for t in toks:
            v[t] = v.get(t, 0) + idf[t]
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        vecs[cid] = {t: x / norm for t, x in v.items()}
    return idf, vecs


IDF, VECS = _tfidf()


def similarity(msg):
    q = {}
    for t in stems(msg):
        if t in IDF:
            q[t] = q.get(t, 0) + IDF[t]
    norm = math.sqrt(sum(x * x for x in q.values())) or 1
    return {cid: sum(w / norm * v.get(t, 0) for t, w in q.items()) for cid, v in VECS.items()}


def route(msg: str, k: int = 2):
    """Keyword/name hits (exact subjects) plus text similarity to the whole card (catches inflected Greek)."""
    m = fold(msg)
    words = set(re.findall(r"[\w\-+|⟩]+", m))
    sim = similarity(msg)
    scored = sorted(((_score(c, words, m) + 10 * sim[cid], cid) for cid, c in CARDS.items()), reverse=True)
    top = [cid for s, cid in scored if s >= 2.0][:k]
    return top, [cid for s, cid in scored[:3]]


def qubits_needed(msg: str) -> int:
    m = fold(msg)
    nums = [int(x) for x in re.findall(r"(\d+)\s*-?\s*(?:qubit|κιουμπιτ)", m)]
    words = {"τρια": 3, "τριων": 3, "three": 3, "τεσσερα": 4, "four": 4, "πεντε": 5, "five": 5}
    for w, n in words.items():
        if re.search(rf"\b{w}\b\s*qubit", m):
            nums.append(n)
    if any(w in m for w in ["toffoli", "ghz", "shor", "qft"]):
        nums.append(3)
    return max(nums, default=2)


def where_to_run(card, nq: int):
    out, blockers = [], []
    budget = card.get("cnot_equiv", 0)
    for e in card["engines"]:
        if e == "spinq":
            if nq > 2:
                blockers.append("more than 2 qubits on hardware")
                continue
            if budget > GATE_BUDGET_CNOT:
                blockers.append("over the gate budget")
                continue
            out.append({"engine": e, "reason": "hardware: 2 qubits, within the gate budget"})
        elif e == "nmr_twin":
            if nq <= 2:
                out.append({"engine": e, "reason": "expected result on a typical machine (noise model)"})
        else:
            out.append({"engine": e, "reason": "ideal simulator"})
    return out, blockers


def plan(msg: str) -> dict:
    lang, lvl = language(msg), level(msg)
    nq = qubits_needed(msg)
    cards, closest = route(msg)
    m = fold(msg)
    steps = next((v for k, v in STEPS.items() if fold(k) in m), [])
    if nq > 2:   # never a hardware card first: the best simulator-only card that fits, else L401
        sim_only = [c for c in cards if "spinq" not in CARDS[c]["engines"] and CARDS[c]["rung"] == "L4"]
        first = sim_only[0] if sim_only else "L401"
        cards = [first] + [c for c in cards if c != first][:1]
    if steps and not cards:
        cards = steps[:2]
    rung = CARDS[cards[0]]["rung"] if cards else None
    ladder = {}
    if rung:
        i = RUNGS.index(rung)
        if any(fold(x) in m for x in LOST) and i > 0:
            ladder["down"] = RUNGS[i - 1]
        if any(fold(x) in m for x in READY) and i < 4:
            ladder["up"] = RUNGS[i + 1]
    runs, blockers = ([], [])
    if cards:
        c0 = dict(CARDS[cards[0]])
        from engines import circuit as Cc
        c0["cnot_equiv"] = Cc.counts(c0["circuit"])["cnot_equiv"] if c0["circuit"] else 0
        runs, blockers = where_to_run(c0, max(nq, Cc.n_qubits(c0["circuit"]) if c0["circuit"] else 2))
    if nq > 2:
        blockers.append("more than 2 qubits on hardware")
    return {"language": lang, "level": lvl, "qubits": nq, "cards": cards, "closest": [] if cards else closest,
            "rung": rung, "ladder": ladder, "where_to_run": runs, "blockers": sorted(set(blockers)), "steps": steps}
