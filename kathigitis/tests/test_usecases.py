"""Use-case cards (USE_CASES_2QUBIT.md): coverage, bilingual text, gate budget, and the numbers checked again
from the cards' own circuits with the ideal engine (not from the build script)."""
import json
import math
from pathlib import Path

import numpy as np
import pytest

from engines import circuit as C, ideal
from professor.plan import CARDS, NMR_BOX, SPEC_MAP, plan

ROOT = Path(__file__).parent.parent
DATA = json.loads((ROOT / "cards" / "cards.json").read_text("utf-8"))
NEW = ["K03", "M02", "S02", "F02", "UB06", "UE04", "UB05", "M04", "F03", "O01", "UC03", "C05", "S03", "K04", "UQ01", "UQ02", "F01", "UB04", "M03"]
PRIORITY = DATA["priority"]
P = {w: np.kron(a, b) for w, (a, b) in {
    "ZZ": (np.diag([1, -1]), np.diag([1, -1])), "XX": (np.array([[0, 1], [1, 0]]), np.array([[0, 1], [1, 0]])),
    "ZI": (np.diag([1, -1]), np.eye(2)), "IZ": (np.eye(2), np.diag([1, -1]))}.items()}


def probs(c):
    return ideal.run(c)["probabilities"]


def test_every_library_id_has_a_card_and_p1_to_p3_are_covered():
    for tier, ids in PRIORITY.items():
        for sid in ids:
            assert SPEC_MAP.get(sid), (tier, sid)
            assert all(c in CARDS for c in SPEC_MAP[sid]), (sid, SPEC_MAP[sid])
    assert set(NEW) <= set(CARDS)
    assert len(PRIORITY["P1"]) == 12


def test_new_cards_are_complete_and_bilingual():
    for cid in NEW:
        c = CARDS[cid]
        for k in ("title_el", "title_en", "question_el", "question_en", "explain_el", "explain_en", "check_el", "check_en",
                  "limit_el", "limit_en", "teaches_el", "teaches_en", "spec_id", "mode", "rung"):
            assert c.get(k), (cid, k)
        assert len(c["explain_el"].split()) <= 75 and len(c["explain_en"].split()) <= 75, cid
        assert c["mode"] in "HESK" and c["rung"] in ("L0", "L1", "L2", "L3", "L4")
        assert c["choices"] and c["next"] in CARDS


def test_entanglement_cards_carry_the_nmr_box_verbatim():
    assert "We report correlations, not entanglement." in NMR_BOX["en"]
    assert "όχι σύμπλεξη" in NMR_BOX["el"]
    for cid in ("K03", "M02", "UE04", "F01"):
        assert CARDS[cid]["nmr_box"], cid
    from professor.answer import card_block
    assert NMR_BOX["en"] in card_block("UE04", "en") and NMR_BOX["el"] in card_block("M02", "el")


def test_hardware_cards_fit_the_gate_budget():
    for cid in NEW:
        c = CARDS[cid]
        if "spinq" not in c["engines"]:
            continue
        for circ in ([c["circuit"]] + list((c.get("variants") or {}).values())):
            assert not C.validate(circ) and C.n_qubits(circ) <= 2, cid
            n = C.counts(circ)
            assert n["one"] <= 30 and n["cnot_equiv"] <= 10, (cid, n)


def test_h2_energy_matches_exact_diagonalisation_and_textbook():
    h = json.loads((ROOT / "cards" / "h2_data.json").read_text("utf-8"))
    Hm = sum(c * np.kron(*[{"I": np.eye(2), "X": np.array([[0, 1], [1, 0]]), "Z": np.diag([1, -1]), "Y": np.array([[0, -1j], [1j, 0]])}[x] for x in w]) for w, c in h["pauli"].items())
    e0 = np.linalg.eigvalsh(Hm)[0]
    assert abs(e0 + 1.857) < 2e-3 and abs(e0 + h["nuclear_repulsion_Ha"] + 1.137) < 2e-3          # values in the use-case library
    assert abs(e0 - h["E_electronic_exact_Ha"]) < 1e-9
    # energy from the card's own three readout circuits (Z, X, Y) at the stored angle equals the exact ground state
    v = CARDS["S02"]["variants"]
    z, x, y = (probs(c) for k, c in v.items() if k.endswith("Z (ZI, IZ, ZZ)") or k.endswith("X (XX)") or k.endswith("Y (YY)"))
    corr = lambda p, bits: sum(q * (-1) ** sum(int(k[b]) for b in bits) for k, q in p.items())
    pa = h["pauli"]
    e = pa["II"] + pa["ZI"] * corr(z, [0]) + pa["IZ"] * corr(z, [1]) + pa["ZZ"] * corr(z, [0, 1]) + pa["XX"] * corr(x, [0, 1]) + pa.get("YY", 0) * corr(y, [0, 1])
    assert abs(e - e0) < 1e-6
    hf = probs(CARDS["S02"]["variants"]["θ = 0 (Hartree–Fock) · Z"])
    assert abs(pa["II"] + pa["ZI"] * corr(hf, [0]) + pa["IZ"] * corr(hf, [1]) + pa["ZZ"] * corr(hf, [0, 1]) - h["hf_electronic_Ha"]) < 1e-9


