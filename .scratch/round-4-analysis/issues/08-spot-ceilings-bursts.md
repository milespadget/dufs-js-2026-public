# 08: Spot: Ceilings, Bursts and detection

**What to build:** The notes report per Half: Spot market-making Ceiling and Feasible Ceiling with book priority (reusing the Level-choice computation); every Burst from the Bot file (side, start, length, Lots per tick) and the Spot move after it; a directional Ceiling per Burst (perfect foresight within the limit); the ticks a Quote at ask + 3 / bid - 3 would have filled, matched to Bursts, with false triggers and detection delay (Seam 4); and Spot book imbalance, depth and Bot quantity outside Bursts against the next Mid change. Spec stories 45-49.

**Blocked by:** 03, 06

**Status:** resolved

- [x] Test: a short Bot and book sequence with one Burst and one isolated large Bot order, giving known fill ticks, detection delay and one false trigger
- [x] Ideas 49-52, 55, 56, 58-60 given numbers for the verdict table
- [x] `just check` passes
