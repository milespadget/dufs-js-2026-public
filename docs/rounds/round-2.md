# Round 2: Foreign Exchange (six Pairs, four currencies)

Opens Thu 4 Dec 17:00 UK. Due Sun 6 Dec 17:00 UK.

Brief: "Try your hand at trading four currencies in the foreign exchange market: USD, GBP, EUR and JPY. Explore how exchange rates evolve and interact, identify potential mispricings across currency pairs, and see whether you can exploit arbitrage opportunities while keeping your currency exposure in check."

- Pairs (Base_Quote): EUR_USD, GBP_USD, USD_JPY, EUR_GBP, EUR_JPY, GBP_JPY. Buying a Pair receives Base and pays Quote; selling does the reverse.
- Currencies: USD, EUR, GBP, JPY. Four shared Balances, all starting at 0; every Pair trade moves two of them. Negative Balances are borrowing, with no funding constraint or interest.
- Price scale: integer ticks × 10,000 on every Pair (11000 on EUR_USD = 1.1000 USD per EUR; 1500000 on USD_JPY = 150 JPY per USD). `state.price_scale`.
- Lots: order and book quantities are whole Lots of 100,000 Base. `state.lot_size`; `state.currency_pairs` maps Pair to (Base, Quote).
- Interface: `Trader.run(state)` returns a flat list of `Order(pair, price, quantity)` with positive integer price ticks and nonzero integer Lots. `state.orderbook[pair]` is keyed by Pair; `state.positions[currency]` (Decimal, currency units) and `state.pos_limit[currency]` are keyed by currency.
- Limits: per currency, each Balance within ±1,000,000,000 units (10,000 Lots of Base). Shared across Pairs. The simulator checks both currencies at each execution price, for our takes and for Bot fills, and clips fills to whole Lots that fit (`fx.py` `fill_capacity`).
- Matching: unchanged from Round 1 (see `docs/COMPETITION_BRIEF.md`, Engine mechanics): our orders take first in order returned, the remainder rests this tick only, then `Round_2_bots.csv` Bots trade against the book and our quotes; the book reloads next tick. Each order fills independently, so one triangle leg can fill while another doesn't.
- Scoring: run in FX mode on unseen data from the same generator. PnL (USD) = USD + EUR × EUR_USD + GBP × GBP_USD + JPY ÷ USD_JPY, at final USD-Pair Mids ÷ 10,000. Non-USD Balances are marked, not liquidated.
- FX mode: required (`main.py --fx`). Without it the simulator uses ordinary positions and cash, which are wrong for this round. Bench: `just bench --round 2 --fx --algo <file>` (USD PnL, max Balance and breaches per currency).
- Data: `vendor/dufs-sim/Data/Round_2.csv` (book, three levels a side) and `Round_2_bots.csv` (one Bot price and size per side per Pair per tick). 5000 ticks per Pair, timestamps 100 to 500000. Halves: in-sample ticks 1-2500, held-out 2501-5000. Vendor `main.py --fx` runs the first 1500 timestamps only.
- Strategy: `trading/rounds/round_2/trader.py` (not written yet).

Source: competition site `content/rounds/round-2.json` (FoxHenderson/trading-competition-website), read 2026-12-05; simulator `fx.py` and `main.py` at submodule 4ab3037.
