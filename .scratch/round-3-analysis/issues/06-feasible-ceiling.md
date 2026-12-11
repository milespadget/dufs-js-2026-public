# 06: Feasible Ceiling

**What to build:** the most Edge a Trader could actually earn per product and Half, as a waterfall from the raw Ceilings with every deduction named, the greedy causal floor beside it, and the round total. This is the Feasible Ceiling seam (spec seam 4). Spec stories 38-41.

**Blocked by:** 05

**Status:** resolved

- [x] Seam: input per product the sequence of per-tick chances (signed volume at each price, Edge against Fair value, Take or Quote) and the limit; output the dynamic-programming optimum over integer Position from -limit to +limit and the greedy causal floor.
- [x] Objective is Edge against Fair value (Fair value known from that tick's book only); look-ahead on the order of chances allowed, not on price direction.
- [x] Tactics on one product share one Position and one Bot volume; each unit counted once.
- [x] Waterfall per product and Half: raw Ceilings, minus volume beyond 3 displayed levels or Bot volume, minus Closed ticks, minus the shared limit, minus double counting, minus book priority, equals the Feasible Ceiling.
- [x] Basket-arbitrage Ceiling reported separately, not added into the Feasible Ceiling.
- [x] Sum over all five products per Half.
- [x] Seam tests: a 3-tick sequence where greedy fills the limit early and misses a larger Edge (known difference); the limit binding on one side; no positive Edge (both 0).
- [x] `just check` passes.

## Comments

Done 2026-12-06. Feasible Ceiling in-sample / held-out (all five): 942,163 / 913,262; greedy floor 912,437 / 879,594 (look-ahead worth ~30k a Half, ~3%). TRIO 531,143 / 551,245, PLUS 389,835 / 339,716, Stocks ~4-9k each. Largest deductions: Closed ticks (962k / 1,026k, almost all PLUS against a rebuilt NAV that carries TRIO's Mid noise), limit per tactic (216k / 219k), shared limit (112k / 108k), book priority (20k a Half). raw matches ticket 05's no-limit taking + market making exactly. Review changes: Quotes after book priority are alternatives per Bot order (rest at the Bot's price behind the market, or inside its levels for more units at less Edge), not only at the Bot's price; a Quote that would cross the book is left to Takes. "Beyond 3 levels" is 0 by construction (never seen in the data).
