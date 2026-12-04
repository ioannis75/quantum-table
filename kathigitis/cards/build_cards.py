"""Source of the two-qubit card set. Run:  python cards/build_cards.py   -> cards/cards.json

Each card is what the small local model gets as its only context (plus the student's question), so every
card carries a ready short explanation in Greek and English (explain_el / explain_en, at most ~70 words),
a check question, an optional common misconception, a verbatim quote with its section of
I. Theodonis, «Από τα bits στα qubits» (EEF 2026), and a circuit. Expected probabilities are computed
here from the ideal simulator, never typed by hand.

Qubit order everywhere: Q0 = 1H, Q1 = 31P, kets written |Q0 Q1⟩ (as in the composer and Castor;
the paper's running text calls them q1 and q2).
Modes: H = runs on the machine, E = machine with the NMR entanglement caveat, S = simulator only,
K = knowledge card (no circuit).
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from engines import circuit as C, ideal  # noqa: E402
from circuit_svg import draw as draw_svg  # noqa: E402

PI = math.pi
SRC = "Θεοδώνης, «Από τα bits στα qubits», ΕΕΦ 2026"
TOUR = SRC + " · ξενάγηση SpinQ portal (/tour/)"
HW = ["aer", "nmr_twin", "spinq"]
SIM = ["aer"]
KNOW = ["aer", "nmr_twin"]

H = lambda q: {"g": "H", "q": q}
X = lambda q: {"g": "X", "q": q}
Z = lambda q: {"g": "Z", "q": q}
S_ = lambda q: {"g": "S", "q": q}
RX = lambda q, t: {"g": "RX", "q": q, "theta": t}
RY = lambda q, t: {"g": "RY", "q": q, "theta": t}
RZ = lambda q, t: {"g": "RZ", "q": q, "theta": t}
CN = lambda c=0, t=1: {"g": "CNOT", "c": c, "t": t}
CZ = {"g": "CZ"}
SWAP = {"g": "SWAP"}

NMR_CAVEAT_EL = ("«Για τόσο μικρό ε η φυσική κατάσταση του δείγματος είναι αποδεδειγμένα διαχωρίσιμη, χωρίς γνήσια "
                 "σύμπλεξη. Το NMR αναπαράγει πιστά τη δυναμική και τα μετρήσιμα μιας συμπλεγμένης κατάστασης, αλλά "
                 "μέσω του μικρού «ψευδοκαθαρού» μέρους.» (§9.4)")
ENSEMBLE_EL = "Το NMR δίνει απευθείας πιθανότητες (μέσος όρος ~10²⁰ μορίων), όχι μεμονωμένα 0 και 1 (§3.3, §9.5)."
REAL_EL = "Στο μηχάνημα οι τιμές δεν είναι ποτέ ακριβώς 0 ή 100%: ένα ιδανικό 100% μπορεί να φανεί ως ~90% (§10.4)."


def deutsch(f):
    c = [X(1), H(0), H(1)]
    c += {"0": [], "1": [X(1)], "x": [CN()], "nx": [CN(), X(1)]}[f]
    return c + [H(0), H(1)]


def grover(t, k=1):
    m = [X(i) for i in (0, 1) if t[i] == "0"]
    it = m + [CZ] + m + [H(0), H(1), X(0), X(1), CZ, X(0), X(1), H(0), H(1)]
    return [H(0), H(1)] + it * k


def chsh(x, y):
    ang = {"a": 0, "ap": 90, "b": 45, "bp": 135}
    return [H(0), CN(), RY(0, -math.radians(ang[x])), RY(1, -math.radians(ang[y]))]



def grover3(k=2):
    """Grover over 8 items, target |111>: H on all, then k x (oracle CCZ, diffusion)."""
    ccz = [H(2), {"g": "CCX", "c": [0, 1], "t": 2}, H(2)]
    diff = [H(0), H(1), H(2), X(0), X(1), X(2)] + ccz + [X(0), X(1), X(2), H(0), H(1), H(2)]
    return [H(0), H(1), H(2)] + (ccz + diff) * k

CARDS = [
    # ------------------------------------------------------------------ L0: from bits to one qubit
    # ---- Unit 1 "primer": read a circuit, core gates, rotations, two-qubit gates, measurement (own words, tied to the NMR)
    dict(id="B11", names=['!διαβάζω κύκλωμα', '!διάβασμα κυκλώματος', '!read a circuit', '!reading a circuit', 'circuit builder'], rung="L0", pillar="foundations", mode="H",
         title_el="Πώς διαβάζεται ένα κύκλωμα", title_en="How to read a circuit",
         question_el="Τι δείχνει η εικόνα ενός κβαντικού κυκλώματος;", question_en="What does the picture of a quantum circuit show?",
         keywords=["κύκλωμα", "circuit", "διαβάζω", "read", "γραμμή", "wire", "πύλη", "gate", "σχέδιο", "diagram", "composer", "συνταγή", "recipe", "από πού ξεκινώ", "where to start"],
         quote_el=None, explain_el="Ένα κύκλωμα διαβάζεται σαν συνταγή, από αριστερά προς τα δεξιά. Κάθε γραμμή είναι ένα qubit (Q0 = ¹H, Q1 = ³¹P), ο χρόνος τρέχει προς τα δεξιά, κάθε κουτί είναι μια πύλη και το M στο τέλος είναι η μέτρηση. Όλα ξεκινούν από |00⟩. Εδώ: H στο Q0 και μετά CNOT. Στο μηχάνημα η μέτρηση δίνει πιθανότητες από πολλά μόρια.",
         explain_en="A circuit reads like a recipe, left to right. Each line is a qubit (Q0 = ¹H, Q1 = ³¹P), time runs to the right, each box is a gate and the M at the end is the measurement. Everything starts from |00⟩. Here: H on Q0, then CNOT. On the machine the measurement gives probabilities from many molecules.",
         check_el="Πόσες γραμμές και πόσες πύλες έχει το κύκλωμα της εικόνας;", check_en="How many lines and how many gates does the circuit in the picture have?",
         misconception_el=None, circuit=[H(0), CN()], limit_el=ENSEMBLE_EL, engines=HW, next="B12"),
    dict(id="B12", names=['!πύλες x y z h', '!βασικές πύλες', '!core gates', '!πύλη y', '!y gate', '!πύλη z', '!z gate'], rung="L0", pillar="foundations", mode="H",
         title_el="Οι βασικές πύλες: X, Y, Z, H", title_en="The core gates: X, Y, Z, H",
         question_el="Τι κάνει καθεμία από τις τέσσερις βασικές πύλες;", question_en="What does each of the four core gates do?",
         keywords=["x", "y", "z", "h", "πύλες", "gates", "βασικές", "core", "pauli", "αναστροφή", "flip", "φάση", "phase", "ορατή", "visible", "μια πύλη"],
         quote_el=None, explain_el="Οι X και Y αναποδογυρίζουν το |0⟩ και διαφέρουν μόνο στη φάση, που δεν φαίνεται σε μια μέτρηση. Η H το βάζει στον ισημερινό, 50–50. Η Z δεν αλλάζει τίποτα ορατό από το |0⟩: αλλάζει τη φάση. Η φάση φαίνεται μόνο αν βάλεις H πριν και μετά: H, Z, H δίνει |1⟩ (P01).",
         explain_en="X and Y flip |0⟩ and differ only in phase, which a measurement cannot see. H puts it on the equator, 50–50. Z changes nothing visible from |0⟩: it changes the phase. Phase shows only if you put H before and after: H, Z, H gives |1⟩ (P01).",
         check_el="Γιατί η Z μόνη της δεν αλλάζει το αποτέλεσμα από το |0⟩;", check_en="Why does Z alone not change the result from |0⟩?",
         misconception_el="Ίδιο αποτέλεσμα μέτρησης δεν σημαίνει ίδια κατάσταση: η φάση μετράει όταν υπάρχει συμβολή.",
         circuit=[X(0)], variants={"X": [X(0)], "Y": [{"g": "Y", "q": 0}], "Z": [Z(0)], "H": [H(0)], "H, Z, H": [H(0), Z(0), H(0)]},
         limit_el=ENSEMBLE_EL, engines=HW, next="B13"),
    dict(id="B13", names=['!πύλες περιστροφής', '!rotation gates', '!rx ry rz', '!γωνία πύλης'], rung="L0", pillar="foundations", mode="H",
         title_el="Περιστροφές: Rx, Ry, Rz με όποια γωνία", title_en="Rotations: Rx, Ry, Rz by any angle",
         question_el="Πώς στρέφω ένα qubit όσο θέλω, όχι μόνο 180°;", question_en="How do I turn a qubit by any amount, not just 180°?",
         keywords=["rx", "ry", "rz", "περιστροφή", "rotation", "γωνία", "angle", "στροφή", "s", "t", "μισή", "quarter", "άξονας", "axis", "ενδιάμεση", "in between"],
         quote_el=None, explain_el="Οι Rx, Ry, Rz στρέφουν το βέλος της σφαίρας Bloch γύρω από έναν άξονα κατά όση γωνία ζητήσεις. Η Rx(180°) είναι η X. Οι S και T είναι μικρές στροφές γύρω από τον z. Στο NMR η γωνία των Rx και Ry είναι η διάρκεια του παλμού (N09). Μια Rz από μόνη της δεν φαίνεται, αλλά H, Rz, H γίνεται Rx.",
         explain_en="Rx, Ry, Rz turn the Bloch arrow about an axis by any angle you ask. Rx(180°) is X. S and T are small turns about z. In NMR the angle of Rx and Ry is the pulse length (N09). An Rz alone is not visible, but H, Rz, H becomes an Rx.",
         check_el="Τι πιθανότητα για |1⟩ δίνει η Rx(90°) από το |0⟩;", check_en="What probability of |1⟩ does Rx(90°) give from |0⟩?",
         misconception_el=None, circuit=[RX(0, PI / 2)],
         variants={"Rx 90°": [RX(0, PI / 2)], "Rx 180°": [RX(0, PI)], "Ry 90°": [RY(0, PI / 2)], "Rz 90°": [RZ(0, PI / 2)], "H, Rz 90°, H": [H(0), RZ(0, PI / 2), H(0)]},
         limit_el=ENSEMBLE_EL, engines=HW, next="B14"),
    dict(id="B14", names=['!πύλες δύο qubit', '!two-qubit gates', '!cnot cz swap'], rung="L0", pillar="foundations", mode="H",
         title_el="Πύλες δύο qubit: CNOT, CZ, SWAP", title_en="Two-qubit gates: CNOT, CZ, SWAP",
         question_el="Πώς δένω δύο qubit μεταξύ τους;", question_en="How do I tie two qubits together?",
         keywords=["cnot", "cz", "swap", "πύλες δύο qubit", "two-qubit gates", "ελεγχόμενη", "controlled", "έλεγχος", "control", "στόχος", "target", "δύο qubit", "two qubits"],
         quote_el=None, explain_el="Οι πύλες δύο qubit δένουν τα qubit. Η CNOT αναποδογυρίζει το Q1 μόνο αν το Q0 είναι 1. Η CZ αλλάζει μόνο τη φάση του |11⟩. Η SWAP ανταλλάσσει τα δύο qubit. Η H, CZ, H στο Q1 κάνει CNOT (P02). Στο NMR η δύναμή τους είναι η σύζευξη J ανάμεσα στους δύο πυρήνες (N02).",
         explain_en="Two-qubit gates tie the qubits together. CNOT flips Q1 only if Q0 is 1. CZ changes only the phase of |11⟩. SWAP exchanges the two qubits. H, CZ, H on Q1 makes a CNOT (P02). In NMR their strength is the J coupling between the two nuclei (N02).",
         check_el="Τι δίνει η CNOT όταν το Q0 είναι 0;", check_en="What does CNOT give when Q0 is 0?",
         misconception_el=None, circuit=[X(0), CN()],
         variants={"CNOT από |10⟩": [X(0), CN()], "CNOT από |00⟩": [CN()], "H, CZ, H στο Q1 από |10⟩": [X(0), H(1), CZ, H(1)], "SWAP από |10⟩": [X(0), SWAP]},
         limit_el="Στο NMR η SWAP κοστίζει τρεις πύλες CNOT σε παλμούς (B05).", engines=HW, next="B15"),
    dict(id="B15", names=['!μέτρηση και αποτελέσματα', '!measurement and results', '!reading results', '!shots'], rung="L0", pillar="foundations", mode="H",
         title_el="Μέτρηση και ανάγνωση αποτελεσμάτων", title_en="Measurement and reading results",
         question_el="Πώς διαβάζω το αποτέλεσμα, και τι είναι τα shots;", question_en="How do I read the result, and what are shots?",
         keywords=["μέτρηση", "measurement", "shots", "αποτελέσματα", "results", "ραβδόγραμμα", "histogram", "counts", "πιθανότητες", "probabilities", "τρεμοπαίζει", "noisy", "διάβασμα", "readout", "ανάγνωση"],
         quote_el=None, explain_el="Μια μέτρηση δίνει ένα κλασικό αποτέλεσμα και χαλά την υπέρθεση. Στον προσομοιωτή τρέχεις το κύκλωμα πολλές φορές (shots) και μετράς πόσες φορές βγήκε κάθε αποτέλεσμα. Στο NMR δεν υπάρχουν shots: το πηνίο δίνει απευθείας τον μέσο όρο όλων των μορίων. Και στις δύο περιπτώσεις διαβάζεις ραβδόγραμμα πιθανοτήτων.",
         explain_en="A measurement gives one classical outcome and spoils the superposition. On the simulator you run the circuit many times (shots) and count how often each outcome appears. In NMR there are no shots: the coil gives the average over all molecules directly. In both cases you read a bar chart of probabilities.",
         check_el="Γιατί με 10 shots το 50% δεν βγαίνει ακριβώς 5 και 5;", check_en="Why do 10 shots not give exactly 5 and 5 for a 50% outcome?",
         misconception_el=None, circuit=[H(0)], variants={"H στο Q0": [H(0)], "Bell: H και CNOT": [H(0), CN()]},
         limit_el=ENSEMBLE_EL + " " + REAL_EL, engines=HW, next="B00"),
    dict(id="B10", names=['bits', 'λογικές πύλες', 'logic gates'], rung="L0", pillar="foundations", mode="K",
         title_el="Bits και λογικές πύλες", title_en="Bits and logic gates",
         question_el="Τι κάνει ένας κλασικός υπολογιστής με τα 0 και 1;", question_en="What does a classical computer do with 0s and 1s?",
         keywords=["bit", "bits", "δυαδικ", "binary", "λογικές πύλες", "logic gate", "and", "or", "nand", "boole", "πίνακας αληθείας", "truth table", "κλασικ", "classical computer", "ημιαθροιστ", "half adder", "τρανζίστορ", "transistor"],
         quote_el="«Κάθε ψηφιακός υπολογιστής […] κάνει στο βάθος ένα πράγμα: μετατρέπει σειρές από 0 και 1 σε άλλες σειρές από 0 και 1, με ελάχιστους απλούς κανόνες.» (§2)",
         explain_el="Ένα bit είναι η απάντηση σε ένα «ναι ή όχι»: 0 ή 1. Οι λογικές πύλες (AND, OR, XOR, NOT) αλλάζουν bits με απλούς κανόνες, τον πίνακα αληθείας. Με n bits υπάρχουν 2ⁿ συνδυασμοί, αλλά ο καταχωρητής κρατά κάθε στιγμή μόνο έναν. Αυτό το «έναν κάθε φορά» είναι που αλλάζει με τα qubit.",
         explain_en="A bit answers a yes/no question: 0 or 1. Logic gates (AND, OR, XOR, NOT) change bits by simple rules, their truth table. With n bits there are 2ⁿ combinations, but a register holds only one at a time. That 'one at a time' is what changes with qubits.",
         check_el="Πόσους συνδυασμούς έχουν 3 bits, και πόσους κρατά ο καταχωρητής κάθε στιγμή;", check_en="How many combinations do 3 bits have, and how many does a register hold at once?",
         misconception_el=None, circuit=[], engines=KNOW, next="B00"),
    dict(id="B00", names=['υπέρθεση', 'επαλληλία', 'superposition'], rung="L0", pillar="foundations", mode="H",
         title_el="Υπέρθεση με μία πύλη H", title_en="Superposition with one H gate",
         question_el="Τι σημαίνει ότι ένα qubit είναι «και 0 και 1»;", question_en="What does it mean for a qubit to be 'both 0 and 1'?",
         keywords=["υπέρθεση", "επαλληλία", "superposition", "hadamard", "qubit", "νόμισμα", "coin", "και 0 και 1", "both 0 and 1", "αρχή", "start", "begin", "basics", "βασικά", "τι είναι το qubit", "what is a qubit"],
         quote_el="«Το qubit είναι ένα bit που, μέχρι να το μετρήσουμε, μπορεί να βρίσκεται σε επαλληλία (υπέρθεση) του 0 και του 1. Η μέτρηση όμως δίνει πάντα ένα κλασικό 0 ή 1, με πιθανότητες που ορίζει η κατάσταση.» (§3)",
         explain_el="Η πύλη H παίρνει το |0⟩ και το κάνει (|0⟩ + |1⟩)/√2: το βέλος του qubit πάει από τον πόλο στον ισημερινό της σφαίρας Bloch. Μια μέτρηση δίνει 0 ή 1 με 50% το καθένα, σαν νόμισμα. Η διαφορά από το νόμισμα φαίνεται αν βάλεις δεύτερη H (κάρτα B02).",
         explain_en="The H gate turns |0⟩ into (|0⟩ + |1⟩)/√2: the qubit's arrow moves from the pole to the equator of the Bloch sphere. A measurement gives 0 or 1 with 50% each, like a coin. The difference from a coin shows when you add a second H (card B02).",
         check_el="Τι περιμένεις αν βάλεις και δεύτερη H στο ίδιο qubit;", check_en="What do you expect if you add a second H on the same qubit?",
         misconception_el="Δεν «είναι και τα δύο ταυτόχρονα» με την καθημερινή έννοια· έχει δύο πλάτη που μπορούν να συμβάλλουν.",
         circuit=[H(0)], limit_el=ENSEMBLE_EL, engines=HW, next="B02"),
    dict(id="B07", names=['πύλη x', 'x gate', 'σειρά των qubit', 'qubit order'], rung="L0", pillar="foundations", mode="H",
         title_el="Πύλη X και σειρά των qubit", title_en="X gate and qubit order",
         question_el="Πώς αναποδογυρίζω ένα qubit και ποιο qubit γράφεται πρώτο;", question_en="How do I flip a qubit, and which qubit is written first?",
         keywords=["x", "not", "αναστροφή", "αναποδογυρ", "flip", "σειρά", "order", "q0", "q1", "1h", "31p", "υδρογόνο", "φώσφορος", "hydrogen", "phosphorus", "comes first", "πρώτο"],
         quote_el="«Η X αντιστρέφει το qubit: X|0⟩ = |1⟩ και X|1⟩ = |0⟩. […] Στη σφαίρα Bloch είναι στροφή 180° γύρω από τον άξονα x, και δύο διαδοχικές X αναιρούν η μία την άλλη.» (§4.2)",
         explain_el="Η X είναι το κβαντικό NOT: |0⟩ ↔ |1⟩. Στο NMR είναι παλμός 180°. Στο μηχάνημα το Q0 είναι ο πυρήνας ¹H και το Q1 ο ³¹P, και η κατάσταση γράφεται |Q0 Q1⟩. Άρα X στο Q0 δίνει |10⟩, ενώ X στο Q1 δίνει |01⟩.",
         explain_en="X is the quantum NOT: |0⟩ ↔ |1⟩. In NMR it is a 180° pulse. On the machine Q0 is the ¹H nucleus and Q1 the ³¹P, and states are written |Q0 Q1⟩. So X on Q0 gives |10⟩, while X on Q1 gives |01⟩.",
         check_el="Τι βγαίνει αν βάλεις X και στα δύο qubit;", check_en="What comes out if you put X on both qubits?",
         misconception_el=None, circuit=[X(0)], variants={"X στο Q0": [X(0)], "X στο Q1": [X(1)], "X και στα δύο": [X(0), X(1)]},
         limit_el="Η αρχική |00⟩ είναι ψευδοκαθαρή κατάσταση (§9.4).", engines=HW, next="B06"),
    dict(id="B02", names=['δύο h', 'two h', 'h twice', 'h δύο φορές'], rung="L0", pillar="foundations", mode="H",
         title_el="H δύο φορές: το νόμισμα που θυμάται", title_en="H twice: the coin that remembers",
         question_el="Γιατί δύο H στη σειρά δίνουν πάλι 0;", question_en="Why do two H gates in a row give 0 again?",
         keywords=["συμβολή", "interference", "δύο h", "two h", "hh", "h δύο φορές", "h twice", "καταστροφική", "destructive", "θυμάται", "remembers", "διπλή σχισμή", "double slit"],
         quote_el="«Ένα κανονικό νόμισμα που ρίχνεται δύο φορές μένει τυχαίο· το «κβαντικό νόμισμα» επιστρέφει με βεβαιότητα εκεί που ξεκίνησε […] Οι δύο «δρόμοι» προς το |1⟩ έχουν αντίθετα πρόσημα και αλληλοαναιρούνται.» (§5.1)",
         explain_el="Μετά την πρώτη H έχουμε 50% – 50%. Η δεύτερη H στέλνει το |0⟩ στο |+⟩ και το |1⟩ στο |−⟩. Οι δύο δρόμοι προς το |1⟩ έχουν αντίθετα πρόσημα και αλληλοαναιρούνται, ενώ οι δρόμοι προς το |0⟩ προστίθενται. Αποτέλεσμα: |0⟩ με βεβαιότητα. Αυτή είναι η συμβολή, το «καύσιμο» κάθε κβαντικού αλγορίθμου.",
         explain_en="After the first H it is 50/50. The second H sends |0⟩ to |+⟩ and |1⟩ to |−⟩. The two paths to |1⟩ have opposite signs and cancel, while the paths to |0⟩ add up. Result: |0⟩ for certain. This is interference, the fuel of every quantum algorithm.",
         check_el="Ένα κλασικό νόμισμα που ρίχνεται δύο φορές: τι πιθανότητες δίνει;", check_en="A classical coin tossed twice: what probabilities does it give?",
         misconception_el="Η υπέρθεση δεν είναι απλή άγνοια (κλασική τυχαιότητα): η κλασική τυχαιότητα δεν αναιρείται με δεύτερη ρίψη.",
         circuit=[H(0), H(0)], limit_el=REAL_EL, engines=HW, next="B03"),
    dict(id="B03", names=['75%', 'πλάτη πιθανότητας', 'amplitudes'], rung="L0", pillar="foundations", mode="H",
         title_el="Πλάτη και πιθανότητες: 75% – 25%", title_en="Amplitudes and probabilities: 75% – 25%",
         question_el="Πώς φτιάχνω ένα qubit που δίνει 0 με 75%;", question_en="How do I make a qubit that gives 0 with 75%?",
         keywords=["πλάτος", "πλάτη", "amplitude", "πιθανότητα", "probability", "75", "25", "μέτρηση", "measurement", "ry", "|α|2", "born", "ensemble", "σύνολο", "shots"],
         quote_el="«Οι αριθμοί α και β λέγονται πλάτη πιθανότητας. Η μέτρηση δίνει 0 με πιθανότητα |α|² και 1 με πιθανότητα |β|². […] για α = √3/2 και β = 1/2 παίρνουμε 75% – 25%.» (§3.1)",
         explain_el="Η κατάσταση α|0⟩ + β|1⟩ δίνει 0 με πιθανότητα |α|² και 1 με |β|². Μια στροφή Ry(θ) από το |0⟩ δίνει α = cos(θ/2), β = sin(θ/2). Για θ = 60° παίρνουμε α = √3/2, β = 1/2, δηλαδή 75% – 25%. Στο NMR δεν μετράμε shot-shot: το όργανο δίνει απευθείας τον μέσο όρο όλων των μορίων.",
         explain_en="The state α|0⟩ + β|1⟩ gives 0 with probability |α|² and 1 with |β|². A rotation Ry(θ) from |0⟩ gives α = cos(θ/2), β = sin(θ/2). For θ = 60° we get α = √3/2, β = 1/2, i.e. 75% – 25%. NMR does not count shots: the instrument directly returns the average over all molecules.",
         check_el="Ποια γωνία θ δίνει 50% – 50%;", check_en="Which angle θ gives 50% – 50%?",
         misconception_el=None, circuit=[RY(0, PI / 3)],
         variants={"θ = 60°": [RY(0, PI / 3)], "θ = 90°": [RY(0, PI / 2)], "θ = 120°": [RY(0, 2 * PI / 3)], "θ = 180°": [RY(0, PI)]},
         limit_el=ENSEMBLE_EL, engines=HW, next="B04"),
    dict(id="B04", names=['bloch'], rung="L0", pillar="foundations", mode="H",
         title_el="Η σφαίρα Bloch: Rx ή Ry;", title_en="The Bloch sphere: Rx or Ry?",
         question_el="Τι δείχνει η σφαίρα Bloch που δεν δείχνει η μέτρηση;", question_en="What does the Bloch sphere show that a measurement does not?",
         keywords=["bloch", "σφαίρα", "sphere", "rx", "στροφή", "rotation", "γεωγραφικό", "latitude", "longitude", "φάση", "βέλος", "arrow", "μαγνήτιση", "magnetisation"],
         quote_el="«Κάθε κατάσταση ενός qubit αντιστοιχεί σε ένα σημείο πάνω σε μια σφαίρα […] Η απόσταση από τον βόρειο πόλο […] ορίζει τις πιθανότητες και το γεωγραφικό μήκος τη φάση.» (§3.2)",
         explain_el="Κάθε κατάσταση ενός qubit είναι ένα σημείο στη σφαίρα Bloch: το «γεωγραφικό πλάτος» δίνει τις πιθανότητες και το «μήκος» τη φάση. Rx(90°) και Ry(90°) φέρνουν το βέλος σε διαφορετικά σημεία του ισημερινού, αλλά και τα δύο δίνουν 50% – 50%. Στο NMR το βέλος είναι η μαγνήτιση των πυρήνων και οι πύλες είναι στροφές της.",
         explain_en="Every one-qubit state is a point on the Bloch sphere: 'latitude' sets the probabilities and 'longitude' the phase. Rx(90°) and Ry(90°) put the arrow at different points of the equator, yet both give 50/50. In NMR the arrow is the nuclear magnetisation and gates are rotations of it.",
         check_el="Πώς θα ξεχώριζες πειραματικά το Rx(90°) από το Ry(90°);", check_en="How would you tell Rx(90°) from Ry(90°) in an experiment?",
         misconception_el=None, circuit=[RY(0, PI / 2)], variants={"Ry(90°)": [RY(0, PI / 2)], "Rx(90°)": [RX(0, PI / 2)]},
         limit_el="Για δύο συμπλεγμένα qubit η εικόνα της σφαίρας δεν αρκεί (§3.2).", engines=HW, next="B07"),
    # ------------------------------------------------------------------ L1: two qubits, CNOT, entanglement, phase
    dict(id="B06", names=['cnot', 'cx'], rung="L1", pillar="foundations", mode="H",
         title_el="CNOT: το αναστρέψιμο XOR", title_en="CNOT: the reversible XOR",
         question_el="Τι κάνει η CNOT στις τέσσερις καταστάσεις βάσης;", question_en="What does CNOT do to the four basis states?",
         keywords=["cnot", "cx", "controlled-not", "ελεγχόμενη", "control", "target", "xor", "αναστρέψιμ", "reversible", "πίνακας αληθείας cnot", "landauer", "αντιγραφ", "copy"],
         quote_el="«Αν το control είναι 1, το target αντιστρέφεται· αν είναι 0, δεν γίνεται τίποτα. Συνοπτικά: |x, y⟩ → |x, y ⊕ x⟩.» (§4.3)",
         explain_el="Η CNOT έχει control και target. Αν το control είναι 1, αντιστρέφει το target· αλλιώς δεν κάνει τίποτα. Το νέο target είναι το XOR των δύο, αλλά κρατάμε και το control, άρα από την έξοδο ξαναβρίσκουμε την είσοδο: η πύλη είναι αναστρέψιμη. Δοκίμασε τις τέσσερις εισόδους 00, 01, 10, 11.",
         explain_en="CNOT has a control and a target. If the control is 1 it flips the target, otherwise it does nothing. The new target is the XOR of the two, but the control is kept, so the input can be recovered from the output: the gate is reversible. Try the four inputs 00, 01, 10, 11.",
         check_el="Αν βάλεις δύο CNOT στη σειρά, τι παίρνεις;", check_en="If you apply two CNOTs in a row, what do you get?",
         misconception_el="Με control σε υπέρθεση η CNOT δεν «αντιγράφει» το qubit: φτιάχνει σύμπλεξη (B01).",
         circuit=[X(0), CN()], variants={"είσοδος 00": [CN()], "είσοδος 01": [X(1), CN()], "είσοδος 10": [X(0), CN()], "είσοδος 11": [X(0), X(1), CN()]},
         limit_el="Η CNOT διαρκεί ~0,8 ms, πολλές φορές περισσότερο από μια πύλη ενός qubit: είναι η κύρια πηγή σφαλμάτων (§9.3).", engines=HW, next="B08"),
    dict(id="B08", names=['αναστρέψιμ', 'reversible', 'landauer'], rung="L1", pillar="foundations", mode="H",
         title_el="Δύο CNOT αναιρούν η μία την άλλη", title_en="Two CNOTs undo each other",
         question_el="Τι σημαίνει ότι οι κβαντικές πύλες είναι αναστρέψιμες;", question_en="What does it mean that quantum gates are reversible?",
         keywords=["αναστρέψιμ", "reversible", "αντίστροφ", "inverse", "μοναδιαί", "unitary", "landauer", "bennett", "kt ln2", "πληροφορία", "information", "δύο cnot", "two cnot"],
         quote_el="«Η χρονική εξέλιξη ενός κλειστού συστήματος (όσο δεν το μετράμε) είναι πάντα αναστρέψιμη. Άρα κάθε κβαντική πύλη πρέπει να έχει όσες εξόδους έχει και εισόδους και να μην χάνει πληροφορία.» (§4.1)",
         explain_el="Μια κβαντική πύλη δεν χάνει ποτέ πληροφορία: από την έξοδο ξαναβρίσκεις την είσοδο. Η CNOT είναι το αντίστροφο του εαυτού της, οπότε δύο CNOT δίνουν πάλι την αρχική κατάσταση. Η AND, αντίθετα, «ξεχνά» και κατά τον Landauer κοστίζει τουλάχιστον kT ln2 θερμότητα ανά σβησμένο bit.",
         explain_en="A quantum gate never loses information: the input can be recovered from the output. CNOT is its own inverse, so two CNOTs give back the starting state. AND, by contrast, forgets, and by Landauer's principle costs at least kT ln2 of heat per erased bit.",
         check_el="Ποια άλλη πύλη που ξέρεις είναι αντίστροφη του εαυτού της;", check_en="Which other gate you know is its own inverse?",
         misconception_el=None, circuit=[X(0), CN(), CN()], limit_el=REAL_EL, engines=HW, next="B01"),
    dict(id="B01", names=['bell'], rung="L1", pillar="foundations", mode="E",
         title_el="Κατάσταση Bell |Φ⁺⟩", title_en="Bell state |Φ+⟩",
         question_el="Πώς φτιάχνω δύο συμπλεγμένα qubit;", question_en="How do I make two entangled qubits?",
         keywords=["bell", "σύμπλεξη", "εμπλοκή", "διεμπλοκή", "entangle", "entanglement", "entangled", "συσχέτιση", "correlation", "φ+", "phi+", "συμπλεγμέν"],
         quote_el="«Η |Φ+⟩ δεν γράφεται ως «κατάσταση του q1» επί «κατάσταση του q2». […] Κανένα από τα δύο qubits δεν έχει δική του κατάσταση· κατάσταση έχει μόνο το ζεύγος.» (§5.3)",
         explain_el="Δύο πύλες αρκούν: H στο Q0 και μετά CNOT. Η H δίνει (|00⟩ + |10⟩)/√2 και η CNOT κάνει το |10⟩ σε |11⟩, οπότε παίρνουμε (|00⟩ + |11⟩)/√2. Μετράμε μόνο 00 ή 11, με 50% το καθένα. Κανένα qubit δεν έχει δική του κατάσταση: κατάσταση έχει μόνο το ζεύγος.",
         explain_en="Two gates are enough: H on Q0, then CNOT. H gives (|00⟩ + |10⟩)/√2 and CNOT turns |10⟩ into |11⟩, giving (|00⟩ + |11⟩)/√2. We only ever see 00 or 11, 50% each. Neither qubit has a state of its own: only the pair does.",
         check_el="Η συσχέτιση 00/11 αρκεί για να αποδείξει σύμπλεξη; Γιατί;", check_en="Is the 00/11 correlation enough to prove entanglement? Why?",
         misconception_el="Η τέλεια συσχέτιση μόνη της δεν αποδεικνύει τίποτα κβαντικό: δύο φάκελοι με ίδιο χρώμα κάρτας κάνουν το ίδιο (E01).",
         circuit=[H(0), CN()], limit_el=NMR_CAVEAT_EL, engines=HW, next="E01"),
    dict(id="E01", names=['κλασικό μείγμα', 'classical mixture', 'μείγμα'], rung="L1", pillar="foundations", mode="E",
         title_el="Bell σε δεύτερη βάση: H και στα δύο", title_en="Bell in a second basis: H on both",
         question_el="Πώς ξεχωρίζω τη σύμπλεξη από ένα κλασικό μείγμα;", question_en="How do I tell entanglement from a classical mixture?",
         keywords=["βάση", "basis", "μείγμα", "mixture", "witness", "μάρτυρας", "κλασικό μείγμα", "classical mixture", "απόδειξη", "proof", "πίνακας πυκνότητας", "density matrix", "συνοχές", "coherences", "τομογραφ"],
         quote_el="«Αν εφαρμόσουμε H και στα δύο qubits πριν τη μέτρηση, η |Φ+⟩ δίνει ξανά μόνο 00 και 11. Ένα κλασικό «μείγμα» (μισές φορές 00, μισές 11) θα έδινε και τα τέσσερα αποτελέσματα με 25% το καθένα.» (§5.3)",
         explain_el="Ένα κλασικό μείγμα (μισές φορές 00, μισές 11) και η |Φ⁺⟩ δίνουν τα ίδια 50% – 50%. Αν όμως βάλεις H και στα δύο qubit πριν τη μέτρηση, η |Φ⁺⟩ δίνει πάλι μόνο 00 και 11, ενώ το μείγμα θα έδινε 25% στο καθένα. Στον πίνακα πυκνότητας η διαφορά είναι οι συνοχές ρ₀₀,₁₁ = ½.",
         explain_en="A classical mixture (half 00, half 11) and |Φ+⟩ both give 50/50. But apply H to both qubits before measuring: |Φ+⟩ again gives only 00 and 11, while the mixture would give 25% each. In the density matrix the difference is the coherences ρ00,11 = ½.",
         check_el="Τι θα έδειχνε ο πίνακας πυκνότητας για το κλασικό μείγμα;", check_en="What would the density matrix show for the classical mixture?",
         misconception_el=None, circuit=[H(0), CN(), H(0), H(1)], limit_el=NMR_CAVEAT_EL, engines=HW, next="E03"),
    dict(id="E03", names=['!φ⁻', '!ψ⁺', '!ψ⁻', '!φ−', '!ψ−', '!ψ+', '|φ−⟩', '|ψ+⟩', 'φ-', 'ψ+', 'ψ-', 'τέσσερις καταστάσεις bell', 'four bell states', 'φ⁻', 'ψ⁺', 'ψ⁻'], rung="L1", pillar="foundations", mode="E",
         title_el="Οι τέσσερις καταστάσεις Bell", title_en="The four Bell states",
         question_el="Πώς φτιάχνω τις |Φ⁻⟩, |Ψ⁺⟩ και |Ψ⁻⟩;", question_en="How do I make |Φ−⟩, |Ψ+⟩ and |Ψ−⟩?",
         keywords=["φ-", "ψ+", "ψ-", "psi", "phi-", "τέσσερις καταστάσεις bell", "four bell states", "singlet", "μονήρη", "βάση bell", "bell basis"],
         quote_el="«Οι άλλες τρεις προκύπτουν αν ξεκινήσουμε από |01⟩, |10⟩ ή |11⟩ (προσθέτοντας πύλες X στην αρχή).» (§5.2)",
         explain_el="Το ίδιο κύκλωμα H + CNOT με διαφορετική αρχή δίνει και τις τέσσερις: από |00⟩ τη |Φ⁺⟩, από |10⟩ τη |Φ⁻⟩ = (|00⟩ − |11⟩)/√2, από |01⟩ τη |Ψ⁺⟩ = (|01⟩ + |10⟩)/√2 και από |11⟩ τη |Ψ⁻⟩. Οι Φ και οι Ψ ξεχωρίζουν στη μέτρηση· το πρόσημο ± φαίνεται μόνο σε άλλη βάση.",
         explain_en="The same H + CNOT circuit with different starts gives all four: from |00⟩ |Φ+⟩, from |10⟩ |Φ−⟩ = (|00⟩ − |11⟩)/√2, from |01⟩ |Ψ+⟩ = (|01⟩ + |10⟩)/√2, and from |11⟩ |Ψ−⟩. Φ and Ψ differ in the measurement; the ± sign shows only in another basis.",
         check_el="Πώς θα ξεχώριζες τη |Φ⁺⟩ από τη |Φ⁻⟩ πειραματικά;", check_en="How would you tell |Φ+⟩ from |Φ−⟩ experimentally?",
         misconception_el=None, circuit=[X(1), H(0), CN()],
         variants={"|Φ⁺⟩": [H(0), CN()], "|Φ⁻⟩": [X(0), H(0), CN()], "|Ψ⁺⟩": [X(1), H(0), CN()], "|Ψ⁻⟩": [X(0), X(1), H(0), CN()]},
         limit_el=NMR_CAVEAT_EL, engines=HW, next="E04"),
    dict(id="E04", names=['!ποια από τις τέσσερις', '!which of the four', 'μέτρηση bell', 'bell measurement', 'βάση bell', 'bell basis'], rung="L1", pillar="foundations", mode="E",
         title_el="Ξε-σύμπλεξη: μέτρηση στη βάση Bell", title_en="Un-entangling: measuring in the Bell basis",
         question_el="Πώς καταλαβαίνω ποια από τις τέσσερις καταστάσεις Bell έχω;", question_en="How do I find out which of the four Bell states I have?",
         keywords=["μέτρηση bell", "bell measurement", "ξεμπλέκω", "disentangle", "αντίστροφο κύκλωμα", "inverse circuit", "αποκωδικοποίηση", "decode", "βάση bell"],
         quote_el="«Δύο διαδοχικές CNOT επαναφέρουν την αρχική κατάσταση.» (§4.3)",
         explain_el="Επειδή οι πύλες είναι αναστρέψιμες, τρέχουμε το κύκλωμα Bell ανάποδα: CNOT και μετά H στο Q0. Κάθε κατάσταση Bell γυρίζει τότε σε μία κλασική κατάσταση (00, 10, 01 ή 11), που διαβάζεται με βεβαιότητα. Έτσι «μετράμε στη βάση Bell» με μια συνηθισμένη μέτρηση.",
         explain_en="Because gates are reversible, we run the Bell circuit backwards: CNOT, then H on Q0. Each Bell state then returns to one classical state (00, 10, 01 or 11), read with certainty. This is how we 'measure in the Bell basis' with an ordinary measurement.",
         check_el="Σε ποια κλασική κατάσταση γυρίζει η |Ψ⁺⟩;", check_en="Which classical state does |Ψ+⟩ return to?",
         misconception_el=None, circuit=[H(0), CN(), CN(), H(0)],
         variants={"από |Φ⁺⟩": [H(0), CN(), CN(), H(0)], "από |Φ⁻⟩": [X(0), H(0), CN(), CN(), H(0)], "από |Ψ⁺⟩": [X(1), H(0), CN(), CN(), H(0)], "από |Ψ⁻⟩": [X(0), X(1), H(0), CN(), CN(), H(0)]},
         limit_el=NMR_CAVEAT_EL, engines=HW, next="C06"),
    dict(id="P01", names=['φάση', 'phase', 'hzh'], rung="L1", pillar="foundations", mode="H",
         title_el="Η φάση γίνεται μετρήσιμη: H, Z, H", title_en="Making phase measurable: H, Z, H",
         question_el="Αφού η Z δεν αλλάζει πιθανότητες, πώς τη βλέπω;", question_en="Z changes no probability, so how do I see it?",
         keywords=["φάση", "phase", "z", "πύλη z", "z gate", "πρόσημο", "sign", "hzh", "αόρατη", "invisible"],
         quote_el="«Η τέταρτη γραμμή του Πίνακα 4 είναι ο πυρήνας όλου του άρθρου: μια αόρατη αλλαγή προσήμου μετατρέπεται σε βέβαιο μετρήσιμο αποτέλεσμα.» (§6.1)",
         explain_el="Η Z αφήνει το |0⟩ και βάζει «−» στο |1⟩: μόνη της δεν αλλάζει καμία πιθανότητα. Σε σάντουιτς H, Z, H όμως το |+⟩ γίνεται |−⟩ και η τελική H το στέλνει στο |1⟩ με βεβαιότητα. Ισχύει HZH = X: μια αόρατη αλλαγή προσήμου έγινε μετρήσιμο αποτέλεσμα.",
         explain_en="Z leaves |0⟩ alone and puts a minus sign on |1⟩: on its own it changes no probability. In an H, Z, H sandwich, however, |+⟩ becomes |−⟩ and the final H sends it to |1⟩ for certain. HZH = X: an invisible sign change became a measurable result.",
         check_el="Τι δίνει το H, H χωρίς τη Z στη μέση;", check_en="What does H, H give without the Z in the middle?",
         misconception_el="Η φάση δεν είναι «τίποτα» επειδή δεν φαίνεται σε μία μέτρηση· καθορίζει τη συμβολή.",
         circuit=[H(0), Z(0), H(0)], variants={"Z μόνη": [Z(0)], "X, Z": [X(0), Z(0)], "H, H": [H(0), H(0)], "H, Z, H": [H(0), Z(0), H(0)]},
         limit_el="Στο NMR οι Z είναι εικονικές στροφές μηδενικής διάρκειας (§9.3).", engines=HW, next="P04"),
    dict(id="P04", names=['!s και t', '!s and t', 'πύλη s', 'πύλη t', 's gate', 't gate'], rung="L1", pillar="foundations", mode="H",
         title_el="Πύλες S και T: κομμάτια της Z", title_en="S and T gates: pieces of Z",
         question_el="Τι είναι οι πύλες S και T;", question_en="What are the S and T gates?",
         keywords=["s gate", "πύλη s", "t gate", "πύλη t", "sdg", "tdg", "τέταρτο", "quarter", "π/2", "π/4", "κλάσμα φάσης"],
         quote_el="«Η φάση είναι η «αόρατη» πληροφορία του qubit: δεν φαίνεται σε μία μέτρηση, αλλά καθορίζει την έκβαση της συμβολής.» (§6)",
         explain_el="Η Z γυρίζει τη φάση του |1⟩ κατά 180°. Η S είναι μισή Z (90°) και η T μισή S (45°). Άρα S·S = Z και T·T = S. Μέσα σε σάντουιτς H…H, δύο S δίνουν |1⟩ με βεβαιότητα, όπως η Z, ενώ μία S δίνει 50% – 50%.",
         explain_en="Z turns the phase of |1⟩ by 180°. S is half a Z (90°) and T half an S (45°). So S·S = Z and T·T = S. Inside an H…H sandwich, two S gates give |1⟩ for certain, like Z, while one S gives 50/50.",
         check_el="Πόσες T χρειάζονται για να φτιάξεις μια Z;", check_en="How many T gates make a Z?",
         misconception_el=None, circuit=[H(0), S_(0), S_(0), H(0)],
         variants={"H, S, H": [H(0), S_(0), H(0)], "H, S, S, H": [H(0), S_(0), S_(0), H(0)], "H, T×4, H": [H(0)] + [{"g": "T", "q": 0}] * 4 + [H(0)]},
         limit_el="Στο NMR οι S, T είναι εικονικές στροφές z, χωρίς διάρκεια (§9.3).", engines=HW, next="P05"),
    dict(id="P05", names=['!άγνωστη φάση', '!unknown phase', 'φάση σε πιθανότητα', 'phase into a probability', '!ramsey', 'συμβολόμετρο', 'interferometer', 'αισθητήρ', 'sensor'], rung="L1", pillar="sensing", mode="H",
         title_el="Συμβολόμετρο φάσης: H, Rz(φ), H", title_en="Phase interferometer: H, Rz(φ), H",
         question_el="Πώς μετατρέπω μια άγνωστη φάση σε πιθανότητα;", question_en="How do I turn an unknown phase into a probability?",
         keywords=["rz", "ramsey", "συμβολόμετρο", "interferometer", "μέτρηση φάσης", "phase estimation", "αισθητήρας", "sensor", "sensing", "μετάπτωση", "precession", "μαγνητόμετρο", "magnetometer"],
         quote_el="«Οι αλγόριθμοι Deutsch και Grover γράφουν την απάντηση πρώτα σε ένα πρόσημο και μετά τη μετατρέπουν σε μετρήσιμο αποτέλεσμα.» (§6)",
         explain_el="Βάζουμε το qubit σε υπέρθεση με H, του δίνουμε φάση φ με Rz(φ) και το ξαναπερνάμε από H. Η πιθανότητα του 1 είναι sin²(φ/2): 0 για φ = 0, 50% για φ = 90°, 100% για φ = 180°. Έτσι μετράμε φάσεις, η ιδέα πίσω από τους κβαντικούς αισθητήρες (Ramsey).",
         explain_en="Put the qubit in superposition with H, give it a phase φ with Rz(φ), then apply H again. The probability of 1 is sin²(φ/2): 0 for φ = 0, 50% for φ = 90°, 100% for φ = 180°. This is how phases are measured, the idea behind quantum sensors (Ramsey).",
         check_el="Ποια φ δίνει 25% στο 1;", check_en="Which φ gives 25% for 1?",
         misconception_el=None, circuit=[H(0), RZ(0, PI / 2), H(0)],
         variants={"φ = 0°": [H(0), RZ(0, 0.0), H(0)], "φ = 60°": [H(0), RZ(0, PI / 3), H(0)], "φ = 90°": [H(0), RZ(0, PI / 2), H(0)], "φ = 180°": [H(0), RZ(0, PI), H(0)]},
         limit_el="Στο μηχάνημα η φάση από αποσυνοχή (T₂*) μικραίνει την αντίθεση (§9.6).", engines=HW, next="N05"),
    dict(id="P02", names=['cz'], rung="L1", pillar="foundations", mode="H",
         title_el="Η CZ και η σχέση της με την CNOT", title_en="CZ and how it relates to CNOT",
         question_el="Τι κάνει η CZ και γιατί είναι «φυσική» πύλη στο NMR;", question_en="What does CZ do, and why is it the 'natural' gate in NMR?",
         keywords=["cz", "controlled-z", "ελεγχόμενη z", "συμμετρική", "symmetric", "φυσική πύλη", "native gate", "h cz h"],
         quote_el="«Η CZ (controlled-Z) αλλάζει μόνο το πρόσημο της |11⟩ […] Είναι συμμετρική […] Αν βάλουμε H πριν και μετά στο target, η CZ γίνεται CNOT, όπως η Z γίνεται X.» (§6.2)",
         explain_el="Η CZ αλλάζει μόνο το πρόσημο του |11⟩ και είναι συμμετρική: δεν έχει σημασία ποιο qubit είναι control. Με H πριν και μετά στο target γίνεται CNOT, όπως η Z γίνεται X. Στο NMR η σύζευξη J δίνει φυσικά μια CZ μετά από 1/(2J) ≈ 717 μs, και η CNOT του λογισμικού είναι μια CZ «ντυμένη» με παλμούς.",
         explain_en="CZ flips only the sign of |11⟩ and is symmetric: it does not matter which qubit is the control. With H before and after on the target it becomes CNOT, as Z becomes X. In NMR the J coupling naturally gives a CZ after 1/(2J) ≈ 717 μs, and the software's CNOT is a CZ dressed with pulses.",
         check_el="Από |10⟩, τι δίνει το H(Q1), CZ, H(Q1);", check_en="Starting from |10⟩, what does H(Q1), CZ, H(Q1) give?",
         misconception_el=None, circuit=[X(0), H(1), CZ, H(1)],
         variants={"CZ μόνη από |11⟩": [X(0), X(1), CZ], "H·CZ·H από |10⟩": [X(0), H(1), CZ, H(1)], "H·CZ·H από |00⟩": [H(1), CZ, H(1)]},
         limit_el="Η CZ διαρκεί ~717 μs ελεύθερης εξέλιξης: πολύ μεγαλύτερη από έναν παλμό (§9.2).", engines=HW, next="P03"),
    dict(id="P03", names=['!φάση του control', '!phase of its control', '!kickback', 'επιστροφή φάσης'], rung="L1", pillar="foundations", mode="H",
         title_el="Επιστροφή φάσης (phase kickback)", title_en="Phase kickback",
         question_el="Πώς μια CNOT αλλάζει τη φάση του control;", question_en="How can a CNOT change the phase of its control?",
         keywords=["kickback", "επιστροφή φάσης", "phase kickback", "|−⟩", "minus state", "target στο −", "μαντείο φάσης", "phase oracle"],
         quote_el="«Η φάση «επιστρέφει» από το target στο control (phase kickback). […] Είναι ο μηχανισμός που θα χρησιμοποιήσουν οι αλγόριθμοι των ενοτήτων 7 και 8.» (§6.2)",
         explain_el="Αν το target είναι στην |−⟩, η CNOT δεν το αλλάζει, αλλά βάζει «−» στο control όταν αυτό είναι 1. Με το control στην |+⟩, το |+⟩ γίνεται |−⟩ και μια τελική H το κάνει 1 με βεβαιότητα. Η φάση «πήγε» από το target στο control: αυτό χρησιμοποιούν οι Deutsch και Grover.",
         explain_en="If the target is in |−⟩, CNOT leaves it unchanged but puts a minus sign on the control when the control is 1. With the control in |+⟩, |+⟩ becomes |−⟩ and a final H turns it into 1 for certain. The phase moved from target to control: Deutsch and Grover use this.",
         check_el="Τι θα έβλεπες στο Q0 αν το target ήταν στην |+⟩ αντί για |−⟩;", check_en="What would you see on Q0 if the target were in |+⟩ instead of |−⟩?",
         misconception_el="Η CNOT δεν επηρεάζει «μόνο το target»: σε άλλη βάση οι ρόλοι αντιστρέφονται.",
         circuit=[X(1), H(1), H(0), CN(), H(0), H(1)],
         variants={"target |−⟩": [X(1), H(1), H(0), CN(), H(0), H(1)], "target |+⟩": [H(1), H(0), CN(), H(0), H(1)]},
         limit_el=REAL_EL, engines=HW, next="C00"),
    # ------------------------------------------------------------------ L2: algorithms and protocols
    dict(id="B05", names=['!swap'], rung="L2", pillar="computing", mode="H",
         title_el="Ανταλλαγή (SWAP) και κόστος παλμών", title_en="SWAP and the cost in pulses",
         question_el="Πόσο κοστίζει μια SWAP στο NMR;", question_en="What does a SWAP cost on NMR?",
         keywords=["swap", "ανταλλαγή", "παλμοί", "pulses", "κόστος", "cost", "βάθος", "depth", "πόσες πύλες", "how many gates", "τρεις cnot", "three cnot"],
         quote_el="«Η CNOT χρειάζεται και τα δύο συστατικά: έναν παλμό 90° στον P, αναμονή 717 μs υπό τη δράση του J και μερικούς ακόμη παλμούς 90° […] Συνολικά διαρκεί περίπου 0,8 ms […] οι πύλες δύο qubits είναι η κύρια πηγή σφαλμάτων.» (§9.3)",
         explain_el="Η SWAP ανταλλάσσει τις καταστάσεις των δύο qubit: |10⟩ → |01⟩. Στο NMR δεν υπάρχει ως ένας παλμός· γίνεται με τρεις CNOT, δηλαδή τρεις αναμονές J και πολλούς παλμούς. Γι’ αυτό διαρκεί πάνω από 2 ms και η πιστότητα πέφτει αισθητά. Σύγκρινε τη στήλη «αναμενόμενο» με την ιδανική.",
         explain_en="SWAP exchanges the two qubits' states: |10⟩ → |01⟩. On NMR it is not one pulse; it is built from three CNOTs, i.e. three J waits and many pulses. So it takes over 2 ms and the fidelity drops noticeably. Compare the 'expected' column with the ideal one.",
         check_el="Γιατί οι πύλες δύο qubit είναι η κύρια πηγή σφαλμάτων;", check_en="Why are two-qubit gates the main source of errors?",
         misconception_el=None, circuit=[X(0), SWAP], limit_el="Η SWAP είναι τρεις CNOT: περισσότεροι παλμοί, χαμηλότερη πιστότητα.", engines=HW, next="C01"),
    dict(id="C00", names=['!f(x)', 'αναστρέψιμη κβαντική πύλη', 'reversible quantum gate', 'xor', 'μαντείο xor', 'xor oracle'], rung="L2", pillar="computing", mode="H",
         title_el="Μαντείο XOR: η συνάρτηση ως κβαντικό κουτί", title_en="XOR oracle: a function as a quantum box",
         question_el="Πώς γίνεται μια συνάρτηση f(x) αναστρέψιμη κβαντική πύλη;", question_en="How does a function f(x) become a reversible quantum gate?",
         keywords=["xor", "μαντείο", "oracle", "συνάρτηση", "function", "κουτί", "box", "f(x)", "uf", "μαύρο κουτί", "black box"],
         quote_el="«Η τελευταία στήλη του Πίνακα 5 δείχνει πώς φτιάχνεται το αντίστοιχο κουτί Uf με πύλες του Gemini Mini.» Uf |x, y⟩ → |x, y ⊕ f(x)⟩ (§7.1)",
         explain_el="Μια συνάρτηση ενός bit γίνεται αναστρέψιμη αν κρατήσουμε την είσοδο: Uf|x, y⟩ = |x, y ⊕ f(x)⟩. Οι τέσσερις συναρτήσεις φτιάχνονται με τίποτα (f = 0), X στο Q1 (f = 1), CNOT (f = x) ή CNOT και X (f = ¬x). Με κλασικές εισόδους το κουτί απλώς υπολογίζει το f(x).",
         explain_en="A one-bit function becomes reversible if we keep the input: Uf|x, y⟩ = |x, y ⊕ f(x)⟩. The four functions are built with nothing (f = 0), X on Q1 (f = 1), CNOT (f = x) or CNOT then X (f = NOT x). With classical inputs the box simply computes f(x).",
         check_el="Πόσες κλήσεις του κουτιού χρειάζεσαι κλασικά για να μάθεις αν η f είναι σταθερή;", check_en="How many calls of the box do you need classically to learn whether f is constant?",
         misconception_el=None, circuit=[X(0), CN()],
         variants={"x=1, f=0": [X(0)], "x=1, f=1": [X(0), X(1)], "x=1, f=x": [X(0), CN()], "x=1, f=¬x": [X(0), CN(), X(1)]},
         limit_el="Κλασικές είσοδοι: καμία υπέρθεση εδώ· η κβαντική ιδέα έρχεται στο Deutsch (C01).", source=TOUR, engines=HW, next="C01"),
    dict(id="C01", names=['!deutsch'], rung="L2", pillar="computing", mode="H",
         title_el="Αλγόριθμος Deutsch", title_en="Deutsch algorithm",
         question_el="Πώς ξέρω αν μια συνάρτηση είναι σταθερή ή ισορροπημένη με μία μόνο κλήση;", question_en="How do I tell constant from balanced with one call?",
         keywords=["deutsch", "σταθερή", "ισορροπημένη", "constant", "balanced", "κάλπικο", "fake coin", "μία κλήση", "one call", "one query", "deutsch-jozsa"],
         quote_el="«Κρίνει αν μια συνάρτηση ενός bit είναι σταθερή (ίδια τιμή για κάθε είσοδο) ή ισορροπημένη (μία φορά 0 και μία φορά 1), καλώντας τη συνάρτηση μία φορά αντί για δύο.» (§7)",
         explain_el="Βάζουμε το Q0 στην |+⟩ και το Q1 στην |−⟩ και καλούμε το κουτί μία φορά. Λόγω επιστροφής φάσης, οι τιμές f(0), f(1) γράφονται ως πρόσημα στο Q0. Η τελική H δίνει Q0 = 0 αν η f είναι σταθερή και 1 αν είναι ισορροπημένη: |01⟩ ή |11⟩ με βεβαιότητα. Δεν μαθαίνουμε όμως τις ίδιες τις τιμές.",
         explain_en="Put Q0 in |+⟩ and Q1 in |−⟩ and call the box once. By phase kickback, f(0) and f(1) are written as signs on Q0. The final H gives Q0 = 0 if f is constant and 1 if balanced: |01⟩ or |11⟩ for certain. We do not learn the values themselves.",
         check_el="Τι κερδίσαμε σε σχέση με τον κλασικό τρόπο, και τι δεν μάθαμε;", check_en="What did we gain over the classical way, and what did we not learn?",
         misconception_el="Ο Deutsch δεν «υπολογίζει παράλληλα» και τις δύο τιμές για να μας τις δώσει· δίνει μόνο μία σχέση τους.",
         circuit=deutsch("x"), variants={"f=0": deutsch("0"), "f=1": deutsch("1"), "f=x": deutsch("x"), "f=¬x": deutsch("nx")},
         limit_el="Πιστότητα κατασκευαστή 0,86 (Mini) / 0,90 (Mini Pro) (§9.6).", engines=HW, next="C02"),
    dict(id="C02", names=['!1 of 4', '!ένα στοιχείο από τα τέσσερα', '!grover'], rung="L2", pillar="computing", mode="H",
         title_el="Αναζήτηση Grover σε 4 στοιχεία", title_en="Grover search over 4 items",
         question_el="Πώς βρίσκω ένα στοιχείο από τα τέσσερα με μία ερώτηση;", question_en="How do I find 1 of 4 items with one query?",
         keywords=["grover", "αναζήτηση", "search", "κατάλογος", "phone book", "database", "βάση δεδομένων", "διάχυση", "diffusion", "ενίσχυση", "amplification", "στόχος", "target", "μέσο όρο", "average"],
         quote_el="«Η διάχυση (diffusion) αναστρέφει κάθε πλάτος ως προς τον μέσο όρο: κάθε a γίνεται 2ā − a. Αυτό το βήμα μετατρέπει την αόρατη αλλαγή προσήμου σε μεγάλη αλλαγή πιθανότητας.» (§8.2)",
         explain_el="Ξεκινάμε με H και στα δύο: τέσσερα ίσα πλάτη ½. Το μαντείο (CZ, με X γύρω της αν ο στόχος έχει 0) γυρίζει το πρόσημο του στόχου: (½, ½, ½, −½), μέσος όρος ¼. Η διάχυση αναστρέφει ως προς τον μέσο όρο: τα λάθος γίνονται 0 και ο στόχος 1. Για N = 4 αρκεί μία επανάληψη.",
         explain_en="Start with H on both: four equal amplitudes ½. The oracle (CZ, with X around it if the target has a 0) flips the target's sign: (½, ½, ½, −½), average ¼. Diffusion reflects about the average: the wrong ones become 0 and the target 1. For N = 4 one iteration is enough.",
         check_el="Πόσες ερωτήσεις θέλει κατά μέσο όρο η κλασική αναζήτηση για N = 4;", check_en="How many queries does classical search need on average for N = 4?",
         misconception_el="Η επιτάχυνση είναι τετραγωνική (√N), όχι εκθετική, και για αποθηκευμένη βάση δεδομένων η φόρτωση κοστίζει ήδη ~N (§8.1).",
         circuit=grover("11"), variants={t: grover(t) for t in ["00", "01", "10", "11"]},
         limit_el="Πιστότητα κατασκευαστή 0,80 (Mini) / 0,86 (Mini Pro): ο στόχος κυριαρχεί, αλλά δεν φτάνει το 100% (§8.4).", engines=HW, next="C03"),
    dict(id="C03", names=['!επαναλάβω', '!repeat', '!δύο επαναλήψεις', 'επαναλήψεις', 'iterations', 'δύο φορές grover', 'grover twice'], rung="L2", pillar="computing", mode="H",
         title_el="Grover με δύο επαναλήψεις: το «παραπάνω» χαλάει", title_en="Grover with two iterations: overshooting",
         question_el="Αν επαναλάβω τον Grover δύο φορές, βγαίνει καλύτερα;", question_en="If I repeat Grover twice, is it better?",
         keywords=["επαναλήψεις", "iterations", "δύο φορές grover", "twice", "overshoot", "ξεπερνά", "περιστροφή", "rotation", "sin2", "περισσότερες επαναλήψεις", "more iterations"],
         quote_el="«Η πιθανότητα του στόχου δεν αυξάνει μονότονα με τις επαναλήψεις, γιατί ο Grover είναι ουσιαστικά μια περιστροφή που μπορεί να «ξεπεράσει» τον στόχο.» (§8.4)",
         explain_el="Ο Grover είναι μια στροφή: P_k = sin²((2k + 1)θ) με sin θ = 1/√N. Για N = 4, θ = 30°: με k = 1 η πιθανότητα είναι sin²90° = 100%, ενώ με k = 2 γίνεται sin²150° = 25%, όσο και η τυχαία επιλογή. Περισσότερες επαναλήψεις δεν σημαίνουν πάντα καλύτερο αποτέλεσμα.",
         explain_en="Grover is a rotation: P_k = sin²((2k + 1)θ) with sin θ = 1/√N. For N = 4, θ = 30°: with k = 1 the probability is sin²90° = 100%, with k = 2 it becomes sin²150° = 25%, the same as guessing. More iterations do not always mean a better result.",
         check_el="Για N = 8, πόσες επαναλήψεις δίνουν τη μέγιστη πιθανότητα;", check_en="For N = 8, how many iterations give the highest probability?",
         misconception_el=None, circuit=grover("11", 2), variants={"k = 1": grover("11", 1), "k = 2": grover("11", 2)},
         limit_el="Με k = 2 το κύκλωμα έχει 4 CZ: περισσότερος θόρυβος στο μηχάνημα (§9.6).", engines=HW, next="E02"),
    dict(id="E02", names=['!chsh'], rung="L2", pillar="foundations", mode="E",
         title_el="Τεστ CHSH: S > 2;", title_en="CHSH test: S > 2?",
         question_el="Είναι οι συσχετίσεις πιο ισχυρές από κάθε κλασικό σύστημα;", question_en="Are the correlations stronger than any classical system allows?",
         keywords=["chsh", "bell test", "τεστ bell", "ανισότητα", "inequality", "2√2", "2.83", "2,83", "μη τοπικότητα", "nonlocality", "τοπικός ρεαλισμός", "local realism", "s > 2", "αλίκη", "alice", "bob"],
         quote_el="«Ισχυρή ένδειξη (όχι ακόμη απόδειξη) κβαντικής συμπεριφοράς είναι ότι η συσχέτιση επιβιώνει και σε άλλη «βάση» μέτρησης.» (§5.3)",
         explain_el="Η Αλίκη (Q0) και ο Βασίλης (Q1) μετρούν σε δύο κατευθύνσεις ο καθένας και υπολογίζουν S = E(a,b) − E(a,b′) + E(a′,b) + E(a′,b′). Κάθε κλασικό σύστημα δίνει S ≤ 2. Η |Φ⁺⟩ με γωνίες 0°, 90°, 45°, 135° δίνει 2√2 ≈ 2,83. Οι γωνίες γίνονται με πύλες Ry πριν τη μέτρηση.",
         explain_en="Alice (Q0) and Bob (Q1) each measure along two directions and compute S = E(a,b) − E(a,b′) + E(a′,b) + E(a′,b′). Any classical system gives S ≤ 2. |Φ+⟩ with angles 0°, 90°, 45°, 135° gives 2√2 ≈ 2.83. The angles are set with Ry gates before measuring.",
         check_el="Γιατί S > 2 στο NMR δεν είναι αυστηρό τεστ Bell;", check_en="Why is S > 2 on NMR not a strict Bell test?",
         misconception_el="Στο NMR οι δύο πυρήνες απέχουν έναν χημικό δεσμό και μετράμε μέσους όρους: δείχνει σωστή κβαντική δυναμική, όχι μη τοπικότητα.",
         circuit=chsh("a", "b"), variants={"E(a,b)": chsh("a", "b"), "E(a,b′)": chsh("a", "bp"), "E(a′,b)": chsh("ap", "b"), "E(a′,b′)": chsh("ap", "bp")},
         chsh=[1, -1, 1, 1],
         limit_el=NMR_CAVEAT_EL + " Επίσης οι δύο πυρήνες απέχουν έναν χημικό δεσμό και μετρώνται ως μέσοι όροι συνόλου, οπότε αυστηρός έλεγχος Bell δεν είναι δυνατός (§9.4).",
         source=TOUR, engines=HW, next="C06"),
    dict(id="C06", names=['!υπερπυκνή', '!superdense', 'dense coding'], rung="L2", pillar="communication", mode="E",
         title_el="Υπερπυκνή κωδικοποίηση: 2 bits σε 1 qubit", title_en="Superdense coding: 2 bits in 1 qubit",
         question_el="Πώς στέλνω δύο bits αλλάζοντας μόνο ένα qubit;", question_en="How do I send two bits by touching only one qubit?",
         keywords=["υπερπυκνή", "superdense", "dense coding", "επικοινωνία", "communication", "στέλνω", "send", "μήνυμα", "message", "κωδικοποίηση", "encoding", "δύο bits", "two bits"],
         quote_el="«Οι άλλες τρεις προκύπτουν αν ξεκινήσουμε από |01⟩, |10⟩ ή |11⟩ (προσθέτοντας πύλες X στην αρχή).» (§5.2)",
         explain_el="Η Αλίκη και ο Βασίλης μοιράζονται μια |Φ⁺⟩. Η Αλίκη αγγίζει μόνο το Q0: τίποτα, X, Z ή X και Z, και έτσι διαλέγει μία από τις τέσσερις καταστάσεις Bell. Ο Βασίλης κάνει CNOT και H (μέτρηση Bell, E04) και διαβάζει δύο bits με βεβαιότητα. Ένα qubit μετέφερε δύο bits, χάρη στη σύμπλεξη.",
         explain_en="Alice and Bob share a |Φ+⟩. Alice touches only Q0: nothing, X, Z, or X and Z, choosing one of the four Bell states. Bob applies CNOT and H (a Bell measurement, E04) and reads two bits for certain. One qubit carried two bits, thanks to entanglement.",
         check_el="Ποιο μήνυμα αντιστοιχεί στην πύλη Z της Αλίκης;", check_en="Which message corresponds to Alice's Z gate?",
         misconception_el="Δεν στέλνεις πληροφορία πιο γρήγορα από το φως: χρειάζεται να σταλεί το qubit της Αλίκης.",
         circuit=[H(0), CN(), X(0), CN(), H(0)],
         variants={"I": [H(0), CN(), CN(), H(0)], "X": [H(0), CN(), X(0), CN(), H(0)], "Z": [H(0), CN(), Z(0), CN(), H(0)], "X·Z": [H(0), CN(), X(0), Z(0), CN(), H(0)]},
         limit_el="Στο NMR και τα δύο qubit είναι στο ίδιο μόριο: δείχνουμε την κωδικοποίηση, όχι πραγματική αποστολή. " + NMR_CAVEAT_EL,
         engines=HW, next="L404"),
    dict(id="C07", names=['!bb84', '!qkd', 'κβαντική κρυπτογραφία', 'quantum key distribution'], rung="L2", pillar="communication", mode="H",
         title_el="BB84: κλειδί με δύο βάσεις μέτρησης", title_en="BB84: a key from two measurement bases",
         question_el="Πώς μοιράζονται η Αλίκη και ο Βασίλης ένα μυστικό κλειδί με qubit;", question_en="How do Alice and Bob share a secret key using qubits?",
         keywords=["bb84", "qkd", "quantum key", "κβαντικό κλειδί", "κλειδί", "key", "κρυπτογραφία", "cryptography", "υποκλοπή", "eavesdropper", "eve", "βάση", "basis", "bennett", "brassard", "κβαντική κρυπτογραφία", "ασφαλής επικοινωνία", "secure communication"],
         quote_el="«Μετρήσεις συνόλου: δεν υπάρχει μέτρηση ενός μόνου μορίου ούτε μέτρηση στη μέση του κυκλώματος, άρα ούτε διόρθωση σφαλμάτων με μετρήσεις.» (§12)",
         explain_el="Η Αλίκη διαλέγει τυχαία ένα bit και μια βάση: Z (|0⟩, |1⟩) ή X (|+⟩ με H, |−⟩ με X και H). Ο Βασίλης μετρά σε τυχαία βάση, με H πριν τη μέτρηση αν διαλέξει X. Αν οι βάσεις συμφωνούν, παίρνει το bit με βεβαιότητα· αν διαφέρουν, 50–50. Κρατούν μόνο τις περιπτώσεις που συμφωνούν. Μια υποκλοπή με τυχαία βάση δίνει περίπου 25% λάθη στο κλειδί.",
         explain_en="Alice picks a random bit and a basis: Z (|0⟩, |1⟩) or X (|+⟩ with H, |−⟩ with X then H). Bob measures in a random basis, with an H before measuring if he picks X. If the bases agree he gets the bit for certain; if not, 50–50. They keep only the agreeing cases. An eavesdropper measuring in a random basis causes about 25% errors in the key.",
         check_el="Ποιο ποσοστό των bits κρατούν κατά μέσο όρο, και γιατί;", check_en="What fraction of the bits do they keep on average, and why?",
         misconception_el="Το NMR δίνει μέσους όρους συνόλου, όχι μεμονωμένα qubit: εδώ φαίνονται οι στατιστικές του BB84, όχι πραγματική διανομή κλειδιού ούτε πραγματική υποκλοπή.",
         circuit=[H(0), H(0)],
         variants={"Αλίκη 1, βάση Z, Βασίλης Z": [X(0)], "Αλίκη 1, βάση Z, Βασίλης X": [X(0), H(0)],
                   "Αλίκη +, βάση X, Βασίλης X": [H(0), H(0)], "Αλίκη −, βάση X, Βασίλης X": [X(0), H(0), H(0)],
                   "Αλίκη +, βάση X, Βασίλης Z": [H(0)]},
         limit_el="Χρησιμοποιεί μόνο το Q0· το Q1 μένει αδρανές. Η υποκλοπή μοντελοποιείται στην κάρτα C08. Η κάρτα δεν προέρχεται από την εργασία: είναι το πρωτόκολλο BB84 (Bennett–Brassard 1984) γραμμένο με πύλες του εργαστηρίου.",
         source="Πρωτόκολλο BB84 (Bennett–Brassard, 1984), κύκλωμα για το εργαστήριο· όριο μετρήσεων: " + SRC, engines=HW, next="C08"),
    dict(id="C08", names=['!υποκλοπέας', '!eavesdropper', 'bb84 eve', 'bb84 με υποκλοπέα'], rung="L2", pillar="communication", mode="H",
         title_el="BB84 με υποκλοπέα: πότε φαίνεται;", title_en="BB84 with an eavesdropper: when is it noticed?",
         question_el="Πώς καταλαβαίνουν η Αλίκη και ο Βασίλης ότι κάποιος άκουγε;", question_en="How do Alice and Bob notice that someone was listening?",
         keywords=["υποκλοπέας", "υποκλοπή", "eavesdropper", "eve", "bb84", "25%", "σφάλματα στο κλειδί", "errors in the key", "intercept", "παρεμβολή", "ανίχνευση", "detection"],
         quote_el="«Μετρήσεις συνόλου: δεν υπάρχει μέτρηση ενός μόνου μορίου ούτε μέτρηση στη μέση του κυκλώματος, άρα ούτε διόρθωση σφαλμάτων με μετρήσεις.» (§12)",
         explain_el="Η Εύα μετρά το qubit πριν φτάσει στον Βασίλη. Εδώ η μέτρησή της γράφεται ως CNOT προς το Q1 («αναβαλλόμενη μέτρηση»). Αν η Εύα μαντέψει τη σωστή βάση, ο Βασίλης δεν βλέπει τίποτα. Αν μαντέψει λάθος, ο Βασίλης διαβάζει 50–50 αντί για βεβαιότητα. Με τυχαία βάση η Εύα πετυχαίνει τις μισές φορές, άρα περίπου 25% λάθη στο κλειδί.",
         explain_en="Eve measures the qubit before it reaches Bob. Here her measurement is written as a CNOT onto Q1 ('deferred measurement'). If Eve guesses the right basis, Bob notices nothing. If she guesses wrong, Bob reads 50–50 instead of certainty. With a random basis Eve is right half the time, so about 25% errors in the key.",
         check_el="Γιατί η Εύα δεν μπορεί απλώς να αντιγράψει το qubit και να το στείλει παρακάτω;", check_en="Why can't Eve simply copy the qubit and pass it on?",
         misconception_el="Το Q1 δεν είναι δεύτερος «παραλήπτης»: είναι το αρχείο της Εύας. Το NMR μετρά μέσους όρους, άρα βλέπεις το ποσοστό λάθους, όχι ένα μεμονωμένο κλειδί.",
         circuit=[H(0), H(0), CN(), H(0), H(0)],
         variants={"Η Εύα μαντεύει σωστά (X)": [H(0), H(0), CN(), H(0), H(0)], "Η Εύα μαντεύει λάθος (Z)": [H(0), CN(), H(0)],
                   "Δεν υπάρχει υποκλοπέας": [H(0), H(0)]},
         limit_el="Το Q1 ξεκινά στο |0⟩ και παίζει τον ρόλο της Εύας. Δείχνει τη στατιστική της υποκλοπής, όχι πραγματική κρυπτογράφηση ούτε διανομή κλειδιού με μεμονωμένα φωτόνια (§12).",
         source="Πρωτόκολλο BB84 (Bennett–Brassard, 1984), κύκλωμα για το εργαστήριο· όριο μετρήσεων: " + SRC, engines=HW, next="L404"),
    dict(id="S01", names=['προσομοιώσω', 'simulate', 'ising', 'hamiltonian', 'χαμιλτονιαν'], rung="L2", pillar="simulation", mode="H",
         title_el="Προσομοίωση δύο σπιν: εξέλιξη ZZ", title_en="Simulating two spins: ZZ evolution",
         question_el="Πώς προσομοιώνω την αλληλεπίδραση δύο σπιν με πύλες;", question_en="How do I simulate a two-spin interaction with gates?",
         keywords=["προσομοίωση", "simulation", "hamiltonian", "χαμιλτονιαν", "ising", "zz", "αλληλεπίδραση", "interaction", "εξέλιξη", "evolution", "feynman", "μόρια", "molecules", "χημεία", "chemistry", "trotter"],
         quote_el="«Αυτό είχε καταλάβει ο Feynman το 1981: για να προσομοιώσουμε τη φύση, χρειαζόμαστε μηχανές που λειτουργούν κβαντικά.» (§3.4)",
         explain_el="Η αλληλεπίδραση ZZ δύο σπιν για χρόνο t γράφεται με πύλες: CNOT, Rz(θ) στο Q1, CNOT, με θ ανάλογο του J·t. Ξεκινώντας από |++⟩ (H και στα δύο) και ξαναβάζοντας H στο τέλος, βλέπουμε πώς η αλληλεπίδραση μεταφέρει πιθανότητα καθώς μεγαλώνει το θ. Στο NMR η ίδια ZZ είναι η φυσική σύζευξη J.",
         explain_en="The ZZ interaction of two spins for a time t is written with gates: CNOT, Rz(θ) on Q1, CNOT, with θ proportional to J·t. Starting from |++⟩ (H on both) and applying H again at the end, we see how the interaction moves probability as θ grows. In NMR the same ZZ is the physical J coupling.",
         check_el="Τι περιμένεις για θ = 0;", check_en="What do you expect for θ = 0?",
         misconception_el=None, circuit=[H(0), H(1), CN(), RZ(1, PI / 2), CN(), H(0), H(1)],
         variants={f"θ = {d}°": [H(0), H(1), CN(), RZ(1, math.radians(d)), CN(), H(0), H(1)] for d in (0, 45, 90, 180)},
         limit_el="Δύο σπιν προσομοιώνονται αμέσως και σε κινητό· η αξία εδώ είναι διδακτική (§12).", engines=HW, next="N02"),
    dict(id="N09", names=['!παλμό 90', '!90° pulse', '!παλμού 90', 'how long', '!rabi', 'βαθμονόμηση παλμού', 'pulse calibration'], rung="L2", pillar="sensing", mode="H",
         title_el="Ταλαντώσεις Rabi: βαθμονόμηση παλμού", title_en="Rabi oscillations: calibrating a pulse",
         question_el="Πώς ξέρει το μηχάνημα πόσο να κρατήσει έναν παλμό 90°;", question_en="How does the machine know how long a 90° pulse is?",
         keywords=["rabi", "ταλαντώσεις", "oscillations", "βαθμονόμηση", "calibration", "διάρκεια παλμού", "pulse length", "παλμός 90", "παλμός 180", "90 degree pulse", "rx(θ)", "γωνία παλμού"],
         quote_el="«Η γωνία στροφής είναι ανάλογη της διάρκειας του παλμού (θ = ω₁t) […] Αν μεταβάλλουμε τη διάρκεια του παλμού και καταγράφουμε το σήμα, παρατηρούμε τις ταλαντώσεις Rabi· από αυτές βαθμονομείται η διάρκεια των παλμών 90° και 180°.» (§9.3)",
         explain_el="Ο παλμός ραδιοσυχνοτήτων στρέφει το σπιν κατά γωνία ανάλογη της διάρκειάς του. Αν αυξάνουμε τη γωνία Rx(θ), η πιθανότητα του 1 ακολουθεί sin²(θ/2): 50% στις 90°, 100% στις 180°, πάλι 0 στις 360°. Από αυτή την ταλάντωση βρίσκεται η διάρκεια του παλμού 90° (~40 μs για το ¹H).",
         explain_en="An RF pulse rotates the spin by an angle proportional to its length. As the angle Rx(θ) grows, the probability of 1 follows sin²(θ/2): 50% at 90°, 100% at 180°, back to 0 at 360°. This oscillation gives the 90° pulse length (~40 μs for ¹H).",
         check_el="Αν ο παλμός είναι 5% πιο μακρύς, τι πιθανότητα θα δώσει μια «X»;", check_en="If the pulse is 5% too long, what probability does an 'X' give?",
         misconception_el=None, circuit=[RX(0, PI / 2)],
         variants={f"θ = {d}°": [RX(0, math.radians(d))] for d in (45, 90, 135, 180, 270)},
         limit_el="Το σφάλμα πλάτους παλμού (~1%) συσσωρεύεται σε μακριά κυκλώματα (§9.6).", engines=HW, next="N05"),
    dict(id="M01", names=['μηχανική μάθηση', 'machine learning', 'qml', 'vqe', 'παραμετρικ', 'parametrised', 'parameterized', 'variational'], rung="L2", pillar="ml", mode="H",
         title_el="Παραμετρικό κύκλωμα: ρυθμίζω μια γωνία", title_en="Parametrised circuit: tuning one angle",
         question_el="Πώς «εκπαιδεύεται» ένα κβαντικό κύκλωμα;", question_en="How is a quantum circuit 'trained'?",
         keywords=["μηχανική μάθηση", "machine learning", "qml", "εκπαίδευση", "training", "παράμετρος", "parameter", "παραμετρικ", "parametrised", "parameterized", "variational", "vqe", "βελτιστοποίηση", "optimisation", "cost function", "συνάρτηση κόστους", "νευρωνικ"],
         quote_el="«Η τέχνη ενός αλγόριθμου είναι να στήσει τη συμβολή έτσι ώστε οι λάθος απαντήσεις να αλληλοαναιρούνται.» (§3.4)",
         explain_el="Σε ένα παραμετρικό κύκλωμα μια γωνία θ (εδώ Ry(θ) πριν από CNOT) είναι το «κουμπί». Ο κλασικός υπολογιστής τρέχει το κύκλωμα, μετρά μια ποσότητα (π.χ. πόσο συχνά βγαίνει 11) και αλλάζει το θ ώστε να πλησιάσει τον στόχο. Αυτός ο βρόχος είναι η ιδέα πίσω από VQE και κβαντική μηχανική μάθηση.",
         explain_en="In a parametrised circuit an angle θ (here Ry(θ) before a CNOT) is the knob. A classical computer runs the circuit, measures a quantity (e.g. how often 11 appears) and changes θ to get closer to a target. That loop is the idea behind VQE and quantum machine learning.",
         check_el="Ποια θ δίνει 11 με πιθανότητα 50%;", check_en="Which θ gives 11 with probability 50%?",
         misconception_el="Στα 2 qubit δεν υπάρχει πλεονέκτημα έναντι κλασικού υπολογιστή· μαθαίνουμε τον βρόχο, όχι την ταχύτητα.",
         circuit=[RY(0, PI / 2), CN()], variants={f"θ = {d}°": [RY(0, math.radians(d)), CN()] for d in (0, 60, 90, 120, 180)},
         limit_el="Κάθε βήμα της βελτιστοποίησης είναι μια εκτέλεση στο μηχάνημα: η ουρά ορίζει πόσα βήματα χωρούν σε ένα μάθημα.", engines=HW, next="L405"),
    # ------------------------------------------------------------------ the machine itself (knowledge cards)
    dict(id="N01", names=["!machine's qubits", '!qubit του μηχανήματος', 'physically', 'φυσικά', 'πυρήνας', 'nucleus', 'πυρήνες', 'nuclei', 'μόριο', 'molecule'], rung="L1", pillar="foundations", mode="K",
         title_el="Πώς ένας πυρήνας γίνεται qubit", title_en="How a nucleus becomes a qubit",
         question_el="Τι είναι φυσικά τα qubit του μηχανήματος;", question_en="What physically are the machine's qubits?",
         keywords=["nmr", "πυρήνας", "πυρήνες", "nucleus", "nuclei", "σπιν", "spin", "μαγνήτης", "magnet", "zeeman", "larmor", "μόριο", "molecule", "διμεθυλοφωσφίτ", "dimethyl phosphite", "spinq", "gemini", "mri", "τομογραφία νοσοκομείου", "πώς δουλεύει", "how does it work", "φυσικά"],
         quote_el="«Στο Gemini Mini τα δύο qubits είναι οι πυρήνες ¹H και ³¹P ενός μορίου διμεθυλοφωσφίτη. Το μαγνητικό πεδίο τους δίνει δύο ενεργειακές στάθμες (0 και 1), οι παλμοί ραδιοσυχνοτήτων τους στρέφουν (πύλες), ο χημικός δεσμός τους «συνδέει» (CZ, CNOT) και ένα πηνίο τους «διαβάζει».» (§9)",
         explain_el="Τα qubit είναι δύο πυρήνες στο ίδιο μόριο, ο ¹H και ο ³¹P, σε πεδίο ~0,65 T. Κάθε πυρήνας είναι ένας μικρός μαγνήτης με δύο στάθμες, 0 και 1. Οι παλμοί ραδιοσυχνοτήτων (~27 MHz για το H, ~11 MHz για τον P) τους στρέφουν, ο χημικός δεσμός τους συνδέει και ένα πηνίο διαβάζει το σήμα. Είναι η φυσική της μαγνητικής τομογραφίας.",
         explain_en="The qubits are two nuclei in the same molecule, ¹H and ³¹P, in a ~0.65 T field. Each nucleus is a tiny magnet with two levels, 0 and 1. RF pulses (~27 MHz for H, ~11 MHz for P) rotate them, the chemical bond couples them and a coil reads the signal. It is the physics of hospital MRI.",
         check_el="Γιατί ένας παλμός στη συχνότητα του H δεν επηρεάζει τον P;", check_en="Why does a pulse at the H frequency not affect P?",
         misconception_el=None, circuit=[], limit_el=NMR_CAVEAT_EL, engines=KNOW, next="N02"),
    dict(id="N02", names=['!πύλη δύο qubit', '!two-qubit gate', 'σύζευξη', 'coupling'], rung="L1", pillar="foundations", mode="K",
         title_el="Σύζευξη J: πώς «μιλούν» τα δύο qubit", title_en="J coupling: how the two qubits talk",
         question_el="Πώς γίνεται πύλη δύο qubit σε ένα μόριο;", question_en="How is a two-qubit gate made in a molecule?",
         keywords=["σύζευξη", "coupling", "j coupling", "σύζευξη j", "697", "717", "χημικός δεσμός", "chemical bond", "zz", "ελεύθερη εξέλιξη", "free evolution", "δύο qubit πύλη", "two-qubit gate"],
         quote_el="«Τα δύο qubits «επικοινωνούν» μέσω των ηλεκτρονίων του χημικού δεσμού P–H. Αυτή η σύζευξη J έχει τιμή J = 697,4 Hz. […] Αν αφήσουμε το σύστημα να εξελιχθεί ελεύθερα για 1/(2J) ≈ 717 μs, το αποτέλεσμα είναι, μαζί με στροφές γύρω από τον άξονα z σε κάθε qubit, μια CZ.» (§9.2)",
         explain_el="Οι πυρήνες H και P «νιώθουν» ο ένας τον άλλον μέσω των ηλεκτρονίων του δεσμού: η συχνότητα του καθενός μετατοπίζεται κατά ±J/2 ανάλογα με την κατάσταση του άλλου (J = 697,4 Hz). Αν περιμένουμε 1/(2J) ≈ 717 μs και προσθέσουμε στροφές z, η |11⟩ αλλάζει πρόσημο: αυτή είναι η CZ.",
         explain_en="The H and P nuclei feel each other through the bond's electrons: each one's frequency shifts by ±J/2 depending on the other's state (J = 697.4 Hz). Waiting 1/(2J) ≈ 717 μs and adding z rotations flips the sign of |11⟩: that is the CZ.",
         check_el="Γιατί η CNOT κρατά πολύ περισσότερο από μια πύλη ενός qubit;", check_en="Why does a CNOT take much longer than a one-qubit gate?",
         misconception_el=None, circuit=[], limit_el="Οι πύλες δύο qubit διαρκούν ~0,8 ms και είναι η κύρια πηγή σφαλμάτων (§9.3).", engines=KNOW, next="P02"),
    dict(id="N03", names=['!ψευδοκαθαρ', '!pseudo-pure', 'pseudopure'], rung="L1", pillar="foundations", mode="K",
         title_el="Ψευδοκαθαρές καταστάσεις", title_en="Pseudo-pure states",
         question_el="Πώς ξεκινά το μηχάνημα από |00⟩ σε θερμοκρασία δωματίου;", question_en="How does the machine start in |00⟩ at room temperature?",
         keywords=["ψευδοκαθαρ", "pseudo-pure", "pseudopure", "θερμοκρασία δωματίου", "room temperature", "boltzmann", "αρχικοποίηση", "initialisation", "initialization", "πόλωση", "polarisation", "polarization", "ε", "μείγμα", "διαχωρίσιμ", "separable"],
         quote_el="«Από ένα εκατομμύριο πυρήνες υδρογόνου, μόλις 2 περισσότεροι βρίσκονται στο «0» παρά στο «1». Το δείγμα δεν είναι λοιπόν σε καθαρή κατάσταση |00⟩ αλλά σε ένα σχεδόν τέλειο «μείγμα».» (§9.4)",
         explain_el="Σε θερμοκρασία δωματίου μόνο ~2 στο εκατομμύριο πυρήνες «περισσεύουν» στο 0. Το μηχάνημα φτιάχνει μια ψευδοκαθαρή κατάσταση: ρ = (1 − ε)I/4 + ε|00⟩⟨00|. Το κομμάτι I/4 δεν δίνει σήμα και δεν αλλάζει με πύλες, οπότε ό,τι μετράμε προέρχεται από το μικρό ε, που συμπεριφέρεται ακριβώς σαν |00⟩.",
         explain_en="At room temperature only ~2 in a million nuclei are in excess in 0. The machine makes a pseudo-pure state: ρ = (1 − ε)I/4 + ε|00⟩⟨00|. The I/4 part gives no signal and does not change under gates, so everything we measure comes from the small ε, which behaves exactly like |00⟩.",
         check_el="Γιατί το σήμα μικραίνει όταν προσθέτουμε qubit;", check_en="Why does the signal shrink when qubits are added?",
         misconception_el="Το NMR δεν έχει γνήσια σύμπλεξη στο δείγμα: αναπαράγει τα μετρήσιμα μέσω του μέρους ε.",
         circuit=[], limit_el=NMR_CAVEAT_EL, engines=KNOW, next="N04"),
    dict(id="N04", names=['!διαβάζει', '!read out', '!readout', 'ανάγνωση', 'readout', 'fid', 'φάσμα', 'spectrum'], rung="L1", pillar="foundations", mode="K",
         title_el="Ανάγνωση: φάσμα, FID και τομογραφία", title_en="Readout: spectrum, FID and tomography",
         question_el="Πώς διαβάζει το μηχάνημα το αποτέλεσμα;", question_en="How does the machine read out the result?",
         keywords=["ανάγνωση", "readout", "fid", "φάσμα", "spectrum", "fourier", "πηνίο", "coil", "faraday", "τομογραφία", "tomography", "διπλέτα", "doublet", "κορυφές", "peaks", "πίνακας πυκνότητας", "density matrix"],
         quote_el="«Το πρόσημο δείχνει λοιπόν την κατάσταση του πυρήνα που παρατηρούμε και η θέση την κατάσταση του γείτονά του.» (§9.5)",
         explain_el="Μετά από έναν παλμό ανάγνωσης η μαγνήτιση επάγει τάση στο πηνίο (FID). Ο μετασχηματισμός Fourier δίνει κορυφές, διπλές λόγω του J: η θέση μιας γραμμής δείχνει την κατάσταση του γείτονα και το πρόσημό της την κατάσταση του πυρήνα. Με έξι αναγνώσεις ανακατασκευάζεται ο πίνακας πυκνότητας (τομογραφία).",
         explain_en="After a readout pulse the magnetisation induces a voltage in the coil (FID). A Fourier transform gives peaks, doubled by J: a line's position shows the neighbour's state and its sign the observed nucleus's state. Six readouts rebuild the density matrix (tomography).",
         check_el="Τι δείχνει μια αρνητική γραμμή του ¹H;", check_en="What does a negative ¹H line show?",
         misconception_el=None, circuit=[], limit_el=ENSEMBLE_EL, engines=KNOW, next="N05"),
    dict(id="N05", names=['t1', 't2', 't2*', 'αποσυνοχή', 'decoherence', 'ηχώ', 'echo'], rung="L2", pillar="foundations", mode="K",
         title_el="T₁, T₂, T₂* και ηχώ σπιν", title_en="T1, T2, T2* and the spin echo",
         question_el="Γιατί χάνεται η κβαντική κατάσταση και πόσο γρήγορα;", question_en="Why is the quantum state lost, and how fast?",
         keywords=["t1", "t2", "t2*", "αποσυνοχή", "decoherence", "χαλάρωση", "relaxation", "ηχώ", "echo", "hahn", "θόρυβος", "noise", "χρόνος συνοχής", "coherence time", "ανομοιογένεια", "inhomogeneity", "πόσο ζει"],
         quote_el="«Ο T1 μετρά πόσο γρήγορα τα σπιν χάνουν ενέργεια και επιστρέφουν στη θερμική ισορροπία· ο T2 πόσο γρήγορα χάνεται η φάση (αποσυνοχή).» (§9.6)",
         explain_el="Ο T₁ (~3–5 s) μετρά πόσο γρήγορα τα σπιν επιστρέφουν στην ισορροπία· ο T₂ (~150–200 ms) πόσο γρήγορα χάνεται η φάση. Στην πράξη μετρά ο T₂* (δεκάδες ms), που τον μικραίνει η ανομοιογένεια του πεδίου. Μια ηχώ σπιν (παλμός 180° στη μέση) αναιρεί την ανομοιογένεια. Δέκα CNOT διαρκούν ~8 ms, αισθητό κλάσμα του T₂*.",
         explain_en="T1 (~3–5 s) measures how fast spins return to equilibrium; T2 (~150–200 ms) how fast the phase is lost. In practice T2* (tens of ms) matters, shortened by field inhomogeneity. A spin echo (a 180° pulse in the middle) undoes the inhomogeneity. Ten CNOTs take ~8 ms, a noticeable fraction of T2*.",
         check_el="Γιατί η ηχώ σπιν δεν μπορεί να αναιρέσει την αποσυνοχή T₂;", check_en="Why can a spin echo not undo T2 decoherence?",
         misconception_el=None, circuit=[], limit_el="Οι τιμές είναι ενδεικτικές· εξαρτώνται από την έκδοση και τη βαθμονόμηση (§9.6).", engines=KNOW, next="N06"),
    dict(id="N06", names=['πιστότητα', 'fidelity', 'δείκτης d', 'd index', 'δεν βγαίνει 100', 'not 100'], rung="L2", pillar="foundations", mode="K",
         title_el="Γιατί δεν βγαίνει ακριβώς 100%: πιστότητα και δείκτης D", title_en="Why it is never exactly 100%: fidelity and the D index",
         question_el="Γιατί το μηχάνημα δεν δίνει ακριβώς το ιδανικό αποτέλεσμα;", question_en="Why does the machine not give exactly the ideal result?",
         keywords=["πιστότητα", "fidelity", "σφάλμα", "error", "λάθος αποτέλεσμα", "wrong result", "90%", "δεν βγαίνει", "not 100", "δείκτης d", "d index", "απόσταση", "distance", "βαθμονόμηση", "recalibrate", "θόρυβος", "noise", "διαφορά", "difference"],
         quote_el="«Οι τιμές δεν θα είναι ποτέ ακριβώς 0 ή 1: ένα ιδανικό 100% μπορεί να εμφανιστεί ως 90% και ένα ιδανικό 0% ως λίγα τοις εκατό. Αυτό δεν είναι αποτυχία του πειράματος αλλά ευκαιρία για συζήτηση του θορύβου.» (§10.4)",
         explain_el="Ατελείς παλμοί, αποσυνοχή και σφάλματα προετοιμασίας και ανάγνωσης κάνουν το 100% να φαίνεται ~90%. Η πιστότητα μετρά πόσο μοιάζει το αποτέλεσμα με το ιδανικό (Deutsch 0,86/0,90, Grover 0,80/0,86). Ο δείκτης D = ½Σ|p − q| συγκρίνει δύο κατανομές: αν το D του μηχανήματος είναι πολύ μεγαλύτερο από της προσομοίωσης με θόρυβο, θέλει βαθμονόμηση.",
         explain_en="Imperfect pulses, decoherence and preparation/readout errors make 100% look like ~90%. Fidelity measures how close the result is to ideal (Deutsch 0.86/0.90, Grover 0.80/0.86). The index D = ½Σ|p − q| compares two distributions: if the machine's D is much larger than the noisy simulation's, it needs calibration.",
         check_el="Ποιο κύκλωμα περιμένεις να έχει μεγαλύτερο D, το Bell ή ο Grover; Γιατί;", check_en="Which circuit do you expect to have a larger D, Bell or Grover? Why?",
         misconception_el="Ένα αποτέλεσμα 90% δεν σημαίνει ότι το κύκλωμά σου είναι λάθος: σύγκρινέ το πρώτα με την προσομοίωση με θόρυβο.",
         circuit=[], limit_el=REAL_EL, engines=KNOW, next="N07"),
    dict(id="N07", names=['!divincenzo'], rung="L2", pillar="foundations", mode="K",
         title_el="Κριτήρια DiVincenzo: τι κάνει καλά το NMR", title_en="DiVincenzo criteria: what NMR does well",
         question_el="Γιατί οι μεγάλοι κβαντικοί υπολογιστές δεν είναι NMR;", question_en="Why are large quantum computers not NMR?",
         keywords=["divincenzo", "κριτήρια", "criteria", "υπεραγώγιμ", "superconducting", "ιόντα", "ions", "πλατφόρμ", "platform", "ibm", "google", "γιατί όχι nmr", "why not nmr", "ιστορία", "history", "1998", "2001"],
         quote_el="«Για τους λόγους αυτούς οι μεγάλοι κβαντικοί υπολογιστές σήμερα βασίζονται σε υπεραγώγιμα κυκλώματα, παγιδευμένα ιόντα, ουδέτερα άτομα ή φωτόνια. Το NMR όμως ήταν η πρώτη πλατφόρμα που έτρεξε τους Deutsch–Jozsa και Grover (1998).» (§9.7)",
         explain_el="Το NMR έχει καθολικό σύνολο πυλών (παλμοί και J), αλλά το σήμα πέφτει εκθετικά με τα qubit, ξεκινά μόνο από ψευδοκαθαρές καταστάσεις και μετρά μέσους όρους συνόλου. Γι’ αυτό οι μεγάλοι υπολογιστές είναι υπεραγώγιμοι, ιόντα, άτομα ή φωτόνια. Το NMR όμως έτρεξε πρώτο Deutsch–Jozsa και Grover (1998) και Shor για το 15 (2001).",
         explain_en="NMR has a universal gate set (pulses and J), but its signal falls exponentially with qubits, it starts only from pseudo-pure states and it measures ensemble averages. That is why large machines are superconducting, ions, atoms or photons. NMR, however, ran Deutsch–Jozsa and Grover first (1998) and Shor for 15 (2001).",
         check_el="Ποιο κριτήριο DiVincenzo ικανοποιεί πλήρως το NMR;", check_en="Which DiVincenzo criterion does NMR fully satisfy?",
         misconception_el=None, circuit=[], limit_el="Δύο qubits: η αξία του οργάνου είναι πειραματική και διδακτική, όχι υπολογιστική ισχύς (§12).", engines=KNOW, next="N08"),
    dict(id="N08", names=['castor', 'spinqit', 'qasm', 'qiskit'], rung="L1", pillar="foundations", mode="K",
         title_el="Μέσα στο κουτί: Gemini Mini Pro, Castor και SpinQit", title_en="Inside the box: Gemini Mini Pro, Castor and SpinQit",
         question_el="Τι υπάρχει μέσα στο μηχάνημα και πώς το προγραμματίζω;", question_en="What is inside the machine, and how do I program it?",
         keywords=["castor", "spinqit", "qasm", "openqasm", "qiskit", "python", "tablet", "fpga", "μόνιμοι μαγνήτες", "permanent magnets", "πώς το προγραμματίζω", "how do i program", "portal", "πύλη πρόσβασης", "ουρά", "queue", "mini pro"],
         quote_el="«Αυτό απομυθοποιεί τον «κβαντικό υπολογιστή»: είναι ένας κλασικός υπολογιστής που ελέγχει ένα μικρό κβαντικό σύστημα.» (§10.2)",
         explain_el="Το Gemini Mini Pro είναι ένα μικρό φασματόμετρο NMR με μόνιμους μαγνήτες, χωρίς υγρό ήλιο. Μια πλακέτα FPGA μετατρέπει κάθε πύλη σε παλμούς και ψηφιοποιεί το σήμα. Το προγραμματίζεις από το Castor ή με SpinQit (Python, OpenQASM, σύνταξη Qiskit). Εδώ στέλνεις κυκλώματα μέσω της ουράς του εργαστηρίου: έως 30 πύλες ενός και 10 δύο qubit.",
         explain_en="The Gemini Mini Pro is a small NMR spectrometer with permanent magnets, no liquid helium. An FPGA board turns each gate into pulses and digitises the signal. You program it from Castor or with SpinQit (Python, OpenQASM, Qiskit syntax). Here you send circuits through the lab queue: up to 30 one-qubit and 10 two-qubit gates.",
         check_el="Γιατί το μηχάνημα χρειάζεται βαθμονόμηση στην αρχή κάθε συνεδρίας;", check_en="Why does the machine need calibration at the start of each session?",
         misconception_el=None, circuit=[], limit_el="Τα όρια πυλών (30/10) είναι του κατασκευαστή και της ρύθμισης του portal.", engines=KNOW, next="B00"),
    # ------------------------------------------------------------------ L4: what two qubits cannot do
    dict(id="L406", names=['!όρια του μηχανήματος', '!limits of the machine', 'machine limits', 'τι δεν μπορεί'], rung="L4", pillar="computing", mode="K", wall=True,
         title_el="Εδώ σταματά το μηχάνημα", title_en="This is where the machine stops",
         question_el="Τι δεν μπορεί να κάνει το NMR των δύο qubit;", question_en="What can the two-qubit NMR not do?",
         keywords=["όρια", "limits", "τι δεν μπορεί", "what it cannot", "δεν γίνεται", "cannot", "περιορισμοί", "limitations", "περισσότερα qubit", "more qubits", "μεμονωμένη μέτρηση", "single shot", "shor", "κβαντική υπεροχή", "quantum advantage"],
         quote_el="«Μετρήσεις συνόλου: δεν υπάρχει μέτρηση ενός μόνου μορίου ούτε μέτρηση στη μέση του κυκλώματος, άρα ούτε διόρθωση σφαλμάτων με μετρήσεις.» (§12)",
         explain_el="Τρία όρια. Πρώτο, μόνο δύο qubit: όχι GHZ, Toffoli, Grover σε 8 στοιχεία, Shor. Δεύτερο, μετράμε μέσους όρους μορίων, όχι μεμονωμένα αποτελέσματα και όχι στη μέση του κυκλώματος. Τρίτο, ο θόρυβος: ένα ιδανικό 100% φαίνεται ~90%, και η σύμπλεξη είναι μικρό «ψευδοκαθαρό» μέρος. Από εδώ και πέρα συνεχίζουμε στον προσομοιωτή.",
         explain_en="Three limits. First, only two qubits: no GHZ, Toffoli, Grover over 8 items, Shor. Second, we measure averages over molecules, not single outcomes and not mid-circuit. Third, noise: an ideal 100% appears as ~90%, and entanglement is a small 'pseudo-pure' part. From here on we continue on the simulator.",
         check_el="Ποιο από τα τρία όρια σταματά την κβαντική διόρθωση σφαλμάτων;", check_en="Which of the three limits stops quantum error correction?",
         misconception_el=None, circuit=[], limit_el="Σε αυτό το σημείο η διαδρομή περνά στον προσομοιωτή: όσα ακολουθούν δεν τρέχουν στο NMR.", engines=KNOW, next="L401"),
    dict(id="L401", names=['!ghz'], rung="L4", pillar="computing", mode="S",
         title_el="Τρία ή περισσότερα qubit (GHZ)", title_en="Three or more qubits (GHZ)",
         question_el="Μπορώ να φτιάξω κατάσταση GHZ τριών qubit;", question_en="Can I make a 3-qubit GHZ state?",
         keywords=["ghz", "τρία qubit", "three qubits", "3 qubit", "3-qubit", "τριών qubit", "κλιμάκωση", "scaling", "πολλά qubit", "many qubits", "περισσότερα qubit", "more qubits"],
         quote_el="«Δεν κλιμακώνεται: το χρήσιμο σήμα των ψευδοκαθαρών καταστάσεων μειώνεται εκθετικά με το πλήθος n των qubits, περίπου ως n/2ⁿ.» (§12)",
         explain_el="Η GHZ (|000⟩ + |111⟩)/√2 θέλει τρία qubit: H και δύο CNOT. Το μηχάνημα έχει δύο, οπότε τρέχει μόνο στον προσομοιωτή. Με δύο qubit η αντίστοιχη κατάσταση είναι η |Φ⁺⟩ (B01). Στο NMR κάθε επιπλέον qubit μικραίνει το σήμα περίπου ως n/2ⁿ.",
         explain_en="GHZ (|000⟩ + |111⟩)/√2 needs three qubits: H and two CNOTs. The machine has two, so it runs only on the simulator. With two qubits the counterpart is |Φ+⟩ (B01). In NMR each extra qubit shrinks the signal roughly as n/2ⁿ.",
         check_el="Ποια κατάσταση δύο qubit μοιάζει με τη GHZ;", check_en="Which two-qubit state resembles GHZ?",
         misconception_el=None, circuit=[H(0), CN(0, 1), CN(1, 2)],
         limit_el="Αυτό θέλει περισσότερα qubit από όσα έχει το μηχάνημα: τρέχει μόνο σε προσομοιωτή.", engines=SIM, next="B01"),
    dict(id="L407", names=['!grover σε 8', '!grover over 8', 'grover 3 qubit', 'grover three qubits'], rung="L4", pillar="computing", mode="S",
         title_el="Grover σε 8 στοιχεία (3 qubit)", title_en="Grover over 8 items (3 qubits)",
         question_el="Πώς δουλεύει ο Grover όταν ψάχνω ανάμεσα σε οκτώ στοιχεία;", question_en="How does Grover work when I search among eight items?",
         keywords=["grover 8", "οκτώ στοιχεία", "eight items", "3 qubit", "three qubits", "ccz", "toffoli", "grover τρία qubit", "n = 8", "βέλτιστες επαναλήψεις", "optimal iterations"],
         quote_el="«Η πιθανότητα του στόχου δεν αυξάνει μονότονα με τις επαναλήψεις, γιατί ο Grover είναι ουσιαστικά μια περιστροφή που μπορεί να «ξεπεράσει» τον στόχο.» (§8.4)",
         explain_el="Με N = 8 είναι sin θ = 1/√8, θ ≈ 20,7°. Μετά από k επαναλήψεις η πιθανότητα του στόχου είναι sin²((2k + 1)θ). Για k = 1 είναι ~78%, για k = 2 είναι ~94,5%, για k = 3 πέφτει στο ~33%. Το κύκλωμα χρειάζεται CCZ (τρία qubit), γι' αυτό τρέχει μόνο στον προσομοιωτή.",
         explain_en="With N = 8, sin θ = 1/√8, θ ≈ 20.7°. After k iterations the target probability is sin²((2k + 1)θ). For k = 1 it is ~78%, for k = 2 ~94.5%, for k = 3 it falls to ~33%. The circuit needs a CCZ (three qubits), so it runs on the simulator only.",
         check_el="Πόσες επαναλήψεις είναι οι βέλτιστες για N = 8;", check_en="How many iterations are best for N = 8?",
         misconception_el=None, circuit=grover3(2), variants={"k = 1": grover3(1), "k = 2": grover3(2), "k = 3": grover3(3)},
         limit_el="Αυτό θέλει τρία qubit και πύλη CCZ: μόνο προσομοίωση, όχι στο NMR.", engines=SIM, next="L403"),
    dict(id="L402", names=['!toffoli', 'ccnot', 'ccx'], rung="L4", pillar="computing", mode="S",
         title_el="Toffoli: το αναστρέψιμο AND", title_en="Toffoli: the reversible AND",
         question_el="Μπορώ να τρέξω Toffoli στο μηχάνημα;", question_en="Can I run a Toffoli on the machine?",
         keywords=["toffoli", "ccnot", "ccx", "αναστρέψιμο and", "reversible and", "ημιαθροιστής", "half adder", "αθροιστής", "adder", "πρόσθεση", "addition"],
         quote_el="«Η Toffoli είναι καθολική για τον κλασικό αναστρέψιμο υπολογισμό, όπως η NAND για τον συνηθισμένο. Χρειάζεται όμως τρία qubits, οπότε δεν τρέχει στο δικύβιτο Gemini Mini.» (§4.4)",
         explain_el="Η Toffoli έχει δύο control και ένα target: |x, y, z⟩ → |x, y, z ⊕ (x ∧ y)⟩. Με το target στο 0 υπολογίζει το AND κρατώντας τις εισόδους. Θέλει τρία qubit, άρα μόνο προσομοιωτής. Με δύο qubit μπορείς να δεις το XOR (CNOT, B06), το «άθροισμα» του ημιαθροιστή.",
         explain_en="Toffoli has two controls and a target: |x, y, z⟩ → |x, y, z ⊕ (x AND y)⟩. With the target at 0 it computes AND while keeping the inputs. It needs three qubits, so simulator only. With two qubits you can see the XOR (CNOT, B06), the 'sum' of a half adder.",
         check_el="Ποιο κομμάτι του ημιαθροιστή χωρά σε δύο qubit;", check_en="Which part of a half adder fits in two qubits?",
         misconception_el=None, circuit=[X(0), X(1), {"g": "CCX", "c": [0, 1], "t": 2}],
         limit_el="Αυτό θέλει περισσότερα qubit από όσα έχει το μηχάνημα: τρέχει μόνο σε προσομοιωτή.", engines=SIM, next="B06"),
    dict(id="L403", names=['!shor'], rung="L4", pillar="computing", mode="K",
         title_el="Grover σε 8 στοιχεία και Shor", title_en="Grover over 8 items, and Shor",
         question_el="Μπορώ να τρέξω Grover με 8 στοιχεία ή τον αλγόριθμο Shor;", question_en="Can I run Grover over 8 items, or Shor's algorithm?",
         keywords=["shor", "παραγοντοποίηση", "factoring", "factor", "κρυπτογραφία", "cryptography", "rsa", "qft", "fourier", "n = 8", "n=8", "8 στοιχεία", "8 items", "τρικύβιτ"],
         quote_el="«Για N = 8, θ ≈ 20,7°: η πιθανότητα ξεκινά από 12,5% και για k = 1, 2, 3 γίνεται 78,1%, 94,5% και 33,0%. Η τρικύβιτη εκδοχή (N = 8) τρέχει στον ενσωματωμένο προσομοιωτή του Gemini Mini.» (§8.4)",
         explain_el="Ο Grover για N = 8 θέλει τρία qubit: με k = 1, 2, 3 επαναλήψεις ο στόχος βγαίνει 78,1%, 94,5% και 33,0%. Ο Shor παραγοντοποιεί αριθμούς με τον κβαντικό μετασχηματισμό Fourier· το NMR τον έτρεξε για το 15 = 3 × 5 με επτά qubit το 2001. Και τα δύο ξεπερνούν τα δύο qubit του μηχανήματος.",
         explain_en="Grover for N = 8 needs three qubits: with k = 1, 2, 3 iterations the target reaches 78.1%, 94.5% and 33.0%. Shor factors numbers with the quantum Fourier transform; NMR ran it for 15 = 3 × 5 with seven qubits in 2001. Both exceed the machine's two qubits.",
         check_el="Γιατί η πιθανότητα πέφτει στο 33% με τρεις επαναλήψεις;", check_en="Why does the probability drop to 33% with three iterations?",
         misconception_el="Ο Shor δεν «σπάει» σήμερα την κρυπτογραφία: θέλει χιλιάδες qubit με διόρθωση σφαλμάτων.",
         circuit=[], limit_el="Αυτό θέλει περισσότερα qubit από όσα έχει το μηχάνημα.", engines=SIM, next="C03"),
    dict(id="L404", names=['!τηλεμεταφορά', '!teleportation', 'teleport'], rung="L4", pillar="communication", mode="S",
         title_el="Κβαντική τηλεμεταφορά", title_en="Quantum teleportation",
         question_el="Μπορώ να κάνω τηλεμεταφορά στο μηχάνημα;", question_en="Can I do teleportation on the machine?",
         keywords=["τηλεμεταφορά", "teleportation", "teleport", "μεταφορά κατάστασης", "state transfer", "κβαντικό διαδίκτυο", "quantum internet"],
         quote_el="«Μετρήσεις συνόλου: δεν υπάρχει μέτρηση ενός μόνου μορίου ούτε μέτρηση στη μέση του κυκλώματος, άρα ούτε διόρθωση σφαλμάτων με μετρήσεις.» (§12)",
         explain_el="Η τηλεμεταφορά θέλει τρία qubit: την κατάσταση που στέλνουμε και ένα ζεύγος Bell. Συνήθως θέλει και μέτρηση στη μέση με κλασικό μήνυμα· εδώ τη γράφουμε με ελεγχόμενες πύλες (αναβαλλόμενη μέτρηση). Τρέχει στον προσομοιωτή. Με δύο qubit, το πιο κοντινό πείραμα είναι η υπερπυκνή κωδικοποίηση (C06).",
         explain_en="Teleportation needs three qubits: the state to send and a Bell pair. It usually needs a mid-circuit measurement and a classical message; here it is written with controlled gates (deferred measurement). It runs on the simulator. With two qubits, the closest experiment is superdense coding (C06).",
         check_el="Γιατί η τηλεμεταφορά δεν στέλνει πληροφορία πιο γρήγορα από το φως;", check_en="Why does teleportation not send information faster than light?",
         misconception_el=None, circuit=[RY(0, PI / 3), H(1), CN(1, 2), CN(0, 1), H(0), CN(1, 2), {"g": "CZ", "c": 0, "t": 2}],
         limit_el="Αυτό θέλει περισσότερα qubit από όσα έχει το μηχάνημα, και στο NMR δεν υπάρχει μέτρηση στη μέση του κυκλώματος (§12).", engines=SIM, next="C07"),
    dict(id="L405", names=['διόρθωση σφαλμάτων', 'error correction'], rung="L4", pillar="computing", mode="K",
         title_el="Διόρθωση σφαλμάτων και μέτρηση στη μέση", title_en="Error correction and mid-circuit measurement",
         question_el="Μπορώ να διορθώσω τα σφάλματα του μηχανήματος;", question_en="Can I correct the machine's errors?",
         keywords=["διόρθωση σφαλμάτων", "error correction", "qec", "μέτρηση στη μέση", "mid-circuit", "reset", "επαναφορά", "feedback", "ανάδραση", "if", "κλασικός έλεγχος", "classical control", "surface code"],
         quote_el="«Μετρήσεις συνόλου: δεν υπάρχει μέτρηση ενός μόνου μορίου ούτε μέτρηση στη μέση του κυκλώματος, άρα ούτε διόρθωση σφαλμάτων με μετρήσεις.» (§12)",
         explain_el="Η κβαντική διόρθωση σφαλμάτων χρησιμοποιεί επιπλέον qubit και μετρήσεις στη μέση του κυκλώματος για να εντοπίσει λάθη χωρίς να χαλάσει τα δεδομένα. Το NMR μετρά μόνο μέσους όρους στο τέλος και έχει δύο qubit, οπότε δεν γίνεται εδώ. Μπορείς όμως να μετρήσεις τον θόρυβο με τον δείκτη D (N06).",
         explain_en="Quantum error correction uses extra qubits and mid-circuit measurements to find errors without destroying the data. NMR only measures ensemble averages at the end and has two qubits, so it cannot be done here. You can, however, measure the noise with the D index (N06).",
         check_el="Γιατί μια απλή «αντιγραφή» του qubit δεν δουλεύει για διόρθωση;", check_en="Why does simply copying the qubit not work for correction?",
         misconception_el=None, circuit=[], limit_el="Αυτό θέλει περισσότερα qubit και μέτρηση στη μέση του κυκλώματος.", engines=SIM, next="N06"),
]


# QBook101 (QWorld) pointers: one short note per card, only where a notebook really matches the card.
# Licence (per the repo README): text and figures CC BY 4.0, code Apache 2.0. Notes are our own short summaries.
QB_URL = "https://qworld.net/qbook101/"
QB_CREDIT = "QWorld, QBook101 (CC BY 4.0), σύνοψη από το εργαστήριο · QWorld, QBook101 (CC BY 4.0), summarised by the lab"
QBOOK = {
    "B00": ("Hadamard Operator · Superposition", "Το QBook101 συγκρίνει την υπέρθεση με ένα κρυφό πιθανοτικό σύστημα: η δική μας άγνοια για ένα κλασικό νόμισμα δεν είναι υπέρθεση. Έχει και τα πειράματα με την H σε Qiskit.", "QBook101 contrasts superposition with a hidden probabilistic system: our ignorance about a classical coin is not superposition. It also has the H-gate experiments in Qiskit."),
    "B02": ("Hadamard Operator", "Το QBook101 ξεκινά με «κβαντική ρίψη νομίσματος» με την πύλη H, ως προθέρμανση πριν ορίσει το qubit αυστηρά.", "QBook101 opens with a 'quantum coin flip' using the H gate, as a warm-up before defining the qubit formally."),
    "B04": ("Bloch Sphere", "Η σφαίρα Bloch του QBook101 είναι μοναδιαία σφαίρα για την κατάσταση ενός qubit, με έξι σημεία αναφοράς.", "QBook101's Bloch sphere is a unit sphere for one qubit's state, with six reference points."),
    "B07": ("Single-qubit quantum gates", "Οι X και Y στο |0⟩ δίνουν καταστάσεις που διαφέρουν μόνο κατά καθολική φάση (|1⟩ και i|1⟩).", "X and Y on |0⟩ give states that differ only by a global phase (|1⟩ and i|1⟩)."),
    "B06": ("Two Qubits", "Στο QBook101 η κατάσταση |ab⟩ σημαίνει: το πρώτο qubit στο |a⟩ και το δεύτερο στο |b⟩, δηλαδή |a⟩⊗|b⟩.", "In QBook101 |ab⟩ means first qubit in |a⟩ and second in |b⟩, i.e. |a⟩⊗|b⟩."),
    "B01": ("Entanglement and Superdense Coding", "Η «Asja» εφαρμόζει H στο qubit της και μετά CNOT με το qubit του «Balvis»: έτσι φτιάχνεται η σύμπλεξη.", "'Asja' applies H to her qubit, then CNOT with 'Balvis''s qubit: that is how entanglement is made."),
    "B05": ("Multi-qubit gates", "Η SWAP αλλάζει |01⟩ ↔ |10⟩ και αφήνει τα |00⟩, |11⟩ ίδια.", "SWAP exchanges |01⟩ ↔ |10⟩ and leaves |00⟩, |11⟩ unchanged."),
    "P03": ("Phase Kickback", "Εφαρμόζουμε CNOT, αλλά επηρεάζεται το qubit ελέγχου, όχι μόνο ο στόχος.", "We apply a CNOT, yet the control qubit is affected, not only the target."),
    "C01": ("Deutsch's Algorithm", "Η f:{0,1}→{0,1} είναι σταθερή αν f(0) = f(1) και ισορροπημένη αν f(0) ≠ f(1). Τη ρωτάμε μόνο με ερωτήματα (oracle).", "f:{0,1}→{0,1} is constant if f(0) = f(1) and balanced if f(0) ≠ f(1). We may only query it (oracle)."),
    "C06": ("Entanglement and Superdense Coding", "Το QBook101 δίνει το ίδιο πρωτόκολλο βήμα-βήμα, με ασκήσεις.", "QBook101 gives the same protocol step by step, with exercises."),
    "L404": ("Quantum Teleportation", "Η «Asja» στέλνει ένα qubit στον «Balvis» μόνο με κλασική επικοινωνία (και ένα ζεύγος σύμπλεξης). Το QBook101 προτείνει να σχεδιάσεις το κύκλωμα με χαρτί και μολύβι.", "'Asja' sends a qubit to 'Balvis' using only classical communication (plus an entangled pair). QBook101 suggests drawing the circuit on paper."),
    "N04": ("Quantum Tomography", "Με 1000 αντίγραφα ενός qubit, η μέτρηση σε μία βάση δεν αρκεί για να μάθεις την κατάστασή του· χρειάζονται και άλλες μετρήσεις.", "With 1000 copies of a qubit, measuring in one basis is not enough to learn its state; you need other measurements too."),
    "E02": ("Correlation", "Το QBook101 δεν έχει CHSH, αλλά ξεκινά την κλασική συσχέτιση: δύο κουτιά με γεύμα που ανοίγεις και μαθαίνεις το άλλο. Αυτό είναι το κλασικό σημείο αναφοράς του S ≤ 2.", "QBook101 has no CHSH, but it starts classical correlation: two lunch boxes, open one and you know the other. That is the classical baseline for S ≤ 2."),
}


# "Choose your own adventure": every card ends with 2-3 next steps, in the student's words.
# Paths go from the first qubit to the hardest 2-qubit experiments, then to the wall card L406,
# then on to simulator-only cards. (id: [(target, Greek label, English label), ...])
CHOICES = {
    "B10": [("B11", "Πώς διαβάζω ένα κύκλωμα;", "How do I read a circuit?"), ("B00", "Ξεκίνα: τι είναι ένα qubit;", "Start: what is a qubit?"), ("N01", "Πώς ένας πυρήνας γίνεται qubit;", "How does a nucleus become a qubit?")],
    "B11": [("B12", "Ποιες είναι οι βασικές πύλες;", "What are the core gates?"), ("B00", "Πάμε στο πρώτο qubit", "On to the first qubit")],
    "B12": [("B13", "Πώς στρέφω όσο θέλω;", "How do I turn by any amount?"), ("P01", "Πώς γίνεται ορατή η φάση;", "How do I make phase visible?")],
    "B13": [("B14", "Πώς δένω δύο qubit;", "How do I tie two qubits together?"), ("N09", "Πώς ρυθμίζεται ο παλμός;", "How is the pulse tuned?")],
    "B14": [("B15", "Πώς διαβάζω το αποτέλεσμα;", "How do I read the result?"), ("B06", "Δες τη CNOT αναλυτικά", "See CNOT in detail")],
    "B15": [("B00", "Πάμε στο πρώτο qubit", "On to the first qubit"), ("N04", "Πώς διαβάζει το NMR;", "How does the NMR read it?")],
    "B00": [("B02", "Τι γίνεται αν βάλω δεύτερη H;", "What if I add a second H?"), ("B03", "Πώς ρυθμίζω τις πιθανότητες;", "How do I set the probabilities?"), ("B07", "Πώς αναποδογυρίζω ένα qubit;", "How do I flip a qubit?")],
    "B02": [("B03", "Πώς φτιάχνω 75% – 25%;", "How do I make 75% – 25%?"), ("P01", "Πώς γίνεται ορατή η φάση;", "How do I make phase visible?")],
    "B03": [("B04", "Πού είναι αυτό στη σφαίρα Bloch;", "Where is this on the Bloch sphere?"), ("N09", "Πώς ρυθμίζεται ο παλμός;", "How is the pulse tuned?")],
    "B04": [("B07", "Πώς αναποδογυρίζω ένα qubit;", "How do I flip a qubit?"), ("P05", "Πώς μετρώ τη φάση;", "How do I measure phase?")],
    "B07": [("B06", "Πώς δένω δύο qubit;", "How do I tie two qubits together?"), ("N01", "Τι είναι φυσικά το qubit εδώ;", "What is the qubit physically here?")],
    "B06": [("B08", "Τι γίνεται με δύο CNOT;", "What happens with two CNOTs?"), ("B01", "Φτιάξε σύμπλεξη", "Make entanglement")],
    "B08": [("B01", "Φτιάξε σύμπλεξη", "Make entanglement"), ("B05", "Πόσο κοστίζει ένα SWAP;", "What does a SWAP cost?")],
    "B01": [("E01", "Είναι πράγματι συμπλεγμένο;", "Is it really entangled?"), ("E03", "Ποιες είναι οι τέσσερις Bell;", "What are the four Bell states?"), ("C06", "Στείλε 2 bits με 1 qubit", "Send 2 bits with 1 qubit")],
    "E01": [("E03", "Ποιες είναι οι τέσσερις Bell;", "What are the four Bell states?"), ("E02", "Δοκίμασε το τεστ CHSH", "Try the CHSH test")],
    "E03": [("E04", "Πώς τις ξεχωρίζω;", "How do I tell them apart?"), ("C06", "Στείλε 2 bits με 1 qubit", "Send 2 bits with 1 qubit")],
    "E04": [("C06", "Στείλε 2 bits με 1 qubit", "Send 2 bits with 1 qubit"), ("N03", "Είναι αληθινή η σύμπλεξη στο NMR;", "Is entanglement real in NMR?")],
    "P01": [("P04", "Τι είναι οι S και T;", "What are S and T?"), ("P05", "Φτιάξε συμβολόμετρο φάσης", "Build a phase interferometer")],
    "P04": [("P05", "Φτιάξε συμβολόμετρο φάσης", "Build a phase interferometer"), ("P02", "Τι είναι η CZ;", "What is CZ?")],
    "P05": [("S01", "Προσομοίωσε δύο σπιν", "Simulate two spins"), ("N05", "Γιατί χαλά το σήμα;", "Why does the signal decay?")],
    "P02": [("P03", "Τι είναι το phase kickback;", "What is phase kickback?"), ("C00", "Πώς κρύβω μια συνάρτηση σε κουτί;", "How do I hide a function in a box?")],
    "P03": [("C00", "Πώς κρύβω μια συνάρτηση σε κουτί;", "How do I hide a function in a box?"), ("C01", "Τρέξε τον αλγόριθμο Deutsch", "Run Deutsch's algorithm")],
    "B05": [("C00", "Πώς κρύβω μια συνάρτηση σε κουτί;", "How do I hide a function in a box?"), ("N06", "Γιατί ο θόρυβος μεγαλώνει;", "Why does noise grow?")],
    "C00": [("C01", "Τρέξε τον αλγόριθμο Deutsch", "Run Deutsch's algorithm"), ("C02", "Ψάξε ανάμεσα σε 4 στοιχεία (Grover)", "Search among 4 items (Grover)")],
    "C01": [("C02", "Ψάξε ανάμεσα σε 4 στοιχεία (Grover)", "Search among 4 items (Grover)"), ("L406", "Και με περισσότερα qubit;", "And with more qubits?")],
    "C02": [("C03", "Τι γίνεται με δύο επαναλήψεις;", "What about two iterations?"), ("L406", "Και με περισσότερα στοιχεία;", "And with more items?")],
    "C03": [("E02", "Δοκίμασε το τεστ CHSH", "Try the CHSH test"), ("L406", "Μέχρι πού φτάνει το μηχάνημα;", "How far does the machine go?")],
    "E02": [("C06", "Στείλε 2 bits με 1 qubit", "Send 2 bits with 1 qubit"), ("C07", "Φτιάξε κλειδί (BB84)", "Make a key (BB84)")],
    "C06": [("C07", "Φτιάξε κλειδί (BB84)", "Make a key (BB84)"), ("L404", "Στείλε ένα qubit (τηλεμεταφορά)", "Send a qubit (teleportation)")],
    "C07": [("C08", "Τι γίνεται αν κάποιος ακούει;", "What if someone listens?"), ("L406", "Και με πραγματικά φωτόνια;", "And with real photons?")],
    "C08": [("L404", "Στείλε ένα qubit (τηλεμεταφορά)", "Send a qubit (teleportation)"), ("L406", "Μέχρι πού φτάνει το μηχάνημα;", "How far does the machine go?")],
    "S01": [("N02", "Τι είναι η σύζευξη J;", "What is the J coupling?"), ("M01", "Ρύθμισε μια γωνία με βελτιστοποίηση", "Tune an angle by optimisation")],
    "N09": [("N05", "Πόσο ζει το σήμα;", "How long does the signal live?"), ("B03", "Πίσω στις πιθανότητες", "Back to probabilities")],
    "M01": [("N06", "Πόσο ακριβές είναι;", "How accurate is it?"), ("L406", "Μέχρι πού φτάνει το μηχάνημα;", "How far does the machine go?")],
    "N01": [("N02", "Πώς μιλούν τα δύο qubit;", "How do the two qubits talk?"), ("B07", "Πίσω στα πειράματα", "Back to the experiments")],
    "N02": [("P02", "Φτιάξε μια CZ", "Make a CZ"), ("S01", "Προσομοίωσε δύο σπιν", "Simulate two spins")],
    "N03": [("N04", "Πώς διαβάζουμε το αποτέλεσμα;", "How do we read the result?"), ("E04", "Δες τη σύμπλεξη στην πράξη", "See entanglement in action")],
    "N04": [("N05", "Πόσο ζει το σήμα;", "How long does the signal live?"), ("N06", "Γιατί δεν είναι ποτέ 100%;", "Why is it never 100%?")],
    "N05": [("N06", "Γιατί δεν είναι ποτέ 100%;", "Why is it never 100%?"), ("P05", "Δες το σε πείραμα φάσης", "See it in a phase experiment")],
    "N06": [("N07", "Τι κάνει καλά το NMR;", "What does NMR do well?"), ("M01", "Δοκίμασε μια παραμετρική πύλη", "Try a parametrised gate")],
    "N07": [("N08", "Μπες μέσα στο μηχάνημα", "Go inside the machine"), ("L406", "Τι δεν μπορεί να κάνει;", "What can it not do?")],
    "N08": [("B00", "Ξεκίνα τα πειράματα", "Start the experiments"), ("L406", "Τι δεν μπορεί να κάνει;", "What can it not do?")],
    "L406": [("L401", "Συνέχισε στον προσομοιωτή: 3 qubit", "Continue on the simulator: 3 qubits"), ("L407", "Grover σε 8 στοιχεία (προσομοίωση)", "Grover over 8 items (simulation)"), ("B00", "Πίσω στην αρχή, στο μηχάνημα", "Back to the start, on the machine")],
    "L401": [("L402", "Φτιάξε το αντίστροφο AND (Toffoli)", "Make the reversible AND (Toffoli)"), ("L407", "Grover σε 8 στοιχεία", "Grover over 8 items"), ("L406", "Πίσω στα όρια του μηχανήματος", "Back to the machine's limits")],
    "L402": [("L407", "Grover σε 8 στοιχεία", "Grover over 8 items"), ("L404", "Στείλε ένα qubit (τηλεμεταφορά)", "Send a qubit (teleportation)")],
    "L407": [("L403", "Και ο Shor;", "And Shor?"), ("L404", "Στείλε ένα qubit (τηλεμεταφορά)", "Send a qubit (teleportation)")],
    "L403": [("L404", "Στείλε ένα qubit (τηλεμεταφορά)", "Send a qubit (teleportation)"), ("L405", "Και τα σφάλματα;", "And the errors?")],
    "L404": [("L405", "Και τα σφάλματα;", "And the errors?"), ("C07", "Πίσω στο μηχάνημα: κλειδί BB84", "Back on the machine: BB84 key")],
    "L405": [("N06", "Πίσω στο μηχάνημα: μέτρησε τον θόρυβο", "Back on the machine: measure the noise"), ("B00", "Ξεκίνα πάλι από την αρχή", "Start again from the beginning")],
}


QUOTE_FROM_ID = {"B11": "B00", "B12": "B07", "B13": "N09", "B14": "B06", "B15": "B00"}   # verbatim quote of an existing card
QUOTE_FROM = {}

UNITS = [
    ("U1", "Γνώρισε τα εργαλεία", "Meet the tools", ["B11", "B12", "B13", "B14", "B15"]),
    ("U2", "Ένα qubit", "One qubit", ["B10", "B00", "B02", "B03", "B04", "B07", "P01", "P04", "P05"]),
    ("U3", "Δύο qubit και σύμπλεξη", "Two qubits and entanglement", ["B06", "B08", "B01", "E01", "E03", "E04", "P02", "P03", "B05"]),
    ("U4", "Αλγόριθμοι και επικοινωνία", "Algorithms and communication", ["C00", "C01", "C02", "C03", "E02", "C06", "C07", "C08"]),
    ("U5", "Το ίδιο το μηχάνημα", "The machine itself", ["N01", "N02", "N03", "N04", "N05", "N06", "N07", "N08", "N09", "S01", "M01"]),
    ("U6", "Πέρα από το μηχάνημα: προσομοίωση", "Beyond the machine: simulation", ["L406", "L401", "L402", "L407", "L403", "L404", "L405"]),
]
MINUTES = {"K": 4, "H": 6, "E": 7, "S": 8}


# ---- use-case cards from USE_CASES_2QUBIT.md (cards/usecases.py): extra cards, links from older cards, unit U7
import usecases as UC  # noqa: E402

_new, _new_choices = UC.build()
_by = {c["id"]: c for c in _new}
CARDS.extend(_by[i] for i in UC.ORDER)
assert set(UC.ORDER) == set(_by), set(UC.ORDER) ^ set(_by)
CHOICES.update(_new_choices)
for _cid, (_to, _el, _en) in UC.EXTRA_CHOICES.items():
    CHOICES[_cid].append((_to, _el, _en))
for _c in CARDS:
    _c["spec_ids"] = sorted(s for s, ids in UC.SPEC_MAP.items() if _c["id"] in ids)
    _c["names"] = list(_c.get("names", [])) + UC.ALIAS_NAMES.get(_c["id"], [])
    _c.setdefault("mode_label", _c["mode"])
UNITS.append((UC.UNIT[0], UC.UNIT[1], UC.UNIT[2], UC.ORDER))


def _ideal(circ):
    if not circ:
        return None
    if C.n_qubits(circ) <= 2:
        return ideal.run(circ)["probabilities"]
    from engines import aer
    return aer.run(circ, 0)["probabilities"] if aer.AVAILABLE else None


def _fmt(p):
    return ", ".join(f"|{k}⟩ {round(v * 100):d}%" for k, v in p.items() if v > 0.005) if p else "—"


def build():
    out = []
    by_id = {c["id"]: c for c in CARDS}
    QUOTE_FROM.update({k: by_id[v]["quote_el"] for k, v in QUOTE_FROM_ID.items()})
    out = []
    for c in CARDS:
        c = dict(c)
        c.setdefault("source", SRC)
        if c.get("quote_el") is None:
            c["quote_el"] = QUOTE_FROM[c["id"]]
        c.setdefault("limit_el", "")
        c["provisional_id"] = False
        c["circuit_svg"] = draw_svg(c["circuit"])
        if c.get("variants"):
            c["variants_svg"] = {k: draw_svg(v) for k, v in c["variants"].items()}
        c["minutes"] = MINUTES[c["mode"]] + (2 if c.get("variants") else 0)
        c["choices"] = [{"to": t, "el": el, "en": en} for t, el, en in CHOICES[c["id"]]]
        if c["id"] in QBOOK:
            t, el, en = QBOOK[c["id"]]
            c["qbook"] = {"title": t, "note_el": el, "note_en": en, "url": QB_URL, "credit": QB_CREDIT}
        p = _ideal(c["circuit"])
        c["ideal"] = {k: round(v, 4) for k, v in p.items()} if p else None
        if c.get("variants"):
            c["ideal_variants"] = {k: _fmt(_ideal(v)) for k, v in c["variants"].items()}
            c["expected_el"] = "; ".join(f"{k}: {v}" for k, v in c["ideal_variants"].items())
        else:
            c["expected_el"] = _fmt(p)
        out.append(c)
    ids = [c["id"] for c in out]
    assert len(ids) == len(set(ids)), "duplicate card id"
    for c in out:
        assert not c.get("next") or c["next"] in ids, (c["id"], c["next"])
        assert len(c["explain_el"].split()) <= 75 and len(c["explain_en"].split()) <= 75, c["id"]
        assert 2 <= len(c["choices"]) <= 3, (c["id"], "needs 2-3 choices")
        assert all(x["to"] in ids and x["to"] != c["id"] for x in c["choices"]), (c["id"], "bad choice target")
    assert set(CHOICES) == set(ids), set(CHOICES) ^ set(ids)
    seen, todo = {"B10"}, ["B10"]          # every card must be reachable by following choices from the start
    by = {c["id"]: c for c in out}
    while todo:
        for x in by[todo.pop()]["choices"]:
            if x["to"] not in seen:
                seen.add(x["to"]); todo.append(x["to"])
    assert seen == set(ids), ("unreachable cards", set(ids) - seen)
    in_units = [i for _, _, _, cs in UNITS for i in cs]
    assert sorted(in_units) == sorted(ids), ("cards not in exactly one unit", set(ids) ^ set(in_units))
    for uid, _, _, cs in UNITS:
        for n, i in enumerate(cs, 1):
            by[i]["unit"], by[i]["lesson_no"] = uid, n
    return {"nmr_box": {"el": UC.NMR_BOX_EL, "en": UC.NMR_BOX_EN}, "spec_map": UC.SPEC_MAP, "priority": UC.PRIORITY, "note": "Two-qubit card set, built by cards/build_cards.py from the EEF 2026 paper and the SpinQ portal tour. "
                    "Expected values come from the ideal simulator.", "units": [{"id": u, "title_el": a, "title_en": b, "cards": cs, "minutes": sum(by[i]["minutes"] for i in cs)} for u, a, b, cs in UNITS], "cards": out}


if __name__ == "__main__":
    data = build()
    (HERE / "cards.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    print(len(data["cards"]), "cards")
    out = HERE / "use_cases"           # one file per use-case card, in the library's suggested format
    out.mkdir(exist_ok=True)
    for c in data["cards"]:
        if c["id"] in UC.ORDER:
            rec = {"id": c["id"], "spec_id": c["spec_id"], "title_en": c["title_en"], "title_el": c["title_el"], "pillar": c["pillar"], "level": c["rung"],
                   "mode": c.get("mode_label", c["mode"]), "student_asks_en": c["question_en"], "student_asks_el": c["question_el"],
                   "keywords": c["keywords"], "recipe_id": c["recipe_id"], "params_default": c.get("params_default"), "circuit": c["circuit"],
                   "variants": c.get("variants"), "expected": c["expected_el"], "facts": c.get("facts", []), "teaches_en": c["teaches_en"], "teaches_el": c["teaches_el"],
                   "limit_en": c["limit_en"], "limit_el": c["limit_el"], "nmr_box": c["nmr_box"], "next": c["next"], "references": c.get("references", [])}
            (out / f"{c['id']}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), "utf-8")
