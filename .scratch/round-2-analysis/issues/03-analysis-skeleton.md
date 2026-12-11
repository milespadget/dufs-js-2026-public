# 03: Round 2 analysis skeleton

**What to build:** `just analyse 2` runs a copy of Round 1's analysis edited for FX (spec decision: copy, don't refactor), blind by Half, writing tables and figures into the Round 2 notes' generated block.

**Blocked by:** 01

**Status:** resolved

- [x] Halves 1-2500 / 2501-5000; nothing crosses the boundary.
- [x] Per Pair and Half: spread and Mid-change distributions, share of no-change ticks, Mid/bid/ask/spread plots.
- [x] Book level structure per Pair: level gaps, volumes per level, share of ticks where the best level departs from the usual gap.
- [x] Share of ticks where Mid differs from Wall mid, and the size of the difference.
- [x] Bot order table per Pair, side and Half (price - Mid binned for JPY Pairs), zero-volume sides counted separately.
- [x] Round 1-specific claims (ANCHOR centre, WALK lag-1, Half-mean Markout reference) removed.
- [x] Generated block written to the Round 2 notes; figures in the round's figures folder.
- [x] `just check` passes.

Done: `trading/rounds/round_2/analysis.py`, `just analyse 2`; six Pair figures in `round_2/figures/`. Departure = gap 1 ≠ the same tick's gap 2 (JPY gaps move with price). Departed best levels hold exactly 2 Lots in both Halves on EUR_GBP (1-2% of ticks) and EUR_JPY (about 1.3%); none on USD Pairs, USD_JPY held-out or GBP_JPY. Mid ≠ Wall mid only on EUR_GBP and EUR_JPY (about 2.5% of ticks). Drift per Pair is recorded here (none holds); ticket 04 must not record it again. The full spread, Mid-change and Bot size distributions are printed, not written to the notes (as in Round 1).
