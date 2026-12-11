# 03: Skew, tuned in-sample

**What to build:** Quote sizes are Skewed by Position: bid = clip(round(S - g·Position), 0, 40 - Position), ask = clip(round(S + g·Position), 0, 40 + Position), with S and g per product. A side of size 0 is not sent. S and g are chosen by a grid on in-sample ticks only (S in {10, 20, 30, 40}, g in {S/40, 2S/40, 3S/40}), ranked by in-sample total PnL with mean and max |Position| reported; near-ties go to the smaller Position. Spec stories 12-14, 16, 37.

**Blocked by:** 02

**Status:** resolved

- [x] Hand-made books: bid and ask sizes at a few given Positions match values worked by hand, including the clip at the limit and the size-0 side not being sent
- [x] The mirror shift test (c) still gives equal PnL and negated Position, confirming the Skew is symmetric
- [x] All other shift tests from 01 still pass
- [x] The grid runs on in-sample ticks only; its full table (S, g, in-sample PnL, mean and max |Position| per product) goes in the round notes
- [x] The chosen S and g per product, and the reason, are recorded in the round notes
- [x] `just check` passes
