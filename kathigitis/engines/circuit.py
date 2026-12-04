"""Circuit format shared by all engines (2 qubits; Aer also takes more).

A circuit is a list of gate dicts, applied in order, starting from |00>:
  {"g": "H", "q": 0}            one-qubit gates: I X Y Z H S T
  {"g": "RX", "q": 1, "theta": 1.5708}   RX RY RZ (radians)
  {"g": "CNOT", "c": 0, "t": 1} CZ and SWAP take no arguments (2-qubit case)
  {"g": "CCX", "c": [0, 1], "t": 2}      simulator only

Qubit order follows the report «Από τα bits στα qubits» and its web simulation:
q0 = 1H, q1 = 31P, basis index = 2*b0 + b1, so the key "01" means b0=0, b1=1.
"""
ONE = {"I", "X", "Y", "Z", "H", "S", "T", "RX", "RY", "RZ"}
TWO = {"CNOT", "CZ", "SWAP"}
ALL = ONE | TWO | {"CCX"}


def n_qubits(circ) -> int:
    n = 2
    for g in circ:
        for k in ("q", "t"):
            if isinstance(g.get(k), int):
                n = max(n, g[k] + 1)
        c = g.get("c")
        for x in (c if isinstance(c, list) else [c] if isinstance(c, int) else []):
            n = max(n, x + 1)
    return n


def validate(circ) -> list:
    errs = []
    if not isinstance(circ, list):
        return ["circuit must be a list of gates"]
    for i, g in enumerate(circ):
        name = str(g.get("g", "")).upper()
        if name not in ALL:
            errs.append(f"gate {i}: unknown gate {g.get('g')!r}")
        elif name in {"RX", "RY", "RZ"} and not isinstance(g.get("theta"), (int, float)):
            errs.append(f"gate {i}: {name} needs a numeric theta")
    return errs


def counts(circ) -> dict:
    """Gate counts used by the budget check."""
    out = {"one": 0, "two": 0, "cnot_equiv": 0}
    for g in circ:
        name = g["g"].upper()
        if name in ONE:
            out["one"] += 1
        else:
            out["two"] += 1
            out["cnot_equiv"] += 3 if name == "SWAP" else 6 if name == "CCX" else 1
    return out


def keys(n: int) -> list:
    return [format(i, f"0{n}b") for i in range(2 ** n)]
