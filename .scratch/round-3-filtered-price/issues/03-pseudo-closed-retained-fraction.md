# 03: Pseudo-Closed retained fraction (the main measure)

**What to build:** on pseudo-Closed windows, the Edge a Trader keeps when it chooses trades on the Filtered price but is scored against the true NAV, relative to a Trader that knows the true NAV, with an honest interval and a scaled range for Closed ticks.

**Blocked by:** 01, 02

**Status:** resolved

- [x] For the 15 cases per Half (window × hidden Stock), each starting flat with the Position carried, per ETF: Edge chosen against the Filtered price, the same trades scored against the true NAV, and the gap. Shown for the DP and the greedy floor.
- [x] Retained fraction = filter-chosen trades scored on the truth ÷ DP with the true NAV on the same window.
- [x] Block bootstrap over whole cases (2,000 draws): 5th-95th percentile interval on the retained fraction per ETF and Half.
- [x] One full-length pseudo window on 3751-4999, with error and retained fraction over time (evaluation only, fits nothing).
- [x] Take rule swept over k = 0, 1, 2, 3, 4, with k chosen on in-sample and held-out reported at that k.
- [x] Scaled Closed-tick range per ETF and Half: retained fraction interval × Open Feasible Ceiling per tick × Closed ticks, with the scaling stated.
- [x] Pass/fail against the bar: at least about 75% retained per ETF in both Halves.
- [x] `just check` passes.
