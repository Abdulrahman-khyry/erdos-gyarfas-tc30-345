# The Tutte–Coxeter substitution minimum is exactly 345

Computer-assisted partial result on the Erdős–Gyárfás conjecture
(Erdős problem #64). Published 2026-12-27 with the limits below
stated up front. Not peer reviewed.

## Claim (exact scope)

Substituting a 3-port gadget from the catalogue {K1, K3, M7, B8, Q15}
(sizes 1, 3, 7, 8, 15; N7/W8 dominated by M7/B8) at every vertex of
the Tutte–Coxeter graph TC30, in any orientation, the smallest
assembled graph of minimum degree ≥ 3 avoiding cycles of lengths
4, 8, 16 and 32 has exactly **345 vertices** (Kawane's graph,
15×B8 + 15×Q15). No substitution of size ≤ 344 works — in the full
window regime, not only the all-long regime.

**Certificate status, next to the claim:** 0 of 125 window cases
remain uncertified; 98 distinct mixes and 27 split cases now have DRUP proofs
(`window_mix{1,2,3,4}_*.drup.gz`, 8 `window_next*_*.drup.gz`,
7 `window_r3_*_*.drup.gz`, 8 `window_r4_*_*.drup.gz` (r4_0-3
duplicate mix1-4; count corrected 2026-12-28) and
8 `window_r5_*_*.drup.gz` and
8 `window_r6_*_*.drup.gz` and
7 `window_r7_*_*.drup.gz` and
8 `window_r8_*_*.drup.gz` and
7 `window_r9_*_*.drup.gz` (r9_6 stuck >900s, uncertified) and
8 `window_r10_*_*.drup.gz`,
3 `window_r11_*_*.drup.gz` and
8 `window_r12_*_*.drup.gz` and
8 `window_r13_*_*.drup.gz` and
4 `window_r14_*_*.drup.gz` and
26 `window_split_noK3_K1eq*_*.drup.gz` and
2 `window_stuck_*_*.drup.gz` (lmax=10, slot0=Q15),
slot0-only symmetry, quotient cycles L<=8; the slowest mix
(2,4,1,4,19) was certified 2026-12-29 by a 64-cube slot1+slot2 split
(all 64 cubes DRUP UNSAT, slot0=M7, lmax=8) — its 128 CNF/proof
files (~1.1GB gz) are held locally pending a Git LFS / release-asset
decision and are **not yet in this repo**); mix (1,5,4,1,19) was
certified 2026-12-29 by a slot1+slot2 cube split (63 cubes: 50 DRUP
UNSAT directly, 13 UNKNOWN split on slot3 into 104 cubes, all DRUP
UNSAT; slot0=B8, lmax=8) — its proof set (~2.8GB gz) is likewise
held locally pending the same decision); mix (2,3,5,1,19) was
certified 2026-12-29 by a slot1+slot2 cube split (64 cubes: 55 DRUP
UNSAT directly, 9 UNKNOWN split on slot3 into 72 cubes, all DRUP
UNSAT; slot0=B8, lmax=8) — its proof set (~2.4GB gz) is likewise
held locally pending the same decision); mix (1,4,5,1,19) was
certified 2026-12-29 by a slot1+slot2 cube split (all 63 cubes DRUP
UNSAT directly, no slot3 split needed; slot0=B8, lmax=8) — its proof
set (~1.4GB gz) is likewise held locally pending the same decision)
— and the final split case (slot0=K3) was certified 2026-12-30 by a
55-cube slot1-option + slot2-type split (all 55 cubes DRUP UNSAT:
51 at lmax=8 (incl. the 4 hard Q15 cubes, single-worker), 2 at
lmax=10, 2 at lmax=12; lmax=8/10 SATs were relaxation artefacts
with assembled C16>0) — its proof set (~1.9GB gz) is likewise held
locally pending the same decision. All 125 window cases are now
DRUP-certified, though the cube-split proof sets above are not yet
in this repo. See ERRATUM.md
(2026-12-27) for a symmetry-breaking bug in the originally
published 338 proof and its correction.

