# 01: Penny baseline with crash guards and the oversized kill switch

**What to build:** a submittable Round 4 Trader. It Pennies both sides of the Live Option and of Spot, oversized (buy up to 2L, sell up to L + q, clipped by the engine), with the limit from `state.pos_limit`. It counts its own ticks and each Option's Live ticks (the state carries no timestamp). It never orders on a non-Live book. An oversized-order kill switch (on) drops to sizes within the room after 5 Live ticks of oversized Quotes with no Fills. Every tactic added later gets an on/off constant; Penny is the first.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] One standalone file, one `Trader` class, imports only the standard library and `from datamodel import Order`, compiles under 3.11 (static tests, as the Round 3 trader tests)
- [x] Only products in `state.products`; each product's orders built inside its own try/except
- [x] Live = volume on the book and more than one price. Pre-listing (all 0), expiry-tick (one price, volume 160) and settled (100/100 or 0/0, no volume) books get no orders: tested on each shape through `run_section`
- [x] Option prices whole numbers in [1, 99]; no Quote on a spread of 2 or less; integer quantities only
- [x] Penny prices and oversized sizes on a hand-built Live Option and Spot book through `run_section`; a `pos_limit` of 40 vs 80 changes sizes; 0 breaches
- [x] Kill switch: tested that it stays off while oversized Quotes fill, and that its fallback sizes stay within the room (the repo engine clips, so it never fires on the real files; say so)
- [x] Bench at 80 and 40: in-sample and held-out `total_pnl`, breaches 0, capture per Option / pooled / book side against the FC; Option Edge compared with Penny's analysis Edge (1.57M / 1.69M at 80, 1.52M / 1.64M at 40); Spot PnL reported with its Burst-window loss
- [x] Results in the Round 4 notes
