"""Exact 2-qubit statevector, numpy only. Used when Qiskit Aer is not installed,
and as the reference for the nmr_twin ideal limit. Same gate matrices as the report's web simulation."""
import numpy as np

from . import circuit as C

LABEL = "Ιδανική προσομοίωση (numpy)"
S2 = 1 / np.sqrt(2)
I2 = np.eye(2, dtype=complex)


def g1(name, theta=0.0):
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    return {
        "I": I2,
        "X": np.array([[0, 1], [1, 0]], complex),
        "Y": np.array([[0, -1j], [1j, 0]], complex),
        "Z": np.array([[1, 0], [0, -1]], complex),
        "H": np.array([[S2, S2], [S2, -S2]], complex),
        "S": np.array([[1, 0], [0, 1j]], complex),
        "T": np.array([[1, 0], [0, np.exp(1j * np.pi / 4)]], complex),
        "RX": np.array([[c, -1j * s], [-1j * s, c]], complex),
        "RY": np.array([[c, -s], [s, c]], complex),
        "RZ": np.array([[np.exp(-1j * theta / 2), 0], [0, np.exp(1j * theta / 2)]], complex),
    }[name]


def on(q, U):
    return np.kron(U, I2) if q == 0 else np.kron(I2, U)


def _perm(f):
    A = np.zeros((4, 4), complex)
    for b in range(4):
        A[f(b), b] = 1
    return A


def _bit(b, q):
    return (b >> 1) & 1 if q == 0 else b & 1


def g2(name, ctrl=0):
    if name == "CNOT":
        t = 1 - ctrl
        return _perm(lambda b: b ^ (2 if t == 0 else 1) if _bit(b, ctrl) else b)
    if name == "CZ":
        return np.diag([1, 1, 1, -1]).astype(complex)
    if name == "SWAP":
        return _perm(lambda b: ((b & 1) << 1) | ((b >> 1) & 1))
    raise ValueError(name)


def gate_u(g):
    name = g["g"].upper()
    if name in C.ONE:
        return on(g.get("q", 0), g1(name, g.get("theta", 0.0)))
    return g2(name, g.get("c", 0))


def statevector(circ):
    v = np.zeros(4, complex)
    v[0] = 1
    for g in circ:
        v = gate_u(g) @ v
    return v


def run(circ, shots: int = 0, seed: int = 12345) -> dict:
    if C.n_qubits(circ) > 2:
        raise ValueError("the numpy engine handles 2 qubits; use Aer")
    v = statevector(circ)
    p = np.abs(v) ** 2
    probs = {k: float(x) for k, x in zip(C.keys(2), p)}
    out = {"engine": LABEL, "engine_id": "ideal", "version": "1", "probabilities": probs,
           "statevector": [[float(z.real), float(z.imag)] for z in v]}
    if shots:
        rng = np.random.default_rng(seed)
        c = rng.multinomial(shots, p / p.sum())
        out["counts"] = {k: int(x) for k, x in zip(C.keys(2), c)}
    return out
