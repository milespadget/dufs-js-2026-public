# 08: Skew, Shade, Hedge (conditional)

**What to build:** Only if Limit-blocked Edge after 06 and 07 is still larger than a tool's measured cost. Try the cheapest of Skew (sizes), Shade (prices) and Hedge (a Take on another Pair) first; each is built only to close that measured gap. Every risk control's cost is reported against the Limit-blocked Edge it recovers, and it is dropped if the cost is bigger. Any fitted number is logged in the Round 2 parameter budget table (cap 2) and kept only if its in-sample gain is clearly bigger than the noise between Halves and held-out PnL does not fall. Spec stories 35-39.

**Blocked by:** 07 (GBP_JPY on the JPY-reducing side only).

**Status:** wontfix

- [x] If Limit-blocked Edge is not larger than any tool's cost: close with the numbers
- [ ] Otherwise, each tool tried: its cost, the Limit-blocked Edge it recovers and its in-sample and held-out USD PnL, 0 breaches, recorded in the notes
- [ ] Parameter budget table updated for every fitted number; never more than 2
- [ ] `just check` passes

## Comments

Closed as not needed by 05. The numbers are in the Round 2 notes, section "v1 attribution and the GBP_JPY decision". Reopen if ticket 06's chosen Offset raises Limit-blocked Edge per Lot above the Hedge cost (about 15 USD).
