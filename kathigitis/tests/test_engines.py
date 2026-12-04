import json
from pathlib import Path

import numpy as np
import pytest

from engines import ideal, nmr_twin, aer

CARDS = json.loads((Path(__file__).parent.parent / "cards" / "cards.json").read_text("utf-8"))["cards"]
TWO_Q = [(c["id"], k, circ) for c in CARDS if "nmr_twin" in c["engines"] and c["circuit"]
         for k, circ in (c.get("variants") or {"main": c["circuit"]}).items()]


@pytest.mark.parametrize("cid,var,circ", TWO_Q)
def test_twin_ideal_limit_matches_ideal(cid, var, circ):
    a = ideal.run(circ)["probabilities"]
    b = nmr_twin.run(circ, noisy=False)["probabilities"]
    assert nmr_twin.tvd(a, b) < 1e-9


@pytest.mark.skipif(not aer.AVAILABLE, reason="qiskit-aer not installed")
@pytest.mark.parametrize("cid,var,circ", TWO_Q)
def test_aer_matches_ideal(cid, var, circ):
    assert nmr_twin.tvd(ideal.run(circ)["probabilities"], aer.run(circ, 0)["probabilities"]) < 1e-9


@pytest.mark.parametrize("dev,deutsch,grover", [("mini", 0.86, 0.80), ("pro", 0.90, 0.86)])
def test_vendor_fidelities(dev, deutsch, grover):
    card = {c["id"]: c for c in CARDS}
    fd = np.mean([nmr_twin.run(c, device=dev, sigma=0)["fidelity"] for c in card["C01"]["variants"].values()])
    fg = np.mean([nmr_twin.run(c, device=dev, sigma=0)["fidelity"] for c in card["C02"]["variants"].values()])
    assert abs(fd - deutsch) <= 0.02 and abs(fg - grover) <= 0.02, (fd, fg)


def test_grover_finds_target_ideal():
    card = {c["id"]: c for c in CARDS}["C02"]
    for t, circ in card["variants"].items():
        assert ideal.run(circ)["probabilities"][t] > 0.999


def test_chsh_ideal_is_2sqrt2():
    card = {c["id"]: c for c in CARDS}["E02"]
    E = lambda p: p["00"] + p["11"] - p["01"] - p["10"]
    S = sum(s * E(ideal.run(c)["probabilities"]) for s, c in zip(card["chsh"], card["variants"].values()))
    assert abs(S - 2 * np.sqrt(2)) < 1e-9


def test_spinq_portal_format():
    from engines import spinq
    out = spinq.to_portal([{"g": "H", "q": 0}, {"g": "CNOT", "c": 0, "t": 1}, {"g": "RY", "q": 1, "theta": 0.5}, {"g": "SWAP"}])
    assert out["qubits"] == 2 and [g["name"] for g in out["gates"]] == ["h", "cx", "ry", "cx", "cx", "cx"]
    assert out["gates"][3]["qubits"] == [0, 1] and out["gates"][4]["qubits"] == [1, 0]
