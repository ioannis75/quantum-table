# Two-qubit use-case library: all pillars of quantum technologies, bottom-up

Companion to `NMR_IDEA_TO_CIRCUIT_PROMPT.md`. Each card below is one recipe (circuit + expected result) plus one explanation card the local model may use to answer a student's question. The model answers only from the card text and the numbers returned by the run. It never invents physics or numbers.

## Mode labels (show them on every result)

- **H** hardware-ready: native on the NMR machine, or a direct expectation-value readout.
- **E** hardware with an ensemble caveat: runs on the SpinQ machine, but the result is an ensemble average from pseudo-pure states. Never say "entangled" or "random bit" without the caveat text in the NMR box below.
- **S** simulator only (Aer). Say so on the page.
- **SDK?** needs a delay or timed pulse the SDK may not expose. Check in Step 0, otherwise run as S.

## Budget and NMR caveats (put these in README and on the page)

- Plan at most about 10 two-qubit gates and 30 single-qubit gates per circuit until Step 0 confirms the limits of this unit. An older Gemini Mini spec lists more than 30 single-qubit and more than 10 two-qubit gate operations with coherence above 20 ms; the Mini Pro has longer coherence. Verify on the installed unit.
- Vendor fidelities are about 0.80 to 0.90 for Grover and Deutsch. Judge hardware with a tolerance and show simulator counts beside it.
- NMR reads ensemble expectation values over many molecules. There are no shots, no single-shot random bits and no mid-circuit measurement with feed-forward (confirm in Step 0). A hardware result is a set of probabilities, not counts; "shots" apply to simulators only.
- NMR box (use verbatim in the "Explain" output for any entanglement card): "NMR uses pseudo-pure states. A pseudo-entangled state is separable when the pure fraction is small (below 1/3 for two qubits), so a Bell-like signal here shows the same expectation values as an entangled state, but whether the state is truly entangled is a debated point. We report correlations, not entanglement."

## The bottom-up ladder

- **L0** one qubit: state, control, phase, readout.
- **L1** two qubits, no entanglement: independent control, CNOT as a gate, state transfer.
- **L2** entanglement: Bell states, correlations in two bases, verification.
- **L3** pillar use cases: computing, simulation, communication, sensing, foundations, machine learning and optimisation.
- **L4** limits: what two qubits cannot show, and what the next rung (three qubits or more) would add.

Every answer to a student question names the rung it sits on and points one rung down if the student is lost, one rung up if they are ready.

---

## L0 and L1: foundations

### B01 superposition_bloch (H)
- Student asks: What is a qubit? What does the Bloch sphere mean?
- Circuit: Ry(theta) then Rz(phi) on qubit 0, measure Z. Qubit 1 idle.
- Expected: P(0) = cos²(theta/2). Sweep theta over 0 to pi.
- Teaches: probabilities come from angles; phase is invisible in Z.
- Limit: Z readout hides phi. Next rung: B05 tomography.

### B02 rabi_sweep (H)
- Student asks: How do you control a qubit with a pulse?
- Circuit: Rx(theta) sweep, measure Z.
- Expected: sinusoidal P(1) = sin²(theta/2).
- Teaches: pulse area equals rotation angle; this is what NMR does natively.
- Limit: ideal rotation only. Next rung: B03.

### B03 ramsey_fringes (H or E)
- Student asks: How can a qubit sense something?
- Circuit: H, Rz(phi), H, measure Z. Here phi stands for the phase picked up from a field.
- Expected: P(0) = cos²(phi/2).
- Teaches: phase accumulation turned into a probability; the root of quantum sensing (see M01).
- Limit: phi is applied by a gate, not by a real field, unless the SDK exposes delays (SDK?).

### B04 echo_and_decay (SDK?)
- Student asks: Why do qubits forget?
- Circuit: superposition, delay, optional pi pulse in the middle (echo), readout.
- Expected: decay with delay; echo recovers the phase lost to static field differences.
- Teaches: T1, T2, why sensors and computers care about coherence.
- Limit: needs timed delays. If not exposed, run as S with a noise model and label it.

