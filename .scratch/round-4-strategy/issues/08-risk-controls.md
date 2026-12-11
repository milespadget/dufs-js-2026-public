# 08: Risk-control candidates

**What to build:** each candidate is a constant at the top of the Trader, off by default (the uncontrolled Trader), benched one at a time against the uncontrolled Trader with parameters chosen in-sample and scored once on held-out. Candidates: Shade by Position (k × Position / limit on both prices); Skew (shrink the side that adds to the Position); soft cap (stop adding beyond |Position| = c, c in 30, 50, 60); flatten before Expiry (quote only the reducing side in the last N Live ticks); pin-risk cap near Expiry; Spot inventory penalty; inventory penalty in the Level-choice score. Miles decides which to switch on.

**Blocked by:** 02, 04, 05, 06

**Status:** done

- [x] Each candidate tested on a hand-built run showing its effect (e.g. the soft cap stops adding at c)
- [x] Per candidate: PnL in-sample and held-out, sd of PnL across Options, worst Option, max and mean |Position|, capture against the FC, and both keep-rule verdicts, at 80 and 40
- [x] The Level-choice inventory penalty's result states the remaining gap to the FC; if over 1%, note the full planner as the next step (not built here)
- [x] One results table in the Round 4 notes for Miles's decision; every constant still off in the file
