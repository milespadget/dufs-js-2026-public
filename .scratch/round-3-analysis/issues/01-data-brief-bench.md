# 01: Round 3 data, brief and bench

**What to build:** Round 3's data is in the simulator submodule, its rules are recorded in the round doc, and `just bench --round 3` runs a Trader on both Halves in normal mode with limit 40 on all five products. Spec stories 1-5 and 47.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Submodule updated with the documented command (adds Round_3.csv and Round_3_bots.csv only; no engine change) and the new pointer committed.
- [x] Round 3 round doc filled from the site brief: products, ETF weights (TRIO 1/1/1; PLUS GOOG 1, NVDA 2, ANT 1), Stock closures, matching, scoring, data files, Halves 1-2500 / 2501-5000.
- [x] Limit recorded as 40 per product with its sources (launch deck, simulator code), noting that no Round 3 document states it and a Trader must read it from the state.
- [x] Round 1 and Round 2 bench numbers unchanged after the update.
- [x] The simulator's example Trader runs through bench on Round 3: in-sample and held-out `total_pnl`, 0 breaches, recorded in the Round 3 notes as the baseline.
- [x] `just check` passes.
