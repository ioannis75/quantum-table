"""Engines with one interface: run(circuit, shots) -> {probabilities, counts?, statevector?, engine, version}.
Pagonis simulator: left out by request (2026-11-30). SpinQ: through the lab's spinq-portal queue (engines/spinq.py)."""
from . import aer, ideal, nmr_twin, spinq

LABELS = {
    "aer": aer.LABEL,
    "ideal": ideal.LABEL,
    "nmr_twin": nmr_twin.LABEL,
    "spinq": spinq.LABEL,
}


def simulator():
    """Aer when installed, otherwise the numpy engine (same results for 2 qubits)."""
    return aer if aer.AVAILABLE else ideal


def run(engine_id, circ, shots=1024, **kw):
    if engine_id == "aer":
        return simulator().run(circ, shots)
    if engine_id == "ideal":
        return ideal.run(circ, shots)
    if engine_id == "nmr_twin":
        return nmr_twin.run(circ, **kw)
    if engine_id == "spinq":
        return spinq.run(circ, shots)
    raise ValueError(engine_id)
