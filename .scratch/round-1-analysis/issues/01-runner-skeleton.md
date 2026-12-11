# 01: Runner skeleton: Half split, descriptive plots, verdict rule, notes output

**What to build:** One command runs the Round 1 analysis end to end. It splits each product's ticks into the in-sample and held-out Halves before computing anything, then shows the data's shape per product and Half: Mid, spread and best bid/ask over time, the spread distribution, the Mid-change distribution and the share of ticks with no Mid change. This ticket also builds the plumbing every later ticket uses: a shared verdict rule, a test counter, and appending findings (numbers from both Halves, the verdict, the running test count) to the round's notes file. Spec stories 1–6, 27–32 and 34.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [ ] Halves follow the bench's definition (Round 1: ticks 1–2500 / 2501–5000), and each Half is cut out as its own table before any statistic is computed
- [ ] Any lagged or forward-looking value whose window crosses the edge of a Half is dropped (NaN), never filled from the other Half
- [ ] Plots of Mid, spread and best bid/ask per product and Half are saved to the round's figures folder and committed
- [ ] The spread distribution, the Mid-change distribution and the share of ticks with no Mid change are printed per product and Half
- [ ] A shared verdict helper marks a result as holding only if both Halves have the same sign, |t| ≥ 2 in each, and the larger effect is ≤ 2× the smaller; it has tests on literal cases on both sides of each threshold
- [ ] Each test run increments a counter, and the count is written to the notes
- [ ] Findings with both Halves' numbers and the verdict are appended to the Round 1 notes file
- [ ] The whole analysis re-runs with one command; the Round 1 Trader is not imported or modified
- [ ] `just check` passes
