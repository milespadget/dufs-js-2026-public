# 09: Priced Hedge and stacking tables, closure signal

**What to build:** Hedge and stacking are priced as risk controls (cost in Edge against variance removed), and the closure-information signal gets a size. Council ideas 6, 7 and 9. Spec stories 33 and 42-43.

**Blocked by:** 05

**Status:** resolved

- [x] Hedge table per ETF and Half: Stock spread cost per Hedge leg against the Position-value variance removed.
- [x] Stacking table: netting between TRIO and PLUS Positions from their Premium correlation, against the variance of holding both.
- [x] Closure signal: ticks where an open Stock is off its ETF-implied value by more than half its spread, fillable volume, and a taking Ceiling.
- [x] `just check` passes.