### B05 tomography_1q_2q (H)
- Student asks: How do I know which state I made?
- Circuit: measure X, Y, Z (single qubit) or the 9 Pauli settings (two qubits).
- Expected: reconstruct rho; show purity and fidelity to the target.
- Teaches: a state is a measured object, not an assumption. Tomography is the NMR standard.
- Limit: NMR has no shots: each readout is an ensemble average over ~10²⁰ molecules, and the error comes from detector noise, pulse errors and field drift, not from sampling. The Mini screen shows only the diagonal of ρ (populations), so full two-qubit tomography needs extra runs with basis-change gates before readout (9 Pauli settings, or the 6 readout experiments the Gemini uses, report section 9.5). Check in Step 0 whether the SDK returns the full ρ. Run time per job, not shots, is the cost.

### B06 independent_addressing (H)
- Student asks: Can I control each qubit separately?
- Circuit: different rotations on qubit 0 and qubit 1; measure both; show a product distribution.
- Expected: P(ab) = P0(a) P1(b).
- Teaches: no correlation without an interaction. This is the control for every entanglement card.

### B07 cnot_truth_table (H)
- Student asks: What does a two-qubit gate do?
- Circuit: prepare each of 00, 01, 10, 11, apply CNOT, measure.
- Expected: target flips when control is 1.
- Teaches: the classical shadow of CNOT, before showing what it does to superpositions (E01).

### B08 swap_state_transfer (H or E)
- Student asks: Can one qubit hand its state to another?
- Circuit: prepare qubit 0 in a state, SWAP (3 CNOT or native), tomograph qubit 1.
- Expected: state moves to qubit 1.
- Limit: SWAP costs 3 two-qubit gates, a large part of the budget. This is state transfer, not teleportation.

## L2: entanglement

### E01 bell_pair (E)
- Student asks: What is entanglement?
- Circuit: H on 0, CNOT 0 to 1, measure ZZ.
- Expected: 00 and 11 about 50% each, 01 and 10 near 0.
- Teaches: perfectly correlated outcomes that neither qubit decided in advance.
- Limit: this alone is also what two coins in the same box look like. Go to E03.

### E02 four_bell_states (E)
- Student asks: Are there other maximally entangled states?
- Circuit: apply I, X, Z, or XZ to qubit 0 of a Bell pair, then the Bell-state analysis (CNOT, H, measure).
- Expected: each input maps to one of four outcomes with certainty.
- Teaches: Bell basis; this is the decoder of superdense coding (K03).

### E03 correlation_in_two_bases (E)
- Student asks: Is that just a classical coin pair?
- Circuit: Bell pair, then measure ZZ in one run and XX in another (H on both before readout).
- Expected: ZZ = +1 and XX = +1 for the Phi+ Bell state.
- Teaches: classical shared randomness correlates in one basis; a Bell state correlates in both. This is the bridge to CHSH.
- Limit: still not a proof of entanglement. See F01 and the NMR box.

### E04 entanglement_check (E)
- Student asks: How do I verify entanglement?
- Circuit: two-qubit tomography of the Bell state; compute fidelity F to Phi+ and concurrence.
- Expected: ideal F = 1. F > 1/2 witnesses entanglement for a pure-state target.
- Teaches: witnesses and thresholds.
- Limit: use the NMR box. A hardware F > 1/2 on pseudo-pure states does not settle the debate.

## L3: quantum computing

### C01 deutsch (H, vendor demo)
- Student asks: How can a quantum computer be faster? What is an oracle?
- Circuit: 1-bit Deutsch-Jozsa with one input qubit and one ancilla; oracle = constant 0, constant 1, identity, NOT.
- Expected: input qubit reads 0 for constant and 1 for balanced.
- Teaches: one oracle call decides a global property that classically needs two. This is a query count, not a clock speed.
- Limit: tiny problem. Bernstein-Vazirani with more than one hidden bit needs three or more qubits.

### C02 grover_2q (H, vendor demo)
- Student asks: How does quantum search work?
- Circuit: H on both, oracle marks one of four items, diffusion, measure.
- Expected: marked item with probability 1 in the ideal case after one iteration.
- Teaches: amplitude amplification. With four items, one quantum query beats an average of 2.25 classical guesses; say this is a toy.
- Limit: one iteration only; no scaling visible.

