# Erratum (2026-12-27, same day as publication)

Found by external review (Claude Sonnet 5.6) hours after publication.
We are grateful; the correction is published rather than silently
patched, and the original artefacts remain in git history.

## The bug

`code/certify_alllong.py` combined two symmetry-breaking devices
that conflict:

1. a slot-0 fix: slot 0 is forced to the rarest piece in the mix
   (sound alone, by vertex-transitivity of TC30), and
2. lex-leader constraints `v <=lex g(v)` for two generators of
   Aut(TC30), where option indices order B8 (4–6) before Q15 (7–9)
   (sound alone: the orbit minimum satisfies them).

Together they are **not** sound: the lex-leader orbit minimum need
not be the representative with the rarest piece at slot 0. For mix
size 338 (16×B8 + 14×Q15), slot 0 was forced to Q15 while
lex-minimality pushes small option indices early; the conjunction
over-constrains the formula (in effect forcing a further Q15),
so the published DRUP proof for 338 proves UNSAT of a formula
strictly stronger than the intended one. It does **not** by itself
certify that mix. The 342 proof was not affected in this way
(slot 0 = M7, option indices 1–3, lex-compatible), attempts to regenerate it under either device alone exceeded
300–600 s solver caps, so the original 342 artefact is retained
and labelled as such in `manifest.json`.

## The fix

Lex-leader constraints are removed from `certify_alllong.py`
(slot-0 fix alone retained). Mix 338 was re-solved under the corrected encoding (UNSAT,
56 s) and its new CNF + DRUP proof replaces the flawed one in
`manifest.json`; it was checked with the bundled `drup_check.c`
including a fake-proof rejection control (PASS). Mixes 343/344
remain uncertified: corrected-encoding attempts exceeded 300 s
caps, as before.
`verify_case.py` covers every listed case. Cases not listed in
`manifest.json` remain uncertified (see below).

The mathematical claim itself is unchanged and was independently
reproduced by the reviewer with a separate encoding (all four
all-long mixes UNSAT, drat-trim verified on their side). That
reproduction is theirs, not an artefact of this repository.

## Wording corrections (same review)

- "MILP-exact" was overstated. The window cases were decided by
  HiGHS, a floating-point MILP solver; its UNSAT verdicts are
  solver verdicts, not exact-arithmetic proofs and not
  certificates. Wording throughout now says so.
- Certificate coverage, stated next to the headline claim:
  **125 window cases (98 mixes + 27 split cases) have no proof
  certificate**, and any all-long mix not in `manifest.json`
  likewise. The headline "exactly 345" rests on those
  uncertified verdicts plus the counting argument in NOTE.md §2.

## Missing code

The published `code/attack.py` imported modules that were not in
the repository (`common.py`, `options.py`, `cp_assign.py`,
`devine_library.json`, plus `window_lazy.py`/`window_sat2.py` for
the window scripts) and pointed at paths outside the repo, so a
fresh clone could not run it. Those files are now included under
`code/` and imports are local.
