"""Use-case cards from USE_CASES_2QUBIT.md (the lab's two-qubit use-case library), in the card format of build_cards.py.

Imported by build_cards.py. Every number on a card (expectation values, fidelities, energies, visibilities) is
computed here from the ideal simulator (engines/ideal.py) or, for C05, from the NMR noise model; nothing is typed by hand.
The H2 Hamiltonian comes from cards/h2_data.json, made from first principles by cards/h2_hamiltonian.py (pyscf, checked
against full CI) and re-checked here by exact diagonalisation.

ID rule: a use-case card keeps its library ID (K03, M02, S02, F02 ...). Where that ID is already taken by an older card
with another meaning (B04, B05, B06, C03, E04, Q01, Q02) the new card gets a U in front (UB04 ...). SPEC_MAP lists, for every
library ID, the card that answers it, so nothing is built twice.
"""
import json
import math
from pathlib import Path

import numpy as np

from engines import circuit as C, ideal

HERE = Path(__file__).resolve().parent
PI = math.pi
H = lambda q: {"g": "H", "q": q}
X = lambda q: {"g": "X", "q": q}
Z = lambda q: {"g": "Z", "q": q}
RX = lambda q, t: {"g": "RX", "q": q, "theta": t}
RY = lambda q, t: {"g": "RY", "q": q, "theta": t}
RZ = lambda q, t: {"g": "RZ", "q": q, "theta": t}
CN = {"g": "CNOT", "c": 0, "t": 1}
CZ = {"g": "CZ"}
HW = ["aer", "nmr_twin", "spinq"]
SIM = ["aer"]
KNOW = ["aer", "nmr_twin"]
SRC = "Βιβλιοθήκη χρήσεων δύο qubit του εργαστηρίου (USE_CASES_2QUBIT), αριθμοί από τον ιδανικό προσομοιωτή"

NMR_BOX_EN = ("NMR uses pseudo-pure states. A pseudo-entangled state is separable when the pure fraction is small "
              "(below 1/3 for two qubits), so a Bell-like signal here shows the same expectation values as an entangled "
              "state, but whether the state is truly entangled is a debated point. We report correlations, not entanglement.")
NMR_BOX_EL = ("Το NMR χρησιμοποιεί ψευδοκαθαρές καταστάσεις. Μια ψευδοσυμπλεγμένη κατάσταση είναι διαχωρίσιμη όταν το καθαρό "
              "κλάσμα είναι μικρό (κάτω από 1/3 για δύο qubit). Ένα σήμα τύπου Bell εδώ δίνει τις ίδιες αναμενόμενες τιμές με "
              "μια συμπλεγμένη κατάσταση, αλλά το αν η κατάσταση είναι πράγματι συμπλεγμένη είναι αμφιλεγόμενο. "
              "Αναφέρουμε συσχετίσεις, όχι σύμπλεξη.")
ENSEMBLE_EL = "Το NMR δίνει απευθείας πιθανότητες (μέσος όρος ~10²⁰ μορίων), όχι μεμονωμένα 0 και 1· δεν υπάρχουν shots."
ENSEMBLE_EN = "NMR gives probabilities averaged over about 10²⁰ molecules, not single 0s and 1s; there are no shots."

# ---------------------------------------------------------------- small numerics on the ideal engine
PAULI = {"I": np.eye(2), "X": np.array([[0, 1], [1, 0]], complex), "Y": np.array([[0, -1j], [1j, 0]]), "Z": np.diag([1.0, -1.0]).astype(complex)}


def pp(word):
    return np.kron(PAULI[word[0]], PAULI[word[1]])


def sv(circ):
    return ideal.statevector(circ)


def probs(circ):
    return ideal.run(circ)["probabilities"]


def ex(circ, word):
    v = sv(circ)
    return float(np.real(v.conj() @ pp(word) @ v))


def unitary(circ):
    M = np.eye(4, dtype=complex)
    for g in circ:
        M = ideal.gate_u(g) @ M
    return M


def corr(p, bits):
    """<Z...Z> on the chosen bits of a probability dict (bits 0 = first qubit)."""
    return sum(v * (-1) ** sum(int(k[b]) for b in bits) for k, v in p.items())


def rot(letter, q):
    """Gate(s) to append so that a Z readout of qubit q measures the Pauli `letter`. Checked, not assumed."""
    if letter == "I":
        return []
    g = {"Z": [], "X": [H(q)], "Y": [RX(q, PI / 2)]}[letter]
    V = unitary(g) if g else np.eye(4)
    Zq = pp("ZI" if q == 0 else "IZ")
    want = pp(letter + "I" if q == 0 else "I" + letter)
    assert np.allclose(V.conj().T @ Zq @ V, want), (letter, q)
    return g


def readout(circ, word):
    """circ followed by the basis changes that make a Z readout measure the two-letter Pauli word."""
    return list(circ) + rot(word[0], 0) + rot(word[1], 1)


def d(x, n=3):
    """Number with a Greek decimal comma."""
    return f"{x:.{n}f}".replace(".", ",")


def fact(el, en):
    return {"el": el, "en": en}


def pct(x):
    return f"{100 * x:.0f}%"


# ---------------------------------------------------------------- H2 (S02): Hamiltonian from cards/h2_data.json, re-verified here
def h2():
    data = json.loads((HERE / "h2_data.json").read_text("utf-8"))
    Hm = sum(c * pp(w) for w, c in data["pauli"].items())
    ev = np.linalg.eigvalsh(Hm)
    assert abs(ev[0] - data["E_electronic_exact_Ha"]) < 1e-9, "stored Hamiltonian does not give the stored exact energy"
    assert abs(ev[0] + data["nuclear_repulsion_Ha"] - data["E_total_fci_Ha"]) < 1e-9, "exact diagonalisation and full CI disagree"
    assert abs(data["E_total_fci_Ha"] + 1.137) < 2e-3 and abs(ev[0] + 1.857) < 2e-3, "not the textbook H2 energy at 0.735 A"
    return data, Hm


def energy_from_runs(data, theta):
    """Energy the way the machine would get it: three runs (Z, X and Y readout), then the weighted sum of the correlators."""
    ans = [RY(0, theta), CN]
    pz, px, py = (probs(readout(ans, w)) for w in ("ZZ", "XX", "YY"))
    e = {"ZI": corr(pz, [0]), "IZ": corr(pz, [1]), "ZZ": corr(pz, [0, 1]), "XX": corr(px, [0, 1]), "YY": corr(py, [0, 1])}
    return data["pauli"].get("II", 0) + sum(data["pauli"].get(w, 0.0) * v for w, v in e.items()), e


def h2_best_theta(data):
    ths = np.linspace(0, 2 * PI, 3601)
    es = [energy_from_runs(data, t)[0] for t in ths]
    i = int(np.argmin(es))
    lo, hi = ths[max(i - 1, 0)], ths[min(i + 1, len(ths) - 1)]
    for _ in range(60):                                        # golden-section refinement
        a, b = lo + (hi - lo) * 0.382, lo + (hi - lo) * 0.618
        if energy_from_runs(data, a)[0] < energy_from_runs(data, b)[0]:
            hi = b
        else:
            lo = a
    return round((lo + hi) / 2, 6)


