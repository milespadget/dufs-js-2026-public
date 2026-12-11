# 07: Verdict, fold the findings into prior Round 3 work, new maximum Feasible Ceiling

**What to build:** one answer to "does the Filtered price raise the ceiling?", written into every place the Round 3 analysis states a Closed-tick fact. Includes a new maximum Feasible Ceiling for the round with Closed ticks counted through the Filtered price.

**Blocked by:** 03, 04, 05, 06

**Status:** resolved

- [x] Hand-written verdict at the top of the Filtered price section: whether the claim holds on (a) pseudo-Closed retained fraction, (b) real-window comparators and (c) reopen z-scores, with numbers for both Halves.
- [x] Our numbers against the council's (estimator sd 2.1, retained 0.90-0.98 / 0.75-0.91, real-window per tick, ceiling 2.9-3.2M), saying which hold.
- [x] **New maximum Feasible Ceiling:** the Feasible Ceiling waterfall rerun per product and Half with NAV on Closed ticks using the Filtered price. Shown in three forms:
  - "ceiling under the estimator" (the DP against the Filtered price);
  - the truth-scored range (ticket 03's retained interval applied to the Closed ticks);
  - the greedy floor.
  The "− Closed" deduction is replaced by "− estimator error" (chosen-on-filter vs scored-on-truth gap). The table sits next to the old 942,163 / 913,262, with the round total.
- [x] Prior work updated in the Round 3 notes (generated blocks and the hand-written summary):
  - per-product Fair value on Closed ticks;
  - the Ceilings table's Closed rows (Filtered price column added; rebuilt and stale kept as comparators);
  - the Feasible Ceiling summary and "Facts the strategy choice will need";
  - the closure-signal verdict (idea 9) and the Generic Closed flag (idea 5) in the checklist;
  - the test-count line;
  - the §5(i) verdict.
- [x] Bench attribution reports capture against the new Feasible Ceiling (Closed ticks included) per product.
- [x] The remaining unknown stated (whether the scored file closes Stocks in the same windows), with ticket 05 as evidence. The dropped extensions are listed in one line with the gap that would revive them.
- [x] Findings doc and council notes left unchanged (they are the record of what was claimed).
- [x] `just check` passes. `just analyse 3` regenerates every updated block.
