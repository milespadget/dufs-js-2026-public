# Round 3 analysis (ETFs)

Status: ready-for-agent

## Problem Statement

Round 3 ("ETF Arbitrage") opened Sat 6 Dec 17:00 UK and is due Mon 8 Dec 17:00 UK. Five products trade: three Stocks (ANT, GOOG, NVDA) and two ETFs. ETF_AI_TRIO holds one of each Stock; ETF_NVDA_PLUS holds one GOOG, two NVDA and one ANT. The brief says individual Stocks temporarily close while the ETFs keep trading. For the first time the round ships a Bot file the earlier chat analysis never saw.

Before any strategy work I want the same disciplined, blind-by-Half analysis we ran for Round 2, tailored to this round, so that I have everything needed to choose a strategy afterwards. Two chat council sessions produced `trading/rounds/round_3/Round3_council_notes.md`: a list of unverified claims, ideas and PnL estimates. Several are already contradicted by the official sources: the weights are published (no regression needed), Quotes can fill because Bots exist, and the limit is 40 per product, not the 20 to 300 the council assumed. Every claim in that file must be re-measured, and every idea it calls viable must get a Ceiling, before I can trust any of it.

I also want one number for the most PnL a Trader could actually earn this round, with everything that can't be captured taken out and named, so I know the size of the prize and where the gaps come from.

Our bench can't run Round 3 yet: the simulator submodule pointer predates the Round 3 data.

## Solution

A repeatable Round 3 analysis (`just analyse 3`) that pulls the data, records the brief, and runs, per product and Half, everything Round 2's analysis ran, plus Round 3 sections: Closed Stock detection, NAV and Premium with three Fair value candidates, Bots against Fair value, the noise structure of the Premium, a Ceiling for every viable tactic in the council notes, the Feasible Ceiling as a waterfall with a greedy causal floor, a priced Hedge and stacking table, an opportunity checklist, and a re-check of every council claim. Bench runs Round 3 and reports Edge and capture per product and tactic. Output is a generated section in the round's notes plus figures, with a hand-written summary on top. No strategy and no Trader are written.

## User Stories

