# 02: Bench FX mode

**What to build:** `just bench --round 2 --fx --algo <file>` runs both Halves with the simulator's FX portfolio and reports USD PnL, the max absolute Balance per currency and breaches per currency. Spec seam 1.

**Blocked by:** 01

**Status:** resolved

- [x] Bench's per-Half run takes an FX switch; the CLI takes `--fx`.
- [x] FX limits are keyed by currency at the simulator's FX limit; max position and breaches are reported per currency.
- [x] Tracing (per-product cash split) raises in FX mode.
- [x] Test on a hand-built one-tick, six-Pair book: buying 1 Lot of EUR_USD at 1.1001 and 1 Lot of USD_JPY at 150.01 gives EUR +100,000, USD -10,010, JPY -15,001,000 and USD PnL -16.667 at Mids 1.1 and 150; 0 breaches. Expected values worked by hand.
- [x] Non-FX bench results unchanged.
- [x] `just check` passes.

Done: `run_section(..., fx=True)` and `--fx`. Round 1 bench unchanged (124764 / 129397, 0 breaches). Simulator example FX algo (`examplefxalgo.py`), `--round 2 --fx`: in-sample -5108 USD, held-out 233259 USD, 0 breaches per currency; JPY Balance peaks near the limit (999.7M / 999.9M of 1,000M).