### C03 qft_and_phase_estimation (E)
- Student asks: How does a quantum computer find a frequency or an eigenvalue?
- Circuit: one counting qubit, one eigenstate qubit with a controlled phase of 0 or pi (eigenphase 0 or 1/2).
- Expected: counting qubit reads 0 or 1 exactly.
- Teaches: phase kickback, the engine behind Shor and chemistry (S02).
- Limit: one bit of precision. A two-qubit QFT is available as an S/E extra.

### C04 superdense_coding (E)
- Student asks: Can one qubit carry two bits?
- Circuit: Bell pair, encode two bits on qubit 0 with I, X, Z or XZ, Bell-state analysis.
- Expected: decoded bits equal the sent bits with certainty.
- Teaches: entanglement as a communication resource.
- Limit: use the NMR box. On NMR the signal can be reproduced by weakly polarised separable ensembles, so this is a demonstration of the circuit, not a proof of entanglement.

### C05 error_physics_and_mitigation (E, budget risk)
- Student asks: Why are the results not perfect, and can we fix it?
- Circuit: any card, repeated with each CNOT folded to CNOT·CNOT·CNOT (noise amplified), then extrapolate to zero noise; also a 2-qubit readout confusion matrix.
- Expected: error grows with folds; the extrapolated value is closer to ideal.
- Limit: three times the two-qubit gates. Only run on circuits with at most 3 CNOTs. A full error-correcting code needs three or more qubits.

## L3: quantum simulation

### S01 two_spin_dynamics (E, native-friendly)
- Student asks: What does a quantum system do as time passes?
- Circuit: Trotter steps of an Ising or Heisenberg dimer, H = J ZZ + h (X1 + X2); measure magnetisation and correlation vs time.
- Expected: oscillations that classical independent spins do not show.
- Teaches: simulation means building the physical Hamiltonian from gates. NMR spins have a natural J coupling, which is why the machine suits this card.
- Limit: few time steps within the gate budget.

### S02 h2_vqe (E)
- Student asks: Can a quantum computer calculate a molecule's energy?
- Circuit: two-qubit H2 Hamiltonian (parity mapping with two-qubit reduction), one-parameter ansatz Ry then CNOT then Ry, scan the parameter; energy from the expectation values of ZI, IZ, ZZ, XX, YY.
- Expected: minimum near the exact ground state. Check values at 0.735 angstrom: electronic energy about -1.857 Ha, total about -1.137 Ha. Compute the coefficients with a chemistry package and verify them against the textbook values; do not hard-code unchecked numbers.
- Teaches: variational principle, measuring a Hamiltonian term by term. H2 ground-state energies have been computed on NMR quantum computers, and a VQE version on two NMR qubits reads exactly these expectation values.
- Limit: the smallest possible molecule; classical methods solve it exactly.

### S03 two_spin_phase_transition (S, E if gates allow)
- Student asks: What is a quantum phase transition?
- Circuit: ground state of a two-spin transverse-field Ising model as the field is swept (state prep via a variational ansatz); watch ZZ correlation drop.
- Expected: smooth crossover in two spins.
- Limit: two spins give a crossover, not a true transition. Say that.

## L3: quantum communication and cryptography

### K01 bb84_emulation (H prep and readout, E interpretation)
- Student asks: How does quantum key distribution work?
- Circuit: one qubit at a time: Alice picks a bit and a basis (Z or X), Bob picks a basis. The second qubit is an optional eavesdropper (intercept-resend).
- Expected: matching bases agree 100% without Eve; with an intercept-resend Eve the error rate on the sifted key is about 25%.
- Teaches: measurement disturbs; error rate reveals the spy.
- Limit: NMR gives ensemble averages, so this is a statistical emulation of the protocol, not a key exchange of individual bits. Label the page "emulation".

### K02 e91_chsh (E; S for the ideal value)
- Student asks: Can two people trust each other's randomness or key without trusting the device?
- Circuit: Bell pair, each side rotates its measurement angle (a0, a1, b0, b1), measure.
- Expected: S = E(a0,b0) - E(a0,b1) + E(a1,b0) + E(a1,b1) up to 2 sqrt 2 ≈ 2.83, against the classical bound of 2. Reuse `chsh_circuit` from the Q-Scientist service.
- Teaches: a violation certifies the correlations; this is the logic behind E91 and device-independent cryptography. The CHSH game: quantum win probability about 0.854 vs 0.75 classical.
- Limit: NMR simulations of the CHSH violation exist for two-qubit systems and discuss the detection loophole. Use the NMR box. Report S and its uncertainty; never claim a loophole-free test.

