# 06: Look 2 of 3: held-out check of the chosen combination

**What to build:** the second permitted look at held-out results. A single bench `--attribution` run of the combination chosen in 05, compared with the v1 baseline from Look 1. The combination is adopted only if `total_pnl` and Edge do not fall in either Half and breaches stay 0. Otherwise `trader.py` reverts to v1 (with 04's verdict kept). No further tuning after this look.

**Blocked by:** 03 (Look 1: v1 held-out baseline), 05 (In-sample variant selection)

**Status:** resolved

- [x] Exactly one held-out-reading bench run; the notes record it as Look 2 of 3
- [x] Both Halves' `total_pnl`, Edge, breaches and capture per product, side by side with v1
- [x] Adopt or revert decision applied to `trader.py` and recorded with its reason
- [x] `just check` passes
