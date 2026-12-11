# Round 3: hidden-stock filter and other council findings (7 Dec 2026)

Information and ideas only. Nothing here is an instruction. Probe numbers were produced by subagents in code and have not been reproduced by Claude Code; advisor numbers are reasoned estimates. Tags: [PROBE] measured by a subagent, [ADVISOR] reasoned estimate, [HYPOTHESIS], [UNKNOWN].

## 1. What the council covered and where it agreed

Question: where could edge come from beyond the 1.86M Feasible Ceiling (limit 40, displayed volumes)? Five advisors (Contrarian, First Principles, Expansionist, Outsider, Executor), five anonymised reviewers, and three data probes.

- All five advisors ranked the same idea first: a causal estimate of the Closed stock's hidden price, giving the ETFs a Fair value on dead-feed ticks. They described the 962k/1,026k Closed deduction as a missing estimator, not a physical loss.
- Points the advisors raised in common: the scored data may have different Closed windows, so the zero-volume rule rather than tick ranges was their preferred way to identify them; basket arbitrage, PLUS vs TRIO + NVDA and old Closed PLUS edge share one position and limit with ETF taking and would be double counted if added; the true limit and fill rule are unknown.
- Reviewers' blind spots: filter error is a random-walk error and persists across a window; only three closure events exist, so masked Open stretches give the statistical power; whether the scorer marks against the hidden NAV or ETF Mid is unknown; Open stocks' Mid changes correlate +0.12 to +0.21 and might serve as a prior; the gap to 3rd place (2,556,641 before Round 3) is large.
- Disagreement: advisor sizes for the filter ranged from 90-140k per half (Expansionist, after a 0.5 haircut) to 300-600k per half (First Principles, Outsider). Reviewers called the high end inflated; the probe's per-tick numbers sit nearer the high end for TRIO.


Source: LLM council run on 7 Dec 2026, five advisors, five anonymised reviewers, three data probes run by subagents. Everything below is information for Claude Code to check. Probe numbers were produced by subagents in code but have not been reproduced by Claude Code; advisor numbers are estimates. Tags: [PROBE] measured by a subagent, [ADVISOR] reasoned estimate, [HYPOTHESIS], [UNKNOWN].

## 2. Main finding: a hidden-state estimate of the Closed stock

- Observation: on Closed ticks the ETF Mids still track the stock's true hidden price. For a closed stock S, y_T = TRIO Mid - open stocks = S + eps_T and y_P = PLUS Mid - open stocks (with the 2*NVDA weight) = w*S + eps_P, where eps is the integer AR(1) Premium (phi about -0.8, innovation sd about 7.7 TRIO, 4.5 PLUS, innovation correlation +0.22). S is a random walk (step sd about 2.05). A negative-phi AR(1) averages out quickly, so its low-frequency noise is small (sd about 4) compared with 12.7 for one tick. [ADVISOR arithmetic, confirmed by PROBE]
- Why earlier tests did not see it: the closure test in notes.md used the raw one-tick ETF-implied value, which carries the full Premium. The "rebuilt" Fair value for PLUS on Closed ticks (TRIO + NVDA) carries TRIO's Premium (sd 12.3-12.8). No filter or smoother over the Closed window appears in the notes. [from notes.md]
- PROBE 1 (one subagent, joint Kalman filter on state (ANT, GOOG, NVDA, eps_T, eps_P), exact initialisation from the last Open tick, parameters cross-fitted across halves):
  - Pretending one Open stock is hidden over 500-tick windows (11 sliding windows plus one 1,249-tick window), est minus truth sd: ANT 2.13, GOOG 2.17, NVDA 1.55. Raw TRIO-implied 13.0, raw PLUS-implied 7.7 (NVDA 3.9), 2-tick average 2.6, EWMA 2.7-3.1. Bias about 0 after the first 5 ticks, z-score sd 1.00-1.02, no drift across a 1,249-tick window.
  - Fair error vs true NAV: TRIO 2.1 (ANT/GOOG hidden), 1.5 (NVDA hidden); PLUS 2.1 and 3.0. Current PLUS rebuild: 12.8.
  - Pseudo-Closed taking backtest (10 windows of 249 ticks, positions reset per window, limit 40, three levels, edge measured vs the true NAV): per-tick edge at k=2, TRIO 336-361 (benchmark with true NAV 354-369), PLUS 190-240 (benchmark 232-263). Retained fraction: TRIO 0.90-0.98, PLUS 0.75-0.91 (0.57-0.84 with NVDA hidden). Edge fell monotonically in k, so k=2 was the grid edge; k below 2 was not tested.
  - Real Closed windows, same rule at k=2, marked at the next ETF Mid (this mark includes Premium reversion): TRIO 806, 671 (GOOG), 642, 811 (ANT), 889 (GOOG+NVDA, 75 ticks); PLUS 457, 410, 504, 482, 479. Open benchmark at k=2: TRIO 867/825, PLUS 572/516.
  - Reopen check (filter value at the last closed tick vs the first reopen Mid): GOOG 995.0 vs 993, NVDA 1515.5 vs 1516, ANT 2203.7 vs 2203. Frozen prices were wrong by 63, 18 and 6. Three points only.
  - GOOG and NVDA closed together (ticks 1501-1575) is identifiable: posterior sd NVDA 2.4, GOOG 3.9 (pseudo test).
  - Not done by the probe: no standard errors on PnL, no k below 2, no fills beyond displayed volume, Gaussian approximation of the integer Premium, only 5 windows per half.
