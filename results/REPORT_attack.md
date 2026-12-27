# Sonnet encoding attack 2026-12-27 — TC30 all-long 345 floor VERIFIED; no <345 graph

Publish0. Candidate rule: no graph <345 found; nothing published.
Labels: [verified]=recomputed here; [claimed]=external (Sonnet).

## 1. Encoding implemented (attack.py)
- Pieces {K1,K3,M7,B8,Q15} (N7/W8 dropped, dominated by M7/B8), 11 options/slot
  (piece+orientation), pmin patterns K1(0,0,0) K3(1,1,1) M7(2,2,3) B8(2,3,3)
  Q15(3,3,5); per-piece minima sums 0,3,7,8,11 [verified from library].
- TC30: 90 8-cycles, each of 90 slot-pairs on exactly 8 of them [verified].
  All-long: every quotient cycle L<=32 minsum>=33-L (non-automatic: 90 8-cycles
  need>=25, 72 10-cycles need>=23). Surplus identity: sum over 8-cycles of
  (minsum-25) = 8*sum(piece minima)-2250.
- SAT version: CaDiCaL, threshold-indicator + DP sum encoding (brute-verified),
  global excess cap sum_c excess_c <= surplus, lex-leader for S6 generators
  (720 of 1440 automorphisms; duality not implemented).
- MILP version (milp_mix.py): same constraints linear, HiGHS via scipy.
  Much faster than my SAT encoding on UNSAT mixes (see below).

## 2. Controls — Sonnet claim VERIFIED in substance
- cap345 mix 15xB8+15xQ15: SAT. SAT solver 10.4s (seqcounter, slot0 case) /
  15.4s (lex, no surplus cap); assembled n=345 m=525 mindeg3 degrees
  {3:330,4:15} (matches Kawane), C4=C8=C16=0 direct, full 41,400-cycle
  oracle 0 violations hence C32=0. graph6 in controls.json.
- cap<=344: counting (8*mins>=2250) leaves exactly 4 mixes [verified
  enumeration]: 16B8+14Q15 (338, mins282, surplus6), 1M7+14B8+15Q15 (344,
  284, 22), 2M7+13B8+15Q15 (343, 283, 14), 3M7+12B8+15Q15 (342, 282, 6).
  ALL FOUR UNSAT all-long [verified, MILP]: 338 in 2.0s, 344 in 183.8s,
  343 in 41.3s, 342 in 3.0s. SAT independently: 338 UNSAT both slot0 cases
  52.9s/55.1s (contended CPU); 344/342 SAT UNKNOWN at 420-900s caps
  (Glucose+lex 344 UNKNOWN 420s) — my SAT encoding is weaker than Sonnet's
  claimed 26-73s/mix, but MILP confirms every verdict.
- Conclusion: TC30 all-long substitution floor is exactly 345. Sonnet's
  claim stands; his SAT timings not reproduced (encoding/symmetry gap:
  full 1440 lex-leader vs my generator-only).

## 3. Rank1 bases — all-long dead everywhere girth 7
- McGee24 (girth7): all-long infeasible at ANY size [verified MILP 4.1s,
  all 5,608 cycle constraints].
- Constructed: TC-cutdown28 (remove adjacent duad+syntheme, rewire; girth7),
  annealed girth-7 cubic bases n=26,28,30 (edge-swap, extra_bases.json).
  Random cubic girth>=7: 0/60,000 tries each n=24..30; circulants n=24..30
  none girth>=6. Coxeter28 not constructed (anneal28g7 substitutes).
- All four extra bases: all-long cap344 UNSAT at first lazy iteration
  (L<=12 cycles only), ~0.1s each [verified]. LP screen (bases_screen.py):
  McGee mixes<=344 passing crude counting 895 — moot, all-long infeasible.
- All-long regime is TC30-only among tested bases; floor 345 there.

## 4. Window (mixed short/long) TC30 — split by mix
- Short 8-cycle (maxsum<=23) needs >=5 K1/K3 slots on the cycle
  (non-small pmax>=6; 4 small => maxsum>=24) [verified arithmetic].
  Hence K1+K3<=4 => all-long => covered by §2. Window needs >=5 small,
  which caps mins<=269 at size<=344 (best 5K3+7B8+18Q15, size341).
- Generic window MILP cap344 (lazy cycles): iter0 incumbent n=40,
  17,435 violated cycles; iter1 (3,162 active) UNKNOWN — killed, too weak.
- Fixed-mix window MILP (window_mix.py), mixes small>=5 & mins>=260
  (98 mixes), active cycles L<=12 + lazy: all 43 K1=0 mixes UNSAT
  (~12s each); 8 K1>0 mixes UNKNOWN at 45-180s caps, 47 K1>0 mixes unrun
  (K1 mixes are the hard core). window_mix.log/json.
- Remaining window space: K1-containing mixes (mins>=260: 55) and mixes
  mins<260 (257 at >=255, 493 at >=250) not exhausted; no counting bound
  yet closing them. No SAT anywhere.
- Bases window cap344 (bases_window.py, lazy L<=9 first): McGee24 UNSAT
  exact 92.5s, anneal26g7 UNSAT exact 76.7s (subset infeasible => full
  infeasible, window included); tc_cutdown28 UNKNOWN (iter1, 3,090 active,
  240s cap). anneal28/30 window not run.

## Artefacts
attack.py, run_controls.py, controls.json, controls3.log, milp_mix.py/.log,
milp_min.py, bases_screen.py/.log/.json, make_bases.py/.log, extra_bases.json,
bases_milp.py/.log/.json, window_milp.py/.log, window_mix.py/.log/.json,
try344.py, run_mixes_lex.py, mixes_lex.log.
