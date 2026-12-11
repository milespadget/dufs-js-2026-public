# Round 3 strategy (ETF Arbitrage)

Status: ready-for-agent

## Problem Statement

Round 3 is due Mon 8 Dec 17:00 UK and there is no Trader yet. The analysis is finished: the "Strategy brief (read first)" at the top of the Round 3 notes names the target, the tactic menu, the defaults and the rules. Its target is the new maximum Feasible Ceiling, 1,777,912 / 1,772,396 ticks of Edge (in-sample / held-out) under the estimator, with a causal greedy floor at 95.3% / 94.2% of it. Nearly half that ceiling sits on Closed ticks, where an ETF's Fair value needs the Filtered price of the Closed Stock(s).

The scored file is unseen data from the same generator, so overfitting is the main risk: closures can fall anywhere, the limit is not stated in any Round 3 document, and every fitted number must have been chosen in-sample and survive held-out. I want a Trader that gets as close to the greedy floor as possible with the fewest tuned numbers, never breaches a limit, and adds a tuned number (λ, Offset 2, a Quote price rule, a covariance change) only when it passes the keep rule in both Halves.

## Solution

A single standalone Trader file built from the brief's defaults, with λ removed from the defaults:

- **Closed** detection every tick by the zero-volume rule (every level on both sides has volume 0), never by tick ranges.
- **Fair value**: a Stock at its Mid; an ETF at NAV (published weights: TRIO = ANT + GOOG + NVDA, PLUS = ANT + GOOG + 2 NVDA), each Closed Stock at its **Filtered price** from a hand-written Kalman filter over the ETF Mids, with the in-sample parameters frozen as constants.
- **Takes** on both ETFs: every displayed level with Edge > 0 against Fair value (k = 0), best first, within the room. λ = 0 everywhere.
- **Quotes** after Takes: Offset 1 from the Mid on every product, only on a side whose price has Edge > 0 against Fair value, sized at the room left. A Closed Stock is never Quoted or Taken.
- **Limit** read from the state for every product, on both sides.
- No Hedge, Skew, Shade, exit rule or end-of-round flattening.

Then a sequence of bench variants, each kept only under the keep rule in both Halves, and one truth-scored check of the filter's covariance reset. Results go into the Round 3 notes; the zip is built for the user to email.

## User Stories