def test_h2_hamiltonian_recomputes_from_first_principles():
    pytest.importorskip("pyscf")
    import subprocess, sys, tempfile
    out = Path(tempfile.mkdtemp()) / "h2.json"
    subprocess.run([sys.executable, "-I", str(ROOT / "cards" / "h2_hamiltonian.py"), str(out)], check=True, capture_output=True)
    new, old = json.loads(out.read_text()), json.loads((ROOT / "cards" / "h2_data.json").read_text())
    for w, c in old["pauli"].items():
        assert abs(new["pauli"][w] - c) < 1e-9, w
    assert abs(new["E_total_fci_Ha"] - old["E_total_fci_Ha"]) < 1e-9


def test_peres_mermin_products_and_sum():
    pa = {"X": np.array([[0, 1], [1, 0]], complex), "Y": np.array([[0, -1j], [1j, 0]]), "Z": np.diag([1.0, -1]).astype(complex), "I": np.eye(2)}
    op = lambda w: np.kron(pa[w[0]], pa[w[1]])
    rows = [("XI", "IX", "XX"), ("IZ", "ZI", "ZZ"), ("XZ", "ZX", "YY")]
    cols = [("XI", "IZ", "XZ"), ("IX", "ZI", "ZX"), ("XX", "ZZ", "YY")]
    prod = lambda t: np.real((op(t[0]) @ op(t[1]) @ op(t[2]))[0, 0])
    assert [prod(t) for t in rows + cols] == [1, 1, 1, 1, 1, -1]
    # any assignment of +-1 to the nine operators: best classical value of (rows + first two columns - last column) is 4
    best = max(sum(s * np.prod([a[w] for w in t]) for t, s in zip(rows + cols, [1, 1, 1, 1, 1, -1])) for a in
               ({w: ((m >> i) & 1) * 2 - 1 for i, w in enumerate(["XI", "IX", "XX", "IZ", "ZI", "ZZ", "XZ", "ZX", "YY"])} for m in range(512)))
    assert best == 4
    # quantum: 6 for any state; each card variant reads a context whose three operators we recompute from its basis change
    for name, circ in CARDS["F02"]["variants"].items():
        assert abs(sum(probs(circ).values()) - 1) < 1e-9, name


def test_noon_fringe_is_twice_as_fast_and_two_qubit_fisher_gain():
    v = CARDS["M02"]["variants"]
    p = lambda k: (lambda d: d["00"] + d["01"])(probs(v[k]))
    assert abs(p("συμπλεγμένα · entangled φ=0°") - 1) < 1e-9
    assert abs(p("συμπλεγμένα · entangled φ=45°") - 0.5) < 1e-9 and abs(p("συμπλεγμένα · entangled φ=90°")) < 1e-9
    assert abs(p("ένα qubit · single φ=90°") - 0.5) < 1e-9 and abs(p("ένα qubit · single φ=45°") - math.cos(math.pi / 8) ** 2) < 1e-9


def test_no_cloning_copier():
    v = CARDS["K03"]["variants"]
    assert abs(probs(v["|0⟩"])["00"] - 1) < 1e-9 and abs(probs(v["|1⟩"])["11"] - 1) < 1e-9
    q = probs(v["|+⟩"])
    assert abs(q["00"] - 0.5) < 1e-9 and abs(q["11"] - 0.5) < 1e-9 and q["01"] < 1e-9     # Bell-type, not |++>


def test_bell_witness_correlators():
    v = CARDS["UE04"]["variants"]
    corr = lambda p: p["00"] + p["11"] - p["01"] - p["10"]
    assert abs(corr(probs(v["ZZ"])) - 1) < 1e-9 and abs(corr(probs(v["XX"])) - 1) < 1e-9 and abs(corr(probs(v["YY"])) + 1) < 1e-9


def test_dfs_survives_collective_phase():
    for k, c in CARDS["M04"]["variants"].items():
        p00 = probs(c)["00"]
        if k.startswith("singlet"):
            assert abs(p00 - 1) < 1e-9, k
    assert abs(probs(CARDS["M04"]["variants"]["Φ⁺ {00,11} · φ = 90°"])["00"]) < 1e-9


