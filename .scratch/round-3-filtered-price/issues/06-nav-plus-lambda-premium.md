# 06: §5(i): Fair = NAV + λ·Premium

**What to build:** whether shifting Fair value by part of the current Premium earns more, judged on a yardstick it doesn't set.

**Blocked by:** 01

**Status:** resolved

- [x] λ grid from -0.8 to 0. The DP and take rule choose on NAV + λ·Premium, and the trades are scored against NAV (Open ticks).
- [x] Markouts at h = 1 to 4 for the same trades.
- [x] λ chosen on in-sample. Adopt λ ≠ 0 only if held-out does not fall (Edge keep rule). Otherwise report λ = 0.
- [x] Compared with ticket 08's overlay result (fails net of the exit spread).
- [x] `just check` passes.
