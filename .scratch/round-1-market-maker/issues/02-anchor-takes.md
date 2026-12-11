# 02: ANCHOR Takes against Fair value

**What to build:** On ANCHOR only, the Trader Takes any book ask strictly below Fair value and any book bid strictly above it, each sized to the smaller of the volume shown and the room left under the limit. Quote sizes are then computed from the Position the Takes would leave if they fill in full, so Takes and Quotes together cannot pass ±40. WALK never Takes. Spec stories 9-11, 15.

**Blocked by:** 01

**Status:** resolved

- [x] Hand-made books through the section runner: a book level strictly better than Fair value is Taken; a level at Fair value or worse is not
- [x] A Take is sized to the smaller of volume shown and room left, worked by hand at a Position near the limit
- [x] Hand-made books: no combination of Takes and Quotes can move Position past ±40
- [x] WALK sends no Takes even when its book would allow one
- [x] All shift tests from 01 still pass
- [x] In-sample bench total PnL, breaches and max |Position| per product recorded in the round notes (no held-out run)
- [x] `just check` passes
