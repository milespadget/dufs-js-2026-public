# 07: Bench attribution per product

**What to build:** `just bench --round 3 --attribution` reports, per product, tactic and Half, the Edge against Fair value, the mark term, capture % against the tactic's Ceiling and against the Feasible Ceiling, Limit-blocked Edge and book-priority volume, so every later Trader run reports capture as CLAUDE.md requires (spec seam 1). Spec story 6.

**Blocked by:** 03, 06

**Status:** resolved

- [x] Normal-round attribution mirrors the FX attribution: Edge against Fair value (NAV for ETFs from 03's chosen candidate, Mid for Stocks), mark term, Edge + mark equals the total to rounding.
- [x] Capture per product and tactic against the tactic Ceiling (05) and the Feasible Ceiling (06).
- [x] Limit-blocked Edge and book-priority volume per product and side.
- [x] Bench's analysis hook routes Round 3 to its own Ceilings and Fair value (the Round 2 shortcut is no longer the only path).
- [x] Seam test: one-tick, five-product hand-built book; a Trader buys TRIO at an ask below NAV and sells a Stock at its bid; cash, Positions, PnL, Edge per product worked by hand; 0 breaches.
- [x] Baseline Trader rerun with attribution; numbers in the Round 3 notes.
- [x] `just check` passes.