# ---------------------------------------------------------------- the cards
def build():
    cards, choices = [], {}

    def add(**k):
        k.setdefault("source", SRC)
        k.setdefault("rung", "L3")
        k.setdefault("circuit", [])
        k.setdefault("engines", HW)
        k.setdefault("nmr_box", False)
        k.setdefault("misconception_el", None)
        k.setdefault("misconception_en", None)
        k["recipe_id"] = k["id"]
        k["quote_el"] = k["teaches_el"]          # our own words from the library, not a quote of the report
        k["names"] = k.get("names", [])
        cards.append(k)
        choices[k["id"]] = k.pop("choices")

    # ============================================================ P1
    ok = {"|0⟩": [CN], "|1⟩": [X(0), CN], "|+⟩": [H(0), CN]}
    tgt = {"|0⟩": np.array([1, 0, 0, 0]), "|1⟩": np.array([0, 0, 0, 1]), "|+⟩": np.full(4, 0.5)}
    ov = {k: float(abs(tgt[k].conj() @ sv(c)) ** 2) for k, c in ok.items()}
    add(id="K03", pillar="communication", mode="H", nmr_box=True, spec_id="K03", level_label="L3",
        title_el="Μη αντιγραφή: γιατί δεν αντιγράφεται ένα qubit", title_en="No cloning: why a qubit cannot be copied",
        question_el="Γιατί δεν μπορεί κάποιος απλώς να αντιγράψει το qubit;", question_en="Why can't someone just copy the qubit?",
        keywords=["no-cloning", "no cloning", "clone", "copy", "αντιγραφή", "αντιγράφω", "αντίγραφο", "κλωνοποίηση", "quantum money", "κβαντικό χρήμα", "κατάσκοπος", "spy", "eavesdropper", "ασφάλεια κλειδιού"],
        names=["!αντιγράψει το qubit", "!αντιγράψω ένα qubit", "!copy the qubit", "!copy a qubit", "!no cloning", "!no-cloning", "!αντιγραφή qubit", "!copy a qubit", "k03"],
        teaches_el="Ένας αντιγραφέας CNOT αντιγράφει σωστά το |0⟩ και το |1⟩, αλλά όχι μια υπέρθεση: αυτός είναι ο λόγος που ένας κατάσκοπος αφήνει ίχνη σε ένα κβαντικό κλειδί.",
        teaches_en="A CNOT copier copies |0⟩ and |1⟩ correctly but not a superposition; this is why a spy leaves traces on a quantum key.",
        explain_el="Η CNOT αντιγράφει σωστά ένα 0 ή ένα 1: το |0⟩ δίνει 00 και το |1⟩ δίνει 11. Για το |+⟩ όμως δίνει την κατάσταση τύπου Bell (|00⟩+|11⟩)/√2 και όχι δύο αντίγραφα |+⟩|+⟩: η επικάλυψη με τα δύο αντίγραφα είναι μόνο 50%. Κανένα κύκλωμα δεν αντιγράφει άγνωστη κατάσταση· γι' αυτό ο κατάσκοπος αφήνει ίχνη.",
        explain_en="A CNOT copies a 0 or a 1 correctly: |0⟩ gives 00 and |1⟩ gives 11. For |+⟩ it gives the Bell-type state (|00⟩+|11⟩)/√2, not two copies |+⟩|+⟩: the overlap with two copies is only 50%. No circuit copies an unknown state, which is why a spy leaves traces.",
        check_el="Ποιες εισόδους αντιγράφει σωστά ο αντιγραφέας και ποια όχι; Δοκίμασε και τις τρεις.", check_en="Which inputs does the copier get right and which not? Try all three.",
        misconception_el="Το να αντιγράψεις το αποτέλεσμα (0 ή 1) είναι εύκολο· το να αντιγράψεις την άγνωστη κατάσταση είναι αδύνατο.",
        misconception_en="Copying a result (0 or 1) is easy; copying the unknown state is impossible.",
        circuit=ok["|+⟩"], variants=ok, params_default={"inputs": list(ok)},
        facts=[fact(f"Επικάλυψη του αποτελέσματος με τα δύο ιδανικά αντίγραφα: |0⟩ {pct(ov['|0⟩'])}, |1⟩ {pct(ov['|1⟩'])}, |+⟩ {pct(ov['|+⟩'])}.",
                    f"Overlap of the output with the two ideal copies: |0⟩ {pct(ov['|0⟩'])}, |1⟩ {pct(ov['|1⟩'])}, |+⟩ {pct(ov['|+⟩'])}.")],
        limit_el="Δείχνει ότι αυτός ο αντιγραφέας αποτυγχάνει· το γενικό θεώρημα θέλει απόδειξη, όχι επίδειξη. Το αποτέλεσμα τύπου Bell στο NMR είναι συσχετίσεις συνόλου (πλαίσιο NMR).",
        limit_en="This shows that this copier fails; the general theorem needs a proof, not a demo. A Bell-type result on NMR is an ensemble of correlations (see the NMR box).",
        references=["Wootters, Zurek, Nature 299, 802 (1982)"], next="C07",
        choices=[("C07", "Φτιάξε κλειδί (BB84)", "Make a key (BB84)"), ("K04", "Είναι αληθινή η κβαντική τυχαιότητα;", "Is quantum randomness real?")])

    ent = lambda ph: [H(0), CN, RZ(0, ph), RZ(1, ph), CN, H(0)]
    one = lambda ph: [H(0), RZ(0, ph), H(0)]
    fisher = lambda f, ph, h=1e-5: (lambda p0, d0: d0 * d0 / (p0 * (1 - p0)))(probs(f(ph))["00"] + probs(f(ph))["01"], ((probs(f(ph + h))["00"] + probs(f(ph + h))["01"]) - (probs(f(ph - h))["00"] + probs(f(ph - h))["01"])) / (2 * h))
    Fe, F1 = fisher(ent, 0.3), fisher(one, 0.3)
    assert abs(Fe - 4) < 1e-4 and abs(F1 - 1) < 1e-4
    add(id="M02", pillar="sensing", mode="E", nmr_box=True, spec_id="M02", level_label="L3",
        title_el="Αισθητήρας NOON: βοηθά η σύμπλεξη;", title_en="NOON sensor: does entanglement help?",
        question_el="Κάνει η σύμπλεξη έναν καλύτερο αισθητήρα;", question_en="Does entanglement make a better sensor?",
        keywords=["sensor", "αισθητήρας", "sensing", "μέτρηση πεδίου", "magnetometer", "μαγνητόμετρο", "noon", "heisenberg limit", "όριο heisenberg", "standard quantum limit", "shot noise", "metrology", "μετρολογία", "ακρίβεια", "precision"],
        names=["!καλύτερο αισθητήρα", "!better sensor", "!noon", "!heisenberg limit", "!όριο heisenberg", "!quantum sensing", "!κβαντικός αισθητήρας"],
        teaches_el="Το κατώφλι του κλασικού αισθητήρα (τυπικό κβαντικό όριο) και το όριο Heisenberg: για N = 2 η διαφορά είναι ένας παράγοντας √2.",
        teaches_en="The standard quantum limit against the Heisenberg limit: for N = 2 the gain is a factor of √2.",
        explain_el="Βάζουμε φάση φ σε καθένα από τα δύο qubit. Χωρίς σύμπλεξη η κροσσοειδής καμπύλη ενός qubit πάει σαν cos(φ). Στην κατάσταση (|00⟩+|11⟩)/√2 οι δύο φάσεις προστίθενται και η καμπύλη πάει σαν cos(2φ): διπλάσια ταχύτητα. Η φάση προσδιορίζεται περίπου √2 ≈ 1,4 φορές καλύτερα απ' ό,τι με δύο ανεξάρτητα qubit.",
        explain_en="We put a phase φ on each of the two qubits. Without entanglement one qubit's fringe goes as cos(φ). In (|00⟩+|11⟩)/√2 the two phases add up and the fringe goes as cos(2φ): twice as fast. The phase is found about √2 ≈ 1.4 times more precisely than with two independent qubits.",
        check_el="Σε ποια γωνία φ ολοκληρώνει μία πλήρη ταλάντωση η συμπλεγμένη καμπύλη, και σε ποια η καμπύλη του ενός qubit;", check_en="At which φ does the entangled fringe complete one full oscillation, and at which the single-qubit fringe?",
        misconception_el="Δύο qubit δεν δίνουν κβαντικό πλεονέκτημα σε ταχύτητα· εδώ κερδίζουμε ακρίβεια μέτρησης, και στην πράξη λιγότερη, λόγω απώλειας συνοχής.",
        misconception_en="Two qubits do not give a quantum speed-up; here we gain measurement precision, and less in practice because of decoherence.",
        circuit=ent(PI / 4),
        variants={"συμπλεγμένα · entangled φ=0°": ent(0), "συμπλεγμένα · entangled φ=45°": ent(PI / 4), "συμπλεγμένα · entangled φ=90°": ent(PI / 2),
                  "ένα qubit · single φ=45°": one(PI / 4), "ένα qubit · single φ=90°": one(PI / 2)},
        params_default={"phi_deg": 45},
        facts=[fact(f"Πληροφορία Fisher ανά εκτέλεση: συμπλεγμένα {d(Fe, 2)}, ένα qubit {d(F1, 2)} (δύο ανεξάρτητα: {d(2 * F1, 2)}). Λόγος σφάλματος φάσης √(4/2) = {d(math.sqrt(Fe / (2 * F1)), 3)}.",
                    f"Fisher information per run: entangled {Fe:.2f}, single qubit {F1:.2f} (two independent: {2 * F1:.2f}). Phase-error ratio √(4/2) = {math.sqrt(Fe / (2 * F1)):.3f}.")],
        limit_el="Οι συμπλεγμένες καταστάσεις χάνουν τη συνοχή πιο γρήγορα, άρα το κέρδος στην πράξη είναι μικρότερο από ~1,4. Στο NMR δεν υπάρχουν shots: το σφάλμα προέρχεται από το όργανο (επαναλήψεις), όχι από δειγματοληψία. Χρησιμοποίησε το πλαίσιο NMR για τη σύμπλεξη.",
        limit_en="Entangled states lose coherence faster, so the real gain is below about 1.4. NMR has no shots: the error comes from the instrument (repeat runs), not from sampling. Use the NMR box for the word entanglement.",
        references=["arXiv:0811.4350", "arXiv:0907.1372", "arXiv:2208.11524"], next="M04",
        choices=[("M04", "Πώς κρύβω πληροφορία από τον θόρυβο;", "How do I hide information from noise?"), ("P05", "Πίσω στο συμβολόμετρο φάσης", "Back to the phase interferometer")])

    data, Hm = h2()
    th = h2_best_theta(data)
    e_star, ee = energy_from_runs(data, th)
    e_hf, _ = energy_from_runs(data, 0.0)
    exact = data["E_electronic_exact_Ha"]
    assert abs(e_star - exact) < 1e-7, ("ansatz does not reach the exact ground state", e_star, exact)
    nuc = data["nuclear_repulsion_Ha"]
    ans = [RY(0, th), CN]
    add(id="S02", pillar="simulation", mode="E", spec_id="S02", level_label="L3",
        title_el="Ενέργεια του μορίου H₂ (VQE)", title_en="Energy of the H₂ molecule (VQE)",
        question_el="Μπορεί ένας κβαντικός υπολογιστής να υπολογίσει την ενέργεια ενός μορίου;", question_en="Can a quantum computer calculate a molecule's energy?",
        keywords=["h2", "μόριο υδρογόνου", "hydrogen molecule", "molecule", "μόριο", "vqe", "variational", "βαθμωτό", "ground state", "θεμελιώδης", "energy", "ενέργεια", "χημεία", "chemistry", "hamiltonian", "ansatz"],
        names=["!vqe", "!h2", "!μόριο h2", "!molecule energy", "!ενέργεια μορίου"],
        teaches_el="Η μεταβολική αρχή: ρυθμίζεις μία γωνία και μετράς την ενέργεια όρο προς όρο· η ελάχιστη τιμή είναι η ενέργεια της θεμελιώδους κατάστασης.",
        teaches_en="The variational principle: tune one angle and measure the energy term by term; the minimum is the ground-state energy.",
        explain_el=f"Το H₂ στα 0,735 Å γράφεται με δύο qubit ως άθροισμα όρων: II, ZI, IZ, ZZ, XX (ο όρος YY είναι ακριβώς 0). Φτιάχνουμε την κατάσταση Ry(θ) και CNOT, μετράμε τους όρους σε βάση Z και X και προσθέτουμε. Το ελάχιστο ({d(exact, 4)} Ha ηλεκτρονική, {d(exact + nuc, 4)} Ha ολική) συμφωνεί με την ακριβή διαγωνιοποίηση.",
        explain_en=f"H₂ at 0.735 Å is written with two qubits as a sum of terms: II, ZI, IZ, ZZ, XX (the YY term is exactly 0). We make the state Ry(θ) then CNOT, measure the terms in the Z and X bases and add them up. The minimum ({exact:.4f} Ha electronic, {exact + nuc:.4f} Ha total) agrees with exact diagonalisation.",
        check_el="Γιατί η ενέργεια στο θ = 0 (Hartree–Fock) είναι υψηλότερη από το ελάχιστο;", check_en="Why is the energy at θ = 0 (Hartree–Fock) above the minimum?",
        misconception_el="Δεν «βρίσκει» ο κβαντικός υπολογιστής την απάντηση μόνος του: το κλασικό πρόγραμμα αλλάζει το θ και ο κβαντικός υπολογιστής μετρά τις τιμές.",
        misconception_en="The quantum computer does not find the answer alone: a classical loop changes θ and the quantum device measures the values.",
        circuit=ans,
        variants={f"θ = {d(th, 3)} rad · Z (ZI, IZ, ZZ)": readout(ans, "ZZ"), f"θ = {d(th, 3)} rad · X (XX)": readout(ans, "XX"),
                  f"θ = {d(th, 3)} rad · Y (YY)": readout(ans, "YY"), "θ = 0 (Hartree–Fock) · Z": readout([RY(0, 0.0), CN], "ZZ")},
        params_default={"R_angstrom": data["R_angstrom"], "theta": th, "pauli": data["pauli"]},
        facts=[fact(f"Συντελεστές (Ha): " + ", ".join(f"{w} {d(c, 4)}" for w, c in sorted(data["pauli"].items())) + ". Υπολογίστηκαν από πρώτες αρχές (pyscf, STO-3G) και ελέγχθηκαν με πλήρη CI.",
                    "Coefficients (Ha): " + ", ".join(f"{w} {c:.4f}" for w, c in sorted(data["pauli"].items())) + ". Computed from first principles (pyscf, STO-3G) and checked against full CI."),
               fact(f"Από τα τρία πειράματα (Z, X, Y) στο θ = {d(th, 3)}: ⟨ZI⟩ {d(ee['ZI'])}, ⟨IZ⟩ {d(ee['IZ'])}, ⟨ZZ⟩ {d(ee['ZZ'])}, ⟨XX⟩ {d(ee['XX'])}, ⟨YY⟩ {d(ee['YY'])} → E = {d(e_star, 5)} Ha· ακριβής {d(exact, 5)} Ha.",
                    f"From the three runs (Z, X, Y) at θ = {th:.3f}: ⟨ZI⟩ {ee['ZI']:.3f}, ⟨IZ⟩ {ee['IZ']:.3f}, ⟨ZZ⟩ {ee['ZZ']:.3f}, ⟨XX⟩ {ee['XX']:.3f}, ⟨YY⟩ {ee['YY']:.3f} → E = {e_star:.5f} Ha; exact {exact:.5f} Ha."),
               fact(f"Hartree–Fock (θ = 0): {d(e_hf, 5)} Ha ηλεκτρονική· ολική ενέργεια στο ελάχιστο {d(e_star + nuc, 5)} Ha (πυρηνική άπωση {d(nuc, 5)} Ha).",
                    f"Hartree–Fock (θ = 0): {e_hf:.5f} Ha electronic; total energy at the minimum {e_star + nuc:.5f} Ha (nuclear repulsion {nuc:.5f} Ha).")],
        limit_el="Το μικρότερο δυνατό μόριο: οι κλασικές μέθοδοι το λύνουν ακριβώς. Η οθόνη του Mini δείχνει μόνο τη διαγώνιο του ρ, γι' αυτό οι όροι XX και YY θέλουν πρόσθετες εκτελέσεις με αλλαγή βάσης. Σε μηχάνημα η ενέργεια θα βγει λίγο ψηλότερη λόγω θορύβου.",
        limit_en="The smallest possible molecule: classical methods solve it exactly. The Mini screen shows only the diagonal of ρ, so XX and YY need extra runs with a basis change. On the machine the energy will come out a little higher because of noise.",
        references=["Du et al., Phys. Rev. Lett. 104, 030502 (2010)", "arXiv:2407.01000"], next="S03",
        choices=[("S03", "Τι είναι μια κβαντική μετάβαση φάσης;", "What is a quantum phase transition?"), ("S01", "Πίσω στην εξέλιξη δύο σπιν", "Back to two-spin dynamics")])

    # --- Peres-Mermin square (F02)
    rows = [("XI", "IX", "XX"), ("IZ", "ZI", "ZZ"), ("XZ", "ZX", "YY")]
    cols = [("XI", "IZ", "XZ"), ("IX", "ZI", "ZX"), ("XX", "ZZ", "YY")]
    ctx = rows + cols
    sign = []
    for t in ctx:
        pr = pp(t[0]) @ pp(t[1]) @ pp(t[2])
        s = np.real(pr[0, 0])
        assert np.allclose(pr, s * np.eye(4)) and abs(abs(s) - 1) < 1e-12
        sign.append(int(round(s)))
    assert sign == [1, 1, 1, 1, 1, -1], sign                  # the product of each context: rows +1, columns +1, +1, -1
    V = {0: [H(0), H(1)], 1: [], 2: [CZ, H(0), H(1)], 3: [H(0)], 4: [H(1)], 5: [CN, H(0)]}   # context -> basis change before the Z readout
    names = ["γραμμή 1 · row 1", "γραμμή 2 · row 2", "γραμμή 3 · row 3", "στήλη 1 · column 1", "στήλη 2 · column 2", "στήλη 3 · column 3"]
    for i, t in enumerate(ctx):                                 # each readout must measure exactly the three operators of its context
        M = unitary(V[i])
        meas = [M.conj().T @ pp("ZI") @ M, M.conj().T @ pp("IZ") @ M, M.conj().T @ pp("ZZ") @ M]
        okc = 0
        for w in t:
            okc += any(np.allclose(m, pp(w)) or np.allclose(m, -pp(w)) for m in meas)
        assert okc == 3, ("context readout does not measure its operators", names[i])
    pm = {n: V[i] for i, n in enumerate(names)}
    psi0 = [RY(0, 1.0), RY(1, 0.6)]                             # an arbitrary state: the sum is the same for every state
    add(id="F02", pillar="foundations", mode="S", engines=KNOW, spec_id="F02", level_label="L3",
        title_el="Το τετράγωνο Peres–Mermin", title_en="The Peres–Mermin square",
        question_el="Υπάρχουν τα αποτελέσματα μιας μέτρησης πριν μετρήσουμε;", question_en="Do quantum measurement results exist before we measure?",
        keywords=["peres", "mermin", "contextuality", "συμφραζόμενα", "contextual", "noncontextual", "hidden variable", "κρυφές μεταβλητές", "πριν μετρήσουμε", "before we measure", "pre-existing", "προϋπάρχουν", "kochen", "specker", "realism", "ρεαλισμός"],
        names=["!πριν μετρήσουμε", "!before we measure", "!peres", "!mermin", "!contextuality", "!συμφραζόμενα"],
        teaches_el="Ο κβαντικός κόσμος δεν δέχεται προϋπάρχουσες τιμές ανεξάρτητες από το ποιες άλλες μετρήσεις γίνονται: διαφορετικό είδος μη κλασικότητας από τη μη τοπικότητα Bell.",
        teaches_en="Quantum theory allows no pre-existing values independent of which other measurements are made: a different kind of non-classicality from Bell nonlocality.",
        explain_el="Έχουμε εννέα τελεστές δύο qubit σε πίνακα 3×3. Τα γινόμενα των γραμμών είναι +1, +1, +1 και των στηλών +1, +1, −1. Αν κάθε τελεστής είχε μία σταθερή τιμή ±1, αυτό είναι αδύνατο: το άθροισμα (με το τελευταίο πρόσημο αλλαγμένο) είναι το πολύ 4 κλασικά, ενώ η κβαντική θεωρία δίνει 6, για οποιαδήποτε κατάσταση.",
        explain_en="Nine two-qubit operators sit in a 3×3 table. The row products are +1, +1, +1 and the column products +1, +1, −1. If every operator had one fixed value ±1 this would be impossible: the sum (last sign flipped) is at most 4 for any such assignment, while quantum theory gives 6, for any state.",
        check_el="Γιατί ο κανόνας «κάθε τελεστής έχει σταθερή τιμή» δεν μπορεί να ικανοποιεί και τις έξι συνθήκες των γινομένων;", check_en="Why can't 'every operator has one fixed value' satisfy all six product conditions?",
        misconception_el="Δεν είναι έλεγχος Bell: όλα τα qubit είναι στο ίδιο μόριο, άρα δείχνει συμφραζόμενα και όχι μη τοπικότητα.",
        misconception_en="This is not a Bell test: both qubits sit in one molecule, so it shows contextuality, not nonlocality.",
        circuit=psi0 + V[0], variants={n: psi0 + V[i] for i, n in enumerate(names)}, params_default={"state": "Ry(1.0) ⊗ Ry(0.6)"},
        facts=[fact("Γινόμενα των τριών τιμών: γραμμές +1, +1, +1 · στήλες +1, +1, −1 (υπολογίστηκαν από τους πίνακες Pauli). Κβαντικό άθροισμα 6, κλασικό όριο 4.",
                    "Products of the three values: rows +1, +1, +1 · columns +1, +1, −1 (computed from the Pauli matrices). Quantum sum 6, classical bound 4."),
               fact("Κάθε γραμμή και στήλη διαβάζεται με μία αλλαγή βάσης πριν τη μέτρηση Z· το κύκλωμα ελέγχθηκε ότι μετρά ακριβώς τους τρεις τελεστές του.",
                    "Each row and column is read with one basis change before the Z readout; the circuit was checked to measure exactly its three operators.")],
        limit_el="Με μία αλλαγή βάσης ανά context το γινόμενο των τριών τιμών καθορίζεται από την άλγεβρα, άρα και το μηχάνημα θα έδινε πάντα το κβαντικό μέγιστο (μείον θόρυβο) και δεν ελέγχει τίποτα. Αληθινός έλεγχος θέλει διαδοχικές συμβατές μετρήσεις στο ίδιο σύστημα (μέτρηση στη μέση του κυκλώματος), που το μηχάνημα δεν κάνει. Διδάξτε το στον προσομοιωτή· για πείραμα στο μηχάνημα δες το CHSH (E02).",
        limit_en="With one basis change per context the product of the three values is fixed by the algebra, so the machine would always score the quantum maximum (minus noise) and tests nothing. A real test needs sequential compatible measurements on the same system (mid-circuit measurement), which the machine cannot do. Teach it on the simulator; for a hardware experiment use CHSH (E02).",
        references=["arXiv:1304.1292", "arXiv:2009.10751"], next="E02",
        choices=[("E02", "Δοκίμασε το τεστ CHSH", "Try the CHSH test"), ("F03", "Γιατί χάνεται η συμβολή όταν ξέρουμε τη διαδρομή;", "Why does interference vanish when we know the path?")])

    # ============================================================ P2
    prod = {"Ry(60°) ⊗ Ry(120°)": [RY(0, PI / 3), RY(1, 2 * PI / 3)], "Rx(90°) · Q1 αδρανές": [RX(0, PI / 2)], "Ry(60°) + CNOT (συσχέτιση)": [RY(0, PI / 3), CN]}
    dev = {}
    for k, c in prod.items():
        p = probs(c)
        p0 = {a: p[a + "0"] + p[a + "1"] for a in "01"}
        p1 = {b: p["0" + b] + p["1" + b] for b in "01"}
        dev[k] = max(abs(p[a + b] - p0[a] * p1[b]) for a in "01" for b in "01")
    assert dev["Ry(60°) ⊗ Ry(120°)"] < 1e-12 and dev["Rx(90°) · Q1 αδρανές"] < 1e-12 and dev["Ry(60°) + CNOT (συσχέτιση)"] > 0.05
    add(id="UB06", pillar="foundations", mode="H", rung="L1", spec_id="B06", level_label="L1",
        title_el="Ανεξάρτητος έλεγχος κάθε qubit", title_en="Independent control of each qubit",
        question_el="Μπορώ να ελέγξω κάθε qubit χωριστά;", question_en="Can I control each qubit separately?",
        keywords=["independent", "ανεξάρτητα", "χωριστά", "separately", "product state", "γινόμενο", "ξεχωριστά qubit", "each qubit", "κάθε qubit", "no correlation", "χωρίς συσχέτιση", "ελεγχος", "control group", "individual"],
        names=["!independent qubits", "!ανεξάρτητα qubit", "!product state", "!separate control", "!χωριστός έλεγχος"],
        teaches_el="Χωρίς αλληλεπίδραση δεν υπάρχει συσχέτιση: αυτός είναι ο μάρτυρας ελέγχου για κάθε πείραμα σύμπλεξης.",
        teaches_en="No correlation without an interaction: this is the control for every entanglement card.",
        explain_el="Βάζουμε διαφορετική στροφή σε κάθε qubit και μετράμε και τα δύο. Η κατανομή που βγαίνει είναι γινόμενο: P(ab) = P₀(a)·P₁(b), δηλαδή το ένα qubit δεν «ξέρει» τίποτα για το άλλο. Μόλις προσθέσεις CNOT, το γινόμενο σπάει και εμφανίζονται συσχετίσεις. Αυτός είναι ο μάρτυρας ελέγχου για κάθε πείραμα σύμπλεξης.",
        explain_en="We put a different rotation on each qubit and measure both. The distribution is a product: P(ab) = P₀(a)·P₁(b), so one qubit 'knows' nothing about the other. Add a CNOT and the product breaks and correlations appear. This is the control for every entanglement experiment.",
        check_el="Πόσο μακριά από το γινόμενο P₀·P₁ είναι το αποτέλεσμα με CNOT;", check_en="How far from the product P₀·P₁ is the result with the CNOT?",
        circuit=prod["Ry(60°) ⊗ Ry(120°)"], variants=prod, params_default={"angles_deg": [60, 120]},
        facts=[fact("Μέγιστη απόκλιση από το γινόμενο P₀(a)·P₁(b): " + ", ".join(f"{k}: {d(v, 3)}" for k, v in dev.items()) + ".",
                    "Largest deviation from the product P₀(a)·P₁(b): " + ", ".join(f"{k}: {v:.3f}" for k, v in dev.items()) + ".")],
        limit_el=ENSEMBLE_EL + " Στο μηχάνημα η απόκλιση από το γινόμενο δεν είναι ακριβώς 0 λόγω θορύβου.",
        limit_en=ENSEMBLE_EN + " On the machine the deviation from the product is not exactly 0 because of noise.",
        references=[], next="B01",
        choices=[("B01", "Φτιάξε σύμπλεξη", "Make entanglement"), ("UE04", "Πώς ελέγχω ότι υπάρχει σύμπλεξη;", "How do I verify entanglement?")])

    bell = [H(0), CN]
    zz, xx, yy = ex(bell, "ZZ"), ex(bell, "XX"), ex(bell, "YY")
    Fid = (1 + zz + xx - yy) / 4
    mix = 0.5 * (np.diag([1, 0, 0, 0]) + np.diag([0, 0, 0, 1]))
    Fmix = float(np.real(sv(bell).conj() @ mix @ sv(bell)))
    assert abs(zz - 1) < 1e-12 and abs(xx - 1) < 1e-12 and abs(yy + 1) < 1e-12 and abs(Fid - 1) < 1e-12 and abs(Fmix - 0.5) < 1e-12
    add(id="UE04", pillar="foundations", mode="E", rung="L2", nmr_box=True, spec_id="E04", level_label="L2",
        title_el="Έλεγχος σύμπλεξης: πιστότητα και μάρτυρας", title_en="Checking entanglement: fidelity and witness",
        question_el="Πώς επαληθεύω τη σύμπλεξη;", question_en="How do I verify entanglement?",
        keywords=["verify entanglement", "επαλήθευση σύμπλεξης", "witness", "μάρτυρας", "fidelity", "πιστότητα", "concurrence", "tomography bell", "entanglement check", "έλεγχος σύμπλεξης", "threshold", "κατώφλι", "f > 1/2", "πόσο συμπλεγμένο"],
        names=["!entanglement witness", "!μάρτυρας σύμπλεξης", "!verify entanglement", "!επαλήθευση σύμπλεξης", "!check entanglement"],
        teaches_el="Μάρτυρες και κατώφλια: για στόχο καθαρής κατάστασης, πιστότητα F > 1/2 μαρτυρά σύμπλεξη.",
        teaches_en="Witnesses and thresholds: for a pure target, fidelity F > 1/2 witnesses entanglement.",
        explain_el="Για την κατάσταση Φ⁺ η πιστότητα προκύπτει από τρεις συσχετίσεις: F = (1 + ⟨ZZ⟩ + ⟨XX⟩ − ⟨YY⟩)/4. Στην ιδανική περίπτωση είναι 1. Ένα κλασικό μείγμα «00 ή 11» δίνει ⟨ZZ⟩ = 1 αλλά ⟨XX⟩ = ⟨YY⟩ = 0, άρα F = 1/2. Μια πιστότητα πάνω από 1/2 μαρτυρά σύμπλεξη.",
        explain_en="For the state Φ⁺ the fidelity follows from three correlations: F = (1 + ⟨ZZ⟩ + ⟨XX⟩ − ⟨YY⟩)/4. Ideally it is 1. A classical mixture '00 or 11' gives ⟨ZZ⟩ = 1 but ⟨XX⟩ = ⟨YY⟩ = 0, so F = 1/2. A fidelity above 1/2 witnesses entanglement.",
        check_el="Ποια από τις τρεις συσχετίσεις ξεχωρίζει το Bell από το κλασικό μείγμα;", check_en="Which of the three correlations tells the Bell state from the classical mixture?",
        circuit=readout(bell, "ZZ"), variants={"ZZ": readout(bell, "ZZ"), "XX": readout(bell, "XX"), "YY": readout(bell, "YY")}, params_default={"state": "Phi+"},
        facts=[fact(f"Ιδανικά: ⟨ZZ⟩ = {d(zz, 2)}, ⟨XX⟩ = {d(xx, 2)}, ⟨YY⟩ = {d(yy, 2)} → F = {d(Fid, 2)}. Κλασικό μείγμα 00/11: F = {d(Fmix, 2)}.",
                    f"Ideal: ⟨ZZ⟩ = {zz:.2f}, ⟨XX⟩ = {xx:.2f}, ⟨YY⟩ = {yy:.2f} → F = {Fid:.2f}. Classical 00/11 mixture: F = {Fmix:.2f}.")],
        limit_el="Χρησιμοποίησε το πλαίσιο NMR: μια πιστότητα F > 1/2 σε ψευδοκαθαρές καταστάσεις δεν λύνει τη διαμάχη για το αν υπάρχει πράγματι σύμπλεξη. Η Y μετριέται με πρόσθετη εκτέλεση· το Mini δείχνει μόνο τις πληθυσμιακές τιμές.",
        limit_en="Use the NMR box: a hardware F > 1/2 on pseudo-pure states does not settle the debate. Y is read with an extra run; the Mini shows only the populations.",
        references=["arXiv:1011.1382", "arXiv:quant-ph/0009002"], next="F01",
        choices=[("F01", "Είναι αληθινή η σύμπλεξη στο NMR;", "Is entanglement real in NMR?"), ("E02", "Δοκίμασε το τεστ CHSH", "Try the CHSH test")])

    th1, ph1 = 1.1, 0.6
    st1 = [RY(0, th1), RZ(0, ph1)]
    bl = [ex(readout(st1, "XI"), "ZI"), ex(readout(st1, "YI"), "ZI"), ex(st1, "ZI")]
    assert np.allclose(bl, [math.sin(th1) * math.cos(ph1), math.sin(th1) * math.sin(ph1), math.cos(th1)], atol=1e-9)
    add(id="UB05", pillar="foundations", mode="H", rung="L1", spec_id="B05", level_label="L1",
        title_el="Τομογραφία ενός qubit: ποια κατάσταση έφτιαξα;", title_en="One-qubit tomography: which state did I make?",
        question_el="Πώς ξέρω ποια κατάσταση έφτιαξα;", question_en="How do I know which state I made?",
        keywords=["tomography", "τομογραφία", "reconstruct", "ανακατασκευή", "which state", "ποια κατάσταση", "density matrix", "πίνακας πυκνότητας", "purity", "καθαρότητα", "measure x y z", "bloch vector", "διάνυσμα bloch", "state estimation"],
        names=["!tomography", "!τομογραφία", "!state tomography"],
        teaches_el="Μια κατάσταση είναι μετρημένο αντικείμενο, όχι υπόθεση: μετράς X, Y και Z και ανακατασκευάζεις το βέλος Bloch.",
        teaches_en="A state is a measured object, not an assumption: measure X, Y and Z and rebuild the Bloch arrow.",
        explain_el="Μια μέτρηση σε μία βάση δεν αρκεί. Μετράμε το ίδιο qubit τρεις φορές, σε Z, X και Y (με αλλαγή βάσης πριν τη μέτρηση). Οι τρεις μέσες τιμές είναι οι συντεταγμένες του βέλους Bloch και το μήκος του είναι η καθαρότητα. Η φάση, που η Z δεν βλέπει, φαίνεται στα X και Y.",
        explain_en="A measurement in one basis is not enough. We measure the same qubit three times, in Z, X and Y (basis change before the readout). The three averages are the coordinates of the Bloch arrow and its length is the purity. The phase, which Z cannot see, shows in X and Y.",
        check_el="Ποια από τις τρεις μετρήσεις δεν μπορεί να δει τη φάση;", check_en="Which of the three measurements cannot see the phase?",
        circuit=st1, variants={"Z": st1, "X": readout(st1, "XI"), "Y": readout(st1, "YI")}, params_default={"theta": th1, "phi": ph1},
        facts=[fact(f"Από τις τρεις εκτελέσεις: ⟨X⟩ = {d(bl[0])}, ⟨Y⟩ = {d(bl[1])}, ⟨Z⟩ = {d(bl[2])}· μήκος βέλους {d(math.sqrt(sum(b * b for b in bl)), 3)} (καθαρή κατάσταση = 1). Αναμενόμενο: ⟨X⟩ = sinθ cosφ, ⟨Y⟩ = sinθ sinφ, ⟨Z⟩ = cosθ.",
                    f"From the three runs: ⟨X⟩ = {bl[0]:.3f}, ⟨Y⟩ = {bl[1]:.3f}, ⟨Z⟩ = {bl[2]:.3f}; arrow length {math.sqrt(sum(b * b for b in bl)):.3f} (pure state = 1). Expected: ⟨X⟩ = sinθ cosφ, ⟨Y⟩ = sinθ sinφ, ⟨Z⟩ = cosθ.")],
        limit_el="Στο NMR κάθε ένδειξη είναι μέσος όρος συνόλου (όχι shots): το σφάλμα προέρχεται από θόρυβο ανίχνευσης, σφάλματα παλμών και μετατόπιση πεδίου. Για δύο qubit χρειάζονται 9 ρυθμίσεις Pauli (ή οι 6 εκτελέσεις του Gemini)· το κόστος είναι ο χρόνος ανά εργασία. Έλεγξε στο Βήμα 0 αν το SDK επιστρέφει ολόκληρο το ρ.",
        limit_en="On NMR each reading is an ensemble average (no shots): the error comes from detector noise, pulse errors and field drift. Two qubits need 9 Pauli settings (or the Gemini's 6 readout experiments); the cost is run time per job. Check in Step 0 whether the SDK returns the full ρ.",
        references=[], next="UE04",
        choices=[("UE04", "Έλεγξε μια κατάσταση Bell", "Check a Bell state"), ("N04", "Πώς διαβάζει το NMR;", "How does the NMR read it?")])

    # --- M04 decoherence-free subspace
    sing = [X(1), H(0), CN, Z(0)]
    uns = list(reversed(sing))
    pha = [H(0), CN]
    rev = lambda c: [g for g in reversed(c)]
    dfs = lambda p, ph: p + [RZ(0, ph), RZ(1, ph)] + rev(p)
    assert abs(sv(sing)[1] ** 2 - 0.5) < 1e-12 and abs(sv(sing)[2] ** 2 - 0.5) < 1e-12 and sv(sing)[1] * sv(sing)[2] < 0     # (|01> - |10>)/sqrt2
    vs = {}
    for lab, p in (("singlet {01,10}", sing), ("Φ⁺ {00,11}", pha)):
        for deg in (0, 45, 90):
            vs[f"{lab} · φ = {deg}°"] = dfs(p, math.radians(deg))
    ret = {k: probs(c)["00"] for k, c in vs.items()}
    assert all(abs(v - 1) < 1e-12 for k, v in ret.items() if k.startswith("singlet"))
    assert all(abs(ret[f"Φ⁺ {{00,11}} · φ = {dg}°"] - math.cos(math.radians(dg)) ** 2) < 1e-12 for dg in (0, 45, 90))
    add(id="M04", pillar="sensing", mode="H", spec_id="M04", level_label="L3",
        title_el="Υποχώρος χωρίς αποσυνοχή", title_en="Decoherence-free subspace",
        question_el="Μπορώ να κρύψω πληροφορία από τον θόρυβο;", question_en="Can I hide information from noise?",
        keywords=["decoherence-free", "decoherence free", "dfs", "υποχώρος", "subspace", "protect", "προστασία", "θόρυβος", "noise", "collective dephasing", "συλλογική αποφασίωση", "singlet", "μονήρες", "symmetry protects", "κρύβω"],
        names=["!κρύψω πληροφορία", "!hide information", "!decoherence-free", "!decoherence free", "!υποχώρος χωρίς αποσυνοχή", "!collective dephasing"],
        teaches_el="Η συμμετρία προστατεύει: η σύμπλεξη χρησιμοποιείται για προστασία, όχι για ταχύτητα.",
        teaches_en="Symmetry protects: entanglement used for protection, not for speed.",
        explain_el="Αν ο θόρυβος βάζει την ίδια φάση φ και στα δύο qubit (συλλογικός), η κατάσταση (|01⟩−|10⟩)/√2 δεν αλλάζει καθόλου, γιατί οι δύο φάσεις αλληλοαναιρούνται. Η (|00⟩+|11⟩)/√2 παίρνει φάση 2φ και καταστρέφεται. Για να το δούμε, γυρίζουμε το κύκλωμα προς τα πίσω: αν η κατάσταση επέζησε, ξαναβρίσκουμε το |00⟩.",
        explain_en="If noise puts the same phase φ on both qubits (collective), the state (|01⟩−|10⟩)/√2 does not change at all, because the two phases cancel. The state (|00⟩+|11⟩)/√2 picks up a phase 2φ and is spoiled. To see it we run the circuit backwards: if the state survived, we get |00⟩ back.",
        check_el="Σε ποια γωνία φ η κατάσταση {00, 11} ξαναβρίσκει το |00⟩ με πιθανότητα 50%;", check_en="At which φ does the {00, 11} state return |00⟩ with 50%?",
        circuit=vs["singlet {01,10} · φ = 90°"], variants=vs, params_default={"phi_deg": [0, 45, 90]},
        facts=[fact("Πιθανότητα επιστροφής στο |00⟩: " + ", ".join(f"{k}: {pct(v)}" for k, v in ret.items()) + ".",
                    "Probability of returning to |00⟩: " + ", ".join(f"{k}: {pct(v)}" for k, v in ret.items()) + ".")],
        limit_el="Προστατεύει μόνο από συλλογικό θόρυβο. Εδώ η κοινή φάση μπαίνει με πύλες Rz· ο πραγματικός θόρυβος του μηχανήματος δεν είναι καθαρά συλλογικός. Για την κατάσταση 01/10 χρειάζεται και η Z στην προετοιμασία.",
        limit_en="It protects only against collective noise. Here the common phase is put in by Rz gates; the machine's real noise is not purely collective.",
        references=[], next="F03",
        choices=[("F03", "Γιατί χάνεται η συμβολή όταν ξέρουμε τη διαδρομή;", "Why does interference vanish when we know the path?"), ("N05", "Πόσο ζει το σήμα;", "How long does the signal live?")])

    # --- F03 which-path / eraser
    def cry(a):
        return [RY(1, a / 2), CN, RY(1, -a / 2), CN]
    wp = lambda a, ph, erase=False: [H(0)] + cry(a) + [RZ(0, ph), H(0)] + ([H(1)] if erase else [])
    vis = {}
    for adeg in (0, 60, 120, 180):
        a = math.radians(adeg)
        scan = [probs(wp(a, t))["00"] + probs(wp(a, t))["01"] for t in np.linspace(0, 2 * PI, 721)]
        v = (max(scan) - min(scan)) / (max(scan) + min(scan))
        D = math.sin(a / 2)
        assert abs(v - math.cos(a / 2)) < 1e-4 and abs(v * v + D * D - 1) < 1e-4
        vis[adeg] = (v, D)
    a120 = math.radians(180)
    def cond(phi):                                  # P(path qubit = 0 | marker read in X = +)
        p = probs(wp(a120, phi, True))
        return p["00"] / (p["00"] + p["10"])
    v_er = abs(cond(0) - cond(PI))
    assert abs(v_er - 1) < 1e-9
    vf = {}
    for adeg in (0, 60, 120, 180):
        for lab, ph in (("φ = 0", 0.0), ("φ = 180°", PI)):
            vf[f"α = {adeg}° · {lab}"] = wp(math.radians(adeg), ph)
    for lab, ph in (("φ = 0", 0.0), ("φ = 180°", PI)):
        vf[f"α = 180° · γόμα/eraser · {lab}"] = wp(a120, ph, True)
    add(id="F03", pillar="foundations", mode="S", engines=KNOW, spec_id="F03", level_label="L3",
        title_el="Ποια διαδρομή και ο σβήστης: συμπληρωματικότητα", title_en="Which path and the eraser: complementarity",
        question_el="Γιατί η γνώση της διαδρομής καταστρέφει τη συμβολή;", question_en="Why does knowing the path destroy the interference?",
        keywords=["which path", "ποια διαδρομή", "which-path", "eraser", "σβήστης", "quantum eraser", "complementarity", "συμπληρωματικότητα", "double slit", "διπλή σχισμή", "davisson", "visibility", "ορατότητα", "distinguishability", "διακριτότητα", "interference vanishes"],
        names=["!which path", "!which-path", "!eraser", "!quantum eraser", "!ποια διαδρομή", "!complementarity", "!συμπληρωματικότητα"],
        teaches_el="Η συμπληρωματικότητα ως ποσοτική σχέση: V² + D² ≤ 1. Η εξάλειψη του δείκτη φέρνει πίσω τα κροσσά στα δεδομένα υπό συνθήκη.",
        teaches_en="Complementarity as a quantitative relation: V² + D² ≤ 1. Erasing the marker restores fringes in the conditioned data.",
        explain_el="Το qubit 0 είναι η διαδρομή (H, φάση φ, H). Το qubit 1 είναι ο δείκτης: μια ελεγχόμενη στροφή γωνίας α τον αφήνει σε διαφορετική κατάσταση ανάλογα με τη διαδρομή. Όσο καλύτερα ξεχωρίζει ο δείκτης (D = sin α/2), τόσο μικραίνει η ορατότητα V = cos α/2, με V² + D² = 1. Αν μετρήσουμε τον δείκτη σε βάση X, τα κροσσά ξαναβγαίνουν στα επιλεγμένα δεδομένα.",
        explain_en="Qubit 0 is the path (H, phase φ, H). Qubit 1 is the marker: a controlled rotation by angle α leaves it in a different state depending on the path. The better the marker tells the paths apart (D = sin α/2), the smaller the fringe visibility V = cos α/2, with V² + D² = 1. If we measure the marker in the X basis, the fringes return in the selected data.",
        check_el="Τι ορατότητα περιμένεις για α = 180°, όπου ο δείκτης ξεχωρίζει πλήρως τις διαδρομές;", check_en="What visibility do you expect for α = 180°, where the marker fully tells the paths apart?",
        circuit=wp(math.radians(60), 0.0), variants=vf, params_default={"alpha_deg": [0, 60, 120, 180], "phi_deg": [0, 180]},
        facts=[fact("Από σάρωση της φάσης: " + "; ".join(f"α = {a}°: V = {d(v, 3)}, D = {d(Dd, 3)}, V²+D² = {d(v * v + Dd * Dd, 3)}" for a, (v, Dd) in vis.items()) + ". Με σβήστη (α = 180°, όπου χωρίς σβήστη V = 0) η ορατότητα υπό συνθήκη είναι " + d(v_er, 2) + ".",
                    "From a phase scan: " + "; ".join(f"α = {a}°: V = {v:.3f}, D = {Dd:.3f}, V²+D² = {v * v + Dd * Dd:.3f}" for a, (v, Dd) in vis.items()) + f". With the eraser (α = 180°, where V = 0 without it) the conditional visibility is {v_er:.2f}.")],
        limit_el="Προσομοίωση: ο σβήστης θέλει να χωρίσεις τα δεδομένα με βάση το αποτέλεσμα του δείκτη. Η ελεγχόμενη στροφή κοστίζει δύο πύλες CNOT. Στο NMR δεν υπάρχουν μεμονωμένα αποτελέσματα για επιλογή· χρειάζεται ανάλυση των πιθανοτήτων.",
        limit_en="Simulation: the eraser needs the data split by the marker's result. The controlled rotation costs two CNOTs. On NMR there are no single outcomes to select; the split comes from the probabilities.",
        references=[], next="B02",
        choices=[("B02", "Πίσω στη συμβολή με δύο H", "Back to interference with two H"), ("F01", "Είναι αληθινή η σύμπλεξη στο NMR;", "Is entanglement real in NMR?")])

    # --- O01 QAOA on one edge
    def qaoa(g, b):
        return [H(0), H(1), CN, RZ(1, -g), CN, RX(0, 2 * b), RX(1, 2 * b)]
    best = (0, 0, 0)
    for g in np.linspace(0, PI, 91):
        for b in np.linspace(0, PI / 2, 46):
            p = probs(qaoa(g, b))
            c = p["01"] + p["10"]
            if c > best[0] + 1e-12:
                best = (c, g, b)
    gb, bb = round(best[1], 6), round(best[2], 6)
    cut = lambda g, b: (lambda p: p["01"] + p["10"])(probs(qaoa(g, b)))
    assert cut(gb, bb) > 0.999
    add(id="O01", pillar="ml", mode="E", spec_id="O01", level_label="L3",
        title_el="QAOA σε δύο κόμβους: βελτιστοποίηση", title_en="QAOA on two nodes: optimisation",
        question_el="Πώς θα βοηθούσε ένας κβαντικός υπολογιστής στη βελτιστοποίηση;", question_en="How could a quantum computer help with optimisation?",
        keywords=["qaoa", "optimisation", "optimization", "βελτιστοποίηση", "maxcut", "max-cut", "γράφος", "graph", "cost function", "συνάρτηση κόστους", "mixer", "variational", "combinatorial", "συνδυαστική", "traveling", "ισινγκ", "ising"],
        names=["!qaoa", "!maxcut", "!max-cut", "!βελτιστοποίηση"],
        teaches_el="Ο βρόχος QAOA: ένα κύκλωμα με δύο παραμέτρους (γ, β), μια μέτρηση του κόστους και ένας κλασικός βελτιστοποιητής.",
        teaches_en="The QAOA loop: a circuit with two parameters (γ, β), a cost measurement and a classical optimiser.",
        explain_el=f"Ο γράφος έχει δύο κόμβους και μία ακμή· «κόψιμο» σημαίνει να πάρουν οι κόμβοι διαφορετικά bit (01 ή 10). Ξεκινάμε από ομοιόμορφη υπέρθεση, βάζουμε φάση ανάλογη του κόστους (γ) και ένα μίκτη (β). Η σάρωση δίνει πιθανότητα κοψίματος {pct(cut(gb, bb))} για γ = {d(gb, 3)}, β = {d(bb, 3)}. Δείχνει τον βρόχο, όχι κέρδος.",
        explain_en=f"The graph has two nodes and one edge; a 'cut' means the nodes get different bits (01 or 10). Start from uniform superposition, add a cost phase (γ) and a mixer (β). A scan gives cut probability {pct(cut(gb, bb))} at γ = {gb:.3f}, β = {bb:.3f}. It shows the loop, not a benefit.",
        check_el="Τι πιθανότητα κοψίματος έχεις αν γ = 0;", check_en="What cut probability do you get if γ = 0?",
        circuit=qaoa(gb, bb), variants={f"βέλτιστο · optimum (γ={d(gb, 2)}, β={d(bb, 2)})": qaoa(gb, bb), "γ = 0, β = 0": qaoa(0, 0), "γ = π/2, β = 0 (χωρίς μίκτη)": qaoa(PI / 2, 0)},
        params_default={"gamma": gb, "beta": bb},
        facts=[fact(f"Πιθανότητα κοψίματος: βέλτιστο {pct(cut(gb, bb))}, γ = β = 0: {pct(cut(0, 0))}, χωρίς μίκτη: {pct(cut(PI / 2, 0))}.",
                    f"Cut probability: optimum {pct(cut(gb, bb))}, γ = β = 0: {pct(cut(0, 0))}, no mixer: {pct(cut(PI / 2, 0))}.")],
        limit_el="Τετριμμένος γράφος: δείχνει τον βρόχο, όχι κάποιο όφελος. Υλοποιεί ένα ZZ με δύο CNOT· το κόστος σε πύλες είναι 2 CNOT.",
        limit_en="A trivial graph: it shows the loop, not any benefit. The ZZ phase costs two CNOTs.",
        references=[], next="UQ02",
        choices=[("UQ02", "Τι είναι ένας κβαντικός πυρήνας;", "What is a quantum kernel?"), ("M01", "Πίσω στη ρύθμιση μιας γωνίας", "Back to tuning one angle")])

    # ============================================================ P3
    add(id="UC03", pillar="computing", mode="E", spec_id="C03", level_label="L3",
        title_el="Εκτίμηση φάσης με ένα bit", title_en="Phase estimation with one bit",
        question_el="Πώς βρίσκει ένας κβαντικός υπολογιστής μια συχνότητα ή μια ιδιοτιμή;", question_en="How does a quantum computer find a frequency or an eigenvalue?",
        keywords=["phase estimation", "εκτίμηση φάσης", "qft", "fourier", "eigenvalue", "ιδιοτιμή", "frequency", "συχνότητα", "kickback", "controlled phase", "shor", "counting qubit", "eigenphase", "ιδιοφάση"],
        names=["!phase estimation", "!εκτίμηση φάσης", "!qpe", "!eigenvalue", "!ιδιοτιμή"],
        teaches_el="Το phase kickback: η ιδιοφάση ενός τελεστή περνά στο qubit μέτρησης. Είναι η μηχανή πίσω από τον Shor και τη χημεία.",
        teaches_en="Phase kickback: an operator's eigenphase moves onto the counting qubit. It is the engine behind Shor and chemistry.",
        explain_el="Το qubit 1 είναι μια ιδιοκατάσταση της Z: |0⟩ (ιδιοφάση 0) ή |1⟩ (ιδιοφάση 1/2). Το qubit 0 μετρά: H, ελεγχόμενη-Z, H. Η φάση «γυρνά» στο qubit 0, που διαβάζει 0 ή 1 με βεβαιότητα, δηλαδή ένα bit της ιδιοφάσης. Με περισσότερα qubit μέτρησης παίρνεις περισσότερα bit.",
        explain_en="Qubit 1 is an eigenstate of Z: |0⟩ (eigenphase 0) or |1⟩ (eigenphase 1/2). Qubit 0 counts: H, controlled-Z, H. The phase kicks back to qubit 0, which reads 0 or 1 with certainty, i.e. one bit of the eigenphase. More counting qubits give more bits.",
        check_el="Τι διαβάζει το qubit 0 αν το qubit 1 ξεκινά από |1⟩;", check_en="What does qubit 0 read if qubit 1 starts in |1⟩?",
        circuit=[X(1), H(0), CZ, H(0)], variants={"ιδιοκατάσταση |0⟩ · eigenstate |0⟩": [H(0), CZ, H(0)], "ιδιοκατάσταση |1⟩ · eigenstate |1⟩": [X(1), H(0), CZ, H(0)]},
        params_default={"eigenphase": [0, 0.5]},
        facts=[fact("Ιδανικά το qubit 0 διαβάζει 0 για ιδιοφάση 0 και 1 για ιδιοφάση 1/2, με πιθανότητα 100%.", "Ideally qubit 0 reads 0 for eigenphase 0 and 1 for eigenphase 1/2, with 100% probability.")],
        limit_el="Ένα bit ακρίβειας. Ένας QFT δύο qubit είναι πρόσθετο για προσομοιωτή ή μηχάνημα με αυξημένη ακρίβεια.",
        limit_en="One bit of precision. A two-qubit QFT is an S/E extra.",
        references=[], next="L406",
        choices=[("L406", "Και με περισσότερα qubit;", "And with more qubits?"), ("S02", "Πού το χρησιμοποιεί η χημεία;", "Where does chemistry use it?")])

    # --- C05 error folding (NMR noise model, sigma 0 = no readout noise)
    from engines import nmr_twin
    bell1, bell3 = [H(0), CN], [H(0), CN, CN, CN]
    run1, run3 = (nmr_twin.run(c, device="pro", sigma=0.0) for c in (bell1, bell3))
    E1, E3 = corr(run1["probabilities"], [0, 1]), corr(run3["probabilities"], [0, 1])
    E0 = (3 * E1 - E3) / 2
    closer = abs(1 - E0) < abs(1 - E1)
    add(id="C05", pillar="computing", mode="E", spec_id="C05", level_label="L3",
        title_el="Γιατί τα αποτελέσματα δεν είναι τέλεια: πολλαπλασιασμός θορύβου", title_en="Why results are not perfect: noise folding",
        question_el="Γιατί τα αποτελέσματα δεν βγαίνουν τέλεια, και μπορούμε να το διορθώσουμε;", question_en="Why are the results not perfect, and can we fix it?",
        keywords=["error mitigation", "μετριασμός σφαλμάτων", "noise", "θόρυβος", "zero-noise", "extrapolation", "extrapolate", "εξαγωγή", "folding", "fold", "readout error", "error", "σφάλμα", "not perfect", "δεν είναι τέλεια", "fidelity", "πιστότητα"],
        names=["!δεν βγαίνουν τέλεια", "!not perfect", "!error mitigation", "!zero-noise", "!μετριασμός σφαλμάτων", "!noise folding"],
        teaches_el="Αν πολλαπλασιάσεις τον θόρυβο σε γνωστό βαθμό, μπορείς να εξαγάγεις προς θόρυβο μηδέν· δεν είναι διόρθωση σφαλμάτων.",
        teaches_en="If you multiply the noise by a known factor you can extrapolate to zero noise; this is not error correction.",
        explain_el=f"Αντικαθιστούμε κάθε CNOT με τρεις (CNOT·CNOT·CNOT = CNOT) και ο θόρυβος τριπλασιάζεται. Στο μοντέλο θορύβου του μηχανήματος η συσχέτιση ⟨ZZ⟩ της Bell πέφτει από {d(E1, 3)} σε {d(E3, 3)}. Η γραμμική εξαγωγή προς μηδενικό θόρυβο δίνει {d(E0, 3)}" + (", πιο κοντά στο ιδανικό 1." if closer else " και, εδώ, δεν πλησιάζει το ιδανικό 1: η μέθοδος δεν δουλεύει πάντα."),
        explain_en=f"We replace each CNOT by three (CNOT·CNOT·CNOT = CNOT) and the noise triples. In the machine's noise model the Bell correlation ⟨ZZ⟩ falls from {E1:.3f} to {E3:.3f}. A linear extrapolation to zero noise gives {E0:.3f}" + (", closer to the ideal 1." if closer else " and, here, does not get closer to the ideal 1: the method does not always work."),
        check_el="Γιατί η εξαγωγή δεν είναι το ίδιο με τη διόρθωση σφαλμάτων;", check_en="Why is extrapolation not the same as error correction?",
        circuit=bell3, variants={"1 CNOT (κανονικό)": bell1, "3 CNOT (θόρυβος ×3)": bell3}, params_default={"folds": [1, 3]},
        facts=[fact(f"Μοντέλο θορύβου Gemini Mini Pro (χωρίς θόρυβο ανάγνωσης): ⟨ZZ⟩ με 1 CNOT = {d(E1, 3)}, με 3 CNOT = {d(E3, 3)}, εξαγωγή στο 0 = {d(E0, 3)}· ιδανικό 1,000.",
                    f"Gemini Mini Pro noise model (no readout noise): ⟨ZZ⟩ with 1 CNOT = {E1:.3f}, with 3 CNOT = {E3:.3f}, extrapolated to 0 = {E0:.3f}; ideal 1.000.")],
        limit_el="Τριπλάσιες πύλες δύο qubit: τρέξε το μόνο σε κυκλώματα με το πολύ 3 CNOT. Ένας πλήρης κώδικας διόρθωσης σφαλμάτων θέλει τρία qubit ή περισσότερα. Οι αριθμοί εδώ είναι από το μοντέλο θορύβου, όχι από μέτρηση στο μηχάνημα.",
        limit_en="Three times the two-qubit gates: only run it on circuits with at most 3 CNOTs. A full error-correcting code needs three or more qubits. The numbers here come from the noise model, not from a measurement on the machine.",
        references=[], next="L405",
        choices=[("L405", "Και η πραγματική διόρθωση σφαλμάτων;", "And real error correction?"), ("N06", "Γιατί δεν είναι ποτέ 100%;", "Why is it never 100%?")])

    # --- S03 two-spin Ising ground state vs field
    def ising(h):
        return -pp("ZZ") - h * (pp("XI") + pp("IX"))
    def ansatz(p):
        return [RY(0, p[0]), RY(1, p[1]), CN, RY(0, p[2]), RY(1, p[3])]
    from math import sqrt
    def fit(h):
        w, v = np.linalg.eigh(ising(h))
        g = v[:, 0]
        best = None
        rng = np.random.default_rng(7)
        for _ in range(60):
            p = rng.uniform(-PI, PI, 4)
            f0 = lambda p: 1 - abs(np.vdot(g, sv(ansatz(p)))) ** 2
            step = 0.5
            f = f0(p)
            for it in range(400):
                q = p + rng.normal(0, step, 4)
                fq = f0(q)
                if fq < f:
                    p, f = q, fq
                else:
                    step = max(step * 0.985, 1e-4)
            if best is None or f < best[0]:
                best = (f, p)
        return w[0], g, best
    ising_rows, ising_var = [], {}
    for h in (0.2, 1.0, 2.0):
        e0, g, (inf, p) = fit(h)
        p = np.round(p, 5)
        inf = 1 - abs(np.vdot(g, sv(ansatz(p)))) ** 2
        assert inf < 1e-6, ("ansatz fidelity", h, inf)
        zz_exact = float(np.real(g.conj() @ pp("ZZ") @ g))
        zz_ans = ex(ansatz(p), "ZZ")
        assert abs(zz_exact - zz_ans) < 1e-3
        ising_rows.append((h, zz_exact, zz_ans, e0))
        ising_var[f"h = {h}"] = ansatz(p)
    add(id="S03", pillar="simulation", mode="S", engines=SIM, spec_id="S03", level_label="L3",
        title_el="Μετάβαση φάσης σε δύο σπιν", title_en="A phase transition in two spins",
        question_el="Τι είναι μια κβαντική μετάβαση φάσης;", question_en="What is a quantum phase transition?",
        keywords=["phase transition", "μετάβαση φάσης", "ising", "transverse field", "εγκάρσιο πεδίο", "crossover", "magnet", "μαγνήτης", "ferromagnet", "σιδηρομαγνητισμός", "critical", "κρίσιμο", "ground state", "correlation"],
        names=["!phase transition", "!μετάβαση φάσης", "!transverse-field ising", "!ising model"],
        teaches_el="Η θεμελιώδης κατάσταση αλλάζει χαρακτήρα καθώς αυξάνει το εγκάρσιο πεδίο: η συσχέτιση ZZ πέφτει.",
        teaches_en="The ground state changes character as the transverse field grows: the ZZ correlation drops.",
        explain_el="Δύο σπιν με H = −ZZ − h(X₁+X₂). Για μικρό πεδίο h τα σπιν «συμφωνούν» (⟨ZZ⟩ κοντά στο 1)· για μεγάλο h το πεδίο τα στρέφει ανεξάρτητα (⟨ZZ⟩ → 0). Φτιάχνουμε τη θεμελιώδη κατάσταση με ένα παραμετρικό κύκλωμα και βλέπουμε το ⟨ZZ⟩ να πέφτει ομαλά. Με δύο σπίν είναι ομαλή μετάβαση, όχι αληθινή μετάβαση φάσης.",
        explain_en="Two spins with H = −ZZ − h(X₁+X₂). For a small field h the spins 'agree' (⟨ZZ⟩ near 1); for a large h the field turns them independently (⟨ZZ⟩ → 0). We make the ground state with a parametrised circuit and watch ⟨ZZ⟩ fall smoothly. With two spins it is a smooth crossover, not a true phase transition.",
        check_el="Τι τιμή του ⟨ZZ⟩ περιμένεις όταν h = 0;", check_en="What ⟨ZZ⟩ do you expect when h = 0?",
        circuit=ising_var["h = 1.0"], variants=ising_var, params_default={"h": [0.2, 1.0, 2.0]},
        facts=[fact("⟨ZZ⟩ στη θεμελιώδη κατάσταση (ακριβής διαγωνιοποίηση / κύκλωμα): " + "; ".join(f"h = {h}: {d(a, 3)} / {d(b, 3)}" for h, a, b, _ in ising_rows) + ". Το κύκλωμα ταιριάζει με πιστότητα > 0,999999.",
                    "⟨ZZ⟩ in the ground state (exact diagonalisation / circuit): " + "; ".join(f"h = {h}: {a:.3f} / {b:.3f}" for h, a, b, _ in ising_rows) + ". The circuit matches with fidelity > 0.999999.")],
        limit_el="Με δύο σπιν παίρνεις ομαλή μετάβαση (crossover), όχι αληθινή μετάβαση φάσης: αυτή εμφανίζεται μόνο σε πολλά σπιν. Οι παράμετροι του κυκλώματος βρέθηκαν στον προσομοιωτή, δεν υπολογίστηκαν από το μηχάνημα.",
        limit_en="With two spins you get a smooth crossover, not a true phase transition: that appears only with many spins. The circuit parameters were found on the simulator, not by the machine.",
        references=[], next="S01",
        choices=[("S01", "Δες πώς εξελίσσονται δύο σπιν", "See two spins evolve"), ("L406", "Και με περισσότερα σπιν;", "And with more spins?")])

    # --- K04 EWL quantum prisoner's dilemma
    def ryy(g):
        a, b = 0, 1
        return [RX(a, PI / 2), RX(b, PI / 2), CN, RZ(b, g), CN, RX(a, -PI / 2), RX(b, -PI / 2)]
    gam = PI / 2
    Dm = np.array([[0, 1], [-1, 0]], complex)
    Jm = np.cos(gam / 2) * np.eye(4) + 1j * np.sin(gam / 2) * np.kron(Dm, Dm)
    Rm = unitary(ryy(gam))
    assert any(np.allclose(Rm * np.exp(1j * ph), Jm) for ph in np.linspace(0, 2 * PI, 721))      # circuit equals J up to a global phase
    stra = {"C": [], "D": [RY(0, PI)], "Q": [Z(0)]}
    def ewl(sa, sb):
        sa_ = [dict(g, q=0) for g in stra[sa]]
        sb_ = [dict(g, q=1) for g in ({"C": [], "D": [RY(1, PI)], "Q": [Z(1)]}[sb])]
        return ryy(gam) + sa_ + sb_ + ryy(-gam)
    pay = {("0", "0"): (3, 3), ("0", "1"): (0, 5), ("1", "0"): (5, 0), ("1", "1"): (1, 1)}   # bit 0 = cooperate, 1 = defect
    def payoff(c):
        p = probs(c)
        return tuple(sum(p[k] * pay[(k[0], k[1])][i] for k in p) for i in (0, 1))
    ewl_var, ewl_pay = {}, {}
    for sa, sb in (("C", "C"), ("D", "D"), ("D", "C"), ("Q", "Q"), ("Q", "D"), ("D", "Q")):
        c = ewl(sa, sb)
        ewl_var[f"{sa} / {sb}"] = c
        ewl_pay[f"{sa} / {sb}"] = payoff(c)
    assert ewl_pay["C / C"] == (3, 3) or all(abs(a - b) < 1e-9 for a, b in zip(ewl_pay["C / C"], (3, 3)))
    assert all(abs(a - b) < 1e-9 for a, b in zip(ewl_pay["D / D"], (1, 1)))
    assert all(abs(a - b) < 1e-9 for a, b in zip(ewl_pay["Q / Q"], (3, 3)))
    add(id="K04", pillar="communication", mode="S", engines=SIM, spec_id="K04", level_label="L3",
        title_el="Τυχαιότητα και παιχνίδια: το κβαντικό δίλημμα του φυλακισμένου", title_en="Randomness and games: the quantum prisoner's dilemma",
        question_el="Είναι αληθινή η κβαντική τυχαιότητα; Μπορεί ένα κβαντικό παιχνίδι να νικήσει το κλασικό;", question_en="Is quantum randomness real? Can a quantum game beat a classical one?",
        keywords=["prisoner", "φυλακισμένου", "dilemma", "δίλημμα", "game theory", "θεωρία παιγνίων", "quantum game", "κβαντικό παιχνίδι", "ewl", "eisert", "random", "τυχαιότητα", "true randomness", "αληθινή τυχαιότητα", "nash", "payoff", "quantum table", "craps"],
        names=["!prisoner", "!φυλακισμένου", "!quantum game", "!κβαντικό παιχνίδι", "!ewl", "!true randomness", "!αληθινή τυχαιότητα"],
        teaches_el="Η σύμπλεξη αλλάζει τους κανόνες ενός παιχνιδιού: με μέγιστη σύμπλεξη η κβαντική στρατηγική ξεφεύγει από το δίλημμα.",
        teaches_en="Entanglement changes the rules of a game: at maximal entanglement the quantum strategy escapes the dilemma.",
        explain_el=f"Δύο παίκτες επιλέγουν C (συνεργασία, 0) ή D (προδοσία, 1). Ο διαιτητής μπλέκει τα δύο qubit με μια πύλη J, οι παίκτες παίζουν τη στρατηγική τους και ο διαιτητής ξεμπλέκει. Κλασικά το (D, D) δίνει 1 και 1. Αν και οι δύο παίξουν την κβαντική στρατηγική Q (πύλη Z), παίρνουν {d(ewl_pay['Q / Q'][0], 0)} και {d(ewl_pay['Q / Q'][1], 0)}. Η τυχαιότητα της H είναι αληθινή μόνο στον προσομοιωτή.",
        explain_en=f"Two players pick C (cooperate, 0) or D (defect, 1). The referee entangles the two qubits with a gate J, the players play their strategies and the referee disentangles. Classically (D, D) pays 1 and 1. If both play the quantum strategy Q (a Z gate) they get {ewl_pay['Q / Q'][0]:.0f} and {ewl_pay['Q / Q'][1]:.0f}. The randomness of H is only real on the simulator.",
        check_el="Γιατί το (D, D) είναι σταθερό σημείο στο κλασικό παιχνίδι;", check_en="Why is (D, D) the stable outcome in the classical game?",
        circuit=ewl_var["Q / Q"], variants=ewl_var, params_default={"gamma": gam, "payoffs": {"CC": [3, 3], "CD": [0, 5], "DC": [5, 0], "DD": [1, 1]}},
        facts=[fact("Μέσες αποδόσεις (παίκτης 1, παίκτης 2) από τις πιθανότητες: " + "; ".join(f"{k}: ({d(v[0], 2)}, {d(v[1], 2)})" for k, v in ewl_pay.items()) + ". Η πύλη J ελέγχθηκε ότι ισούται με exp(iγ D⊗D/2).",
                    "Average payoffs (player 1, player 2) from the probabilities: " + "; ".join(f"{k}: ({v[0]:.2f}, {v[1]:.2f})" for k, v in ewl_pay.items()) + ". The gate J was checked to equal exp(iγ D⊗D/2).")],
        limit_el="Το NMR δίνει μέσες τιμές συνόλου, όχι τυχαία bit: η «αληθινή τυχαιότητα» δείχνεται μόνο στον προσομοιωτή. Το παιχνίδι είναι παίχνιδι παραδείγματος· δείτε και το Quantum Table.",
        limit_en="NMR gives ensemble averages, not random bits: true randomness is shown on the simulator only. The game is a worked example; see also the Quantum Table.",
        references=["Eisert, Wilkens, Lewenstein, Phys. Rev. Lett. 83, 3077 (1999)"], next="E02",
        choices=[("E02", "Δοκίμασε το τεστ CHSH", "Try the CHSH test"), ("C07", "Φτιάξε κλειδί (BB84)", "Make a key (BB84)")])

    # --- UQ02 quantum kernel
    fm = lambda x: [RY(0, x[0]), RY(1, x[1]), CN, RZ(1, x[0] * x[1])]
    inv = lambda c: [dict(g, theta=-g["theta"]) if "theta" in g else g for g in reversed(c)]
    pts = {"a": (0.4, 1.1), "b": (1.5, 0.2), "c": (2.6, 2.0)}
    kern = lambda u, v: fm(pts[u]) + inv(fm(pts[v]))
    kval = {(u, v): probs(kern(u, v))["00"] for u in pts for v in pts}
    assert all(abs(kval[(u, u)] - 1) < 1e-12 for u in pts) and all(abs(kval[(u, v)] - kval[(v, u)]) < 1e-12 for u in pts for v in pts)
    add(id="UQ02", pillar="ml", mode="E", spec_id="Q02", level_label="L3",
        title_el="Κβαντικός πυρήνας (kernel)", title_en="Quantum kernel",
        question_el="Τι είναι ένας κβαντικός πυρήνας;", question_en="What is a quantum kernel?",
        keywords=["kernel", "πυρήνας", "quantum kernel", "κβαντικός πυρήνας", "feature map", "svm", "machine learning", "μηχανική μάθηση", "overlap", "επικάλυψη", "similarity", "ομοιότητα", "classifier", "κατηγοριοποίηση"],
        names=["!kernel", "!quantum kernel", "!κβαντικός πυρήνας", "!feature map"],
        teaches_el="Ο κβαντικός πυρήνας μετρά την ομοιότητα δύο σημείων δεδομένων ως επικάλυψη δύο κβαντικών καταστάσεων.",
        teaches_en="A quantum kernel measures the similarity of two data points as the overlap of two quantum states.",
        explain_el="Κάθε σημείο x γίνεται κβαντική κατάσταση με ένα κύκλωμα U(x). Για δύο σημεία εφαρμόζουμε U(x) και μετά το αντίστροφο U†(x′): η πιθανότητα να ξαναβρούμε |00⟩ είναι η επικάλυψη |⟨φ(x′)|φ(x)⟩|², ο πυρήνας k(x, x′) ανάμεσα σε 0 και 1. Τον πίνακα των τιμών τον δίνεις σε έναν κλασικό ταξινομητή (SVM).",
        explain_en="Each point x becomes a quantum state through a circuit U(x). For two points we apply U(x) and then the inverse U†(x′): the probability of finding |00⟩ again is the overlap |⟨φ(x′)|φ(x)⟩|², the kernel k(x, x′) between 0 and 1. You give the table of values to a classical classifier (SVM).",
        check_el="Γιατί το k(x, x) είναι πάντα 1;", check_en="Why is k(x, x) always 1?",
        circuit=kern("a", "b"), variants={f"k({u}, {v})": kern(u, v) for u, v in (("a", "a"), ("a", "b"), ("a", "c"), ("b", "c"))}, params_default={"points": pts},
        facts=[fact("Τιμές πυρήνα: " + "; ".join(f"k({u},{v}) = {d(kval[(u, v)], 3)}" for u, v in (("a", "a"), ("a", "b"), ("a", "c"), ("b", "c"))) + ". Ο πίνακας είναι συμμετρικός (ελέγχθηκε).",
                    "Kernel values: " + "; ".join(f"k({u},{v}) = {kval[(u, v)]:.3f}" for u, v in (("a", "a"), ("a", "b"), ("a", "c"), ("b", "c"))) + ". The matrix is symmetric (checked).")],
        limit_el="Λίγα σημεία χωρούν στην ουρά του μηχανήματος και ο πίνακας υπολογίζεται κυρίως στον προσομοιωτή. Τα κυκλώματα χρησιμοποιούν 2 CNOT. Δεν υπάρχει ισχυρισμός πλεονεκτήματος.",
        limit_en="Only a few points fit in the machine's queue and the matrix is mostly simulated. The circuits use 2 CNOTs. No advantage is claimed.",
        references=[], next="UQ01",
        choices=[("UQ01", "Μπορεί ένα κύκλωμα να μάθει;", "Can a circuit learn?"), ("O01", "Πίσω στη βελτιστοποίηση", "Back to optimisation")])

    # --- UQ01 variational classifier on XOR
    pts_x = {"(0,0)": ((0, 0), 0), "(0,π)": ((0, PI), 1), "(π,0)": ((PI, 0), 1), "(π,π)": ((PI, PI), 0)}
    clf = lambda x, w: [RX(0, x[0]), RX(1, x[1]), CN, RY(1, w)]
    def acc2(w):
        return sum((probs(clf(x, w))["01"] + probs(clf(x, w))["11"] > 0.5) == bool(y) for x, y in pts_x.values()) / 4
    def acc1(w):       # the same circuit without the entangling gate: the output then depends on x1 alone
        f = lambda x: [RX(0, x[0]), RX(1, x[1]), RY(1, w)]
        return sum((probs(f(x))["01"] + probs(f(x))["11"] > 0.5) == bool(y) for x, y in pts_x.values()) / 4
    ws = np.linspace(0, 2 * PI, 361)
    a2 = [acc2(w) for w in ws]
    a1 = [acc1(w) for w in ws]
    w_best = round(float(ws[int(np.argmax(a2))]), 6)
    assert max(a2) == 1.0 and max(a1) <= 0.5 + 1e-12
    add(id="UQ01", pillar="ml", mode="E", spec_id="Q01", level_label="L3",
        title_el="Μπορεί ένα κβαντικό κύκλωμα να μάθει;", title_en="Can a quantum circuit learn?",
        question_el="Μπορεί ένα κβαντικό κύκλωμα να μάθει;", question_en="Can a quantum circuit learn?",
        keywords=["learn", "μαθαίνει", "machine learning", "μηχανική μάθηση", "classifier", "κατηγοριοποιητής", "xor", "training", "εκπαίδευση", "variational classifier", "neural", "νευρωνικό", "qml", "quantum machine learning", "κβαντική μηχανική μάθηση", "ai", "τεχνητή νοημοσύνη"],
        names=["!κύκλωμα να μάθει", "!circuit learn", "!variational classifier", "!quantum machine learning", "!qml", "!κβαντική μηχανική μάθηση", "!can a quantum circuit learn"],
        teaches_el="Ένα κύκλωμα με παραμέτρους που εκπαιδεύονται κλασικά μπορεί να ταξινομήσει δεδομένα τύπου XOR που ένα κύκλωμα χωρίς πύλη σύμπλεξης δεν ξεχωρίζει.",
        teaches_en="A circuit with classically trained parameters can classify XOR-type data that a circuit without an entangling gate cannot.",
        explain_el=f"Δεδομένα τύπου XOR στις γωνίες (0 ή π, 0 ή π): η κλάση είναι 1 όταν οι δύο γωνίες διαφέρουν. Κωδικοποιούμε τα δύο χαρακτηριστικά ως στροφές στα δύο qubit, βάζουμε CNOT και μία εκπαιδευόμενη στροφή w. Χωρίς CNOT η έξοδος εξαρτάται μόνο από το δεύτερο χαρακτηριστικό και φτάνει το πολύ {pct(max(a1))} ορθότητα· με CNOT φτάνει {pct(max(a2))}.",
        explain_en=f"XOR-type data at angles (0 or π, 0 or π): the class is 1 when the two angles differ. We encode the two features as rotations on the two qubits, add a CNOT and one trainable rotation w. Without the CNOT the output depends on the second feature only and reaches at most {pct(max(a1))} accuracy; with the CNOT it reaches {pct(max(a2))}.",
        check_el="Γιατί χωρίς CNOT η έξοδος δεν μπορεί να λύσει το XOR;", check_en="Why can the output without the CNOT not solve XOR?",
        circuit=clf((0, PI), w_best), variants={k: clf(x, w_best) for k, (x, y) in pts_x.items()}, params_default={"w": w_best},
        facts=[fact(f"Η εκπαίδευση έγινε στον προσομοιωτή με σάρωση της w: καλύτερη w = {d(w_best, 3)}, ορθότητα {pct(max(a2))} (χωρίς CNOT: {pct(max(a1))}). Κλάση = 1 όταν η έξοδος του qubit 1 είναι 1.",
                    f"Training was done on the simulator by scanning w: best w = {w_best:.3f}, accuracy {pct(max(a2))} (without CNOT: {pct(max(a1))}). Class = 1 when the output of qubit 1 is 1.")],
        limit_el="Παιχνιδιάρικα δεδομένα· δεν υπάρχει ισχυρισμός πλεονεκτήματος. Η εκπαίδευση γίνεται στον προσομοιωτή· το μηχάνημα κάνει μόνο έλεγχο εξαγωγής (inference).",
        limit_en="Toy data; no advantage is claimed. Training is done on the simulator; the machine only runs the trained circuit as an inference check.",
        references=[], next="L406",
        choices=[("L406", "Μέχρι πού φτάνει το μηχάνημα;", "How far does the machine go?"), ("UQ02", "Πίσω στον κβαντικό πυρήνα", "Back to the quantum kernel")])

    # --- knowledge cards: F01, UB04, M03
    add(id="F01", pillar="foundations", mode="K", engines=KNOW, nmr_box=True, spec_id="F01", level_label="L3",
        title_el="Είναι αληθινή η σύμπλεξη στο NMR;", title_en="Is NMR entanglement real?",
        question_el="Είναι πραγματική σύμπλεξη αυτό που βλέπουμε στο NMR;", question_en="Is what we see in NMR real entanglement?",
        keywords=["nmr entanglement", "σύμπλεξη nmr", "pseudo-entangled", "ψευδοσυμπλεγμένη", "pseudo-pure", "ψευδοκαθαρή", "separable", "διαχωρίσιμη", "debate", "διαμάχη", "braunstein", "real entanglement", "πραγματική σύμπλεξη", "is it entangled"],
        names=["!nmr entanglement", "!entanglement in nmr", "!σύμπλεξη στο nmr", "!is nmr entanglement real"],
        teaches_el="Τα σήματα NMR μπορεί να αναπαράγονται από διαχωρίσιμες καταστάσεις: ονομάζουμε τα αποτελέσματα συσχετίσεις, όχι σύμπλεξη.",
        teaches_en="NMR signals can be reproduced by separable states: we call the results correlations, not entanglement.",
        explain_el=NMR_BOX_EL, explain_en=NMR_BOX_EN,
        check_el="Τι διαφορά έχει το να αναφέρεις συσχετίσεις από το να ισχυρίζεσαι σύμπλεξη;", check_en="What is the difference between reporting correlations and claiming entanglement?",
        circuit=[], facts=[],
        limit_el="Καλό για προχωρημένους φοιτητές. Η διαμάχη είναι ανοιχτή· η κάρτα δεν την κλείνει.", limit_en="Good for advanced students. The debate is open; this card does not close it.",
        references=["arXiv:1011.1382", "arXiv:quant-ph/0009002"], next="E02",
        choices=[("E02", "Δοκίμασε το τεστ CHSH", "Try the CHSH test"), ("UE04", "Πώς ελέγχω τη σύμπλεξη;", "How do I check entanglement?")])

    sdk_el = "Θέλει χρονισμένη καθυστέρηση ή παλμό που το SDK ίσως δεν παρέχει: έλεγξέ το στο Βήμα 0· αλλιώς τρέξτο ως προσομοίωση με μοντέλο θορύβου και βάλε την ετικέτα."
    sdk_en = "It needs a timed delay or pulse the SDK may not expose: check in Step 0, otherwise run it as a simulation with a noise model and label it."
    add(id="UB04", pillar="foundations", mode="K", engines=KNOW, rung="L0", spec_id="B04", sdk_check=True, mode_label="SDK?", level_label="L0",
        title_el="Γιατί τα qubit ξεχνούν: ηχώ σπιν", title_en="Why qubits forget: the spin echo",
        question_el="Γιατί τα qubit ξεχνούν;", question_en="Why do qubits forget?",
        keywords=["decay", "ξεχνούν", "forget", "decoherence", "αποσυνοχή", "t1", "t2", "spin echo", "ηχώ σπιν", "echo", "ηχώ", "coherence time", "χρόνος συνοχής", "dephasing", "αποφασίωση", "hahn"],
        names=["!spin echo", "!ηχώ σπιν", "!hahn echo", "!why qubits forget", "!γιατί ξεχνούν"],
        teaches_el="T1, T2 και ο λόγος που αισθητήρες και υπολογιστές νοιάζονται για τη συνοχή: ένας παλμός π στη μέση ανακτά τη φάση που χάθηκε από στατικές διαφορές πεδίου.",
        teaches_en="T1, T2 and why sensors and computers care about coherence: a π pulse in the middle recovers the phase lost to static field differences.",
        explain_el="Βάζουμε το qubit σε υπέρθεση και περιμένουμε. Το σήμα φθίνει, γιατί κάθε μόριο βλέπει λίγο διαφορετικό πεδίο. Αν στη μέση της αναμονής βάλουμε παλμό π (ηχώ), η φάση που χάθηκε από τις στατικές διαφορές ξαναβγαίνει. Έτσι ξεχωρίζουν το T2* (χωρίς ηχώ) και το T2 (με ηχώ).",
        explain_en="Put the qubit in superposition and wait. The signal fades because each molecule sees a slightly different field. A π pulse in the middle of the wait (the echo) brings back the phase lost to static differences. That is how T2* (no echo) and T2 (with echo) are told apart.",
        check_el="Γιατί η ηχώ δεν διορθώνει το T1;", check_en="Why does the echo not fix T1?",
        facts=[], limit_el=sdk_el, limit_en=sdk_en, references=[], next="M03",
        choices=[("M03", "Πώς κρατάμε έναν αισθητήρα πιο πολύ;", "How do we keep a sensor working longer?"), ("N05", "Δες τα T1 και T2", "See T1 and T2")])
    add(id="M03", pillar="sensing", mode="K", engines=KNOW, spec_id="M03", sdk_check=True, mode_label="SDK?", level_label="L3",
        title_el="Δυναμική αποσύζευξη", title_en="Dynamical decoupling",
        question_el="Πώς κρατάμε έναν αισθητήρα να δουλεύει περισσότερο;", question_en="How do we keep a sensor working for longer?",
        keywords=["dynamical decoupling", "δυναμική αποσύζευξη", "cpmg", "pulse sequence", "ακολουθία παλμών", "refocus", "echo train", "sensor lifetime", "longer coherence", "πιο πολύ συνοχή", "keep the signal", "pi pulses", "παλμοί π"],
        names=["!αισθητήρα να δουλεύει", "!sensor working", "!dynamical decoupling", "!δυναμική αποσύζευξη", "!cpmg"],
        teaches_el="Πολλοί παλμοί π σε σταθερά διαστήματα αναιρούν αργές διαταραχές και κρατούν το σήμα ζωντανό για περισσότερο από την ελεύθερη εξέλιξη.",
        teaches_en="Many π pulses at regular intervals undo slow disturbances and keep the signal alive longer than free evolution.",
        explain_el="Ένα μόνο qubit σε υπέρθεση χάνει τη φάση του στον χρόνο T2*. Αν το «γυρίσουμε» με παλμούς π σε ίσα διαστήματα (ακολουθία CPMG), οι αργές μεταβολές του πεδίου αναιρούνται και το σήμα ζει περισσότερο. Αυτή η ιδέα προστατεύει αισθητήρες και υπολογιστές.",
        explain_en="A single qubit in superposition loses its phase in the time T2*. If we flip it with π pulses at equal intervals (a CPMG sequence), slow changes of the field cancel and the signal lives longer. This idea protects sensors and computers.",
        check_el="Τι περιμένεις αν οι παλμοί π γίνουν πιο πυκνοί;", check_en="What do you expect if the π pulses come closer together?",
        facts=[], limit_el=sdk_el, limit_en=sdk_en, references=[], next="M04",
        choices=[("M04", "Μπορώ να κρύψω πληροφορία από τον θόρυβο;", "Can I hide information from noise?"), ("M02", "Βοηθά η σύμπλεξη έναν αισθητήρα;", "Does entanglement help a sensor?")])

    return cards, choices


