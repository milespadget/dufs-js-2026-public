# 08: Strategy brief: one place with every council recommendation, our evidence, and the ceiling to aim at

**What to build:** a "Strategy brief (read first)" section at the very top of the Round 3 notes. The strategy session reads it and nothing else to choose and build the Trader. It brings together, in one place, every council recommendation for Round 3 with our evidence for and against it, all findings from the round-3-analysis tickets (01-11) and this feature's tickets (01-07), and the new maximum Feasible Ceiling as the target. Every row links to the section or ticket holding the full numbers, so nothing has to be re-derived.

**Blocked by:** 07

**Status:** resolved

- [x] **Council ledger.** One row for every recommendation, idea, sizing claim and warning in both council docs. Columns:
  - the claim in one line;
  - source (doc and section);
  - our evidence for and against, with in-sample / held-out numbers;
  - verdict (holds / fails / priced / dropped / moved to Trader / untested);
  - what it means for the Trader.

  Both council docs are covered:
  - The first council notes: §3 structure claims, §4 measured trade results, §5 ideas 1-10, §6 disputes, §7 risks.
  - The Filtered price findings doc: §2 filter and its extensions, §3 limit sensitivity (dropped: limit read from the state, no live run), §5(i)-(iii), the advisor warnings, §6 disputes.

  Nothing in either doc is left without a row. The ticket-10 re-check of 47 claims is summarised by group, with the ones not to trust named.
- [x] **Target.** The new maximum Feasible Ceiling per product, tactic and Half (from 07), shown three ways: ceiling under the estimator, the range scored against the truth, and the greedy floor. Next to it, the old 942,163 / 913,262, and the capture % bench must report against it.
- [x] **Tactic menu per product.** For each tactic the evidence supports (taking against NAV, market making, PLUS vs TRIO + NVDA, basket arbitrage, Closed-tick taking on the Filtered price): its Ceiling Open and Closed for both Halves, its overlap with the other tactics on the same Position, and which ticket proved it. Dead tactics are listed with the test that killed them.
- [x] **Decisions handed to the Trader**, with the evidence for each default:
  - the kept estimator and its frozen parameters;
  - k for Takes;
  - λ (from 06);
  - the exit question (value on odd horizons, h = 2 about 0);
  - Quote Offsets beyond 1 (§5(ii), a capture question);
  - Hedge and stacking prices;
  - the limit lost within a tick.
- [x] **Rules the Trader must follow:**
  - read the limit from the state;
  - detect Closed by the zero-volume rule, never by tick ranges;
  - handle two and three Stocks Closed (ticket 05's results);
  - stay a standalone single file with standard library plus `Order` only;
  - keep `run()` constant time per tick.
- [x] **Open unknowns:** where the scored file's closures fall, and anything else still unresolved, each with what would settle it.
- [x] Uses glossary terms only (Filtered price, Closed, NAV, Premium, Feasible Ceiling, Half, Edge, Markout…).
- [x] The round doc's Strategy line points to the brief.
- [x] Council docs and findings doc left unchanged.
- [x] `just check` passes.
