# 04: Real Closed windows: comparators and reopen check

**What to build:** on the real Closed windows, whether the Filtered price earns more than the other Fair values a Trader could use, measured by Markout at the ETF Mid (the way the score marks), and how well each reopening matches the filter's prediction.

**Blocked by:** 02

**Status:** resolved

- [x] The same take rule (Edge against the decision Fair value > k, within the limit, Position carried) on the real Closed ticks with four Fair values: Filtered price, PLUS rebuild (TRIO + NVDA), stale NAV (frozen Stock price), raw one-tick implied value.
- [x] Markouts at the ETF Mid at h = 1, 2, 3, 4 and 10 per Fair value, ETF and Half.
- [x] The Filtered price's Markout minus each comparator's, per ETF and Half, with t-stats.
- [x] A flag if h = 2 is not near zero.
- [x] The DP on real Closed ticks against the Filtered price, labelled "ceiling under the estimator", never as measured Edge.
- [x] Reopen check for GOOG (2001), NVDA (1576) and ANT (3751): Filtered price at the last Closed tick, first reopen Mid, error, and z-score against the predicted sd.
- [x] Pass/fail against the bar: Filtered price minus each comparator positive in both Halves.
- [x] `just check` passes.
