"""NMR simulation with noise: a numpy port of the 2-qubit model in the web simulation that accompanies
I. Theodonis, «Από τα bits στα qubits» (https://ioannis75.github.io/bits-to-qubits/, composer section).
Logic only; the UI is not copied.

q0 = 1H, q1 = 31P, basis index = 2*b0 + b1. Gates compile to RF pulses, virtual z rotations and free
J evolution; after each primitive of duration d: amplitude damping (T1) then dephasing (T2*) on each qubit.
Pulse angles are scaled by (1 + amplitude error). At the end, prep-and-readout depolarisation, then
Pauli tomography with Gaussian noise sigma on each non-identity expectation value.
Parameter values are those of the web simulation (sigma = 0.012, amplitude errors +1.5% / -1.2% on Mini,
+0.8% / -0.64% on Mini Pro). They are indicative, chosen to reproduce the vendor fidelities."""
import numpy as np

from . import circuit as C
from .ideal import g1, on, statevector

LABEL = "NMR simulation with noise (Θεοδώνης, «Από τα bits στα qubits»)"
J_HZ = 697.4
SIGMA = 0.012
DEVICES = {
    "mini": {"name": "Gemini Mini", "T1": 3.0, "T2s": 0.030, "t90": (40e-6, 60e-6), "err": (0.015, -0.012), "spam": 0.165},
    "pro": {"name": "Gemini Mini Pro", "T1": 5.0, "T2s": 0.050, "t90": (40e-6, 60e-6), "err": (0.008, -0.0064), "spam": 0.12},
}
PI = np.pi


def _pulse(q, th, ph, tag):
    return {"k": "pulse", "q": q, "th": th, "ph": ph, "g": tag}


def _z(q, th, tag):
    return {"k": "z", "q": q, "th": th, "g": tag}


def _cz(tag):
    return [{"k": "J", "t": 1 / (2 * J_HZ), "g": tag}, _z(0, -PI / 2, tag), _z(1, -PI / 2, tag)]


def _cnot(ctrl, tag):
    t = 1 - ctrl
    return [_pulse(t, PI / 2, 3 * PI / 2, tag), *_cz(tag), _pulse(t, PI / 2, PI / 2, tag)]


def compile_seq(circ):
    seq = []
    for g in circ:
        n, q = g["g"].upper(), g.get("q", 0)
        if n == "X": seq.append(_pulse(q, PI, 0, n))
        elif n == "Y": seq.append(_pulse(q, PI, PI / 2, n))
        elif n == "Z": seq.append(_z(q, PI, n))
        elif n == "S": seq.append(_z(q, PI / 2, n))
        elif n == "T": seq.append(_z(q, PI / 4, n))
        elif n == "H": seq += [_pulse(q, PI / 2, PI / 2, n), _pulse(q, PI, 0, n)]
        elif n == "RX": seq.append(_pulse(q, g["theta"], 0, n))
        elif n == "RY": seq.append(_pulse(q, g["theta"], PI / 2, n))
        elif n == "RZ": seq.append(_z(q, g["theta"], n))
        elif n == "CZ": seq += _cz(n)
        elif n == "CNOT": seq += _cnot(g.get("c", 0), n)
        elif n == "SWAP": seq += _cnot(0, n) + _cnot(1, n) + _cnot(0, n)
        elif n == "I": pass
        else: raise ValueError(f"{n} is not available on the 2-qubit NMR model")
    return seq


def _rphi(th, ph):
    c, s = np.cos(th / 2), np.sin(th / 2)
    return np.array([[c, -1j * s * np.exp(-1j * ph)], [-1j * s * np.exp(1j * ph), c]], complex)


def _uj(t):
    a = PI * J_HZ * t / 2
    return np.diag(np.exp(1j * np.array([-a, a, a, -a])))


def _bit(b, q):
    return (b >> 1) & 1 if q == 0 else b & 1


def _dephase(R, q, f):
    for a in range(4):
        for b in range(4):
            if _bit(a, q) != _bit(b, q):
                R[a, b] *= f


def _amp_damp(R, q, gam):
    K0 = on(q, np.array([[1, 0], [0, np.sqrt(1 - gam)]], complex))
    K1 = on(q, np.array([[0, np.sqrt(gam)], [0, 0]], complex))
    return K0 @ R @ K0.conj().T + K1 @ R @ K1.conj().T


def prim_duration(p, dev):
    if p["k"] == "pulse":
        return abs(p["th"]) / (PI / 2) * dev["t90"][p["q"]]
    return p["t"] if p["k"] == "J" else 0.0


def run_seq(seq, dev, noisy=True):
    R = np.zeros((4, 4), complex)
    R[0, 0] = 1
    for p in seq:
        if p["k"] == "pulse":
            err = dev["err"][p["q"]] if noisy else 0.0
            U = on(p["q"], _rphi(p["th"] * (1 + err), p["ph"]))
        elif p["k"] == "z":
            U = on(p["q"], g1("RZ", p["th"]))
        else:
            U = _uj(p["t"])
        R = U @ R @ U.conj().T
        d = prim_duration(p, dev) if noisy else 0.0
        if d > 0:
            for q in (0, 1):
                gam = 1 - np.exp(-d / dev["T1"])
                R = _amp_damp(R, q, gam)
                _dephase(R, q, np.exp(-d / dev["T2s"]) / np.sqrt(1 - gam))
    if noisy and dev["spam"]:
        R = (1 - dev["spam"]) * R + dev["spam"] * np.eye(4) / 4
    return R


_PAULI = [g1("I"), g1("X"), g1("Y"), g1("Z")]


def tomography(R, sigma, rng):
    out = np.zeros((4, 4), complex)
    for i in range(4):
        for j in range(4):
            P = np.kron(_PAULI[i], _PAULI[j])
            c = 1.0 if i + j == 0 else float(np.real(np.trace(R @ P))) + (sigma * rng.standard_normal() if sigma > 0 else 0.0)
            out += c * P / 4
    return out


def tvd(p, q) -> float:
    """The report's index D = 1/2 sum |p - q|."""
    return 0.5 * sum(abs(p.get(k, 0) - q.get(k, 0)) for k in set(p) | set(q))


def run(circ, shots: int = 0, device: str = "pro", noisy: bool = True, sigma: float = SIGMA, seed=None) -> dict:
    if C.n_qubits(circ) > 2:
        raise ValueError("the NMR machine has 2 qubits")
    dev = DEVICES[device]
    seq = compile_seq(circ)
    R = run_seq(seq, dev, noisy)
    if noisy and sigma > 0:
        R = tomography(R, sigma, np.random.default_rng(seed))
    p = np.clip(np.real(np.diag(R)), 0, None)
    p = p / (p.sum() or 1)
    v = statevector(circ)
    F = float(np.clip(np.real(v.conj() @ R @ v), 0, 1))
    return {"engine": LABEL, "engine_id": "nmr_twin", "version": f"bits-to-qubits port, {dev['name']}",
            "probabilities": {k: float(x) for k, x in zip(C.keys(2), p)},
            "density_matrix": {"re": np.real(R).round(4).tolist(), "im": np.imag(R).round(4).tolist()},
            "fidelity": F, "duration_s": sum(prim_duration(x, dev) for x in seq),
            "pulses": sum(1 for x in seq if x["k"] == "pulse"), "device": dev["name"]}
