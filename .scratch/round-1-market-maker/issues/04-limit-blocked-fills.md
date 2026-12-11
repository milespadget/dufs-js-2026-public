# 04: Count Fills blocked by the limit, and decide on a Take at Fair value

**What to build:** From an in-sample bench trace of the tuned Trader plus the Bot file, the share of ticks per product on which the position limit stopped a Fill that would otherwise have happened: a Bot's price reached our Quote price on the side that adds to Position, while the size we showed was cut by the room under the limit. If the share is near zero, a Take at Fair value (zero Edge, to unload Position) is skipped and the number recorded. If it is meaningful, the Take at Fair value is added behind a switch and benched with and without, and kept only under the keep rule (this spends one of the three held-out looks; it is logged). Spec stories 17-18.

**Blocked by:** 03

**Status:** resolved

- [x] The limit-blocked share per product is computed on in-sample ticks and recorded in the round notes, with its definition
- [x] A test on a hand-made trace and Bot record checks the count against a value worked by hand
- [x] The decision (skip, or bench with and without) and its reason are recorded in the round notes
- [x] (not benched) If benched: in-sample and held-out total PnL and breaches for both versions are recorded, the held-out look is logged, and the keep rule decides
- [x] `just check` passes
