# 01: Trader v1 on Open ticks

**What to build:** a standalone, submittable Round 3 Trader. It detects Closed Stocks by the zero-volume rule and prices Stocks at their Mid and ETFs at NAV at the published weights. Each tick it Takes every displayed ETF level with Edge > 0 against Fair value (k = 0, λ = 0), best first, within the room, then Quotes Offset 1 from the Mid on each side whose price has Edge > 0, sized to the room left after Takes. While any Stock is Closed the ETFs stand down (no Filtered price yet) and a Closed Stock is never Taken or Quoted. The limit comes from `state.pos_limit` for every product. Spec: `.scratch/round-3-strategy/spec.md`.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] One file, one `Trader` class, standard library plus `from datamodel import Order` only; compiles on Python 3.11; constant work per tick
- [x] No tick numbers, timestamps or price levels hard-coded; no hard-coded 40
- [x] Seam-1 tests through `Trader().run(state)` with hand-built States and literal expected orders: Closed detection (no orders on a zero-volume Stock), Takes best first at level price and size clipped to the room, a non-40 limit changes sizes, Quote gating at Offset 1 sized to the room left after Takes, static import check
- [x] Bench `--attribution` run reporting **in-sample numbers only** (`total_pnl`, breaches 0, capture per product); held-out not read (held-out budget)
- [x] `just check` passes
