# Round 3: ETF Arbitrage (three Stocks, two ETFs)

Opens Sat 6 Dec 17:00 UK. Due Mon 8 Dec 17:00 UK.

Brief: "Trade GOOG, NVDA and ANT alongside two ETFs: ETF_AI_TRIO holds one unit of each stock, while ETF_NVDA_PLUS holds one GOOG, two NVDA and one ANT. Explore pricing differences between the ETFs and their baskets, and adapt when individual stocks temporarily close while the ETFs keep trading."

- Products: three Stocks (ANT, GOOG, NVDA) and two ETFs (ETF_AI_TRIO, ETF_NVDA_PLUS).
- ETF weights, published in the brief (never fitted): ETF_AI_TRIO = 1 ANT + 1 GOOG + 1 NVDA; ETF_NVDA_PLUS = 1 ANT + 1 GOOG + 2 NVDA. So PLUS - TRIO = 1 NVDA.
- Creation and redemption: none. The brief offers none and the simulator only matches orders, so the ETFs are ordinary products and nothing converts an ETF into its Stocks.
- Stock closures: individual Stocks temporarily close while the ETFs keep trading. In the data a Closed Stock keeps its last prices on all three levels with volume 0 on every level of both sides. Detect closures by that rule, never by tick ranges: scored data comes from the same generator, so its closures can fall elsewhere.
- Limits: 40 per product on all five products, each its own Position (no sharing across products). No Round 3 document states a limit: the brief above and the site's FAQ (empty) say nothing. 40 comes from the launch deck ("Position limit: 40 per product (normal rounds)", `docs/COMPETITION_BRIEF.md`) and the simulator's single non-FX limit (`main.py` `POSITION_LIMIT = 40`, applied to every product). A Trader must read the limit from `state.pos_limit[product]`, not hard-code 40, so a different scored limit can't break it silently. Fills are clipped to the limit, not rejected.
- Interface: unchanged from Round 1. `Trader.run(state)` returns a flat list of `Order(product, price, quantity)`; `state.orderbook[product]["BUY"]` / `["SELL"]` are `{price: qty}` dicts, three levels a side; `state.positions`, `state.pos_limit`, `state.products`.
- Matching: unchanged from Round 1 (see `docs/COMPETITION_BRIEF.md`, Engine mechanics): our orders take first in the order returned, the remainder rests this tick only, then `Round_3_bots.csv` Bots trade against the book and our Quotes; the book reloads next tick. A Closed Stock's book has no volume to take.
- Scoring: normal mode (not `--fx`), on unseen data from the same generator. PnL = cash + Positions at each product's final Mid.
- Data: `vendor/dufs-sim/Data/Round_3.csv` (book, three levels a side) and `Round_3_bots.csv` (one Bot price and size per side per product per tick). 5000 ticks per product, timestamps 100 to 500000. Halves: in-sample ticks 1-2500, held-out 2501-5000. Vendor `main.py` runs the first 1500 timestamps only.
- Bench: `just bench --round 3 --algo <file>` (normal mode, limit 40 per product).
- Strategy: `trading/rounds/round_3/trader.py` (not written yet). Read first: the "Strategy brief (read first)" at the top of `trading/rounds/round_3/notes.md`, with the target, tactic menu, defaults, rules and council ledger.

Source: competition site `content/rounds/round-3.json` (FoxHenderson/trading-competition-website), read 2026-12-06; simulator `main.py` and `datamodel.py` at submodule a0fdda6, whose only change since 4ab3037 adds `Data/Round_3.csv` and `Data/Round_3_bots.csv`.
