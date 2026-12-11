# 05: Held-out check and write-up

**What to build:** The final Trader is benched on both Halves, spending one held-out look (or none if 04 already ran the final configuration on held-out). Its PnL is split into Spread capture and Inventory PnL per product. The round notes record every held-out look, every parameter with its reason, and the final numbers against the baseline. Spec stories 32-36, 38.

**Blocked by:** 04

**Status:** resolved

- [x] In-sample and held-out total PnL, breaches and max |Position| per product reported
- [x] Held-out total PnL is above the baseline's 189 and breaches are 0 in both Halves
- [x] Spread capture and Inventory PnL per product per Half are recorded in the round notes
- [x] The round notes list each held-out look (date, configuration tested), with no more than three in total
- [x] The round notes record k, S and g per product and whether the Take at Fair value is on, each with its reason
- [x] `just check` passes
