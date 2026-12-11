# Round 3: Filtered price for Closed Stocks (stress test)

Status: ready-for-agent

## Problem Statement

Round 3's Feasible Ceiling is 942,163 / 913,262 ticks of Edge per Half. It deducts every Closed tick (962,549 / 1,025,938): on Closed ticks TRIO has no Fair value, and PLUS's rebuilt NAV (TRIO + NVDA) carries TRIO's Premium noise (sd 12.3-12.8). A council run on 7 Dec (`trading/rounds/round_3/Round3_hidden_stock_filter_findings.md`) says that deduction is a missing estimator, not a physical loss. Its argument: on Closed ticks the ETF Mids still price the Closed Stock, the Premium is AR(1) with phi about -0.8 and averages out within a few ticks, so a causal filter over the ETF Mids can recover the Stock to an sd of about 2. Its probes claim TRIO keeps 90-98% and PLUS 75-91% of the Edge it would earn knowing the true NAV, and that the round's ceiling would move from about 1.86M to 2.9-3.2M.

None of the probe numbers has been reproduced. They were fitted across both Halves, which breaks our tuning rule. They scored per-window Edge with positions reset at each window and had no comparator, no interval and no k below 2. Before the strategy (due Mon 8 Dec 17:00 UK) relies on this, I want the claim tested and stress-tested with our own analysis, under our Half rules. The same test should also cover §5(i) of the doc: Fair = NAV + λ·Premium.

## Solution

Add a Filtered price section to the Round 3 analysis (`just analyse 3`). It fits a Filtered price estimator on in-sample only and freezes it for held-out. Then it answers four things.

1. **Pseudo-Closed windows (the main measure).** Hide an Open Stock and let the DP and the take rule choose trades from the Filtered price. Score those same trades against the true NAV. Report the Edge chosen on the estimate, the Edge scored on the truth, the gap between them (what estimator error costs), and the retained fraction against a DP with the true NAV on the same window, with a block-bootstrap interval.
2. **Real Closed windows.** Run the same take rule with each candidate Fair value. Report Markouts at the ETF Mid at h = 1, 2, 3, 4 and 10, and the Filtered price's Markout minus each comparator's. Report the DP here only as "ceiling under the estimator".
3. **Reopen check.** Report the z-score of each reopening against the filter's own predicted sd.
4. **Stress scenarios and §5(i).** Run window length and onset, two Stocks Closed, all three Closed and wrong parameters. Test λ on a grid, trading on NAV + λ·Premium and scoring against NAV.

The output is a generated section in the Round 3 notes and a hand-written verdict. The verdict says whether the claim holds, and gives the revised Feasible Ceiling with Closed ticks added back as a scaled range, not a point.

## User Stories