### K03 no_cloning (H)
- Student asks: Why can't someone just copy the qubit?
- Circuit: CNOT copier from qubit 0 onto a |0> qubit 1. Test inputs |0>, |1>, |+>.
- Expected: |0> and |1> copy perfectly; |+> gives a Bell state, with overlap fidelity 1/2 to the two-copy state |++>.
- Teaches: the reason QKD is secure and quantum money is possible.
- Limit: Z-basis copying works; it is the superposition that fails, so test both.

### K04 randomness_and_games (S)
- Student asks: Is quantum randomness real? Can quantum beat a classical game?
- Circuit: H and measure (true randomness in simulation only); EWL quantum prisoner's dilemma with an entangling gate J = exp(i gamma D⊗D/2); CHSH game.
- Expected: for the EWL game at maximal entanglement the quantum strategy escapes the dilemma.
- Limit: NMR gives ensemble averages, not random bits. Tie to the Quantum Table game as a worked example.

## L3: quantum sensing and metrology

### M01 ramsey_sensor
See B03. Add a "sensor" view: estimate phi from the fringe. On the simulator, show the error bar shrinking as 1/sqrt(shots). On NMR there are no shots: estimate the error from the spread of repeated runs, and say that it comes from the instrument, not from sampling.

### M02 noon_two_qubit (E)
- Student asks: Does entanglement make a better sensor?
- Circuit: prepare |00> + |11> (Bell state), apply phase phi to each qubit, undo the entangling gates, read parity; compare with two unentangled qubits.
- Expected: the entangled fringe oscillates as cos(2 phi), twice as fast as cos(phi). Heisenberg scaling (error 1/N) against shot-noise scaling (1/sqrt N); for N = 2 this is a factor of sqrt 2.
- Teaches: the standard quantum limit versus the Heisenberg limit. NMR experiments have used pseudo-entangled cat states of up to 13 spins to measure a magnetic field beyond the standard quantum limit.
- Limit: entangled states lose coherence faster, so the gain shrinks in practice. State that; two qubits give a factor of about 1.4 at best.

### M03 dynamical_decoupling (SDK?)
- Student asks: How do we keep a sensor working for longer?
- Circuit: superposition, spaced pi pulses (echo, CPMG), readout vs delay.
- Expected: longer surviving signal than free evolution.
- Limit: needs timed delays; otherwise S with a dephasing model.

### M04 decoherence_free_subspace (H via injected phase, S for real noise)
- Student asks: Can I hide information from noise?
- Circuit: encode logical states in the subspace {01, 10}; apply a common phase Rz(phi) on both qubits (emulating collective dephasing); compare the singlet-like state (|01> - |10>) with a state in {00, 11}.
- Expected: the {01, 10} state is unchanged; the {00, 11} state picks up a phase 2 phi.
- Teaches: symmetry protects. Entanglement used for protection rather than for speed.
- Limit: protects only against collective noise.

## L3: quantum machine learning and optimisation

### Q01 variational_classifier (S for training, E for inference)
- Student asks: Can a quantum circuit learn?
- Circuit: encode two features with rotations, a trainable entangling layer, readout. Train classically on the simulator; run the trained circuit on the hardware as an inference check.
- Expected: separates XOR-like data that a single qubit cannot (an entangling layer is needed).
- Limit: toy data; no advantage claim.

