"""Build-time only: H2 two-qubit Hamiltonian from first principles (pyscf STO-3G + own Jordan-Wigner), verified against FCI.
Writes cards/h2_data.json. Run: python3 -I cards/h2_hamiltonian.py"""
import json, sys, itertools
from pathlib import Path
import numpy as np
from pyscf import gto, scf, ao2mo, fci

R_A = 0.735
mol = gto.M(atom=f"H 0 0 0; H 0 0 {R_A}", basis="sto-3g", unit="Angstrom", verbose=0)
mf = scf.RHF(mol); mf.kernel()
C = mf.mo_coeff
h1 = C.T @ mf.get_hcore() @ C
eri = ao2mo.restore(1, ao2mo.kernel(mol, C), 2)      # (pq|rs), chemist notation
enuc = mol.energy_nuc()
e_fci = fci.FCI(mf).kernel()[0]                       # total energy

# spin orbitals: 0=(0,up) 1=(1,up) 2=(0,dn) 3=(1,dn); Jordan-Wigner on 4 modes
I2 = np.eye(2); Zm = np.diag([1., -1.]); lower = np.array([[0., 1.], [0., 0.]])   # |0><1|: annihilates an occupied mode
def kron(*m):
    out = np.eye(1)
    for x in m: out = np.kron(out, x)
    return out
a = [kron(*([Zm] * j + [lower] + [I2] * (3 - j))) for j in range(4)]
ad = [x.T for x in a]
so = lambda p, s: p + 2 * s
H = np.zeros((16, 16))
for p, q in itertools.product(range(2), repeat=2):
    for s in range(2):
        H += h1[p, q] * ad[so(p, s)] @ a[so(q, s)]
for p, q, r, s_ in itertools.product(range(2), repeat=4):
    for s, t in itertools.product(range(2), repeat=2):
        H += 0.5 * eri[p, q, r, s_] * ad[so(p, s)] @ ad[so(r, t)] @ a[so(s_, t)] @ a[so(q, s)]
vac = np.zeros(16); vac[0] = 1
basis = {(u, d): ad[so(u, 0)] @ ad[so(d, 1)] @ vac for u in range(2) for d in range(2)}   # one up, one down
keys = [(0, 0), (0, 1), (1, 0), (1, 1)]                # qubit 0 = orbital of the up electron, qubit 1 = of the down electron
H4 = np.array([[basis[i] @ H @ basis[j] for j in keys] for i in keys])
assert np.allclose(H4, H4.T)
P = {"I": np.eye(2), "X": np.array([[0, 1], [1, 0.]]), "Z": np.diag([1., -1.]), "Y": np.array([[0, -1j], [1j, 0]])}
coef = {}
for l0, l1 in itertools.product("IXYZ", repeat=2):
    c = np.trace(np.kron(P[l0], P[l1]) @ H4) / 4
    assert abs(c.imag) < 1e-12
    if abs(c.real) > 1e-10: coef[l0 + l1] = float(c.real)
E4 = np.linalg.eigvalsh(H4)
# whole N=2 sector (all spins) for the cross-check
Nop = sum(x @ y for x, y in zip(ad, a))
w = np.linalg.eigvalsh(H[np.ix_(np.diag(Nop) == 2, np.diag(Nop) == 2)])
assert abs(E4[0] + enuc - e_fci) < 1e-9 and abs(w[0] + enuc - e_fci) < 1e-9, (E4[0] + enuc, w[0] + enuc, e_fci)
out = {"R_angstrom": R_A, "basis": "STO-3G", "method": "RHF orbitals, Jordan-Wigner, projected on one-up-one-down (Sz=0) states, 4x4 = 2 qubits (q0 = orbital of the up electron, q1 = of the down electron; 0 = bonding)",
       "nuclear_repulsion_Ha": enuc, "pauli": coef, "E_electronic_exact_Ha": float(E4[0]), "E_total_fci_Ha": float(e_fci),
       "hf_electronic_Ha": float(H4[0, 0]), "tool": f"pyscf {__import__('pyscf').__version__}", "all_eigenvalues_electronic": [float(x) for x in E4]}
print(json.dumps(out, indent=1))
Path(sys.argv[1] if len(sys.argv) > 1 else "h2_data.json").write_text(json.dumps(out, indent=1))
