# STATUS (2026-12-01, updated)

## Runs
- LAN app (`DEPLOY=lan`), one port, Greek first with English toggle; pages: Home, How it works,
  Ladder, Experiments (+ card pages), Ask the professor, Limits, Simulators, Instructor.
- Engines: Qiskit Aer (ideal), numpy ideal (same results, 2 qubits), NMR simulation with noise.
- Every result shows its engine label. Card pages show ideal vs "expected on a typical machine"
  with the report's index D = ½ Σ|p − q|, and an empty hardware column.
- Professor: deterministic plan (20/20 of `tests/professor_cases.json` with the model off,
  card, engines and level), Ollama-only call, JSON validation, rule-based fallback, log.

## nmr_twin calibration
Values taken from the web simulation's source (index.html in ioannis75/bits-to-qubits),
so no fitting was needed: tomography σ = 0.012; pulse amplitude error +1.5% (¹H), −1.2% (³¹P)
on Mini and +0.8%, −0.64% on Mini Pro. Results (σ = 0, mean over the 4 variants):

| Device | Deutsch F | target | Grover F | target |
|---|---|---|---|---|
| Mini | 0.857 | 0.86 | 0.803 | 0.80 |
| Mini Pro | 0.898 | 0.90 | 0.864 | 0.86 |

Ideal limit (all noise off) equals the ideal engine for every 2-qubit card (test).

## Not built yet / open items
- SpinQ path: `engines/spinq.py` sends jobs to the lab's existing spinq-portal queue
  (POST /api/jobs, GET /api/jobs/{id}?wait=) as user "kathigitis". The portal is unchanged.
  Tested against a local copy of the portal with PORTAL_HW_KIND=sim, not yet on the machine.
- USB package for the portal PC (Windows, Python 3.10, offline wheels): `usb/` + build steps below.
- `NMR_IDEA_TO_CIRCUIT_PROMPT.md` and `USE_CASES_2QUBIT.md` not received: no free-form
  idea-to-circuit router, card IDs are provisional, 12 cards (10 from the paper, XOR oracle and
  CHSH from the portal's /tour/).
- Gate budget: the portal accepts 30 one-qubit / 10 two-qubit gates (its config, "a guess");
  the professor's plan uses a placeholder of 4 CNOT-equivalents for "within budget".
- SDK delays: unknown.
- Teaching text: only the EEF 2026 paper (22 pages, sections 1–13) is available. The spec's
  section numbers (six lab experiments in §11–12, misconceptions §13.3, glossary §15) refer to a
  longer report; a Word or Markdown export of it is needed.
- Pagonis simulator: left out by Ioannis's decision (2026-11-30).
- Model response time on the i5: not measured yet (Ollama could not be installed in the build
  environment). Measure the median over the 20 test questions on the PC.
- Boxd deployment (option B), job queue and outbound worker: not built; Ioannis asked for a LAN PC first.

## Building the USB zip
Download Windows wheels for Python 3.10 into `wheels/` (on any machine):
`pip download -r usb/requirements-win.txt -d wheels --only-binary=:all: --platform win_amd64 --python-version 3.10 --implementation cp`
plus their dependencies; then zip app.py, engines, professor, cards, static, tests, README*,
STATUS.md, usb/* (at the top level) and wheels/ into a folder named `kathigitis`.
