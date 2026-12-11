# 03: Price dynamics: autocorrelation, variance ratio, ADF, Hurst, step sizes, cross-correlation

**What to build:** The analysis tells whether each product's Mid is a random walk, mean-reverting or trending, and whether ANCHOR and WALK lead each other. All of it is built as tested shared statistics helpers that work on any round's data. Each result gets an effect size and a t or z, a verdict, and a line in the notes. Spec stories 9–13 and 26.

**Blocked by:** 01

**Status:** resolved

- [ ] Autocorrelation of Mid changes at lags 1–20 with ±1.96/√n bands per product and Half, plotted
- [ ] Lo–MacKinlay variance ratio with heteroskedasticity-robust z at horizons 2, 5, 10 and 20 (numpy)
- [ ] ADF on the Mid level (a thin wrapper around statsmodels); statsmodels and scipy are added as dev dependencies with uv
- [ ] Hurst exponent from how the std of lagged differences scales with lag (numpy)
- [ ] Step-size counts of Mid changes, with an up/down symmetry test for each size
- [ ] ANCHOR/WALK cross-correlation of Mid changes at lags −5..+5 with bands
- [ ] Tests use independent expected values: a strictly alternating series has lag-1 autocorrelation −1; a hand-computed short series gives exact autocorrelation and cross-correlation; seeded white noise gives autocorrelation ≈ 0, variance ratio ≈ 1, and Hurst of its cumulative sum ≈ 0.5 (tolerances justified by sample size); ADF rejects an AR(1) process and does not reject a random walk; step counts are checked on a literal sequence
- [ ] Re-checks the preliminary claims (ANCHOR mean-reverts to 10000; WALK lag-1 autocorrelation ≈ −0.12) and records the verdicts
- [ ] `just check` passes
