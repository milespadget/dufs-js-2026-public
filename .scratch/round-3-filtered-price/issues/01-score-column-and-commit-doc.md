# 01: Commit the findings doc; Feasible Ceiling chooses on one Fair value and scores on another

**What to build:** the council's findings doc committed unchanged. The Feasible Ceiling DP and greedy floor accept an optional score column: they choose trades on the edge column as now, and report the totals of the chosen path in score. That makes "trade on the filter, score on the truth" possible.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Findings doc committed exactly as received, in its own commit.
- [x] The DP backtracks its argmax path. With a score column it returns the DP and greedy totals in score. Without one, results are unchanged.
- [x] Worked-by-hand test: a 3-tick case where the edge column picks a unit that loses at the score column. Literal expected totals for the DP and greedy.
- [x] Test: when score equals edge, the scored totals equal the existing values.
- [x] Existing Round 3 analysis tests pass unchanged. `just analyse 3` output unchanged.
- [x] `just check` passes.
