# A sum-32 4-port piece, and why it alone does not beat 345 on bases 19–21

Addition 2026-12-28. Not peer reviewed. This note makes **no structural
barrier claim**: it exhibits one piece and proves a negative statement
about that piece alone on six explicit bases. Mixed libraries and other
pieces are not excluded by anything here.

## The piece

`sum32_piece.json`: 16 vertices, ports 0–3 of internal degree 2, all
other vertices degree ≥ 3, no internal cycles of length 4, 8 or 16.
Port-pair simple-path length sets (recomputed by `check_sum32.py`):

- weak pairs 01 and 23: paths of every length 2–7;
- cross pairs 02, 03, 12, 13: paths of every length 7–15.

Port-pair minima are [2,7,7,7,7,2] in pair order
01,02,03,12,13,23, summing to **32** — the best clean 4-port piece
found in this project so far (previous best sum 31 at 16 vertices).
Graph6: `O?qAH__CGK?E?PAA??o?R`.

## Negative result: this piece alone, bases 19/20/21

Substituting this piece (any orientation per slot) at every vertex of
each of the six explicit 4-regular girth-5 bases in `bases19_21.json`
(two on 19 vertices including the Robertson graph, two on 20, two on
21) always creates a 32-cycle. Total size would be 304/320/336 ≤ 344,
so size is not the obstruction; the 5-cycles are.

Counting proof. Take a 5-cycle of the base and let k be the number of
its slots where the cycle uses a weak port pair (path lengths 2–7; the
other pairs give 7–15). Lifted cycle lengths form the contiguous
interval [5 + (35 − 5k), 5 + (75 − 8k)], since every path-length set
above is contiguous. For k ≥ 2 this interval contains 32. So avoiding
C32 forces k ≤ 1 on every base 5-cycle, and total weak incidences over
all 5-cycles would be at most the number of 5-cycles.

But at each base vertex, an orientation places the two weak pairs on a
perfect matching of the 4 incident edges. Summing, over vertices, the
minimum possible weak incidences over the three matchings gives:

| base | n | #5-cycles | min total weak incidences |
|---|---|---|---|
| robertson19 | 19 | 54 | 74 |
| anneal4_19 | 19 | 54 | 74 |
| anneal4_20 | 20 | 54 | 80 |
| anneal4_20b | 20 | 48 | 64 |
| anneal4_21a | 21 | 50 | 62 |
| anneal4_21b | 21 | 49 | 56 |

Each total exceeds the 5-cycle count, contradiction. `check_counting.py`
recomputes the table from the edge lists.

## Scope

- Only this piece alone, only these six bases. A mixed library (this
  piece combined with other 4-port pieces) is a different question and
  is **not** settled by the counting argument.
- No claim that sum 33+ pieces do not exist, and no claim about other
  bases, other girths, or non-substitution constructions.

## Verify

```bash
python3 fourport/check_sum32.py
python3 fourport/check_counting.py
```

## AI assistance disclosure

Produced with substantial AI assistance (Muse directed and executed
the computation; Claude Sonnet 5.6 consulted on strategy), as in the
main README. No independent human mathematical verification is claimed.
