# Round 2 analysis (FX)

Status: ready-for-agent

## Problem Statement

Round 2 is out and due Sat 6 Dec 17:00 UK. It is an FX round: six Pairs (EUR_USD, GBP_USD, USD_JPY, EUR_GBP, EUR_JPY, GBP_JPY) over four currencies, with limits on currency Balances rather than Pairs, sizes in Lots, and PnL scored in USD. Before any strategy work I want the same disciplined, blind-by-Half analysis we ran for Round 1, on Round 2's data, so I know what each Pair does and where the money is.

Round 1's analysis was built around one stable and one drifting product, a 40-unit limit and PnL in ticks. None of that carries over as-is: prices are scaled by 10,000 and a tick is worth a different amount of USD on each Pair, the brief invites arbitrage across Pairs, and the organiser's previous competition suggests later-round designs (wide fills, predictable Bots, mean reversion, product groups) that I must check for explicitly rather than stumble on. Our bench also can't run an FX round correctly yet, and the Round 2 data and brief aren't in the repo.

A first look (since discarded) suggested the USD Pairs are clean (Mid equals Wall mid on every tick, constant spread), EUR_GBP and EUR_JPY are noisy around their Cross rates (lag-1 autocorrelation about -0.44 and -0.47) with occasional thin best levels far inside the normal book, and GBP_JPY Bots trade far from its Mid. The analysis must confirm or reject these blind.

## Solution

A repeatable Round 2 analysis that pulls the data, records the brief, and runs, per Pair and Half, everything Round 1's analysis ran, plus FX-specific sections: Fair value candidates, Cross rates and triangle arbitrage at tradeable prices, an opportunity checklist where every item is reported found or absent with numbers, and a Ceiling per tactic per Pair per Half in ticks and USD. Bench gains an FX mode so a baseline Trader can be run per Half with USD PnL and per-currency limits. Output is a generated section in the round's notes plus figures. No strategy and no Trader are written.

## User Stories

