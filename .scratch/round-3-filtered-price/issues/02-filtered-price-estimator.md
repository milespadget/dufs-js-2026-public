# 02: Filtered price estimator and its error on pseudo-Closed windows

**What to build:** a causal Filtered price for Closed Stocks, fitted on in-sample only and frozen for held-out, and a generated notes block showing how far it is from the true price on pseudo-Closed windows, compared with simpler estimators.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Parameters fitted on in-sample Open ticks only: Premium phi and innovation sd per ETF, the innovation correlation, the Stock step sd. Printed next to the council's (phi about -0.8, sd 7.7 / 4.5, corr +0.22, step 2.05).
- [x] Filtered price: a Kalman filter with the Closed Stock(s) as a random walk and the two Premiums as AR(1) with correlated innovations. It starts from the last Open Mid with sd 0, uses books up to and including t only, and never reads the Closed Stock's own book. It returns the estimate and the predicted sd. With all three Stocks Closed it returns NVDA and ANT + GOOG.
- [x] Simpler candidates: the raw one-tick implied value and a 2-tick average.
- [x] Pseudo-Closed windows: non-overlapping 250-tick windows inside the Open stretches (5 per Half), each Stock hidden in turn.
- [x] Notes block per Stock and Half: error sd, mean and z-score sd for each estimator, and error by ticks since closure. Compared with the council's 2.13 / 2.17 / 1.55.
- [x] The kept estimator is the simplest within 1% of the best on in-sample, stated in the notes.
- [x] Worked-by-hand tests: a 2-tick closure with a known Premium path; the start at the last Open tick (estimate = last Mid, sd 0); all three Closed on a noiseless path recovering NVDA and ANT + GOOG exactly.
- [x] `just check` passes.
