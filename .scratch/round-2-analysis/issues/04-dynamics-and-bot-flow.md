# 04: Price dynamics and Bot flow

**What to build:** The analysis reports how each Pair's Mid moves and whether Bot flow predicts it, with every test in the findings table.

**Blocked by:** 03

**Status:** resolved

- [x] Per Pair and Half: autocorrelation lags 1-20 with bands, variance ratio (2, 5, 10, 20) with robust z, ADF, Hurst, step symmetry, drift per tick with t (drift already recorded by 03's `main`; don't record it twice).
- [x] Correlation matrix of Mid changes across the six Pairs per Half.
- [x] Lead-lag cross-correlation between each cross Pair and its Cross rate.
- [x] Bot signed volume -> next Mid change OLS, and runs test on its sign, per Pair and Half.
- [x] Every test recorded with the holds rule; figure(s) saved.
- [x] `just check` passes.

Done: `dynamics` and `bot_flow` copied from Round 1 into `round_2/analysis.py`, edited for six Pairs; `cross_rates` (tested by hand in `test_round_2_analysis.py`); `figures/dynamics.png`. 303 tests, 26 hold. ADF is recorded with t = the normal quantile of its one-sided p (ADF t is Dickey-Fuller, not normal); no Pair rejects a unit root in both Halves. Step symmetry is recorded per size (JPY in whole pips) and over all moves, so sub-pip JPY moves still count. EUR_GBP and EUR_JPY mean-revert fast: lag-1 ACF -0.44 / -0.47 in both Halves (the first look's numbers confirmed), VR(20) about 0.06-0.12, z* -6 to -8; ADF does not reject a unit root on the level (they track a moving Cross rate). USD_JPY lag-1 -0.10 holds (VR(2), VR(5) too). EUR_USD, GBP_USD, GBP_JPY look like random walks. Changes correlate at lag 0 with the Cross rate (EUR_GBP 0.26/0.32, EUR_JPY 0.26/0.25, GBP_JPY 0.96/0.97), no lead at ±1; EUR_GBP has a -0.09 to -0.15 dip at lags ±3 in both Halves. GBP_JPY moves almost one-for-one with GBP_USD (r 0.93/0.94). GBP_JPY Bot signed volume predicts the next Mid change (5.2 / 5.5 ticks per Lot, t 8.7) and its sign clusters (runs z -4.3 / -4.0); no other Pair's Bot flow holds. JPY step sizes are binned to whole pips.
