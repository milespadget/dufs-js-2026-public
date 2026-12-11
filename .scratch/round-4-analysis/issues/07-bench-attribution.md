# 07: Bench attribution for Round 4

**What to build:** `just bench --round 4 --attribution` reports per Option (and pooled) and for Spot, per side and Half: Edge against Fair value (Options) or Mid (Spot), mark term, capture % against the Feasible Ceiling, Limit-blocked and book-priority Lots. A Position held through Expiry marks at exactly Settlement, and no Option is Live across the Half boundary. Spec stories 7-8.

**Blocked by:** 06

**Status:** resolved

- [x] Test on a hand-built Round 4 book with Edge, capture and Settlement mark worked by hand
- [x] Runs on a do-nothing Trader at 80 and 40
- [x] `just check` passes

**Notes (2026-12-09):**
- Spot reports Edge against Mid and mark term, but its capture is NaN until ticket 08 builds a Spot Feasible Ceiling.
- Book side: `ask` = our Quote sells and Take buys, matching the FC's sell side. Pinned by a test of `feasible_by_side` (a Bot BUY with a Clear-2 on the ask books 240 on `ask`, 0 on `bid`).
- An Option Fill on a tick with no Fair value (each Half's first ~20 ticks, before σ) is measured against the Mid, and the FC leaves those ticks out, so it goes to a `no_fair` row outside capture (full-room Penny: 14.9k / 15.1k Edge there). Seeding σ from the implied ~12.5 would remove it but changes ticket 04's Fair value; not done.
- Engine vs FC model (council Traders' zip is not in the repo, so none was run): a full-room Penny Trader (sell sized to room, oversized buy clipped Fill by Fill) at 80 earns bench Edge 1,569,134 / 1,690,877 on Fair-value ticks against ticket 06's Penny 1,568,942 / 1,690,838 (within 0.01%), capture 67.4% / 65.7%, PnL 1.58M / 1.70M, 0 breaches. So the FC's Bot BUY before Bot SELL, Fill-by-Fill limit and oversized sizing match the engine for Penny; Clear-k (Taking levels, then resting behind them) is not cross-checked this way.
- Do-nothing Trader: 0 PnL, 0 breaches; pooled FC 2.33M / 2.57M at 80, 2.13M / 2.32M at 40 (ticket 06's figures). Penny 20 Lots a side at 80: 468k / 506k, capture 20.1% / 19.7%.
