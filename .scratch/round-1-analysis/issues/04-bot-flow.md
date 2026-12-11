# 04: Bot flow: signed volume → next Mid change (OLS), runs test

**What to build:** The analysis tells whether Bot flow predicts price and whether Bot buying and selling cluster. It regresses the t+1 Mid change on Bot signed volume (buy − sell) at t, and runs a runs test on the sign of signed volume, per product and Half, with verdicts in the notes. Spec stories 21–22.

**Blocked by:** 02 (zero-volume rule), 03 (scipy/statsmodels dependency)

**Status:** resolved

- [x] A shared OLS helper returning the coefficient, t-stat and R², tested against a hand-computed short series
- [x] A shared Wald–Wolfowitz runs test returning runs, expected runs and z, tested against a published worked example
- [x] The t+1 target is dropped at the edge of a Half
- [x] Zero-volume Bot sides are excluded from the runs test, using ticket 02's helper
- [x] Results and verdicts are written to the notes for each product and Half
- [x] `just check` passes
