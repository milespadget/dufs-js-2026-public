# 06: Markouts and Edge minus Markout

**What to build:** The analysis shows adverse selection and what a Quote actually keeps. Markouts at t+1, t+5 and t+10 are computed after the simulated buy and sell Fills from ticket 05, signed so that a positive Markout is a move against us. Edge minus Markout is reported per Offset. Spec stories 18–20.

**Blocked by:** 05

**Status:** resolved

- [x] Markouts are computed from the Fill record and the Half's Mid series, against a selectable reference (the Mid, or a constant)
- [x] ANCHOR is reported against both the Mid and that Half's own mean Mid; WALK against the Mid only
- [x] A Markout whose horizon crosses the edge of a Half is dropped
- [x] Markout curves are plotted, and Edge minus Markout per Offset, side, product and Half goes into the notes with verdicts
- [x] Tests on a hand-built Mid series check the sign convention and the dropping at the edge
- [x] Re-checks the preliminary claim of no adverse selection
- [x] `just check` passes

## Comments

- From 05: the Fill record's `edge` is per unit against the Mid only. Story 19 also wants ANCHOR **Edge** against the Half's mean Mid; no ticket covers that yet, so compute it here alongside the Markout reference (Edge vs constant c = side * (c - price)). The 05 table weights Edge by size (per unit filled), not a plain average over Fills.
