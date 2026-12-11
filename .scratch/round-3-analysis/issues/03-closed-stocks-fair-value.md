# 03: Closed Stocks and Fair value

**What to build:** the analysis finds every Closed window by the Closed rule and gives each ETF's NAV under three Fair value candidates, with the Premium, so the Fair value for Open and Closed ticks can be chosen. This is the Fair value seam (spec seam 2). Spec stories 13-20.

**Blocked by:** 02

**Status:** resolved

- [x] Fair value seam: input one tick's five books; output Closed flag per Stock and, per ETF, NAV stale / rebuilt / own smoothed Mid, and the Premium. Weights from the brief, never fitted.
- [x] Rebuilt NAV: Closed NVDA = PLUS - TRIO; one Closed of ANT/GOOG solved from TRIO and the open Stocks; ANT and GOOG Closed together reported unknown.
- [x] Smoothed-Mid candidate uses only past ticks within its Half.
- [x] Seam tests from hand-worked books: all open, NVDA Closed, GOOG Closed, ANT and GOOG Closed (unknown), a reopening tick.
- [x] Closed windows per Stock and Half found by the rule (start, end, length, price at close and reopening); never fixed tick ranges.
- [x] Bots trading a Closed Stock: count, prices, sizes.
- [x] Reopening jump compared with the ETF-implied Stock value just before it.
- [x] Candidates compared on the same tests per ETF and Half, Open and Closed ticks separately; constant offset (Open ticks, all ticks); Premium distribution, integer check, sd.
- [x] How often ANT and GOOG are Closed together.
- [x] Closed ticks shaded on the product plots.
- [x] Closed ticks masked in ticket 02's distributions, book-level volumes and dynamics tests (story 12), and the caveat line above them removed.
- [x] `just check` passes.
