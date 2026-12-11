# 01: FX Fill log and Edge attribution in bench

**What to build:** Bench in FX mode can return a log of every Fill (tick, Pair, tactic Take or Quote, side, price, Lots) and an attribution per Pair, tactic and Half in USD: Edge against Fair value, the term for Fair value differing from the Mid, and Inventory PnL per currency. Fair value is the analysis's choice: Mid on EUR_USD, GBP_USD, USD_JPY and GBP_JPY; Cross rate on EUR_GBP and EUR_JPY. Each Fill's USD value uses that tick's USD-Pair Mids. The tactic comes from the simulator's two phases (our orders matched first = Take, Bots meeting our resting orders = Quote), tagged from outside the simulator. Nothing under `vendor/` is edited. Spec: `.scratch/round-2-strategy/spec.md` (stories 1-5, 9-12).

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] An option on bench's section runner, next to `balances`, returns the Fill log and the attribution tables; without it, bench output is unchanged
- [x] On the hand FX book with a small Trader that Takes one level and rests one Quote met by a Bot, the Fill tags, USD Edge and Inventory PnL match values worked by hand
- [x] Identity holds: Edge + (Fair value - Mid) term + Inventory PnL per currency = bench USD PnL, checked with `np.testing.assert_allclose` and stated tolerances, on the hand book and on the example FX algo over both Halves
- [x] The non-FX per-product trace and existing bench tests are unchanged; Round 1 bench stays 124764 / 129397, 0 breaches
- [x] Attribution of the simulator's example FX algo recorded in the Round 2 notes, both Halves
- [x] `just check` passes

Done: `run_section(..., fx=True, attribution=True)` returns `fills` (timestamp, pair, tactic, side, price, Lots, Fair value, edge_usd, mark_usd), `attribution` (Lots, Edge and Mark term per Pair and tactic) and `inventory` (Inventory PnL per currency). Tactic comes from patching `main.match_order` (Take) and `main.add_bot_orders` (Quote) for the run; a Fill outside both raises. The literal "(Fair value − Mid)" term cannot close the sum, because the score values a cross at its Cross rate. It is replaced by the Mark term (Mark rate − Fair value), which is nonzero only on GBP_JPY. Spec and glossary are updated to match. Example FX algo, all Quotes: Edge 165,078 / 176,233, Mark term 121 / 228, Inventory PnL EUR −48,840 / −100,770, GBP −120,039 / +157,143, JPY −1,428 / +425; sum −5,108 / 233,259 USD = bench, 0 breaches. Round 1 is unchanged at 124,764 / 129,397, 0 breaches. Limit clipping is left to ticket 02.