- Size arithmetic (mine, from the probe's per-tick edges; [HYPOTHESIS] until run inside the Feasible Ceiling DP): TRIO 336-361/tick x 1,250 Closed ticks is roughly 420-450k per half against 7k today; PLUS 190-240/tick is roughly 240-300k per half against a Closed figure in the old ceiling that is largely edge against a noisy rebuilt NAV. Added edge is roughly +1.2-1.4M over the round. The old 1.86M would move to roughly 2.9-3.2M. Advisors who sized this by haircutting the Open rate gave 90-140k per half (TRIO) and 50-90k (PLUS) [ADVISOR]; others gave 300-600k per half [ADVISOR]. The probe's per-tick numbers sit near the higher range for TRIO.
- Open questions: whether scored PnL is marked against the hidden NAV or against ETF Mid (the real-window MTM at the next ETF Mid is positive either way, but the closing mark at the end of the round is unknown) [UNKNOWN]; whether the scored data has the same windows [UNKNOWN]; whether Premium dynamics on Closed ticks match Open (the three reopen checks agree) [UNKNOWN]; filter error is a random-walk error, so a position held across a long window carries it [ADVISOR].
- Extensions suggested by advisors and reviewers, none tested: filter the NAV combination directly (for TRIO only ANT+GOOG+NVDA matters, so ANT+GOOG as one quantity is identifiable even if both are closed) [HYPOTHESIS]; use the +0.12 to +0.21 correlation of Open stocks' Mid changes as a prior on the Closed stock's step [HYPOTHESIS]; scale size by filter variance and be more careful at closure onset [ADVISOR]; inject filter noise into the Feasible Ceiling DP to get a robust lower bound [ADVISOR].

## 3. Limit sensitivity (PROBE 2, greedy taking at k=0 on the 2,500 all-Open ticks; Edge against NAV with displayed volume)

| limit L | TRIO | PLUS |
|---|---|---|
| 20 | 498k | 362k |
| 40 | 923k | 646k |
| 60 | 1,084k | 752k |
| 80 | 1,115k | 770k |
| 100 | 1,138k | 779k |
| 150 | 1,171k | 793k |

- k=0 was best at every L; any positive k lowered edge. The two limit interpretations (per tick, end of tick) gave identical results because no tick had both a takeable ask and a takeable bid.
- Marginal value of the 41st unit of limit: about 2% of edge, roughly 30k over both ETFs. Knee near 50-60.
- Share of takeable volume blocked at L=40: TRIO 31%, PLUS 29%.
- Inventory-aware thresholds (k + c*|pos|/L), tuned on one half and scored on the other: no gain (c=0 chosen, or a loss of 270).
- A shared gross limit of 40 across both ETFs: 914k vs 1,569k with separate limits (-42%); a shared net limit: 1,248k (-20%). Premium sd measured at 12.75 (TRIO) and 7.73 (PLUS), not 8.1 [PROBE; the notes use 8.1 for PLUS in one half].
- Greedy with a carried position on Open ticks gave TRIO 453k/470k and PLUS 344k/302k per half; note it can swing from +40 to -40 in one tick, which the notes' "limit lost from flat" rows do not.

## 4. Things the probes found that do not add edge (PROBE 3, Open ticks, both halves)

- Premium innovations: close to Gaussian-iid; squared-innovation ACF within +/-0.07; no variance regime (Levene on innovations p 0.14-0.96); tail fraction beyond 3 sd 0.3-0.7% vs 0.27%; no time trend.
- Non-linear reversion (stronger when the Premium is large): slopes flip between halves, cubic term t = -2.4 in one half only, no held-out R2 gain.
- Forecasting the next Premium: own lag gives held-out R2 0.63 (TRIO), 0.63-0.68 (PLUS). Adding the other ETF's Premium, PLUS - TRIO - NVDA, stock returns, AR(2) or book features changes R2 by -0.0014 to +0.0008.
- ETF book: best bid/ask fixed 5 (TRIO) or 2 (PLUS) from Mid, gaps 1; imbalance, depth and microprice correlate -0.05 to +0.04 with the Premium and flip sign across halves.
- Exit comparison (TRIO buys, k=4): crossing at h=1 +19.7/+20.3 per unit, h=2 -4.1/-4.0, h=3 +14.8/+16.4, h=4 -0.1/-0.3, h=5 +11.2/+14.6. Passive exit at NAV: fills about 10% at h=1 and 60-66% at h=2; +8.1/+9.3 at h=2. Per unit of inventory-time crossing at h=1 is about 4-6x better.

## 5. Smaller ideas raised by advisors (all [HYPOTHESIS]; sizes are advisor guesses)

- Fair = NAV + lambda * Premium for takes and quotes (lambda between 0 and -0.8): 10-20k per half.
- Quote offsets beyond 1, chosen per tick using the bot band (-8 to +5 around Mid): 10-25k per half. The MM ceiling used Offset 1 only.
- Reading the true limit and fill rule early in a live run (one order larger than displayed volume; a buy and a sell in the same tick). Worth 0 if the limit is 40; per probe 2, limit 60 is about +16-17% on each ETF. The cost of a rejected or void order is unknown.
- Advisor warnings: double-counting basket arbitrage, PLUS vs TRIO + NVDA and Closed PLUS on top of taking; hindsight NAV; windows that move in regenerated data (detect closure from zero volume).

## 6. Disputes left open

- Advisor sizes for the filter ranged from 90k to 600k per half. The probe's per-tick edge supports the upper half for TRIO, but it is edge against the true NAV on short windows with positions reset.
- Whether PLUS Closed edge in the old ceiling was phantom: advisors say mostly yes. The probe found the rebuilt PLUS Fair earns about -20 to +25 per tick against the true NAV, vs 190-240 for the filtered Fair.
