# 05: Stress scenarios

**What to build:** evidence that the Filtered price holds up wherever and however the scored data closes Stocks, and when its parameters are wrong.

**Blocked by:** 03

**Status:** resolved

- [x] Window length: pseudo windows of 50, 250 and 1,249 ticks. Error and retained fraction over the first ticks after onset reported separately.
- [x] Two Stocks Closed: the real GOOG + NVDA window (1501-1575), plus pseudo pairs hidden together.
- [x] All three Stocks hidden: the estimator works on NVDA and ANT + GOOG. Retained fraction per ETF.
- [x] Wrong parameters: phi ±0.1 and innovation sd ×0.7 and ×1.5. Retained fraction for each.
- [x] One table per scenario, both Halves side by side.
- [x] `just check` passes.