# card in the app that answers each library ID (spec_id -> card id); the library's own IDs that were already taken keep their old card
SPEC_MAP = {
    "B01": ["B03", "B04"], "B02": ["N09"], "B03": ["P05"], "B04": ["UB04"], "B05": ["UB05"], "B06": ["UB06"], "B07": ["B06"], "B08": ["B05"],
    "E01": ["B01"], "E02": ["E03"], "E03": ["E01"], "E04": ["UE04"],
    "C01": ["C01"], "C02": ["C02"], "C03": ["UC03"], "C04": ["C06"], "C05": ["C05"],
    "S01": ["S01"], "S02": ["S02"], "S03": ["S03"],
    "K01": ["C07", "C08"], "K02": ["E02"], "K03": ["K03"], "K04": ["K04"],
    "M01": ["P05"], "M02": ["M02"], "M03": ["M03"], "M04": ["M04"],
    "Q01": ["UQ01"], "Q02": ["UQ02"], "O01": ["O01"],
    "F01": ["F01"], "F02": ["F02"], "F03": ["F03"],
}
# library ID -> existing card that gets it as an extra name (only where the library ID is not already another card's ID)
ALIAS_NAMES = {
    "C07": ["k01"], "E02": ["k02", "!without trusting the device", "!device-independent", "!χωρίς να εμπιστευόμαστε τη συσκευή", "!trust each other's randomness"],
    "C06": ["c04", "!carry two bits", "!μεταφέρει δύο bit", "!δύο bits με ένα qubit"],
    "N09": ["!control a qubit with a pulse", "!ελέγχω ένα qubit με παλμό", "!qubit with a pulse"],
    "P05": ["!qubit sense something", "!qubit να αισθανθεί", "!sense something"],
    "B06": ["!what does a two-qubit gate do", "!τι κάνει μια πύλη δύο qubit"],
    "B05": ["!hand its state to another", "!state to another", "!δώσει την κατάστασή του"],
    "E03": ["!maximally entangled states", "!other bell states", "!άλλες μέγιστα συμπλεγμένες"],
    "E01": ["!classical coin pair", "!coin pair", "!ζευγάρι κλασικών νομισμάτων"],
    "S01": ["!as time passes", "!καθώς περνά ο χρόνος", "!quantum system do as time"],
}
PRIORITY = {"P1": ["B01", "B03", "E01", "E03", "K03", "C01", "C02", "K02", "M02", "S02", "F02", "K01"],
            "P2": ["B02", "B05", "B06", "B07", "E02", "E04", "C04", "S01", "M04", "F03", "O01"],
            "P3": ["B04", "B08", "C03", "C05", "S03", "M03", "K04", "Q01", "Q02"]}
