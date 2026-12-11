# 02: Round 3 analysis skeleton

**What to build:** `just analyse 3` runs a copy of Round 2's analysis edited for ETFs (spec decision: copy, don't refactor), blind by Half, writing tables and figures into the Round 3 notes' generated block. Spec stories 7-12 and 48-49.

**Blocked by:** 01

**Status:** resolved

- [x] FX-specific parts removed (USD conversion, Cross rates, triangles, `--fx`).
- [x] Halves 1-2500 / 2501-5000; no lag, difference or estimate crosses the boundary.
- [x] Per product and Half: spread and Mid-change distributions, share of no-change ticks, Mid/bid/ask/spread plots.
- [x] Book level structure per product (level gaps, volume per level, departures from the usual gap), so the council's fixed-offset ladder claim is confirmed or rejected.
- [x] Dynamics per product and Half (lag autocorrelation, variance ratios, ADF, drift), recorded through the shared findings recorder.
- [x] Generated block written to the Round 3 notes; figures in the round's figures folder.
- [x] `just check` passes.
