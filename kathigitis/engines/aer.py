"""Qiskit Aer (ideal simulator) behind the common interface run(circuit, shots).
Qiskit orders bitstrings little-endian; we map our q0 to Qiskit's highest qubit so that
the keys read b0 b1 ... exactly as in the report (q0 = 1H first)."""
from . import circuit as C

LABEL = "Qiskit Aer (ideal simulator)"

try:
    import numpy as np
    import qiskit
    from qiskit import QuantumCircuit, transpile
    from qiskit_aer import AerSimulator
    AVAILABLE = True
except Exception:  # Aer is optional on the LAN PC
    AVAILABLE = False


def _qc(circ, n):
    m = lambda q: n - 1 - q
    qc = QuantumCircuit(n)
    for g in circ:
        name = g["g"].upper()
        if name in {"RX", "RY", "RZ"}:
            getattr(qc, name.lower())(g["theta"], m(g.get("q", 0)))
        elif name in C.ONE:
            if name != "I":
                getattr(qc, name.lower())(m(g.get("q", 0)))
        elif name == "CNOT":
            c = g.get("c", 0)
            qc.cx(m(c), m(g.get("t", 1 - c)))
        elif name == "CZ":
            qc.cz(m(g.get("c", 0)), m(g.get("t", 1)))
        elif name == "SWAP":
            qc.swap(m(0), m(1))
        elif name == "CCX":
            a, b = g["c"]
            qc.ccx(m(a), m(b), m(g["t"]))
    return qc


def run(circ, shots: int = 1024, seed: int = 12345) -> dict:
    if not AVAILABLE:
        raise RuntimeError("qiskit-aer is not installed")
    n = C.n_qubits(circ)
    qc = _qc(circ, n)
    qc.save_statevector()
    qc.measure_all()
    sim = AerSimulator(method="statevector")
    res = sim.run(transpile(qc, sim, optimization_level=0), shots=shots or 1, seed_simulator=seed).result()
    sv = np.asarray(res.data(0)["statevector"])
    probs = {k: float(abs(sv[int(k, 2)]) ** 2) for k in C.keys(n)}
    out = {"engine": LABEL, "engine_id": "aer", "version": f"qiskit {qiskit.__version__}", "probabilities": probs}
    if n <= 3:
        out["statevector"] = [[float(z.real), float(z.imag)] for z in sv]
    if shots:
        out["counts"] = {k.replace(" ", ""): int(v) for k, v in res.get_counts().items()}
    return out
