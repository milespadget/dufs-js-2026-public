# DUFS Quant Fund x Jane Street Algorithmic Trading Competition 2026: brief for Claude Code

Sources: launch deck (2 Dec 2026), competition website
(foxhenderson.github.io/trading-competition-website, repo FoxHenderson/trading-competition-website)
and the simulator repo FoxHenderson/DUFS-trading-simulator-2026.
Facts only: no data analysis or strategy.

## Rules and logistics
- 4 rounds, teams of up to 4, prizes from Jane Street. AI tools are explicitly allowed.
- Schedule (all 17:00 UK): R1 opens Tue 2 Dec 18:00, due Thu 4 Dec. R2 Thu 4 -> Sat 6 Dec. R3 Sat 6 -> Mon 8 Dec. R4 Mon 8 -> Wed 10 Dec.
- Submission: ALL strategy code in ONE .py file, zipped, emailed to the organisers with the team name and the round number. Not uploaded to a site.
- Scoring: the strategy is run on a DIFFERENT, unseen test dataset with the same number of ticks and the same generating methodology. Score = final PnL = cash + open positions marked at the final mid. Overfitting to the sample path is punished.
- Interface: Python 3.11. `class Trader` with `run(self, state)` returning a flat list of `Order(product, price, quantity)`. Positive quantity buys, negative sells. Prices are positive ints, quantities nonzero ints. `from datamodel import Order`.
- `state.orderbook[product]["BUY"]` / `["SELL"]` are `{price: qty}` dicts (top 3 levels). Also `state.positions`, `state.pos_limit`, `state.products`.
- The same Trader instance persists between ticks, so history can be stored on `self`.
- Position limit: 40 per product (normal rounds). Fills are clipped to the limit, not rejected.
- Libraries: not stated. The simulator only needs pandas, matplotlib and plotly. Prefer the standard library (plus numpy only if confirmed) inside the submitted Trader.
- FX rounds only: run with `--fx`. Six pairs (EUR_USD, GBP_USD, USD_JPY, EUR_GBP, EUR_JPY, GBP_JPY). Prices are integer ticks x 10,000 and quantities are lots of 100,000 base units. Limits are per CURRENCY (1,000,000,000 units = 10,000 lots), shared across all pairs and checked on both currencies. PnL is in USD at mids.

## Engine mechanics (read from the source; matching code unchanged since 2025)
1. Our orders are matched first against the current book (taking), in the order we return them. Taking decrements the book for later orders in the same tick.
2. The unfilled remainder rests for THIS tick only.
3. Bot orders from `<round>_bots.csv` are then processed: one best price and quantity per side per product. A bot buy fills sells at prices <= its price in ascending order. At each price, MARKET orders fill before OURS.
4. The book is reloaded from the CSV next tick, so our trades have no market impact.
5. `main.py` runs ticks 1..1499 only (MAX_TICKS = 1500), even though the sample CSV has 5000 ticks. 

## Round 1: Market Making (ANCHOR and WALK)
Brief: "Explore two assets, one stable and one taking a slow random walk, and see whether market making can capture the spread while you keep your inventory in check."
Data: Data/Round_1.csv (book) and Data/Round_1_bots.csv (bot orders).

## Opportunity checklist
Patterns common in IMC Prosperity-style rounds, to check each round's data for (not rules of this competition):
stable and drifting assets, wide fills when bot quotes are missing, predictable bot trades at fixed timestamps,
mean reversion to a fixed level, options on an underlying, named counterparties, product groups and baskets.
