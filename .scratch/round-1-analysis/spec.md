# Round 1 statistical analysis

Status: ready-for-agent

## Problem Statement

Round 1 (ANCHOR and WALK) is due Thu 4 Dec 17:00 UK. Before designing a strategy or touching the Round 1 Trader, I want to understand the data: how each Mid moves, what the Bots do, what a Quote at each Offset would earn after Markout, and where the baseline Trader's PnL actually comes from (1,451 in-sample, 189 held-out, 0 breaches).

The score comes from a different, unseen dataset generated the same way, so a pattern that only shows up in one sample path is worthless. My earlier ad-hoc statistics were not blind between the two Halves: Markouts near the boundary looked ahead into the held-out Half, and the first held-out Mid change used the last in-sample tick. I need a disciplined, repeatable analysis in which each Half is computed on its own, and a result counts only if both Halves agree.

## Solution

A repeatable Round 1 analysis that splits each product's ticks into the two Halves first, runs the same battery of statistics on each Half alone, and reports every result side by side with an explicit verdict (holds / does not hold). It produces plots, tables, and a findings entry in the round's notes file for every test run, passing or failing, before anything goes into the Trader.

The statistics are built as reusable shared helpers so that Rounds 2–4 can run the same battery on their own data.

## User Stories

1. As a competitor, I want each product's ticks split into the in-sample and held-out Halves before any calculation, so that no statistic for one Half can see the other.
2. As a competitor, I want any rolling value, mean, lag, difference or Markout that would need a tick outside its Half to be dropped rather than borrowed from the other Half, so that the Halves stay blind at the boundary.
3. As a competitor, I want any level estimate (such as ANCHOR's centre) taken from that Half's own data, so that nothing is fitted on the held-out Half.
4. As a competitor, I want plots of Mid, spread, and best bid/ask over time for each product and Half, so that I can see the data's shape before testing it.
5. As a competitor, I want the spread distribution per product and Half, so that I know how often the book is tight.
6. As a competitor, I want the tick-to-tick Mid-change distribution and the share of ticks with no Mid change, per product and Half, so that I know how often the Mid moves at all.
7. As a competitor, I want a table of Bot orders by price relative to the Mid and by size, per side, product and Half, so that I can see where Bots trade and how much.
8. As a competitor, I want WALK Bot sides with zero volume counted as "no Bot trade on that side", reported as their own count and excluded from size statistics and the runs test, so that empty rows don't distort sizes or direction.
9. As a competitor, I want autocorrelation of Mid changes at lags 1–20 with ±1.96/√n bands per product and Half, so that I can see whether price changes have structure.
10. As a competitor, I want the Lo–MacKinlay variance ratio with its heteroskedasticity-robust z at horizons 2, 5, 10 and 20, so that I can tell random walk (≈1) from mean reversion (<1) and trending (>1).
11. As a competitor, I want an Augmented Dickey–Fuller test on the Mid level, so that I can tell whether a product is tied to a level or wanders freely.
12. As a competitor, I want a Hurst exponent on the Mid level, so that I have a second, independent read on reversion versus trending.
13. As a competitor, I want the step-size distribution of Mid changes and a symmetry check of up versus down moves of each size, so that I know whether moves are always ±1 and balanced.
14. As a competitor, I want simulated Quotes at Offsets 1–5 on each side, matched by the simulator's own engine, so that "Fill" means exactly what the bench means by it.
15. As a competitor, I want the simulated Quotes to run with no position limit and a size larger than any Bot, so that fill numbers measure what the Bots give rather than our limit.
16. As a competitor, I want an Offset of k to mean a bid at floor(Mid − k) and an ask at ceil(Mid + k), so that half-tick Mids round away from the Mid consistently.
17. As a competitor, I want fill probability per tick, average fill size, and gross Edge per Fill at each Offset, product, side and Half, so that I can compare Offsets.
18. As a competitor, I want Markout curves at t+1, t+5 and t+10 after simulated buy and sell Fills, so that I can see adverse selection.
19. As a competitor, I want ANCHOR Edge and Markout reported both against the Mid and against that Half's mean Mid, and WALK against the Mid only, so that ANCHOR's Mid bouncing around its centre is not mistaken for profit or loss.
20. As a competitor, I want Edge minus Markout reported per Offset, so that I can see what a Quote actually keeps.
21. As a competitor, I want an OLS regression of the t+1 Mid change on Bot signed volume (buy volume − sell volume) at t, with coefficient, t-stat and R² per product and Half, so that I know whether Bot flow predicts price.
22. As a competitor, I want a runs test on the sign of Bot signed volume per tick, so that I know whether Bot buying and selling cluster or are independent.
23. As a competitor, I want the baseline Trader run on each Half separately with a fresh Trader and portfolio, so that its inventory analysis is blind like everything else.
24. As a competitor, I want the baseline's position over time and its share of ticks at ±40 per product and Half, so that I can see whether it is making markets or pinned.
25. As a competitor, I want the baseline's PnL split into Spread capture and Inventory PnL per product and Half, so that I know where the 1,451 and 189 come from.
26. As a competitor, I want the correlation between ANCHOR and WALK Mid changes at lags −5 to +5, with bands, so that I know whether either product leads the other or they are independent.
27. As a competitor, I want every statistic reported with its effect size and t-stat or z, not just a p-value, so that I can judge how big an effect is.
28. As a competitor, I want each result marked as holding only if it has the same sign in both Halves, |t| ≥ 2 in each, and effect sizes within 2× of each other, so that chance results are filtered out.
29. As a competitor, I want a count of every test run, including the ones that fail, so that I can judge how many results to expect by chance.
30. As a competitor, I want every finding written to the round's notes file with its numbers for both Halves before anything goes into the Trader, so that strategy decisions trace back to evidence.
31. As a competitor, I want the plots saved in the round's figures folder and committed, so that the evidence sits alongside the notes.
32. As a competitor, I want the whole analysis re-runnable with one command, so that I can re-run it if the data or the code changes.
33. As a competitor in later rounds, I want the statistics available as shared helpers that work on any round's data, so that Rounds 2–4 start from a tested toolkit.
34. As a competitor, I want the Round 1 Trader left untouched by this work, so that analysis and strategy stay separate.

## Implementation Decisions

- **Split first.** Halves follow the bench's existing definition: the first half of each product's ticks is in-sample and the second half is held-out (Round 1: ticks 1–2500 and 2501–5000). Each Half is cut out as its own table before any statistic is computed. Every helper takes a single Half's data and has no knowledge of the other Half. Lagged and forward-looking quantities whose window crosses the Half's edge are dropped (NaN), never filled.
- **Shared statistics module (array seam).** Pure functions over one Half's series, returning plain numbers or small tables:
  - autocorrelation at lags 1..L with the ±1.96/√n band;
  - Lo–MacKinlay variance ratio at given horizons with the heteroskedasticity-robust z;
  - ADF on a level series (a thin wrapper around statsmodels);
  - Hurst exponent from how the spread of lagged differences scales with lag: std of x(t+τ) − x(t) grows like τ^H; a random walk gives 0.5;
  - step-size counts with an up/down symmetry test per size;
  - lagged cross-correlation between two change series at lags −L..+L;
  - OLS of y on x returning coefficient, t-stat and R²;
  - Wald–Wolfowitz runs test on a sign series, returning runs, expected runs and z.
- **Shared fill module (engine seam).** Takes one Half's book and Bot data plus a quoting rule, and drives the simulator's own taking and Bot-matching functions tick by tick, without editing anything under the vendored simulator. Quotes are placed at Offset k using the rounding rule in story 16, sized above any Bot size, with no effective position limit. It returns a per-tick Fill record (side, price, size, Mid at Fill). Markouts are computed from that record and the Half's Mid series at horizons 1, 5 and 10, signed so that a positive Markout is a move against us, against a selectable reference (Mid, or a constant such as the Half's mean Mid).
- **Baseline PnL split.** The bench's per-Half run gains an optional per-tick trace (position, cash, Mid) without changing its existing summary output. Spread capture per tick is the sum over Fills of qty × (Mid − price), which equals Mid × Δposition + Δcash from the trace. Inventory PnL is total PnL minus Spread capture.
- **Verdict rule.** A result holds only if both Halves give the same sign, |t| ≥ 2 in each, and the larger effect is no more than 2× the smaller. Every test run increments a test count reported in the notes.
- **Bot zero volume.** WALK Bot sides with volume 0 are treated as absent: excluded from size statistics and from the runs test, and counted separately.
- **Round 1 runner.** A Round 1 analysis script (beside the Round 1 Trader) wires the helpers together: it splits the Halves, runs sections 1–6 per product and Half, prints tables, writes plots to the round's figures folder, and appends findings with both Halves' numbers, verdicts and the test count to the round's notes file. It does not import into, or modify, the Round 1 Trader.
- **Libraries.** Add statsmodels and scipy as development dependencies (with uv) for ADF, t-distribution p-values and the runs test. Hurst and the Lo–MacKinlay z are written in numpy. None of this enters any Trader.
- **Glossary.** Terms follow the project glossary at the repo root (Half, Mid, Bot, Fill, Quote, Take, Offset, Edge, Markout, Spread capture, Inventory PnL).