1. As a competitor, I want Round 2's book and Bot data pulled into the simulator submodule and the pointer committed, so that every analysis and bench run uses the same data.
2. As a competitor, I want the round's brief recorded in the round doc (Pairs, Lots, price scale, per-currency limits, matching, scoring formula, FX mode), so that I never need the website to recall the rules.
3. As a competitor, I want to confirm the simulator update leaves Round 1's bench numbers unchanged (124764 / 129397, 0 breaches), so that I know the update changed nothing under us.
4. As a competitor, I want bench to run an FX round with the simulator's FX portfolio, so that PnL is in USD and limits apply to currency Balances.
5. As a competitor, I want bench's FX report to give the maximum absolute Balance and breaches per currency, so that I can see limit use where the limit actually applies.
6. As a competitor, I want bench to refuse per-product PnL tracing in FX mode, so that I never read a per-Pair cash split that doesn't exist.
7. As a competitor, I want the Round 2 ticks split into Halves (1-2500 in-sample, 2501-5000 held-out) before any calculation, so that no statistic for one Half sees the other.
8. As a competitor, I want any lag, difference, Markout or level estimate that would need a tick outside its Half dropped, so that the Halves stay blind at the boundary.
9. As a competitor, I want plots of Mid, best bid/ask and spread over time per Pair and Half, so that I see each Pair's shape first.
10. As a competitor, I want the spread distribution, Mid-change distribution and share of no-change ticks per Pair and Half, so that I know how each book behaves.
11. As a competitor, I want the book's level structure per Pair (gaps between levels, volumes per level, how often the best level departs from the usual gap), so that I can spot displaced thin orders.
12. As a competitor, I want the share of ticks where Mid differs from Wall mid, and by how much, per Pair and Half, so that I know when the Mid is a poor reference.
13. As a competitor, I want a Bot order table per Pair, side and Half: count, zero-volume sides, size distribution, and price relative to the Mid (binned for JPY Pairs), so that I see where Bots trade and how much.
14. As a competitor, I want autocorrelation of Mid changes at lags 1-20 with bands, per Pair and Half, so that I see structure in price changes.
15. As a competitor, I want the variance ratio with robust z at horizons 2, 5, 10, 20, ADF on the Mid level and Hurst, per Pair and Half, so that I can tell random walk, mean reversion and trending apart.
16. As a competitor, I want up/down step symmetry and drift per tick with t-stats per Pair and Half, so that I can find stable versus drifting assets.
17. As a competitor, I want the correlation matrix of Mid changes across all six Pairs per Half, so that I can see which Pairs move together.
18. As a competitor, I want lead-lag cross-correlation between each cross Pair and its Cross rate, so that I know whether one leads the other.
19. As a competitor, I want OLS of the next Mid change on Bot signed volume and a runs test on its sign, per Pair and Half, so that I know whether Bot flow predicts price or clusters.
20. As a competitor, I want simulated Quote Fills at Offsets 1-5 per Pair and Half through the simulator's own matching, with fill probability, size and Edge, so that I can see what quoting earns at each distance.
21. As a competitor, I want Offsets measured in a per-Pair unit (1 tick for non-JPY Pairs, 1 pip = 100 ticks for JPY Pairs), so that Offsets mean comparable distances across Pairs.
22. As a competitor, I want Markouts at t+1, t+5, t+10 after those Fills, and Edge minus Markout, per Pair, side, Offset and Half, so that I know whether quoting is adversely selected.
23. As a competitor, I want Edge, Markout and Ceiling reported both in ticks and in USD per Lot, so that I can compare against the book and against the score.
24. As a competitor, I want candidate Fair values compared per Pair and Half (Mid, Wall mid, and for crosses the Cross rate from the USD Pairs), by how well each predicts the Mid's move over 1, 5 and 10 ticks, so that the Ceiling uses the right reference.
25. As a competitor, I want each cross Pair's direct price minus its Cross rate summarised per Half (mean, sd, extremes, autocorrelation, ADF), so that I know whether crosses revert to the Cross rate.
26. As a competitor, I want triangle arbitrage measured at prices I can actually trade (buy at asks, sell at bids, across all three legs) with available volume, per triangle and Half, so that I know whether real arbitrage exists, how often and how large in USD.
27. As a competitor, I want the triangle arbitrage figures to state how whole-Lot rounding across legs leaves residual exposure, so that I don't overstate it.
28. As a competitor, I want a wide-fill check: ticks with an empty or thin book side, and on such ticks how far from Fair value Bots still trade, so that I know whether quoting at a fixed tolerance would fill.
29. As a competitor, I want a predictable-Bot check: whether Bot activity, size or direction repeats at fixed timestamps or periods, within and across Halves and Pairs, so that I can trade ahead of scheduled Bots if they exist.
30. As a competitor, I want a mean-reversion check against a fixed long-run level per Pair, so that I know whether a threshold strategy would apply.
31. As a competitor, I want the options and named-counterparty items reported as absent with the evidence (no option products; the Bot file has no buyer or seller IDs), so that the checklist has no silent gaps.
32. As a competitor, I want a product-group check: constant sums or products across Pairs, mirrored Pairs, one Pair's returns linear in another's (beta and R²), and discrete jumps that snap back within a few ticks, so that I know whether any group trade exists.
33. As a competitor, I want a market-making check per Pair: Bot volume reachable inside the spread and its Edge against Fair value, so that I know where quoting pays.
34. As a competitor, I want a Ceiling per tactic per Pair per Half: market making (all Bot volume × best fill Edge against Fair value), taking/arbitrage (every mispriced book unit or triangle unit × its mispricing, within limits) and directional (perfect foresight within the limit, for scale only), in ticks and USD, so that strategy work has targets.
35. As a competitor, I want the Ceilings summed in USD across Pairs per Half, so that I know the round's total scale.
36. As a competitor, I want every checklist item reported found or absent with numbers from both Halves, so that nothing is decided from one sample path.
37. As a competitor, I want every statistical test recorded in the findings table with a holds / does not hold verdict across Halves, so that the test count and passing share are visible.
38. As a competitor, I want a baseline Trader run per Half in FX mode (the simulator's example FX algo), with USD PnL and maximum Balances, so that I have a reference point.
39. As a competitor, I want all results written to a generated block in the round's notes and figures saved beside it, rewritten on each run, so that the analysis is reproducible.
40. As a competitor, I want the analysis run with one command (`just analyse 2`), so that I can rerun it after data changes.

## Implementation Decisions

- Pull the data with the documented submodule update and commit the new pointer; fill the Round 2 round doc from the site brief.
- Bench's per-Half run gains an FX switch, and the command line gains `--fx`. In FX mode it uses the simulator's FX portfolio, limits keyed by currency at the simulator's FX limit, and reports max absolute Balance and breaches per currency. PnL is the portfolio's USD mark-to-market. Tracing raises in FX mode.
- Round 2's analysis is a copy of Round 1's analysis module, edited for FX (decision Q3 b), not a refactor into shared helpers. It stays local tooling and imports from the shared helpers freely.
- Round 1-specific claims (ANCHOR centred on 10000, WALK lag-1 about -0.12, the ANCHOR Half-mean reference in Markouts) are removed; Round 2 claims replace them only where the data suggests them.
- Quote Fills reuse the shared quote-fill helper, called per Pair with that Pair's Offset unit, using the plain simulator portfolio with no limit, so Fills measure Bots, not our limits.
- USD per Lot conversion: a tick on a Pair is 1/10,000 of the Quote currency per unit of Base; one Lot is 100,000 Base; the Quote currency is converted to USD at that tick's USD-Pair Mids (USD = 1, JPY via ÷ USD_JPY).
- Cross rates come from the USD Pairs: EUR_GBP = EUR_USD ÷ GBP_USD, EUR_JPY = EUR_USD × USD_JPY, GBP_JPY = GBP_USD × USD_JPY (scaled by 10,000).
- One new per-tick Ceiling function is the FX analysis seam. Input: the tick's six books, its Bot orders and a choice of Fair value. Output: per Pair, the Ceiling per tactic (market making, taking/arbitrage including triangle legs, directional) in ticks and USD. The analysis sums it over each Half.
- Market-making Ceiling follows the Glossary Ceiling: each Bot order filled at its own price, Edge against Fair value where positive. Taking Ceiling: every book level better than Fair value. Triangle arbitrage: per triangle and direction, the round-trip profit at tradeable prices × the volume all three legs allow, in USD, before Lot rounding, with the rounding residual reported.
- Directional Ceiling: perfect-foresight PnL at the limit, sum of |Fair value change| × the most Lots the limit allows, in USD; reported for scale only.
- Baseline: the simulator's example FX algo, run through bench in FX mode per Half.
- Output: the same generated-block mechanism as Round 1 in the Round 2 notes; figures in the round's figures folder.
- Every number for both Halves; tests recorded through the shared findings recorder with its holds rule.

## Testing Decisions

- Good tests check external behaviour against values worked out by hand from small books, never recomputed the way the code does it; numeric checks use `assert_allclose` with stated tolerances.
- Seam 1: bench's per-Half run in FX mode. A one-tick, six-Pair hand-built book; a Trader buys 1 Lot of EUR_USD and 1 Lot of USD_JPY at the ask. Expected: EUR +100,000, USD -110,010 + 100,000, JPY -15,001,000 and USD PnL -16.667 at Mids 1.1 and 150 (the brief's worked example extended), max Balances per currency, 0 breaches.
- Seam 2: the per-tick Ceiling function. Small hand-worked books: a Bot buy above Fair value (market making), an ask below Fair value (taking), a triangle priced so a round trip at bid/ask makes a known USD profit and one where mid-based arbitrage looks profitable but bid/ask doesn't, and a JPY Pair to check the USD conversion.
- The copied Round 1 sections stay untested in the round module, as in Round 1; their shared helpers already have tests.
- Prior art: the existing bench tests (hand-built books, independent arithmetic in comments) and the shared fill and stats tests.
- `just check` after every change.

## Out of Scope

- Any strategy, Trader or tuning for Round 2.
- Refactoring Round 1's analysis into shared helpers.
- Changing anything inside the simulator.
- Exact Lot-rounded triangle execution (only the residual is reported).
- Rounds 3 and 4.

## Further Notes

- Decisions from the grilling session on 2026-12-05: data pull and brief (Q1), bench FX mode (Q2), copy-and-edit (Q3), ticks and USD (Q4), Glossary FX terms (Q5, committed), every checklist item reported found or absent including triangle arbitrage (Q6), Halves and output as Round 1 (Q7), Ceiling per tactic (Q8), branch from the Round 1 gap-attribution branch (Q9), spec only, no issues at the time (Q10), one commit per step leaving unrelated edits out (Q11). The stop point (Q12): stop after the analysis and report findings, the checklist and Ceilings; no strategy.
- The FX position limit (±1,000,000,000 units per currency, 10,000 Lots) is far above visible book volume, so the directional Ceiling will be very large; it is scale only.
- Opportunity checklist source: the competition brief's opportunity checklist.