# extra "what next" links from older cards into the new ones (each card keeps at most three)
EXTRA_CHOICES = {
    "B06": ("UB06", "Μπορώ να ελέγξω κάθε qubit χωριστά;", "Can I control each qubit separately?"),
    "E01": ("UE04", "Πώς επαληθεύω τη σύμπλεξη;", "How do I verify entanglement?"),
    "C08": ("K03", "Γιατί δεν αντιγράφεται ένα qubit;", "Why can't a qubit be copied?"),
    "P05": ("M02", "Βοηθά η σύμπλεξη έναν αισθητήρα;", "Does entanglement help a sensor?"),
    "S01": ("S02", "Υπολόγισε την ενέργεια του H₂", "Calculate the energy of H₂"),
    "C02": ("UC03", "Πώς βρίσκεται μια ιδιοτιμή;", "How is an eigenvalue found?"),
    "N04": ("UB05", "Μέτρησε μια κατάσταση: τομογραφία", "Measure a state: tomography"),
    "N03": ("F01", "Είναι αληθινή η σύμπλεξη στο NMR;", "Is entanglement real in NMR?"),
    "N05": ("UB04", "Πώς ανακτάται η φάση που χάθηκε;", "How is the lost phase recovered?"),
    "B02": ("F03", "Γιατί χάνεται η συμβολή όταν ξέρουμε τη διαδρομή;", "Why does interference vanish when we know the path?"),
    "M01": ("O01", "Πώς βοηθά στη βελτιστοποίηση;", "How does it help with optimisation?"),
    "N06": ("C05", "Μπορούμε να μετριάσουμε τον θόρυβο;", "Can we mitigate the noise?"),
    "E04": ("F02", "Τι είναι η συμφραζόμενη φύση (Peres–Mermin);", "What is contextuality (Peres–Mermin)?"),
}
UNIT = ("U7", "Χρήσεις ανά πυλώνα", "Use cases by pillar")
ORDER = ["UB06", "UB05", "UB04", "UE04", "F01", "K03", "M02", "M04", "M03", "S02", "S03", "F02", "F03", "UC03", "C05", "O01", "UQ02", "UQ01", "K04"]