## Testing Decisions

- Tests check external behaviour only: inputs in, numbers out. They do not check internal steps. Expected values come from an independent source (a literal, a hand-worked example, or a textbook case), never recomputed the way the code computes them, and numeric checks use `np.testing.assert_allclose` with stated `rtol`/`atol`, as the project rules require.
- **Array seam (statistics module):**
  - a strictly alternating series has a lag-1 autocorrelation of −1;
  - a short hand-computed series gives exact autocorrelation, OLS (coefficient, t, R²) and cross-correlation values;
  - long seeded white noise gives autocorrelation ≈ 0 within its band, variance ratio ≈ 1, and the Hurst exponent of its cumulative sum ≈ 0.5, with tolerances justified by sample size;
  - a stationary AR(1) process is rejected by ADF, and a random walk is not;
  - the runs test matches a published worked example;
  - step-size counts and symmetry are checked on a literal sequence.
- **Engine seam (fill module and baseline split):** tiny 2–3 tick books and Bot rows built by hand, following the existing bench test. Cases:
  - a Quote better than the book fills ahead of it;
  - a Quote at the book's price fills only after the book's own volume;
  - a Quote outside the Bot price never fills;
  - half-tick Mids round away from the Mid;
  - Markouts are dropped at the Half's edge;
  - the Spread capture plus Inventory PnL split adds up to the hand-worked total PnL.
