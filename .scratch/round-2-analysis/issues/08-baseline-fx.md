# 08: Baseline in FX mode

**What to build:** The analysis runs the simulator's example FX algo per Half through bench's FX mode and reports a reference point.

**Blocked by:** 02, 03

**Status:** resolved

- [x] Fresh Trader and FX portfolio per Half.
- [x] USD PnL, max absolute Balance per currency, breaches, per Half, in the notes.
- [x] Balance-over-time figure.
- [x] `just check` passes.

Done: `run_section(..., balances=True)` returns per-tick Balances (tested on the seam-1 book); `baseline()` in the Round 2 analysis runs `examplefxalgo.py` per Half in bench's Pair order (file order: near a limit, fill order decides clipping; sorted order gave -4,738 / 233,308). In-sample -5,108 USD, held-out 233,259 USD, 0 breaches per currency; capture of the MM Ceiling -0.7% / 29.1%; max |Balance| JPY 999.7M / 999.9M of 1,000M, others at most 39M. Figure `figures/baseline.png`.