1. As a competitor, I want Round 3's book and Bot data pulled into the simulator submodule and the pointer committed, so that every analysis and bench run uses the same data.
2. As a competitor, I want the round's brief recorded in the round doc (products, ETF weights, Stock closures, limit 40 per product and its sources, matching, scoring, data files, Halves), so that I never need the website to recall the rules.
3. As a competitor, I want the round doc to state that no Round 3 document gives a limit, that 40 comes from the launch deck and the simulator code, and that a Trader must read the limit from the state, so that a different scored limit can't break us silently.
4. As a competitor, I want to confirm the simulator update leaves Round 1 and Round 2 bench numbers unchanged, so that I know the update changed nothing under us.
5. As a competitor, I want bench to run Round 3 in normal mode with limit 40 on all five products, so that I can backtest any Trader on it.
6. As a competitor, I want bench's attribution to report, per product and tactic and Half, the Edge against Fair value (NAV for ETFs, Mid for Stocks), the mark term, capture % against that tactic's Ceiling and against the Feasible Ceiling, Limit-blocked Edge and book-priority volume, so that capture is reported on every bench run as CLAUDE.md requires.
7. As a competitor, I want the ticks split into Halves (1-2500 in-sample, 2501-5000 held-out) before any calculation, so that no statistic for one Half sees the other.
8. As a competitor, I want any lag, difference, Markout, smoothing or level estimate that would need a tick outside its Half dropped, so that the Halves stay blind at the boundary.
9. As a competitor, I want plots of Mid, best bid/ask and spread over time per product and Half, with Closed ticks shaded, so that I see each product's shape first.
10. As a competitor, I want the spread distribution, Mid-change distribution and share of no-change ticks per product and Half, so that I know how each book behaves.
11. As a competitor, I want the book's level structure per product (gaps between levels, volume per level, how often the best level departs from the usual gap), so that I can confirm or reject the council's fixed-offset ladder claim.
12. As a competitor, I want the dynamics tests Round 2 ran (lag autocorrelation, variance ratios, ADF, drift) per product and Half, with Closed ticks masked, so that I know which products are random walks and which mean-revert.
13. As a competitor, I want every Closed window found by the Closed rule (zero volume at every level on both sides), never by fixed tick ranges, with start, end, length and the Stock's price at close and at reopening, so that the rule works on scored data whose closures fall elsewhere.
14. As a competitor, I want to know whether Bots in the Bot file trade a Closed Stock, at what prices and sizes, so that I know whether a Closed Stock can be filled at all.
15. As a competitor, I want the jump at each reopening compared with the ETF-implied value of the Stock just before it, so that I know whether the ETFs priced the Stock while it was Closed.
16. As a competitor, I want each ETF's NAV built from the published weights on the Stocks' Mids, with no fitted weights, so that Fair value carries no in-sample fitting.
17. As a competitor, I want three Fair value candidates per ETF compared on the same tests: stale NAV (Closed Stock at its frozen Mid), rebuilt NAV (Closed Stock's value solved from the other ETF and the open Stocks) and the ETF's own smoothed Mid, so that I can choose the Fair value for Closed and Open ticks separately.
18. As a competitor, I want the case where two Stocks with equal weights in both ETFs are Closed together (ANT and GOOG) reported as unknown, with how often it happens, so that the rebuilt NAV never claims what it can't solve.
19. As a competitor, I want any constant offset between ETF Mid and NAV measured per Half on Open ticks and on all ticks, so that the council's +1.8 vs -4.8 dispute is settled.
20. As a competitor, I want the Premium's distribution, integer check and sd per ETF and Half, so that I know the noise's size and form.
21. As a competitor, I want the Premium's autocorrelation at lags 1-10 per ETF and Half with Closed ticks masked, and the TRIO-PLUS Premium correlation in levels and changes, so that the council's dispute on the noise process is settled by one blind test.
22. As a competitor, I want an AR model of the Premium fitted on in-sample ticks and its R² on held-out ticks, so that I know how much of the noise can be forecast out of sample.
23. As a competitor, I want the autocorrelation checked block by block for the reported sign flip around ticks 2000-3500, so that I know whether the noise process changes within the round.
24. As a competitor, I want a test of whether the noise path repeats exactly (within an ETF over time, and between the two ETFs), and whether the quote offsets and integer noise are fixed, so that generator structure is reported found or absent.
25. As a competitor, I want the Premium's mean-reversion half-life and Markouts of a Take at horizons 1-20 ticks, so that I have the facts the baseline and exit-rule choice will need later.
26. As a competitor, I want Bot prices, sizes and sides per product and Half, measured against Fair value (NAV for ETFs, Mid for Stocks), including how far from Fair value Bots trade and whether they take within a fixed tolerance, so that I know whether Quoting inside the 10-wide TRIO book or the 4-wide PLUS book pays.
27. As a competitor, I want Quote Fills and Markouts per product at each Offset, using Bot volume and the engine's matching, so that market making is measured, not assumed.
28. As a competitor, I want a market-making Ceiling per product and Half (all Bot volume × best Edge against Fair value), so that each product's quoting prize is known.
29. As a competitor, I want a taking Ceiling per ETF and Half (every displayed unit through 3 levels better than Fair value × its Edge), so that the council's main idea is sized at displayed prices and volumes.
30. As a competitor, I want a basket-arbitrage Ceiling per ETF and Half: the ETF Take hedged with Stock Takes at displayed prices, with the Hedge cost and the Stock limits applied (PLUS needs two NVDA per unit, so the NVDA limit caps it at 20), so that hedged arbitrage is sized net of its legs.
31. As a competitor, I want a Ceiling for PLUS against TRIO + NVDA at tradeable prices, so that the relative-value idea is sized separately from each ETF against its own NAV.
32. As a competitor, I want a taking Ceiling for the noise-timing overlay, built on the AR forecast of the Premium, next to the current-Premium taking Ceiling, so that the overlay's worth is the gap between the two.
33. As a competitor, I want the closure-information signal sized: ticks where an open Stock sits off its ETF-implied value by more than half its spread, with the fillable volume and a taking Ceiling, so that idea 9 gets a number.
34. As a competitor, I want a directional Ceiling per product and Half (perfect foresight within the limit), for scale only, so that the other Ceilings have context.
35. As a competitor, I want every ETF Ceiling reported in separate rows for Open ticks and Closed ticks, and on Closed ticks for each Fair value candidate, so that the cost of mishandling a closure is visible.
36. As a competitor, I want every Ceiling computed at limit 40 per product, with the share each Ceiling loses to the limit, so that I know how much the limit binds.
37. As a competitor, I want each tactic's Ceiling reported on its own line where tactics share a product, so that no tactic can hide losses in another.
38. As a competitor, I want the Feasible Ceiling per product and Half: the dynamic-programming optimum over Position (-40 to +40) of Edge against Fair value from Takes at displayed prices and volumes and Quote Fills on Bot volume, with Fair value known only from that tick's book, so that I know the most PnL a Trader could actually earn.
39. As a competitor, I want the Feasible Ceiling shown as a waterfall from the raw Ceilings: minus volume beyond the 3 displayed levels or Bot volume, minus Closed ticks, minus the shared limit of 40, minus double counting between tactics, minus book priority, so that every gap has a named cause.
40. As a competitor, I want a greedy causal floor beside the Feasible Ceiling (take every positive-Edge unit while there is room, no look-ahead), so that I can see how much knowing the order of chances is worth.
41. As a competitor, I want the Feasible Ceiling summed over all five products per Half, so that I have one number for the round's prize.
42. As a competitor, I want a priced Hedge table: for each ETF, the spread cost of hedging its Position with Stocks against the Position-value variance it removes, so that the Hedge idea (council idea 7) is priced as a risk control.
43. As a competitor, I want a priced stacking table: the netting between TRIO and PLUS Positions from their Premium correlation, against the variance of holding both, so that council idea 6 is priced.
44. As a competitor, I want an opportunity checklist where every item is reported found or absent with numbers in both Halves, covering the organiser's patterns (stable/drifting assets, wide fills, predictable Bots, mean reversion to a fixed level, options, named counterparties, product groups, baskets) plus every council idea, so that nothing is silently skipped.
45. As a competitor, I want the council's dead ideas (lead-lag, book imbalance, scheduled GOOG shock, directional Stock bets, fitted weights) re-tested and reported as checklist rows, so that they don't return later as "discoveries".
46. As a competitor, I want every [CHAIR] and [ADVISOR] claim in the council notes listed with our measured value per Half and marked holds or fails, so that I know which parts of that file to trust.
47. As a competitor, I want a baseline run of the simulator's example Trader through bench per Half, so that later Traders have a reference.
48. As a competitor, I want every test recorded through the shared findings recorder, with the count that holds in both Halves, so that the summary says how much of the analysis is robust.
49. As a competitor, I want the output as a generated section in the round's notes with figures in the round's figures folder, and a hand-written summary on top, so that the findings are in one place.
50. As a competitor, I want the work done in priority order (data and bench; Closed and NAV; Bots; Ceilings and the Feasible Ceiling; noise; Hedge and stacking; checklist and council re-check), so that if time runs short the strategy-critical parts already exist.

## Implementation Decisions

- Pull the data with the documented submodule update and commit the new pointer. The simulator commit adds only the two Round 3 data files; no engine code changed. Fill the Round 3 round doc from the site brief.
- Limit: 40 per product on all five products. Sources: the launch deck's "40 per product (normal rounds)" and the simulator's single non-FX limit. The Round 3 brief and its empty FAQ say nothing about limits. Recorded as such in the round doc.
- Round 3 runs in normal (non-FX) mode. Bench needs no new mode, only per-product attribution for normal rounds (Edge against a Fair value per product, mark term, capture per product and tactic, Limit-blocked Edge, book priority), mirroring the FX attribution. Bench's analysis hook currently imports Round 2's Ceilings (a marked shortcut); it gains a route to Round 3's Ceilings and Fair value.
- Round 3's analysis is a copy of Round 2's analysis module edited for ETFs, the same copy-and-edit decision as Round 2, not a refactor into shared helpers. It stays local tooling and imports the shared helpers freely. FX-specific parts (USD conversion, Cross rates, triangles) are removed.
- Terms follow the Glossary: Stock, ETF, NAV, Premium, Closed, Hedge (widened to any product), Feasible Ceiling. Avoid "underlying", "residual", "ghost book".
- New Fair value seam. Input: one tick's five books. Output: the Closed flag per Stock, and per ETF the NAV under each candidate (stale, rebuilt, own smoothed Mid) and the Premium. Closed means zero volume at every level on both sides. Rebuilt NAV solves the Closed Stock from the other ETF and the open Stocks (PLUS - TRIO = NVDA; with NVDA open, ETF - NVDA weight × NVDA - the open one of ANT/GOOG gives the Closed one). ANT and GOOG Closed together can't be separated and are reported unknown. The smoothed-Mid candidate uses only past ticks within its Half.
- Weights are fixed from the brief: TRIO (ANT 1, GOOG 1, NVDA 1), PLUS (ANT 1, GOOG 1, NVDA 2). No weights are fitted anywhere except in the checklist row that re-tests fitted weights.
- Per-tick Ceiling seam, copied from Round 2's and adapted. Input: the tick's books, its Bot orders, a Fair value per product. Output: per product, the Ceiling per tactic: market making (each Bot order at its own price, Edge against Fair value where positive), taking (every displayed level better than Fair value), basket arbitrage (ETF Take hedged at displayed Stock prices, net of Hedge cost, within Stock limits), PLUS against TRIO + NVDA, the closure signal, and directional (scale only). The noise-timing overlay uses the same taking rule against a forecast Premium.
- Feasible Ceiling seam, new. Input: per product, the sequence of per-tick chances (signed volume available at each price, its Edge against Fair value, Take or Quote) and the limit. Output: the dynamic-programming optimum over integer Position from -limit to +limit, the greedy causal floor, and the waterfall of deductions. Edge against Fair value is the objective, so price direction adds nothing (decision Q19 a); look-ahead on the order of chances is allowed and its worth is the gap to the greedy floor. Tactics on one product share one Position and one Bot volume, so the dynamic program counts each unit once. Per product the problem is independent, because the objective is Edge against Fair value; the basket-arbitrage Ceiling is reported separately and not added into the Feasible Ceiling.
- Hedge and stacking are priced as risk controls: cost in Edge (Stock spread per Hedge leg) against the Position-value variance removed, per the CLAUDE.md keep rule, no Ceiling.
- Council claims are re-measured from scratch; their PnL figures (§4) are not reproduced. The council file stays unchanged as an input.
- Output: the same generated-block mechanism as Round 2 in the Round 3 notes, figures in the round's figures folder. Every number for both Halves, tests recorded through the shared findings recorder with its holds rule.
- Priority order if time runs short: (1) data and bench; (2) Closed detection, NAV, Premium, Fair value candidates; (3) Bots against Fair value; (4) Ceilings, Feasible Ceiling waterfall and greedy floor; (5) noise ACF, AR held-out R², Markouts, half-life; (6) Hedge and stacking tables, closure signal; (7) council re-check, dead-idea and generator rows. Target: analysis finished by Sun 7 Dec 12:00 UK.

## Testing Decisions

- Good tests check external behaviour against values worked out by hand from small books, never recomputed the way the code does it; numeric checks use `assert_allclose` with stated tolerances.
- Seam 1, bench's per-Half run on a normal round with attribution: a one-tick, five-product hand-built book. A Trader buys TRIO at an ask below its NAV and sells a Stock at its bid. Expected cash, Positions, PnL at Mids, Edge against Fair value per product, and 0 breaches, all worked by hand in comments.
- Seam 2, Fair value: books with all Stocks open (NAV = weighted sum of Mids); NVDA Closed with both ETFs open (rebuilt NVDA = PLUS - TRIO); GOOG Closed (rebuilt from TRIO, ANT and NVDA); ANT and GOOG Closed together (unknown); a reopening tick. Expected NAV and Premium by hand.
- Seam 3, per-tick Ceiling: a Bot buy above Fair value (market making), asks below Fair value over 3 levels (taking), a PLUS arbitrage where the NVDA limit caps the hedged size at 20, a PLUS against TRIO + NVDA case where Mid-based value looks profitable but bid/ask does not.
- Seam 4, Feasible Ceiling: a 3-tick sequence where greedy fills the limit early and misses a larger Edge later (the dynamic program and greedy differ by a known amount); a case where the limit binds on one side; a case with no positive Edge (both 0).
- The copied Round 2 sections and the new descriptive sections stay untested in the round module, as in Rounds 1 and 2; their shared helpers already have tests.
- Prior art: the existing bench tests and Round 2 analysis tests (hand-built books, independent arithmetic in comments), and the shared fill and stats tests.
- `just check` after every change.

## Out of Scope

- Any strategy, Trader, tuning or submission for Round 3.
- Choosing a baseline, exit rule, threshold or noise model for trading (the analysis reports the facts these need).
- Refactoring Round 2's analysis into shared helpers.
- Changing anything inside the simulator.
- Reproducing the council's PnL estimates.
- Limits other than 40 per product.
- Round 4.

## Further Notes

- Decisions from the grilling session on 2026-12-06 (Q1-Q20): Round 2 session shape (Q1); council claims re-measured, PnL replaced (Q2); three Fair value candidates (Q3); Closed rule, Bots on Closed Stocks, reopening (Q4); standard Halves, so the closure rule is set on GOOG (in-sample, ticks 750-1999) and tested on ANT (held-out, ticks 2500-3749) (Q5); Bots against Fair value (Q6); a Ceiling for every viable council idea, ideas 1-10 (Q7); one blind noise test (Q8); Glossary terms (Q9, Q15, Q17); dead ideas as checklist rows (Q10); non-tactic ideas measured as in Q11; limit 40 (Q12); volume-aware fills (Q13); Open and Closed rows (Q14); per-product bench attribution (Q16); Feasible Ceiling waterfall (Q18) with option (a) look-ahead on scheduling only and the greedy floor beside it (Q19); priority order and cutoff (Q20).
- The council notes (`trading/rounds/round_3/Round3_council_notes.md`) are unverified chat output; the official brief already settles their weight dispute, the Bot file contradicts "no passive fill model exists", and limit 40 replaces their caps of 20-300.
- The council's data was extracted from a web page; whether it matches the simulator's file line for line is unchecked. The council re-check (story 46) would expose a mismatch.
- Both data files have the same five products, 5,000 ticks each, timestamps 100 to 500,000.
