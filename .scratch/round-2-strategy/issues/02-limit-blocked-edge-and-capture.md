# 02: Limit-blocked Edge and capture % in the attribution

**What to build:** The FX attribution also reports Limit-blocked Edge: Bot Lots that crossed our Quote price but went unfilled because the simulator clipped them at a Balance limit, times that Quote's Edge against Fair value in USD, per Pair, side and Half. Bot volume lost to book priority is reported separately, not counted as blocked. It also reports capture % per Pair and tactic against the analysis's market-making and taking Ceilings (from the analysis's existing Ceiling functions, not recomputed differently), with cross Takes also credited against the triangle Ceiling. Spec stories 6-8.

**Blocked by:** 01 (FX Fill log and Edge attribution in bench).

**Status:** resolved

- [x] Clipping is recorded from outside the simulator (wrapping the FX portfolio's fill capacity); nothing under `vendor/` is edited
- [x] A test Trader pushed to the JPY limit on a hand-built book reports the clipped Lots and their USD Edge, worked by hand
- [x] Bot volume lost to book priority is a separate bucket from Limit-blocked Edge
- [x] Capture % per Pair and tactic against the MM and taking Ceilings, and cross Takes against the triangle Ceiling, both Halves
- [x] `just bench --round N --fx --attribution --algo <file>` prints the attribution per Half (Edge, Mark term, Inventory PnL per currency, Limit-blocked Edge, capture %) beside the existing JSON; without the flag the output is unchanged
- [x] `just check` passes

Done: `run_section(..., fx=True, attribution=True)` also returns `limit_blocked` and `priority` (Lots and edge_usd per Pair and our side). Clipped Lots come from wrapping the FX portfolio's `fill_capacity` during the Quote phase and reading the Bot Lots on offer from `add_bot_orders`' frame. Book priority = Bot Lots that crossed our resting price (captured from `match_order`'s return) less Quote Fills and blocked Lots. `capture(attribution, ceilings)` divides Edge by Round 2's `half_ceilings` (Quote vs market making, Take vs taking, cross Takes vs triangle summed over cycles). `just bench --round 2 --fx --attribution` adds an `attribution` block per Half and runs in about 3 s; `just bench` now runs `python -m trading.bench` so bench can import the analysis. Example FX algo: Limit-blocked Edge 3,585 / 1,634 USD (USD_JPY 601 / 420, GBP_JPY 2,871 / 2,026, EUR_JPY 112 / -812), book priority 0, Quote capture 16-40% / 16-41% (EUR_JPY -16% / -14%). Output without the flag is unchanged (-5,108 / 233,259, 0 breaches); Round 1 unchanged at 124,764 / 129,397, 0 breaches.

Departures from the spec text: clipped Lots live in the `limit_blocked` table, not as a column on the Fill log (a clip has no Fill to sit on). A tactic with a Ceiling but no Fills reports 0% capture; one with no Ceiling reports none. Blocked and book-priority Lots are exact only while we Quote one price per side (`shortcut:` comments in bench.py); the clip reading depends on `add_bot_orders`' local names `bot_quantity` and `available_algo`, so a renamed local raises `KeyError` after a simulator update.
