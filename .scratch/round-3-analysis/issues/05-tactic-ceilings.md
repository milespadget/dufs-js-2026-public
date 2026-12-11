# 05: Ceiling per tactic

**What to build:** a Ceiling for every viable tactic per product and Half at limit 40, with Open and Closed rows, so each council idea has a size. This is the per-tick Ceiling seam (spec seam 3), copied from Round 2's and adapted. Spec stories 28-31 and 34-37.

**Blocked by:** 03

**Status:** resolved

- [x] Per-tick Ceiling seam: input the tick's books, Bot orders and a Fair value per product; output a Ceiling per product per tactic.
- [x] Market making: each Bot order at its own price, Edge against Fair value where positive.
- [x] Taking: every displayed level through 3 levels better than Fair value × its Edge.
- [x] Basket arbitrage: ETF Take hedged with Stock Takes at displayed prices, net of Hedge cost, within Stock limits (NVDA caps PLUS at 20).
- [x] PLUS against TRIO + NVDA at tradeable prices.
- [x] Directional: perfect foresight within the limit, scale only.
- [x] Every ETF Ceiling in Open and Closed rows; Closed rows for each Fair value candidate.
- [x] Share of each Ceiling lost to the limit of 40.
- [x] Each tactic on its own line where tactics share a product.
- [x] Seam tests from hand-worked books: Bot buy above Fair value, asks below Fair value over 3 levels, PLUS arbitrage capped at 20 by NVDA, a PLUS against TRIO + NVDA case that pays at Mids but not at bid/ask.
- [x] `just check` passes.
