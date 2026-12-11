# 04: Bots against Fair value, Quote Fills and Markouts

**What to build:** the analysis shows where Bots trade against Fair value on all five products and what Quotes at each Offset would fill and keep, so whether quoting inside the ETF books pays is measured. Spec stories 26-27.

**Blocked by:** 03

**Status:** resolved

- [x] Bot prices, sizes and sides per product and Half, against NAV (ETFs, chosen candidate from 03) and Mid (Stocks).
- [x] Distance from Fair value at which Bots trade, and whether they take within a fixed tolerance.
- [x] Quote Fills and Markouts per product at each Offset, using the shared quote-fill helper, Bot volume and the engine's matching.
- [x] Results recorded through the findings recorder for both Halves.
- [x] `just check` passes.
