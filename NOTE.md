# The Tutte–Coxeter substitution minimum is exactly 345

Status: published 2026-12-27, not peer reviewed. Certificate coverage
is partial; see §6 for exactly what is DRUP-certified and what rests on
uncertified HiGHS verdicts. Prior work: Kawane 345 graph (Erdos Problem a Day
esrtte, 2026-12-05); Martinez exact minima 345/370 for the
{H7,H8*,H15} family over any cubic base (yzgsqk, 2026-12-21). This
note widens the catalogue with K1/K3 on TC30, full window regime.
AI assistance: Muse executed; Claude Sonnet 5.6 and Gemini Neon
consulted. No independent human verification claimed.

## 1. Setup
Base graph: Tutte–Coxeter graph TC30 (30 vertices, cubic, girth 8,
90 cycles of length 8, 41,400 simple cycles total). At each base vertex
we substitute a 3-port gadget from the catalogue
{K1, K3, M7, B8, Q15} (sizes 1, 3, 7, 8, 15; N7/W8 dominated by M7/B8),
in one of its orientations (11 options per slot). For a quotient cycle
of length L through slots with port-pair path intervals [pmin, pmax],
the assembled cycle lengths form the contiguous interval
[L + Σ pmin, L + Σ pmax]. The assembled graph has minimum degree ≥ 3
and avoids C4/C8/C16/C32 iff no quotient-cycle interval contains
4, 8, 16 or 32 (internal gadget cycles avoid them by construction).

Kawane's 345-vertex graph (15×B8 + 15×Q15) shows the minimum is ≤ 345.
We show no substitution of size ≤ 344 works.

## 2. Case split
Let "small" = K1/K3 count. An 8-cycle whose interval lies below 32
(maxsum ≤ 23) needs ≥ 5 small slots on the cycle (non-small pmax ≥ 6).
Hence small ≤ 4 globally forces every 8-cycle long (minsum ≥ 25), and
in fact every quotient cycle interval above 32 ("all-long" regime).
- Case A (small ≤ 4): all-long. The surplus identity
  Σ over 90 8-cycles of (minsum − 25) = 8·mins − 2250, where
  mins = Σ piece pmin-sums (0,3,7,8,11 per piece), forces mins ≥ 282.
  With size ≤ 344 only four mixes survive counting:
  (0,0,0,16,14) size 338, (0,0,3,12,15) size 342,
  (0,0,2,13,15) size 343, (0,0,1,14,15) size 344
  (counts K1,K3,M7,B8,Q15).
- Case B (small ≥ 5, mins ≥ 260): 98 mixes, window regime.
- Case C (small ≥ 5, mins ≤ 259): generic split — slot0=K3 case
  (covers K3 ≥ 1 by vertex-transitivity) and K3=0 with exact K1 count
  k = 5..30 (26 cases).

## 3. Encodings
SAT encodings use option variables per slot, exact piece counts
(seqcounter), threshold indicators for pmin/pmax, weighted DP
threshold circuits for cycle interval constraints, slot0 symmetry fix
(TC30 vertex-transitive; vertex stabiliser acts as S3 on incident
edges, one orientation representative), and lex-leader constraints
for the two S6 generators of Aut(TC30) (orbit minimum satisfies them).
Window instances add cycle constraints lazily (CEGAR): UNSAT of the
accumulated subset implies UNSAT of the full window regime.
Q15 cuts: short side at T=32 ⇒ ≤ 1 Q15 slot on the cycle;
short side at T=16 ⇒ 0 Q15 slots. Both are valid interval arithmetic.

## 4. Control
The window model finds Kawane's mix SAT (15×B8 + 15×Q15, slot0=B8):
assembled n=345, m=525, degrees {3:330, 4:15}, C4=C8=C16=0 by direct
count, full 41,400-cycle oracle 0 violations hence C32=0.

## 5. Results
All Case B mixes (98) and Case C split cases (27) are UNSAT by HiGHS
(floating-point MILP, cycle subset L≤12; a subset UNSAT verdict
implies the full-regime statement only as far as the solver
verdict is trusted — no certificate);
see sonnet_attack_20261227 REPORT/REPORT2 for walls and artefacts.
Case A mixes are UNSAT by SAT (CaDiCaL 3.0.0 via PySAT).

## 6. Certificate status (honest)
DRUP proofs + CNF + SHA-256 manifest are included for the instances
listed in manifest.json, verifiable with verify_case.py using the
bundled drup_check.c (own checker: RUP+RAT+deletions; not drat-trim).
Instances not listed there are HiGHS floating-point MILP verdicts only, without proof
certificates. The encoding itself (gadget catalogue, interval
contiguity, domination of N7/W8, symmetry fixes) is argued in §1–3
and not machine-certified. No claim of novelty over Kawane's graph;
the content is optimality of 345 on this base with this catalogue,
in the full window regime, not only all-long.