1. As a competitor, I want the council's findings doc committed unchanged before any work, so that the claims being tested are on record exactly as received.
2. As a competitor, I want the estimator's parameters (Premium phi per ETF, innovation sd per ETF, their innovation correlation, the Stock step sd) fitted on in-sample Open ticks only and frozen for held-out, so that no held-out tick tunes anything.
3. As a competitor, I want the fitted parameters printed next to the council's (phi about -0.8, sd 7.7 / 4.5, correlation +0.22, step sd 2.05), so that I can see where ours differ.
4. As a competitor, I want the Filtered price to start from the Closed Stock's last Open Mid with zero variance, so that it uses only what a Trader would know at closure.
5. As a competitor, I want the Filtered price at tick t to use only books up to and including t, so that it matches the Feasible Ceiling's definition and a Trader could run it.
6. As a competitor, I want the Filtered price to come with its predicted sd every tick, so that the reopen check and any later sizing can use it.
7. As a competitor, I want three estimators compared on the same windows (the raw one-tick implied value, a 2-tick average of the implied value, and the Kalman filter), so that the simplest one within 1% of the best on in-sample is kept.
8. As a competitor, I want each estimator's error against the true price (sd, mean, and z-score sd where it has a predicted sd) on pseudo-Closed windows, per Stock and Half, so that the council's 2.13 / 2.17 / 1.55 claims are checked.
9. As a competitor, I want error reported against ticks since closure, so that I can see how long the filter takes to settle and whether error grows across a long window.
10. As a competitor, I want pseudo-Closed windows as non-overlapping 250-tick windows inside the Open stretches (in-sample 1-750 and 2001-2500, held-out 3751-5000: 5 per Half), each Stock hidden in turn, 15 cases per Half, so that overlapping windows can't inflate the evidence.
11. As a competitor, I want every pseudo window to start flat and carry its Position through, so that the comparison matches a Trader entering a closure.
12. As a competitor, I want each pseudo window's DP to choose its trades from the Filtered price and then score those same trades against the true NAV, so that the result is Edge actually earned, not Edge against our own estimate.
13. As a competitor, I want three numbers per case: the Edge chosen against the estimate, the same trades scored against the truth, and the gap between them, so that I see what estimator error costs.
14. As a competitor, I want the retained fraction (trades chosen on the filter, scored against the truth, divided by the DP with the true NAV on the same window), so that the start-flat effect cancels.
15. As a competitor, I want the same three numbers for the greedy causal floor, so that I know what a causal rule keeps, not only the optimum.
16. As a competitor, I want a block bootstrap over whole cases (not ticks) giving an interval on the retained fraction per ETF and Half, so that the number reflects how few independent windows we have.
17. As a competitor, I want one full-length pseudo window on 3751-4999 (1,249 ticks), so that I can check whether filter error drifts over a window as long as a real closure.
18. As a competitor, I want the retained fraction scaled to the 1,250 Closed ticks per Half (retained fraction × Open Feasible Ceiling per tick × Closed ticks), with the scaling stated, so that I get a revised Feasible Ceiling as a range.
19. As a competitor, I want the take rule swept over k = 0, 1, 2, 3, 4, with k chosen on in-sample, so that the council's k = 2 (at the edge of its grid) is tested properly.
20. As a competitor, I want the same take rule run on real Closed windows with four Fair values (Filtered price, PLUS rebuild TRIO + NVDA, stale NAV with the frozen Stock price, raw one-tick implied value), so that the Filtered price has comparators.
21. As a competitor, I want Markouts at the ETF Mid at h = 1, 2, 3, 4 and 10 for each Fair value, so that odd horizons carry the value and h = 2 serves as a check that should be near zero.
22. As a competitor, I want the Filtered price's Markout minus each comparator's, per ETF and Half, so that only the part the filter adds counts.
23. As a competitor, I want a flag if h = 2 is not near zero, so that a Markout that is picking up something other than Premium reversion gets noticed.
24. As a competitor, I want the DP on real Closed ticks reported as "ceiling under the estimator", never as measured Edge, so that the filter is never graded on itself.
25. As a competitor, I want each reopening (GOOG 2001, NVDA 1576, ANT 3751) reported as the Filtered price at the last Closed tick, the first reopen Mid, the error and its z-score against the predicted sd, so that three points say something beyond three raw errors.
26. As a competitor, I want the real GOOG + NVDA window (1501-1575) and pseudo pairs of Stocks hidden together, so that two Stocks Closed at once is tested.
27. As a competitor, I want a pseudo case with all three Stocks hidden, where the estimator works on NVDA (PLUS − TRIO) and ANT + GOOG as one quantity, so that the trader can handle a case the scored data could contain and ours does not.
28. As a competitor, I want pseudo windows of 50, 250 and 1,249 ticks, with error and retained fraction over the first ticks after onset reported separately, so that short closures and onsets are covered.
29. As a competitor, I want the retained fraction rerun with phi ±0.1 and innovation sd ×0.7 and ×1.5, so that I know how much a wrong parameter costs on scored data.
30. As a competitor, I want §5(i) tested by choosing trades on NAV + λ·Premium (λ from -0.8 to 0, chosen on in-sample) and scoring them against NAV and by Markout at h = 1 to 4, so that it is judged on a yardstick it doesn't set.
31. As a competitor, I want λ ≠ 0 adopted only if held-out does not fall, so that the Edge change rule applies.
32. As a competitor, I want every result for both Halves side by side, so that I can see what holds in both.
33. As a competitor, I want a hand-written verdict at the top of the section, stating whether the claim holds and what each measure showed, so that the strategy ticket can use it without rereading the tables.
34. As a competitor, I want the verdict to compare our numbers with the council's (sd 2.1, retained 0.90-0.98 / 0.75-0.91, ceiling 2.9-3.2M) and say which hold, so that I know how far to trust the doc's other claims.
35. As a competitor, I want the remaining unknown (whether the scored file closes Stocks in the same windows) stated, with the stress scenarios as the evidence that the method works anywhere, so that I don't overfit to our three closures.
36. As a competitor, I want the dropped extensions (the Open Stocks' correlated-step prior, sizing by filter variance, filter noise injected into the DP) listed in one line, with the gap that would revive them, so that they aren't lost.
37. As a competitor, I want `just check` to pass after every change, so that the analysis stays tested and typed.

## Implementation Decisions

- **Claim and yardstick.** The claim holds only if (a) the pseudo-Closed retained fraction, trading on the filter and scoring on the truth, is at least about 75% per ETF in both Halves, with the bootstrap interval reported, and (b) on real Closed windows the Filtered price's Markout minus each comparator's is positive in both Halves. (c) is supporting evidence only. Ranking: (a) above (b) above (c).
- **Scoring mark is settled.** PnL = cash + Positions at each product's final Mid (round brief). It is not listed as unknown. The one unknown is where the scored file's closures fall.
- **Feasible Ceiling, extended (existing seam).** The DP and greedy floor take an optional score column alongside the edge column. They choose on edge as now, and report the totals of the chosen path in score. The DP backtracks its argmax path to do this. With no score column the behaviour and results are unchanged.
- **Filtered price (new seam).** A function takes, from the last Open tick before a closure up to tick t, the ETF Mids, the Open Stocks' Mids and which Stocks are Closed, plus the frozen parameters. It returns the Filtered price per Closed Stock, or NVDA and ANT + GOOG when all three are Closed, plus the predicted sd. Kalman state: the Closed Stock price(s) as a random walk and the two Premiums as AR(1) with correlated innovations. The Premium is integer but is approximated as Gaussian. The 2-tick average and the raw implied value are the simpler candidates. The kept estimator is the simplest one within 1% of the best on in-sample.
- **NAV on Closed ticks.** It uses the Filtered price as the Closed Stock's Fair value (glossary: NAV is the Stocks at their Fair values). The PLUS rebuild and stale NAV remain only as comparators.
- **Pseudo-Closed windows** come from the Open stretches using the existing Closed-window helper, never fixed tick ranges for real closures. Within a pseudo window the hidden Stock's book is treated as Closed. Its true Mid is kept aside for scoring.
- **Chances** reuse the existing per-Half chances builder, with the decision Fair value and the scoring Fair value as two inputs giving the edge and score columns.
- **Take rule for (b) and the k sweep:** take every displayed level whose Edge against the decision Fair value exceeds k, within the limit, with the Position carried. Same rule for every comparator.
- **Bootstrap:** resample whole cases (window × Stock), 2,000 draws, report the 5th to 95th percentile of the retained fraction.
- **Limit:** 40 per product, as everywhere in Round 3 analysis.
- **Output:** a generated block in the Round 3 notes, appended by `just analyse 3`, plus a hand-written verdict. Glossary already updated: **Filtered price** added, and the Feasible Ceiling now allows Fair value from the books up to and including the tick.

## Testing Decisions

- Tests check behaviour through the two seams only, with expected values worked by hand as literals (`np.testing.assert_allclose` with stated `rtol`/`atol`), never recomputed the way the code does it.
- **Seam 1, Feasible Ceiling with a score column:**
  - A 3-tick case where the edge column (wrong Fair value) picks a unit that loses at the score column (true value): the expected DP and greedy totals in score are written as literals.
  - Without a score column the existing tests still pass unchanged.
  - When score equals edge, the scored total equals the DP value.
- **Seam 2, Filtered price:**
  - A 2-tick closure with a known Premium path: the estimate and sd are worked by hand from the Kalman equations.
  - Starting from the last Open tick: the estimate equals the last Mid with sd 0.
  - All three Stocks Closed: NVDA from PLUS − TRIO and ANT + GOOG from TRIO − NVDA on a noiseless path, recovered exactly.
  - The estimator never reads the Closed Stock's own book.
- Everything else (pseudo-window slicing, Markouts, bootstrap, k sweep, stress runs) is checked through the notes output, not new seams.
- Prior art: the Round 3 analysis tests, which build hand-made books with Closed Stocks at volume 0 and test the Feasible Ceiling DP and greedy on 2-3 tick worked cases (`test_feasible_ceiling_greedy_fills_the_limit_early_and_misses_a_larger_edge`, `test_fair_value_goog_and_nvda_closed_both_rebuilt`).

## Out of Scope

- §3 of the findings doc (limit sensitivity): the Trader reads `state.pos_limit`, and there is no live run in which to probe the limit.
- §5(ii), Quote Offsets beyond 1: the Feasible Ceiling already fills Quotes at each Bot's own price, so this is about capture and belongs to the trader ticket.
- §5(iii), reading the limit or fill rule in a live run: there is no live run.
- Writing or changing the Round 3 Trader.
- Extensions not tested unless the Kalman leaves a gap over 1% against the true-NAV benchmark: the Open Stocks' correlated-step prior (corr +0.12 to +0.21), sizing by filter variance, filter noise injected into the DP.
- Hedging Closed-window Positions, and stacking with basket arbitrage or PLUS vs TRIO + NVDA (already priced in ticket 09, overlapping, not added).

## Further Notes

- Deadline: Round 3 is due Mon 8 Dec 17:00 UK and the Trader isn't written. Time-box this to about half a day. Order: the filter and the pseudo-Closed measure first, then the real-window comparators, then stress and λ.
- Pseudo-window counts: in-sample has two Open stretches (1-750 and 2001-2500). GOOG's real closure starts at 751, so the 250-tick windows sit before it. Held-out has one stretch (3751-5000). The only full-length window, 3751-4999, is held-out, which is fine for evaluation but must not be used to fit anything.
- Council probe figures to compare against: estimator error sd ANT 2.13, GOOG 2.17, NVDA 1.55; retained TRIO 0.90-0.98, PLUS 0.75-0.91 (0.57-0.84 with NVDA hidden); real-window per-tick TRIO 642-889, PLUS 410-504 against an Open benchmark of 867 / 825 and 572 / 516; reopen errors +2.0, -0.5, +0.7.
- Scale check before running: Open TRIO Feasible is about 425 per tick (531,143 / 1,250), so 90% retention over 1,250 Closed ticks would add about +480k per Half for TRIO alone.
