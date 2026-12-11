# 04: Reach gate with Probes and Misses

**What to build:** Skip-k and Clear-k run only up to a Reach gate kept per Option and per side (ask = against Bot BUYs, bid = against Bot SELLs), level 0-2, with Penny the fallback at 0. Each Option's first 4 Live ticks are Probes (ask Skip-1, bid Skip-1, ask Skip-2, bid Skip-2), each the only Quote on that Option that tick. A hit opens that level on that side; level 2 needs level 1. Re-probe every 100 Live ticks, one side at a time, alternating, at the open level + 1 (or 2). A Probe or Skip/Clear Quote counts only with room for at least one Lot. On normal ticks, the Position change net of our known Takes is a hit for the side it points to; a zero residual is a Miss for each side that rested a Skip/Clear Quote with room. 2 Misses in the last 10 Skip/Clear ticks on a side step it down one level. Thresholds tuned in-sample.

**Blocked by:** 03

**Status:** done

- [x] Bot at the opposite L3: both levels open on both sides after the 4 Probes
- [x] Bot at the opposite L2: Skip-1 and Clear-1 open, Skip-2 and Clear-2 stay shut, on each side separately
- [x] Bot at the opposite L1: gate stays at 0 and the Trader Pennies
- [x] Bot buys reach L3 while Bot sells reach L1: the two sides' gates differ
- [x] A run of Misses steps a side down one level; a later Probe hit reopens it
- [x] A Probe with no room is not counted
- [x] Bench at 80 and 40: PnL, capture, and the Probe cost (Edge given up on Probe ticks) against the ~60-70k estimate
- [x] Results in the Round 4 notes
