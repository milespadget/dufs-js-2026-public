# Round 1: Market Making (ANCHOR and WALK)

Opens Tue 2 Dec 18:00 UK. Due Thu 4 Dec 17:00 UK.

Brief: "Explore two assets, one stable and one taking a slow random walk, and see whether market making can capture the spread while you keep your inventory in check."

- Products: ANCHOR (stable), WALK (slow random walk).
- Data: `vendor/dufs-sim/Data/Round_1.csv` (book) and `Round_1_bots.csv` (bot orders).
- Position limit: 40 per product.
- Strategy: `trading/rounds/round_1/trader.py`. Backtest: `just bench --round 1 --algo trading/rounds/round_1/trader.py`.

Source: `docs/COMPETITION_BRIEF.md`.