- **Not tested:** the Half split, which is a one-line slice, and the Round 1 runner, which only wires the tested pieces together and does I/O and plotting.
- **Prior art:** the existing bench test, which checks `run_section` against a two-tick, one-product book worked by hand.
- `just check` must pass.

## Out of Scope

- Any change to the Round 1 Trader, and any strategy design or parameter choice.
- Benchmarking new strategies or sweeping parameters.
- An `--fx` option for the bench (later FX rounds).
- Any edit under the vendored simulator.
- Analysis of rounds other than Round 1, beyond making the helpers reusable.

## Further Notes

- Bench facts already established (from the simulator source):
  - fills are clipped at ±40, never rejected;
  - Bots fill our Quote at our price;
  - at the same price, book volume fills before ours;
  - our orders last one tick;
  - the Trader cannot see Bot orders.
- A preliminary, non-blind pass suggested the following. These must be re-established under the blind rules, not assumed:
  - ANCHOR Bots always trade at 9999/10001;
  - WALK Bots trade at mid ±3;
  - no adverse selection;
  - ANCHOR strongly mean-reverts to 10000;
  - WALK shows a lag-1 autocorrelation of about −0.12.
- With dozens of tests, a few will pass at 5% by chance in one Half. Requiring both Halves, plus the size rule, is the guard against this. Report the test count alongside the findings.
