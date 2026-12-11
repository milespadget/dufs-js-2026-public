# DUFS Quant Fund x Jane Street algorithmic trading competition 2026

My entry to the DUFS Quant Fund x Jane Street 2026 competition, an IMC Prosperity-style contest. It ran over four rounds, and each round's Python `Trader` was scored on unseen data from the same simulator ([FoxHenderson/DUFS-trading-simulator-2026](https://github.com/FoxHenderson/DUFS-trading-simulator-2026), in `vendor/`).

## Rounds
1. **Market making (ANCHOR, WALK).** Quotes around a Wall-mid Fair value, Takes on the stable asset, and quote sizes Skewed by Position.
2. **FX (six currency pairs, limits per currency).** Quotes one tick inside on the USD pairs, Fair values from Cross rates for Takes and Quotes on the crosses, and a Shade on inventory.
3. **ETFs and their stocks (ANT, GOOG, NVDA, two ETFs).** NAV-based Fair values from the published weights, with a filtered estimate of a stock's hidden price on the ticks when that stock is closed.
4. **BTC Spot and short-lived Options.** For each Option, a choice each tick of which book level to quote inside or clear (Penny, Skip, Clear), a gate on quotes, Spot Burst detection, and a Spot inventory Shade.

Each round's strategy is `trading/rounds/round_N/trader.py`. Findings and decisions are in `notes.md` beside it, and each submitted zip is in `submissions/`.

## Working process (with Claude Code)
- **Ideas:** chat-based LLM "council" sessions proposed ideas. These were recorded as unverified (`Round*_council_*.md`).
- **Analysis:** each round's ticks are split into an in-sample Half and a held-out Half. For each product we named the tactics the data supports, computed a ceiling for each tactic, and checked every council claim against the data. Specs and tickets are in `.scratch/`.
- **Strategy and implementation:** we started from the simplest Trader near the ceiling, reported capture % on every backtest, and added complexity only to close a measured gap. Each change was test-first, with `just check` on every change.
- **No look-ahead bias:** parameters are tuned on in-sample ticks only. The held-out Half judges a change, which counts only if held-out PnL doesn't fall and there are no position-limit breaches. The Trader uses only past and current ticks.

Rules for the agent are in `CLAUDE.md`, and the vocabulary is in `GLOSSARY.md`.

## Running
```
git submodule update --init && uv sync
just check                                     # lint, types, tests
just bench --round 1 --algo trading/rounds/round_1/trader.py
```
