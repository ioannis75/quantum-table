"""Draw a circuit (the list-of-gates format of engines/circuit.py) as a small inline SVG.

No dependencies, no network: used at build time by build_cards.py and stored in cards.json.
Colours come from currentColor, so the picture follows the page's light/dark theme.
Qubit labels: Q0 = 1H, Q1 = 31P (the machine's order, as everywhere in the lab).
"""
import math
from xml.sax.saxutils import escape

W, ROW, PAD_L, PAD_R, PAD_T = 46, 42, 58, 34, 14
BOX = 30
LABELS = ["Q0 ¹H", "Q1 ³¹P", "Q2", "Q3"]


def _ang(t):
    d = round(math.degrees(t), 1) + 0.0
    return f"{d:g}°"


def _gate_text(g):
    n = g["g"].upper()
    if n in ("RX", "RY", "RZ"):
        return n[0] + n[1].lower(), _ang(g["theta"])
    return n, None


def _cn(g):
    c = g.get("c", 0)
    return (c if isinstance(c, list) else [c]), g.get("t", 1)


def draw(circ):
    if not circ:
        return None
    n = 2
    for g in circ:
        for k in ("q", "t"):
            if isinstance(g.get(k), int):
                n = max(n, g[k] + 1)
        for x in (g.get("c") if isinstance(g.get("c"), list) else [g.get("c")]):
            if isinstance(x, int):
                n = max(n, x + 1)
    width = PAD_L + W * len(circ) + PAD_R
    height = PAD_T + ROW * n
    y = lambda q: PAD_T + ROW * q + ROW // 2
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
         f'role="img" class="circ-svg" font-family="system-ui,sans-serif" font-size="13" fill="none" stroke="currentColor" stroke-width="1.5">']
    desc = " → ".join(f"{_gate_text(g)[0]}{'(' + _gate_text(g)[1] + ')' if _gate_text(g)[1] else ''}" for g in circ)
    o.append(f"<title>{escape(desc)}</title>")
    for q in range(n):
        o.append(f'<line x1="{PAD_L - 6}" y1="{y(q)}" x2="{width - PAD_R + 12}" y2="{y(q)}" stroke-opacity=".55"/>')
        o.append(f'<text x="4" y="{y(q) + 4}" fill="currentColor" stroke="none">{LABELS[q] if q < len(LABELS) else "Q" + str(q)}</text>')
        o.append(f'<text x="{width - PAD_R + 16}" y="{y(q) + 4}" fill="currentColor" stroke="none" opacity=".7">M</text>')
    for i, g in enumerate(circ):
        x = PAD_L + W * i + W // 2
        name = g["g"].upper()
        if name in ("CNOT", "CZ", "SWAP", "CCX"):
            if name in ("CZ", "SWAP") and "t" not in g:
                cs, t = [0], 1
            else:
                cs, t = _cn(g)
            ends = cs + [t]
            o.append(f'<line x1="{x}" y1="{y(min(ends))}" x2="{x}" y2="{y(max(ends))}"/>')
            if name == "SWAP":
                for q in (cs[0], t):
                    o.append(f'<path d="M{x - 6} {y(q) - 6}L{x + 6} {y(q) + 6}M{x + 6} {y(q) - 6}L{x - 6} {y(q) + 6}"/>')
                continue
            for c in cs:
                o.append(f'<circle cx="{x}" cy="{y(c)}" r="4.5" fill="currentColor"/>')
            if name == "CZ":
                o.append(f'<circle cx="{x}" cy="{y(t)}" r="4.5" fill="currentColor"/>')
            else:
                o.append(f'<circle cx="{x}" cy="{y(t)}" r="10" fill="var(--card,#fff)"/>'
                         f'<path d="M{x - 10} {y(t)}H{x + 10}M{x} {y(t) - 10}V{y(t) + 10}"/>')
        else:
            q = g.get("q", 0)
            lab, ang = _gate_text(g)
            bw = BOX + (10 if ang else 0)
            o.append(f'<rect x="{x - bw // 2}" y="{y(q) - 13}" width="{bw}" height="26" rx="4" fill="var(--card,#fff)"/>')
            if ang:
                o.append(f'<text x="{x}" y="{y(q) - 1}" text-anchor="middle" fill="currentColor" stroke="none" font-size="11">{lab}</text>'
                         f'<text x="{x}" y="{y(q) + 9}" text-anchor="middle" fill="currentColor" stroke="none" font-size="9">{ang}</text>')
            else:
                o.append(f'<text x="{x}" y="{y(q) + 5}" text-anchor="middle" fill="currentColor" stroke="none">{escape(lab)}</text>')
    o.append("</svg>")
    return "".join(o)
