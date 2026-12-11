# 02: Filtered price on Closed ticks

**What to build:** the ETFs keep trading through every Closed window, with each Closed Stock inside NAV at its Filtered price. A hand-written Kalman filter (no numpy, at most 4 states and a 2 × 2 innovation inverse) uses the frozen in-sample parameters (phi TRIO −0.798, PLUS −0.828; Premium mean −0.175 / +0.011; innovation sd 7.66 / 4.53; correlation +0.218; step sd ANT 2.06, GOOG 2.03, NVDA 1.99). The filter restarts whenever the Closed set changes: from the last Open Mids, or the latest estimate for a Stock still Closed, with the covariance reset to 0 as in the analysis's closed-window filter. ANT + GOOG count as one summed state when both are Closed. A reopened Stock returns to its live Mid and its filter state is dropped. The Trader's Fair value step is a module function that `run` calls every tick (seam 2).

**Blocked by:** 01 (Trader v1 on Open ticks)

**Status:** resolved

- [x] Fair value step matches the analysis's numpy `filtered_price` on the real GOOG, NVDA and ANT windows and on pseudo windows including ANT + GOOG together (`assert_allclose`, atol 1e-9)
- [x] Onset: on a window's first Closed tick the prior equals the last Open Mid exactly; reopen: on the first Open tick NAV uses the live Mid. Checked at GOOG 751/2001, ANT 2501/3751 and the NVDA 1501/1576 change inside GOOG's window
- [x] Premium model on Open ticks, per ETF and per Half: normalised innovation sd within 0.9-1.1, lag-1 ACF within ±0.1
- [x] Masked Open Stock (volumes zeroed), per Stock and per Half: error RMSE near 2 (ANT, GOOG) and 1.5 (NVDA), z sd near 1
- [x] One, two and three Closed Stocks all run without error
- [x] Bench `--attribution` run reporting **in-sample numbers only**; held-out not read
- [x] `just check` passes
