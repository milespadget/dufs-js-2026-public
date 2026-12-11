# 06: Option Level-choice Ceilings

**What to build:** Per Option and Half, at limit 80 and 40, against Fair value and against Mid: the Ceiling (all Bot Lots at the best filling price, no limit), the Feasible Ceiling (per-tick, per-side Level choice among Penny, Skip-k, Clear-k with Bot quantity known, book priority, Bot BUY before SELL, Fill-by-Fill limit) and the greedy causal floor (Bot quantity from past ticks only) (Seam 3). Also: Edge of the fixed rules Penny, Skip-1, Clear-1, Clear-2; the Feasible Ceiling split by Level choice used; with and without oversized orders (mild rule risk); the best start-of-tick Position and the Edge of start-of-tick Takes. Spec stories 32-40.

**Blocked by:** 02, 04

**Status:** resolved

- [x] Tests: one tick where Penny, Skip-1 and Clear-1 each give a hand-computed Edge; the limit clipping the Bot SELL after the Bot BUY freed room; a 3-tick sequence where Feasible Ceiling and greedy floor differ by a known amount; no positive Edge gives 0
- [x] Table of all figures per Option, pooled, per Half, at 80 and 40
- [x] Ideas 1-7, 16-19, 21, 25, 27 given numbers for the verdict table
- [x] `just check` passes
