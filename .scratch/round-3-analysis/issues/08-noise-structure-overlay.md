# 08: Premium noise structure and the timing overlay

**What to build:** one blind test settles the council's dispute on the Premium's noise process, and the noise-timing overlay gets a Ceiling next to the current-Premium one, along with the facts a baseline and exit rule will need. Spec stories 21-25 and 32.

**Blocked by:** 05

**Status:** resolved

- [x] Premium autocorrelation at lags 1-10 per ETF and Half, Closed ticks masked.
- [x] TRIO-PLUS Premium correlation in levels and in changes.
- [x] AR model fitted on in-sample, R² on held-out, per ETF.
- [x] Autocorrelation by block to test the reported sign flip around ticks 2000-3500.
- [x] Repetition test: does the noise path repeat within an ETF or between ETFs; are quote offsets fixed; is the noise integer.
- [x] Mean-reversion half-life and Take Markouts at horizons 1-20.
- [x] Overlay taking Ceiling using the forecast Premium (per-tick Ceiling seam), next to the current-Premium taking Ceiling.
- [x] Results recorded through the findings recorder for both Halves.
- [x] `just check` passes.
