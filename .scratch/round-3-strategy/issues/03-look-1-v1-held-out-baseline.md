# 03: Look 1 of 3: v1 held-out baseline

**What to build:** the first of three permitted looks at held-out results. One bench `--attribution` run of v1 (tickets 01-02), recorded in the Round 3 notes as the frozen baseline: in-sample and held-out `total_pnl`, breaches in both Halves, capture per product against the ceiling under the estimator, Takes and Quotes reported apart. Any gap to the greedy floor over 1% gets a named cause. No parameter changes are made from what this run shows.

**Blocked by:** 02 (Filtered price on Closed ticks)

**Status:** resolved

- [x] Exactly one bench run on v1 reads held-out; the notes record it as Look 1 of 3
- [x] Both Halves' `total_pnl`, `position_limit_breaches` (must be 0) and capture per product written into the notes
- [x] Gaps over 1% to the greedy floor attributed to a named cause
- [x] v1 tagged in the notes (commit hash) as the baseline that Look 2 compares against