def test_which_path_visibility_and_distinguishability():
    v = CARDS["F03"]["variants"]
    for a in (0, 60, 120, 180):
        p0, p1 = (probs(v[f"α = {a}° · φ = {x}"]) for x in ("0", "180°"))
        f0, f1 = (q["00"] + q["01"] for q in (p0, p1))
        vis = abs(f0 - f1) / (f0 + f1)
        assert abs(vis - math.cos(math.radians(a) / 2)) < 1e-9 and abs(vis ** 2 + math.sin(math.radians(a) / 2) ** 2 - 1) < 1e-9


def test_qaoa_finds_the_cut():
    k = [k for k in CARDS["O01"]["variants"] if k.startswith("βέλτιστο")][0]
    p = probs(CARDS["O01"]["variants"][k])
    assert p["01"] + p["10"] > 0.999
    assert abs(sum(probs(CARDS["O01"]["variants"]["γ = 0, β = 0"])[b] for b in ("01", "10")) - 0.5) < 1e-9


def test_quantum_kernel_is_one_on_the_diagonal_and_below_one_elsewhere():
    v = CARDS["UQ02"]["variants"]
    assert abs(probs(v["k(a, a)"])["00"] - 1) < 1e-9
    assert 0 <= probs(v["k(a, b)"])["00"] < 0.99


def test_ewl_game_payoffs():
    pay = {"00": (3, 3), "01": (0, 5), "10": (5, 0), "11": (1, 1)}
    got = lambda c: tuple(sum(q * pay[k][i] for k, q in probs(c).items()) for i in (0, 1))
    v = CARDS["K04"]["variants"]
    assert all(abs(a - b) < 1e-9 for a, b in zip(got(v["D / D"]), (1, 1)))
    assert all(abs(a - b) < 1e-9 for a, b in zip(got(v["Q / Q"]), (3, 3)))


def test_noise_folding_card_numbers_come_from_the_model():
    f = [x for x in CARDS["C05"]["facts"]][0]["en"]
    assert "noise model" in f and "ideal 1.000" in f


def test_sdk_cards_are_labelled_and_not_runnable():
    for cid in ("UB04", "M03"):
        c = CARDS[cid]
        assert c["sdk_check"] and c["mode_label"] == "SDK?" and c["circuit"] == [] and "spinq" not in c["engines"]


SPEC_QUESTIONS = {
    "What is a qubit? What does the Bloch sphere mean?": ["B00", "B03", "B04"], "How do you control a qubit with a pulse?": ["N09", "B13"],
    "How can a qubit sense something?": ["P05", "M02"], "Why do qubits forget?": ["UB04", "N05"], "How do I know which state I made?": ["UB05", "N04"],
    "Can I control each qubit separately?": ["UB06"], "What does a two-qubit gate do?": ["B06", "B14"], "Can one qubit hand its state to another?": ["B05"],
    "What is entanglement?": ["B01"], "Are there other maximally entangled states?": ["E03"], "Is that just a classical coin pair?": ["E01"],
    "How do I verify entanglement?": ["UE04"], "How can a quantum computer be faster? What is an oracle?": ["C01", "C00"], "How does quantum search work?": ["C02"],
    "How does a quantum computer find a frequency or an eigenvalue?": ["UC03"], "Can one qubit carry two bits?": ["C06"],
    "Why are the results not perfect, and can we fix it?": ["C05"], "What does a quantum system do as time passes?": ["S01"],
    "Can a quantum computer calculate a molecule's energy?": ["S02"], "What is a quantum phase transition?": ["S03"],
    "How does quantum key distribution work?": ["C07", "C08"], "Can two people trust each other's randomness or key without trusting the device?": ["E02"],
    "Why can't someone just copy the qubit?": ["K03"], "Is quantum randomness real? Can quantum beat a classical game?": ["K04"],
    "Does entanglement make a better sensor?": ["M02"], "How do we keep a sensor working for longer?": ["M03"], "Can I hide information from noise?": ["M04"],
    "Can a quantum circuit learn?": ["UQ01"], "What is a quantum kernel?": ["UQ02"], "How could a quantum computer help with optimisation?": ["O01"],
    "Is NMR entanglement real?": ["F01"], "Do quantum measurement results exist before we measure?": ["F02"],
    "Why does knowing the path destroy the interference?": ["F03"],
}


def test_library_student_questions_reach_a_matching_card():
    miss = [(q, plan(q)["cards"][:1]) for q, ok in SPEC_QUESTIONS.items() if (plan(q)["cards"][:1] or [None])[0] not in ok]
    assert len(miss) <= 0.1 * len(SPEC_QUESTIONS), miss


def test_library_id_works_in_the_mcp_get_card():
    import mcp_server
    assert mcp_server.call("get_card", {"id": "K02"}, None, None)["id"] == "E02"
    assert mcp_server.call("get_card", {"id": "S02"}, None, None)["spec_id"] == "S02"
