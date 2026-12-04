# El Professor: intro site and professor for the 2-qubit NMR machine

A standalone app, separate from the Quantum Table game (it shares nothing with `../app.py`).
It runs on **one PC on the lab network** (tested target: Intel i5, 8 GB RAM) and students open it
from their phones on the same Wi-Fi. **No cloud model is ever called**: the professor uses
[Ollama](https://ollama.com) on this PC (or on a stronger PC set in `OLLAMA_URL`), and when no
model answers it still works with rule-based answers labelled «απάντηση χωρίς μοντέλο».

## Install on the LAN PC (once)

1. Install **Python 3.11+** (Windows: from python.org, tick "Add python.exe to PATH").
2. Install **Ollama** (ollama.com/download). Leave it on its default `127.0.0.1:11434`:
   only this app talks to it, so the model is not exposed to the network.
3. Pull the model. On 8 GB RAM use a 4B model at 4-bit (about 3–3.5 GB in memory):
   ```
   ollama pull qwen3.5:4b
   ```
   If that tag is not available in your Ollama version, use `qwen3:4b` and set
   `OLLAMA_MODEL=qwen3:4b` in `.env`. Do not use 9B models on this PC (too slow, too much RAM).
4. Get the code: clone the repo, or copy the `kathigitis/` folder to the PC.

## Run

- **Windows** (PowerShell, inside `kathigitis/`): `.\run.ps1`
  (if scripts are blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once)
- **Linux**: `./run.sh`

The first run creates `.env` from `.env.example`, a `.venv`, installs the packages and pulls the
model. It prints the address students use, for example `http://192.168.1.23:8090`.

**Windows firewall** (once, PowerShell as administrator), so phones can reach the port:
```
New-NetFirewallRule -DisplayName "Kathigitis 8090" -Direction Inbound -Protocol TCP -LocalPort 8090 -Action Allow -Profile Private
```
Make sure the lab network is set as **Private** in Windows network settings.

Tips for an 8 GB PC: close the browser tabs you do not need on that PC; the first answer after a
pause takes longer while the model loads (it then stays loaded for 30 minutes). If answers take
over ~60 s, the app falls back to rule-based answers on its own.

## What is in it

| Part | Where |
|---|---|
| Engines, one interface `run(circuit, shots)` | `engines/aer.py` (Qiskit Aer), `engines/ideal.py` (numpy, used if Aer is missing), `engines/nmr_twin.py` |
| NMR simulation with noise | `engines/nmr_twin.py`: port of the model in the report's web simulation (bits-to-qubits) |
| Cards (68: paper cards, use cases, public Q-cards) | `cards/cards.json`, quotes from the EEF 2026 paper with section numbers |
| Deterministic plan | `professor/plan.py` |
| Persona prompts | `professor/system_el.txt`, `professor/system_en.txt` |
| Ollama call, validation, fallback, log | `professor/answer.py`, log in `out/professor_log.jsonl` (no names) |
| Pages | `static/` (no CDNs, no external fonts; works offline) |
| Tests | `tests/` (`python -m pytest -q tests`) |

See `STATUS.md` for what is done and what is open.

## Sources and licences

- Core cards: I. Theodonis, «Από τα bits στα qubits», ΕΕΦ 2026.
- Pointers on 13 cards: [QWorld QBook101](https://qworld.net/qbook101/). Text and figures are CC BY 4.0, code snippets Apache 2.0, per the README of the QBook101 repository (copy: github.com/ioannis75/Qworld-Quantum-Computing-Course). We only add short summaries of our own (the `qbook` field of a card, built in `cards/build_cards.py`) and a link, with credit to QWorld. We changed nothing in their material; a summary is marked as ours.
- BB84 card (C07): the standard protocol (Bennett–Brassard 1984), circuit written for this lab. Not from the paper or QBook101.

Circuit pictures: `cards/circuit_svg.py` draws each card's circuit (and each variant) as an inline SVG at build time (`python cards/build_cards.py`). No library, no network; the colours follow the light/dark theme.

Card flow ("choose your own adventure"): every card ends with 2–3 choices (`CHOICES` in `cards/build_cards.py`). Paths go from the first qubit to the hardest two-qubit experiments, then to the card "Εδώ σταματά το μηχάνημα" (L406), then on to simulator-only cards (marked 💻). The build fails if a card has no choices or cannot be reached from the start card B10.

Lessons: the cards are grouped into 6 units (`UNITS` in `cards/build_cards.py`), each lesson with an estimated time. The home page has a "where you left off" panel and a progress bar; "Μαθήματα" lists all units. Progress ("Το κατάλαβα") is kept only in the student's browser (localStorage), never sent to the server. Unit 1 (B11–B15: reading a circuit, core gates, rotations, two-qubit gates, measurement) is written in our own words for this lab; the idea of short timed lessons in units is a common teaching format, no text or layout is copied from another site.

## Two-qubit use cases (4 Dec 2026)
The lab's library `cards/USE_CASES_2QUBIT.md` is now part of the card set: 19 new cards (unit U7 "Χρήσεις ανά πυλώνα", 49 → 68 cards), built by `cards/usecases.py` from the library, and the rest of the library mapped onto the older cards. Every library ID resolves to a card: `SPEC_MAP` in `cards/usecases.py` (also in `cards.json` as `spec_map`; the MCP `get_card` accepts a library ID such as `K02`). Where a library ID was already taken by an older card with another meaning, the new card has a `U` in front: UB04 echo, UB05 tomography, UB06 independent addressing, UC03 phase estimation, UE04 entanglement check, UQ01 classifier, UQ02 kernel. Older cards answer the rest (e.g. K02 → E02 CHSH, K01 → C07/C08 BB84, C04 → C06 superdense coding).

- **Every number on a new card is computed**, not typed: by the ideal simulator from the card's own circuits, and for C05 (noise folding) from the NMR noise model, labelled as such. `tests/test_usecases.py` recomputes them from the circuits.
- **H2 (S02)**: the two-qubit Hamiltonian comes from first principles (`cards/h2_hamiltonian.py`: pyscf STO-3G, own Jordan-Wigner, one-up-one-down sector, checked against full CI) and is stored in `cards/h2_data.json`. At 0.735 Å: electronic energy −1.85728 Ha, total −1.13731 Ha, the values of the library. In this orbital labelling the YY coefficient is exactly 0, so XX and the Z terms are enough; the YY run is on the card anyway. One Ry then CNOT reaches the exact ground state (error below 1e-7 Ha).
- **Label and rung on every card** (L0–L4; H, E, S, or SDK?). The prompt for the local model includes them, the card's limit, the computed numbers, and for entanglement cards (K03, M02, UE04, F01) the NMR box word for word (`nmr_box` in `cards.json`; the Greek text is our translation of the library's English text).
- **SDK? cards (UB04 echo, M03 dynamical decoupling)** are knowledge cards for now: the circuit format has no delay, so nothing runs until Step 0 shows that the SDK has timed delays.
- **F02 (Peres–Mermin) runs only as a demonstration**: the hardware would always score the quantum maximum, so the card says so and points to CHSH (E02).
- One file per new card in the library's suggested format: `cards/use_cases/<ID>.json` (made by `build_cards.py`).
- Not done: teleportation, repetition code, three-party entanglement etc. stay on the L4 simulator cards (L401–L407); no new L4 card was needed.

## Intro animation and references (4 Dec 2026)
The home page opens with the animated intro of the EEF talk («Από τα bits στα qubits», from MRI to qubits, 90 s), taken from the public page of the simulation (repo ioannis75/bits-to-qubits). `static/bits-to-qubits/index.html` is a copy of that page's `index.html` with two changes: the Google Fonts links are removed (offline, system fonts instead) and `?embed=1` shows only the animation. The same copy opens in full (simulation and circuit composer) from the link under the animation. If the original page changes, copy the new `index.html` over it and re-apply those two changes. A "References and more" list on the Simulators page, and a link on every NMR card, point to the public page https://ioannis75.github.io/bits-to-qubits/ and the GitHub repo; cards also list their own references (`references`).

## Question bank (3 Dec 2026)
`cards/question_bank.json` holds 48 public questions ranked by Google search volume (Serpstat via Treg), each with a short answer in Greek and English linked to a card. Ten new plain-language cards (Q01–Q10, `cards/public_cards.json`, original text) cover what the old set did not: what a quantum computer is, do they exist, uses, encryption and Q-Day, Schrödinger's cat, entanglement myths, AI, hype and stocks, how to start. The home page shows the questions as a clickable cloud (`/api/questions`). `prewarm.bat` now caches the answers to these questions first (`--no-bank` skips them). Cards are not generated by `build_cards.py`; edit `public_cards.json` directly.

## License

© 2026 Ioannis Theodonis (School of Applied Mathematical and Physical Sciences, NTUA). Code under [MIT](../LICENSE), content (cards, question bank, texts, persona prompts) under [CC BY 4.0](../LICENSE-CONTENT). QWorld QBook101 material keeps its own licence (see "Sources and licences" above). Part of NTUA's background in the Erasmus+ project QUANTUM-LEAP (2026-1-PL01-KA220-HED-000464860).
