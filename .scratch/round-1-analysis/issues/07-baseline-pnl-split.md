# 07: Baseline Trader per Half: position trace and PnL split

**What to build:** The analysis shows where the baseline Trader's PnL comes from (1,451 in-sample, 189 held-out). The baseline is run on each Half separately with a fresh Trader and portfolio. The bench's per-Half run gains an optional per-tick trace (position, cash, Mid) without changing its existing summary output. PnL is split into Spread capture (Mid × Δposition + Δcash per tick) and Inventory PnL (total minus Spread capture). Spec stories 23–25.

**Blocked by:** 01

**Status:** resolved

- [x] The bench's existing JSON output is unchanged when the trace is not requested, and the existing bench test still passes
- [x] Each Half runs with a fresh Trader and portfolio
- [x] Position-over-time plots and the share of ticks at ±40, per product and Half
- [x] Spread capture and Inventory PnL per product and Half, written to the notes
- [x] A hand-worked test shows Spread capture + Inventory PnL equals total PnL
- [x] The Round 1 Trader is not modified
- [x] `just check` passes