1. As the competitor, I want a single standalone Trader file with one `Trader` class, so that it can be zipped and emailed as the Round 3 submission.
2. As the competitor, I want the Trader to import only the standard library and `Order` from `datamodel`, so that it runs under the competition's unknown library rules.
3. As the competitor, I want the Trader to compile under Python 3.11, so that the competition's interpreter accepts it.
4. As the competitor, I want `run()` to do constant work per tick, keeping only the filter state, the Closed set and what one tick needs, so that it can never hit an unknown per-iteration time limit by growing with history.
5. As the competitor, I want each Stock's Closed state detected every tick by the zero-volume rule, so that closures anywhere in the scored file are found.
6. As the competitor, I want no tick numbers, timestamps or price levels hard-coded, so that nothing is tied to this file's path.
7. As the competitor, I want a Stock's Fair value to be its Mid when Open, so that market making on Stocks prices against the market.
8. As the competitor, I want each ETF's Fair value to be NAV at the published weights, so that the Premium noise is what we trade against.
9. As the competitor, I want a Closed Stock inside NAV valued at its Filtered price, so that the ETFs keep a sound Fair value on Closed ticks, which hold nearly half the ceiling.
10. As the competitor, I want the filter's parameters (phi, Premium mean, innovation sd per ETF, innovation correlation, step sd per Stock) frozen from the in-sample fit, so that nothing is tuned on held-out or on the scored file.
11. As the competitor, I want ANT and GOOG filtered as one summed state when both are Closed, so that the filter stays identifiable when only their sum enters both ETFs.
12. As the competitor, I want every combination of one, two or three Closed Stocks handled, so that no closure pattern in the scored file crashes or blinds the Trader.
13. As the competitor, I want the filter started on a window's first Closed tick from the last Open Mids, exactly, so that the onset carries no error.
14. As the competitor, I want the filter restarted whenever the Closed set changes, from its own estimate for any Stock still Closed, with the covariance reset to 0, so that the Trader trades on the same Fair value the ceiling was scored on.
15. As the competitor, I want a reopened Stock to return to its live Mid on its first Open tick and its filter state dropped, so that a stale estimate never outlives its window.
16. As the competitor, I want every displayed ETF level with Edge > 0 against Fair value Taken, best first, so that the Trader follows the k = 0 rule the greedy floor uses.
17. As the competitor, I want each Take sized to the level's volume and clipped to the room left on that side, so that Takes never push the Position past the limit.
18. As the competitor, I want Takes sent before Quotes, best Edge first, so that the engine fills the most valuable units first and a worse level is never swept ahead of a better one.
19. As the competitor, I want Quotes at Offset 1 from the Mid on each side whose price has Edge > 0 against Fair value, so that market making never pays away Edge.
20. As the competitor, I want each Quote sized to the room left after this tick's Takes on its side, so that Quotes use the limit without breaching it.
21. As the competitor, I want a Closed Stock never Taken or Quoted, so that no order goes to a dead book.
22. As the competitor, I want the position limit read from the state for each product, so that a different scored limit cannot break the Trader silently.
23. As the competitor, I want buy room = limit − Position and sell room = limit + Position, recomputed after Takes, so that both sides respect the limit actually given.
24. As the competitor, I want both ETFs traded to their own limit, so that the per-product limits are used in full.
25. As the competitor, I want no Hedge, Skew, Shade, exit rule or end-of-round flattening in v1, so that no unpriced risk control costs Edge.
26. As the competitor, I want λ = 0 in v1, so that a parameter tuned on this file is not a default.
27. As the competitor, I want a bench variant with λ on Open-tick Takes only (TRIO −0.3, PLUS −0.1, the in-sample choice from F-06, no refit), kept only if `total_pnl` and Edge do not fall in either Half and breaches stay 0, so that λ earns its place.
28. As the competitor, I want a further variant extending λ to Closed ticks, judged the same way against the previous step, so that its untested use is tested.
29. As the competitor, I want a further variant extending λ to Quotes, judged the same way, so that each extension is judged on its own.
30. As the competitor, I want a TRIO Offset 2 Quote variant judged by bench capture against the ceiling and the keep rule, so that the brief's open capture question is closed.
31. As the competitor, I want a Quote-price variant that clamps the Quote to `min(Mid − 1, ceil(Fair) − 1)` (and the mirror on the sell side) instead of dropping the side, judged the same way, so that positive-Edge Quotes further from the Mid are tested.
32. As the competitor, I want the covariance reset checked against the truth: z sd and retained Edge over the first 10 ticks after each Closed-set change, on the real NVDA change inside the GOOG window and on the F-05 pseudo two-Closed cases, reset against carrying each still-Closed group's variance, so that the reset is replaced only if it measurably hurts (z sd over about 1.3 and carrying improves retained Edge).
33. As the competitor, I want bench run with attribution on every version, reporting in-sample and held-out `total_pnl`, breaches, and capture against the ceiling under the estimator per product, so that every change is reported in the CLAUDE.md form.
34. As the competitor, I want any gap to the greedy floor over 1% given a named cause before a parameter is added, so that complexity follows a measured gap.
35. As the competitor, I want Takes and Quotes reported per product separately, so that one tactic cannot hide losses in the other.
36. As the competitor, I want the Round 3 notes updated with the v1 result, each variant's verdict and the covariance check, so that the submission's choices are on record.
37. As the competitor, I want the submission zip built the same way as rounds 1 and 2, and committed only after I confirm I emailed it, so that `submissions/` holds exactly what was sent.
38. As a future reader, I want each tuned number in the Trader to carry a one-line source (in-sample fit, ticket), so that its origin is clear without the notes.

## Implementation Decisions

- **One Trader module** for Round 3, standalone, with the `Trader` class and module-level functions. It copies nothing from the shared helpers or the analysis module at import time.
- **Two module functions are the Trader's interface** besides `run`:
  - a **Fair value step**: one tick's books plus the carried filter state in; Fair value per product, each Closed group's Filtered price and its sd, and the new filter state out. `run` calls it every tick; tests call it directly.
  - the order rules (Takes, then Quotes) from books, Fair values, Positions and limits, called by `run`.
