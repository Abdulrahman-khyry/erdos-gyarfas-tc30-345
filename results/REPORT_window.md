# K1 window core 2026-12-27 — TC30 window cap344 FULLY UNSAT; bases window UNSAT; no <345

Publish0. No candidate <345 found; nothing published.
Labels: [verified]=recomputed here; UNSAT = exact MILP (HiGHS) infeasibility of a
subset of cycle constraints (L<=12 active), hence exact for full window.

## 1. Counting/LP bound attempt (order 1) — weak, not used
- Category-counting LP over L=8,10,12,14,16 cycle classes (short/middle/long vs
  16/32, minsum/maxsum incidence identities inc*M, inc*P, Q15 incidence,
  short-cycle K1 demand): feasible for all relevant mixes tested, incl.
  (0,5,0,7,18) mins269 and (1,4,2,4,19) mins267. LP relaxation of generic
  window MILP: size bound 30.07 (useless). Counting does not close mins<260.
- Useful arithmetic retained: 8-cycle below-32 (maxsum<=23) needs >=5 small
  (K1/K3) on the cycle (big pmax>=6, 4 big => maxsum>=24); short (maxsum<=7)
  needs >=5 K1; middle (maxsum<=23) has <=1 Q15; long (minsum>=25) has
  #Q15>#small. Hence small<=4 globally => all-long (REPORT §2, floor 345).

## 2. Stronger encoding (window2.py / window_generic.py)
- Fixed-mix MILP as before (462 active cycles L<=12, y-disjunction per
  cycle/target) plus: (a) slot0 symmetry fix — TC30 vertex-transitive, fix
  rarest present type at slot0, one orientation rep (vertex stabilizer acts
  as full S3 on incident edges); (b) Q15 cuts: y32=1 => <=1 Q15 on cycle,
  y16=1 => 0 Q15 and big-count cap; (c) tight big-M from mix pmin/pmax
  multisets; (d) objective min sum(10*y32+y16).
- Controls [verified]: Kawane mix 15B8+15Q15 window SAT 1.7s, assembled
  n=345 m=525 mindeg3 degrees {3:330,4:15}, C4=C8=C16=0 direct, oracle
  41,400 cycles 0 violations (C32=0), sha256 139536da... Known-UNSAT mix
  (0,5,0,7,18) UNSAT 6.4s. Benchmark UNKNOWN mix (1,4,2,4,19): UNSAT 16.4s
  (was UNKNOWN at 180s).

## 3. K1 mixes mins>=260 — ALL 55 UNSAT [verified]
- All 55 K1-containing mixes (small>=5, mins>=260, size<=344) UNSAT exact,
  descending mins, 300s budget each, total wall 1543.6s, max single ~129s.
  window2_k1.json / run_k1_mixes.log. With REPORT's 43 K1=0 mixes UNSAT,
  all 98 mins>=260 window mixes closed.
- Robustness: 7 mixes whose slot0 fix was M7/B8 re-run with slot0=K1 forced:
  all 7 UNSAT again (window2_k1_recheck.json). Orientation-rep assumption
  not load-bearing for those.

## 4. mins<260 window mixes — CLOSED by generic split [verified]
Generic window MILP (size<=344, small>=5, mins<=259, cuts, max-mins objective):
- slot0=K3 case: UNSAT exact 404.6s. Covers every assignment with K3>=1
  (vertex-transitivity moves a K3 to slot0; K3 has one orientation).
- Remaining: K3=0 => K1>=5. Unsplit generic UNKNOWN at 600s; split by exact
  K1 count k=5..30 (26 cases, slot0=K1): ALL UNSAT exact, walls 2.1-184.1s.
  generic_minslt260.json, generic_noK3_split.json.
- (slot0=K1 unsplit generic UNKNOWN 600s and noK3 unsplit UNKNOWN 600s are
  superseded by the two bullets above; no open residue.)

## 5. TC30 conclusion
small<=4 => all-long, floor exactly 345 (REPORT §2). small>=5 split by
mins>=260 (98 mixes) / mins<260 (generic K3 + noK3 K1-split): all UNSAT at
size<=344. Therefore **TC30 6-gadget substitution minimum is exactly 345 in
the full window regime**, not only all-long [verified, MILP-exact, no proof
certificates]. Kawane 345 is optimal on this base with this catalogue;
<345 needs a different base or pieces outside {K1,K3,M7,B8,Q15} (N7/W8
dominated, REPORT §1).

## 6. Other bases window cap344 — ALL UNSAT exact [verified]
Generic window MILP, no slot0 fix (not arc-transitive), objective max-mins,
active L<=12, 300s budget: tc_cutdown28 UNSAT 128.4s, anneal28g7 UNSAT
152.9s, anneal30g7 UNSAT 240.3s (bases_window2.json). With REPORT's
McGee24 + anneal26g7 UNSAT, every constructed girth-7 base is window-dead
at cap344. No SAT anywhere; candidate rule never triggered.

## Artefacts
window2.py, window_generic.py, run_k1_mixes.py/.log, window2_k1.json,
window2_k1_recheck.json, generic_minslt260.json, generic_minslt260_noK3.json,
generic_noK3_split.json, bases_window2.json, bench_k1.json.
Spend ~2.6 core-hours of 3 cap.
Next frontier: bases with girth 8 / mostly-girth-8 24-30 not yet constructed
(random girth>=7 cubic search failed REPORT §3), 4-port gadgets (Sonnet rank),
or below-72 {4,8,16} bases 16/18. TC30 + girth-7 bases are closed at 345.
