# 03: Level choice on the Live Option

**What to build:** each tick, the Trader picks a pair of Levels on the Live Option (one per side, among Penny, Skip-1, Skip-2, Clear-1, Clear-2) with the highest expected Edge against Mid. Both sides are scored together in the engine's order: our Takes (the side that reduces the Position first), then a Bot BUY of 68 at the opposite L3 against our sell, then a Bot SELL of 68 against our buy, each capped by the room left after the steps before it and by book volume ahead at better prices. A Clear-k is offered only if its Takes fit the room whole. Takes are listed before Quotes. The Reach gate is fixed fully open here (ticket 04 adds it). No Fair value.

**Blocked by:** 01

**Status:** done

- [x] Worked books through `run_section` where a hand calculation gives the chosen pair: one where Clear-1 wins, one where Penny wins, one where engine-order room changes the answer from scoring sides separately, one where the reducing-side Take must go first
- [x] Takes before Quotes; no Clear whose Takes would be clipped
- [x] 0 breaches at 80 and 40
- [x] Bench at 80 and 40 against the greedy floor (2.07M / 2.30M at 80; 1.86M / 2.04M at 40) and the FC; any capture gap over 1% attributed to a named cause
- [x] Results in the Round 4 notes
