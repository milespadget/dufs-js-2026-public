# Round 4: Options on Spot

Opens Mon 8 Dec 17:00 UK. Due Wed 10 Dec 17:00 UK.

Brief: not released yet (checked 2026-12-09). Everything below comes from the simulator's `r4` commit and its data. When the brief lands it overrides this page, especially the limit.

- Products: eleven. Spot `BTC_SPOT` (Mid near 60,000, trades every tick) and ten Options `option_001` to `option_010`.
- Option payoff: digital call. At Expiry the Option settles at 100 if Spot's Mid is above the Strike, else 0. In the data all ten Settlements agree with Spot's Mid on the Expiry tick against the CSV `strike` (4 at 100, 6 at 0).
- Live windows: one Option is Live at a time, each for 500 ticks, back to back. option_00k lists on tick 500(k-1)+1 and expires on tick 500k (option_010: ticks 4501-4999, expiring on the round's last tick). In the CSV, `expiry_timestamp` = 50,000·k (option_010: 499,900).
- Book shapes outside the Live window, which a Trader must guard against:
  - Before listing, all prices and volumes are 0.
  - On the expiry tick there is one price (the Settlement, 100 or 0) on all three levels a side, each with volume 160.
  - After Expiry the book stays at the Settlement on every level with volume 0, so 100/100 or 0/0.
- Strike and Expiry are not in the Trader's state. `strike` and `expiry_timestamp` are CSV columns only (NaN before listing). `State` carries `orderbook` (prices and volumes, three levels a side), `positions`, `products` and `pos_limit`. A Trader must infer both from the books. The council's rule (Strike = Spot Mid on the first Live tick, Expiry 499 ticks later) is unverified until ticket 04.
- Limits, unresolved:
  - The simulator's `main.py` changed `POSITION_LIMIT` from 40 to 80 (and `MAX_TICKS` from 1500 to 5000) in `r4`.
  - The launch deck says 40 per product in normal rounds (`docs/COMPETITION_BRIEF.md`).
  - Analysis reports 80 as the headline and 40 beside it.
  - A Trader must read `state.pos_limit[product]`, never hard-code either. Fills are clipped to the limit, not rejected.
- Interface and matching: unchanged from Round 1 (see `docs/COMPETITION_BRIEF.md`, Engine mechanics). Engine facts specific to Options are checked in ticket 02.
- Scoring: normal mode (not `--fx`), on unseen data from the same generator. PnL = cash + Positions at each product's final Mid. A Position held through Expiry marks at the Settlement, since the book stays there.
- Data:
  - `vendor/dufs-sim/Data/Round_4.csv` has the book, three levels a side, plus `strike` and `expiry_timestamp`. `Round_4_bots.csv` has one Bot price and size per side per product per tick.
  - 4999 ticks per product, timestamps 100 to 499,900 (no tick 5000). Vendor `main.py` now runs all 4999.
- Halves: in-sample ticks 1-2500 (options 1-5), held-out ticks 2501-4999 (options 6-10). No Option is Live across the boundary. Bench splits at `(n + 1) // 2` ticks, so Rounds 1-3 (5000 ticks) are unchanged.
- Bench: `just bench --round 4 --limit 80 --algo <file>` (normal mode). `--limit` defaults to 40, so leaving it out runs at 40.
- Analysis: spec and tickets in `.scratch/round-4-analysis/`. Unverified council ideas are in `trading/rounds/round_4/Round4_council_ideas.md`.

Source: simulator submodule at `5edd7e8` (`r4`). Its only change since `a0fdda6` (`r3`) adds `Data/Round_4.csv` and `Data/Round_4_bots.csv` and changes the two `main.py` constants above. Read 2026-12-09.
