# 04: Option Fair value

**What to build:** A causal Option Fair value per tick from the books alone: Bachelier digital on Spot's Mid at t, inferred Strike and Expiry, robust σ from past Spot changes inside the Half (Seam 2). The notes report the fit of Fair value at t, at t-1 and the Mid (RMSE, mean residual per Option, lag-0 / lag-1 correlation of Mid change with Fair value change), implied σ from Option Mids against robust and raw Spot σ, the K + 0.5 question, each Option's slow Mid-minus-Fair-value offset, calibration of Fair value against Settlement, and delta per Lot over an Option's life against Spot's limit and spread. Spec stories 21-26.

**Blocked by:** 03

**Status:** resolved

- [x] Tests: Strike and Expiry inferred from a short book sequence; Fair value at known S, K, σ, τ against a textbook normal-CDF value; robust σ on a series with one jump against a hand IQR value; last Live tick and expiry tick behaviour
- [x] Council claims (lag 1, σ about 12.5, residual RMSE about 3.4) each marked Confirmed / Contradicted / Partly
- [x] `just check` passes
