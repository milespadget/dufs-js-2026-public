# 03: Trader tracer: EUR_USD, GBP_USD and USD_JPY Quotes

**What to build:** A first Round 2 `trader.py` that already runs end to end and could be submitted: one standalone file, one Trader class, standard library plus `from datamodel import Order` only, constant time per tick. It quotes EUR_USD and GBP_USD one tick inside the best bid and ask, and USD_JPY at Offset 1 pip from the Mid. Size is the most Lots any Balance limit allows on that Pair; the simulator clips, so we never size to the room left. No orders on GBP_JPY or the crosses yet, and no Skew, Shade or Hedge. Pair names, Lot size, price scale and limits are read from `state`. The structural choices (USD_JPY Offset in pips, GBP_JPY mode, unlimited Lot size) are class-level constants. Spec stories 13-15, 18, 20-23, 27-29.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Tests through `Trader().run(state)` on hand-built FX States: Quote prices one tick inside, USD_JPY Offset, sizes, every order with a positive integer price and nonzero integer Lots, an empty book side skips that Pair, no GBP_JPY orders
- [x] Imports check: standard library plus `datamodel` only (as in the Round 1 Trader tests)
- [x] `just bench --round 2 --fx` in-sample and held-out USD PnL, max |Balance| and 0 breaches per currency recorded in the Round 2 notes
- [x] `just check` passes, including the Python 3.11 compile