### Q02 quantum_kernel (E)
- Student asks: What is a quantum kernel?
- Circuit: feature map U(x), then inverse U†(x'), measure P(00) as the kernel entry.
- Expected: kernel values between 0 and 1; use in a classical SVM.
- Limit: only a few data points fit in the queue; the kernel matrix is mostly simulated.

### O01 qaoa_two_node (E)
- Student asks: How could a quantum computer help with optimisation?
- Circuit: QAOA p = 1 for MaxCut on one edge (two nodes), scan (gamma, beta).
- Expected: the cut is found with high probability.
- Limit: trivial graph; shows the loop, not any benefit.

## L3: foundations (basic science)

### F01 chsh_and_the_nmr_question (E)
See K02. Add the teaching card "Is NMR entanglement real?" built from the NMR box. Good for advanced students.

### F02 peres_mermin_square (S; hardware runs only as a demonstration)
- Student asks: Do quantum measurement results exist before we measure?
- Circuit: for each of the six rows and columns of the 3x3 table of two-qubit Pauli operators, rotate into that context's common eigenbasis and read the three commuting values. Rows: XI, IX, XX / IZ, ZI, ZZ / XZ, ZX, YY.
- Expected: row products are +1, +1, +1; column products are +1, +1, -1. The sum with the last column sign flipped is 6 in quantum theory and at most 4 for any non-contextual assignment, for any state.
- Teaches: contextuality, a different kind of non-classicality from Bell nonlocality.
- Limit: with one basis change per context, the product of the three values is fixed by the algebra, so the hardware always scores the quantum maximum (minus noise) and tests nothing. A real test needs sequential compatible measurements on the same system, which the machine cannot do (no mid-circuit measurement). Teach the square on the simulator; for a hardware contextuality experiment use K02/F01 (CHSH read as a 4-cycle contextuality inequality: both qubits sit in one molecule, so it tests contextuality rather than nonlocality).

### F03 which_path_and_eraser (S, or H with controlled rotations)
- Student asks: Why does knowing the path destroy the interference?
- Circuit: qubit 0 is the path (H, phase phi, H); qubit 1 is a marker, set by a controlled rotation with strength alpha; optionally erase the marker by measuring it in X.
- Expected: fringe visibility V and distinguishability D satisfy V² + D² ≤ 1; erasing restores fringes in the conditioned data.
- Teaches: complementarity as a quantitative relation. Connect to the Davisson-Germer and double-slit labs.

## L4: what two qubits cannot do (use this to answer "why not?" questions)

- Teleportation: needs three qubits. Give the SWAP transfer (B08) and say so.
- Repetition-code error correction, syndrome measurement: needs three or more qubits and mid-circuit measurement.
- Shor factoring, Simon, Bernstein-Vazirani beyond one bit, three-party entanglement (GHZ, Mermin), quantum secret sharing: need three or more qubits.
- Any quantum advantage: two qubits can be simulated on any laptop in microseconds. These cards teach the principles; they do not demonstrate speed.
- A Hubbard dimer with spin: four qubits (spinless dimer: two).
- The Triangulum Mini (three qubits) is the next rung for GHZ and teleportation if the lab ever adds it.

## How the model uses the cards

1. Router: map the student's question to one card ID using the keywords (Greek and English) and the "Student asks" line. If no card fits, say so and show the three closest cards; do not invent a circuit.
2. Show the rung (L0 to L4), the mode label (H, E, S, SDK?), and the circuit from the registry.
3. After the run, the "Explain" step may use only: the card's Teaches and Limit lines, the NMR box where relevant, and the numbers in the run record. It must include the mode label and the limit.
4. Offer one follow-up: the next card up the ladder, or one down if the counts look wrong.

Suggested file format: `cards/<ID>.json` with fields `id`, `title_en`, `title_el`, `pillar`, `level`, `mode`, `student_asks_en`, `student_asks_el`, `keywords_en`, `keywords_el`, `recipe_id`, `params_default`, `expected`, `teaches`, `limit`, `next`, `references`.

## Build priority

- **P1 (first, covers every pillar):** B01, B03, E01, E03, K03, C01, C02, K02, M02, S02, F02, K01.
- **P2:** B02, B05, B06, B07, E02, E04, C04, S01, M04, F03, O01.
- **P3:** B04, B08, C03, C05, S03, M03, K04, Q01, Q02.

## References (for the README)

- NMR H2 ground-state energy: Du et al., Phys. Rev. Lett. 104, 030502 (2010). VQE of H2 on two NMR qubits: arXiv:2407.01000.
- Pseudo-pure states and entanglement in NMR: arXiv:1011.1382, arXiv:quant-ph/0009002.
- NMR CHSH simulation and detection loophole: Alexandre et al., New J. Phys. (CBPF).
- Peres-Mermin square: arXiv:1304.1292 (review); NMR ensembles: Moussa et al.; online-processor version: arXiv:2009.10751.
- NMR cat-state magnetometry beyond the standard quantum limit: arXiv:0811.4350, arXiv:0907.1372; NOON states and Heisenberg scaling: arXiv:2208.11524.
- SpinQ Gemini hardware: https://www.spinquanta.com/products-services/spinq-gemini-mini