This is optimality **on this base with this catalogue only**. It is
not a general lower bound of 345 for unrestricted graphs, and it does
not resolve Erdős #64.

## Prior work (priority)

- Kawane's 345-vertex graph: Erdős Problem a Day submission `esrtte`,
  2026-12-05 (verified there).
- Álvaro Martínez, Erdős Problem a Day submission `yzgsqk`
  (2026-12-21): exact minima 345/370 for the three-block family
  {H7, H8*, H15} over **any** cubic base. That claim precedes this
  package and is broader in base scope, narrower in catalogue.
- What this package adds: the same optimum 345 on TC30 when the
  catalogue is widened with K1/K3 (singletons and triangles) and
  M7 orientations, covering the full window regime (short quotient
  cycles allowed), with the case split and artefacts below.

## Certificate status (honest limits)

- DRUP-certified, independently checkable here: all-long mixes of
  size 338 and 342 (CNF + proof + SHA-256 in `manifest.json`).
- All-long mix 344 (0,0,1,14,15) was DRUP-certified 2026-12-30 by a
  36-cube slot1+slot2 option split (all 36 cubes DRUP UNSAT,
  Cadical300, slot0=M7; proof set ~1.3GB gz held locally pending the
  Git LFS / release-asset decision, not yet in this repo).
- All-long mix 343 (0,0,2,13,15) was DRUP-certified 2026-12-30 by a
  72-cube slot1+slot2 option split (all 72 cubes DRUP UNSAT,
  Cadical300, slot0=M7; proof set ~0.78GB gz held locally pending the
  same Git LFS / release-asset decision, not yet in this repo). No
  all-long mix now rests on a HiGHS verdict alone.
- All 125 window cases (98 mixes with mins ≥ 260 and
  27 split cases with mins ≤ 259) are now DRUP-certified; the
  cube-split proof sets are held locally pending a Git LFS /
  release-asset decision and are not yet in this repo. Results and
  walls in `results/`.
- The checker `drup_check.c` is our own (RUP+RAT+deletions), not
  drat-trim. The encoding (catalogue, interval contiguity, domination,
  symmetry fixes) is argued in `NOTE.md` §1–3, not machine-certified.

## Verify

```bash
python3 verify_case.py alllong_mix0_size338
python3 verify_case.py alllong_mix1_size342
```

Each checks SHA-256 against `manifest.json`, compiles the checker,
requires a truncated fake proof to be rejected, then checks the real
proof. No solver is run.

## Contents

- `NOTE.md` — the argument, case split, encodings, certificate status
- `manifest.json`, `alllong_results.json` — hashes and solver records
- `*.cnf.gz`, `*.drup.gz` — certified instances (338, 342)
- `verify_case.py`, `drup_check.c` — independent verification
- `code/` — encoding and search code (attack, MILP mixes, window,
  certification)
- `results/` — run reports and raw result JSON for the uncertified HiGHS part
- `SHA256SUMS` — hashes of every file in this package

## AI assistance disclosure

This work was produced with substantial AI assistance: Muse
(Meta) directed and executed the computation; Claude Sonnet 5.6 and
Gemini Neon were consulted on strategy and encoding. The human author
directed the project and authorized publication. No independent human
mathematical verification is claimed.

## Addition 2026-12-28: sum-32 4-port piece

`fourport/` exhibits a clean 4-port piece with port-pair minima
[2,7,7,7,7,2] summing to 32, with an independent distance checker,
and a counting proof that this piece alone (any orientation per slot)
creates a 32-cycle on each of six explicit 4-regular girth-5 bases on
19/20/21 vertices. No structural barrier claim; mixed libraries are
not excluded. See `fourport/NOTE.md`.