- **Filter state** carried between ticks on the Trader instance: the Closed set, the state vector (one entry per Closed group, plus the two Premiums) and its covariance, and the last Open Mid per Stock. Nothing else is kept.
- **Kalman step written by hand**: at most 4 states (NVDA, ANT + GOOG or ANT or GOOG, two Premiums) and a 2 × 2 innovation inverse, with no numpy. Each Closed group is a random walk with step variance the sum of its Stocks' step variances; the Premiums are AR(1) about their means with correlated innovations. Each tick both ETF Mids less the Open Stocks at their weights are observed without noise.
- **Frozen parameters** (in-sample fit on Open ticks, F-02): phi TRIO −0.798, PLUS −0.828; Premium mean TRIO −0.175, PLUS +0.011; innovation sd TRIO 7.66, PLUS 4.53; innovation correlation +0.218; step sd ANT 2.06, GOOG 2.03, NVDA 1.99. The agent may carry more digits from the in-sample fit, never a held-out or whole-file fit.
- **Restart rule** mirrors the analysis's closed-window filter: on any change of the Closed set the filter restarts with each Closed Stock at its last Open Mid or, if it was already Closed, at its latest estimate; covariance 0; the Premiums solved from that tick's observation. Unlike the analysis, ANT + GOOG together is supported (no assert).
- **Takes** at each displayed level's own price and full size, clipped to the room; best Edge first on each side. Only one side of an ETF can have Edge > 0 at k = 0, since Fair value sits on one side of each level.
- **Quotes** at Mid ± 1, integer prices; the side is dropped when its price has Edge ≤ 0 against Fair value. On TRIO (spread 10) and the 4-wide books this is inside the touch, so it never crosses.
- **Variant switches** are plain module constants (λ per ETF and where it applies, TRIO Offset, Quote price rule), defaulting to v1, so each variant is a one-constant change benched on a copy of the file.
- **Bench** is unchanged: it already prints Round 3 attribution and capture against the ceiling under the estimator.
- **Covariance check** lives with the Round 3 analysis code (it needs the true prices on pseudo windows), not in the Trader.

## Testing Decisions

- Good tests check external behaviour: orders returned for a given State, and Fair values and Filtered prices for given books. They don't check private attributes or the arithmetic of the Kalman step. Expected values come from literals, worked examples or the analysis's independently written numpy filter, never recomputed the Trader's way. Numeric checks use `np.testing.assert_allclose` with stated tolerances.
- **Seam 1, `Trader().run(state)`**, through bench's Trader import as the Round 2 trader tests do, with hand-built States:
  - Closed detection: a zero-volume Stock gets no orders; its ETFs still trade.
  - Takes: each level with Edge > 0, best first, at its price and size, clipped to the room; a limit other than 40 in `pos_limit` changes the sizes.
  - Quote gating at Offset 1, sized to the room left after Takes on each side.
  - The Trader file imports only the standard library and `datamodel`.
- **Seam 2, the Trader's Fair value step**, fed every tick of the Round 3 file in order:
  - Matches the analysis's numpy filter on the real GOOG, NVDA and ANT windows and on pseudo windows including ANT + GOOG together (`atol` 1e-9).
  - Onset: on a window's first Closed tick the prior equals the last Open Mid exactly. Reopen: on the first Open tick NAV uses the live Mid. Checked at GOOG 751/2001, ANT 2501/3751 and the NVDA 1501/1576 change inside the GOOG window.
  - Premium model on Open ticks, per ETF and per Half: normalised innovation sd within 0.9-1.1, lag-1 ACF within ±0.1.
  - Masked Open Stock (Closed made by zeroing its volumes), per Stock and per Half: error RMSE near 2 for ANT and GOOG and near 1.5 for NVDA, z sd near 1. This is the one test that exercises Closed-window behaviour on the Trader's own code path.
- **Prior art**: the Round 2 trader tests (hand-built States through `run`, static import checks), the Round 3 analysis tests (filter checks with literal tolerances).
- `just check` after every change; bench numbers are reported, not asserted.

## Out of Scope

- Hedge, Skew, Shade, exit rules and end-of-round flattening (priced or untested; off by the brief).
- Taking Stocks, Stock directional trading, noise-timing overlays, basket arbitrage or PLUS vs TRIO + NVDA as separate tactics (dead or inside NAV taking, per the brief's tactic menu).
- Refitting filter parameters online or on held-out.
- The PLUS estimator extensions (correlated-step prior, sizing by filter variance, filter noise in the DP), deferred in F-07.
- Logging or printing from the Trader.
- New bench features.
- Emailing the submission (the user does it).

## Held-out budget

At most three looks at held-out results over the whole effort, to limit overfitting:

1. v1's held-out bench result (the baseline).
2. One held-out check of the single combination of variants chosen on in-sample alone (λ steps, TRIO Offset 2, Quote price rule), against v1, under the keep rule. Every variant choice before this look uses in-sample numbers only.
3. The final ticket's `just bench --round 3 --attribution` run on the submitted `trader.py`.

The final ticket is a write-up that states the PnL of `trader.py` in both Halves (`just bench`), confirms 0 position-limit breaches in both Halves and a clean `just check`, and only then zips `trader.py` for submission.

## Further Notes

- Source of every default: the "Strategy brief (read first)" in the Round 3 notes and tickets A-01-A-10, F-01-F-08. Grilling changed two defaults: λ moved out of v1 into the first variant, and the covariance reset gained a truth-scored check.
- Bench Edge on Closed ticks is scored against the reset filter's NAV, so bench can't judge the covariance variant; only the truth-scored check can.
- The organisers return only the score, so diagnostics belong in tests, not in the Trader.
- Deadline Mon 8 Dec 17:00 UK: v1 with its tests first, so that a submittable file exists before any variant.
