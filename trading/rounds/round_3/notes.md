# Round 3 notes

## Strategy brief (read first)

The strategy session reads this and nothing else to choose and build the Trader. Each row points at the section below (*in italics*) or the ticket holding the full numbers. The tickets are `.scratch/round-3-analysis/issues/NN` (A-NN) and `.scratch/round-3-filtered-price/issues/NN` (F-NN). The council docs are C1 = `Round3_council_notes.md` and C2 = `Round3_hidden_stock_filter_findings.md`. Numbers are in-sample / held-out, in ticks of Edge per Half at limit 40, unless labelled. Open = every Stock open; Closed = any Stock Closed.

### In one paragraph

Two ETFs carry the round: TRIO = ANT + GOOG + NVDA and PLUS = ANT + GOOG + 2 NVDA (published weights, no offset). Each ETF's Mid is its NAV plus an integer AR(1) Premium (phi about -0.8, sd 12.7 TRIO / 7.7 PLUS) that flips sign every tick. The Trader takes every displayed ETF level that beats Fair value (k = 0) and Quotes the rest of the room. Fair value is NAV, with each Closed Stock at its Filtered price (a Kalman filter over the ETF Mids). The limit binds, not the chances. The target is the new maximum Feasible Ceiling, **1,777,912 / 1,772,396** under the estimator. Nearly half of it is on Closed ticks, and the greedy floor already reaches 95% / 94% of it. The floor looks at no later tick, but its Quotes know each tick's Bot orders, so only its Takes are causal (Look 1). The Stocks add about 21k / 22k by market making.

### Target: the new maximum Feasible Ceiling (F-07)

The Feasible Ceiling is a DP over Takes and Quotes sharing one Position (limit 40, book priority applied, Fair value from the books up to the tick). It is not split by tactic: the tactic Ceilings below overlap and do not add. *Feasible Ceiling* (Summary) and *New maximum Feasible Ceiling* hold the waterfalls.

| product | under the estimator | truth-scored 5th-95th (point) | greedy floor | old Feasible (Closed deducted) |
|---|---|---|---|---|
| ANT | 8,494 / 4,528 | same | 8,466 / 4,518 | 8,494 / 4,528 |
| GOOG | 4,347 / 8,843 | same | 4,326 / 8,808 | 4,347 / 8,843 |
| NVDA | 8,344 / 8,930 | same | 8,306 / 8,898 | 8,344 / 8,930 |
| ETF_AI_TRIO | 1,040,262 / 1,059,004 (Closed part 509,119 / 507,759) | 1,036,460-1,040,988 (1,038,670) / 1,057,326-1,059,795 (1,058,566) | 995,538 / 1,008,323 | 531,143 / 551,245 |
| ETF_NVDA_PLUS | 716,466 / 691,091 (Closed part 326,631 / 351,375) | 703,523-710,181 (706,961) / 669,892-680,375 (675,309) | 677,768 / 638,826 | 389,835 / 339,716 |
| **all five** | **1,777,912 / 1,772,396** | **1,761,168-1,772,354 (1,766,816) / 1,749,520-1,762,471 (1,756,176)** | **1,694,403 / 1,669,373** | **942,163 / 913,262** |

- Over the round (both Halves): 3.55M under the estimator, 3.51-3.53M truth-scored and 3.36M greedy floor, against the old 1.86M. These are ceilings on Edge, not PnL: Inventory PnL comes on top, with either sign.
- **Bench reports capture against the ceiling under the estimator.** `just bench --round 3 --attribution --algo trading/rounds/round_3/trader.py` prints Edge / Feasible per product. Edge is measured against the same NAV, at the Filtered price on Closed ticks.
- The bar to clear is the greedy floor: 95.3% / 94.2% of the ceiling. Its Quote leg prices each Quote at the incoming Bot's own price, so that part is not causal (Look 1, ticket 03); the Takes part is, and v1 matches it. Look-ahead is worth the other 4.7% / 5.8%. A gap to the floor over 1% needs a named cause (CLAUDE.md) before any parameter is added.
- The baseline, the simulator example algo, captures -0.06% (*Baseline with attribution*).

### Tactic menu

The Ceilings are within a tick from flat at limit 40 (*Ceilings per tactic*, A-05), with the ETF Closed column at the Filtered price (F-07). Tactics on one product share its Position and Bot volume.

| product | tactic | Open | Closed | overlap | proved by |
|---|---|---|---|---|---|
| ANT, GOOG, NVDA | market making, Offset 1 | ANT 6,671 / 7,704; GOOG 8,060 / 7,164; NVDA 7,572 / 7,359 | another Stock's Closed ticks: ANT 7,178 / 0, GOOG 0 / 7,960, NVDA 6,935 / 7,728 | the only Stock tactic; book priority costs about a third (Bots fill the book's levels first) | A-04, A-05, A-06 |
| ETF_AI_TRIO | taking against NAV | 271,952 / 286,268 (54% / 55% lost to the limit) | 259,589 / 257,585 | shares the Position with TRIO market making; the largest tactic | A-05, A-08 (keep_1 +19.5 / +20.2), F-04 |
| ETF_AI_TRIO | market making | 120,218 / 119,341 | 109,875 / 111,578 | same Position as taking; shared limit 108,811 / 109,630 in the DP | A-04, A-05 |
| ETF_NVDA_PLUS | taking against NAV | 209,762 / 184,914 (52% / 52% lost) | 174,577 / 186,356 | shares the Position with PLUS market making and the PLUS volume of PLUS vs TRIO + NVDA | A-05, A-08 (keep_1 +12.6 / +12.1), F-04 |
| ETF_NVDA_PLUS | market making | 100,603 / 88,471 | 89,247 / 90,553 | same Position as taking; shared limit 100,627 / 96,557 in the DP | A-04, A-05 |
| both ETFs | Closed-tick taking on the Filtered price | - | DP Closed part, Takes and Quotes: TRIO 509,119 / 507,759, PLUS 326,631 / 351,375. Real windows, keep at h = 1: TRIO +20.36 / +19.14 a unit, PLUS +11.54 / +12.39 | the same taking and market making on Closed ticks, not a new tactic: Fair value changes, the rule does not | F-02-F-07 |
| ETF_NVDA_PLUS | PLUS vs TRIO + NVDA | 153,841 / 164,984 | 136,081 / 142,139 | the same PLUS volume as PLUS taking. On Closed ticks it is the PLUS rebuild, which keeps +1.6 / +1.8 a unit against the Filtered price's +11.5 / +12.4 (F-04). Inside NAV taking: not added | A-05, F-04 |
| ETF_AI_TRIO / ETF_NVDA_PLUS | basket arbitrage | TRIO 102,315 / 105,378; PLUS 15,576 / 10,622 (NVDA's weight 2 caps it at 20) | 0 / 0 (a Closed Stock has no volume) | an ETF Take plus a Hedge, paying the Stock spreads: taking with a priced Hedge (below), not added | A-05, A-09 |
| all | directional (scale only) | Stocks 78-83k each; TRIO 158,640 / 167,360; PLUS 219,440 / 236,400 | similar | perfect foresight, a loose bound; no signal exists | A-05 |

The following are dead, each with the test that killed it:

| tactic | killed by |
|---|---|
| Taking a Stock | no displayed level ever beats the Mid: taking Ceiling 0 / 0 (A-05) |
| Stock directional | 0 of 78 drift, ACF, VR and ADF tests hold (A-03, A-10) |
| Noise-timing overlay (AR forecast) | net of the exit spread, TRIO -20.9 / -18.5 a tick (holds negative), PLUS +0.4 / -2.9 (A-08) |
| Live Stocks against the ETF-implied value (closure signal) | NVDA marked at the next Mid: -80.6 / -83.2 a tick (A-09) |
| Trading a Closed Stock | zero volume on its book, 0 Bot rows on 2,575 Closed Stock ticks (A-03) |
| Stale NAV or the PLUS rebuild as Closed Fair value | the Filtered price beats both in both Halves (F-04): stale takes 12-38% of the units; the rebuild takes nothing on TRIO and keeps +1.6 / +1.8 on PLUS with h = 2 at -2.1 / -2.3 |
| Lead-lag, book imbalance, Bot periodicity | 0 of 12, 0 of 5 and 0 of 10 hold (A-10) |
| Fitted weights | same held-out Premium sd as the published ones: 12.85, 7.39 (A-10) |
| Smoothed ETF Mid as Fair value | Premium sd 14.5 / 15.0 against NAV's 12.7 / 12.8 (A-03) |

### Decisions handed to the Trader

Each row gives the default and the evidence for it. The Trader may change a default only under the CLAUDE.md keep rules: tune in-sample, and held-out `total_pnl` must not fall.

| decision | default | evidence |
|---|---|---|
| Fair value | Stocks: Mid. ETFs: NAV = weights × Stock Fair values, each Closed Stock at its Filtered price | NAV beats every comparator (A-03, F-04); published weights hold (fit 1.006 / 0.995 / 0.991 and 1.002 / 0.997 / 1.997); offset not significant (t -0.5 / 0.2) |
| Estimator | Kalman over the ETF Mids (`filtered_price` in `analysis.py`), parameters fitted in-sample and frozen. **phi TRIO -0.798, PLUS -0.828; Premium mean TRIO -0.175, PLUS +0.011; innovation sd TRIO 7.66, PLUS 4.53; innovation correlation +0.218; step sd ANT 2.06, GOOG 2.03, NVDA 1.99**. State: each Closed Stock (ANT + GOOG as one sum when both are Closed) plus the two Premiums. Start from the last Open Mid; when the Closed set changes, restart from the filter's own estimate | error sd 2.10 / 2.10 (ANT), 2.09 / 2.16 (GOOG), 1.48 / 1.55 (NVDA), z sd 0.98-1.03, flat out to 1,249 ticks (F-02, F-03); DP retained TRIO 0.997 / 0.999, PLUS 0.971 / 0.955 (F-03); wrong parameters move retained by at most 0.010 (F-05). The 2-tick mean (error sd 4.2) and raw implied (12.8) lose |
| k for Takes | **k = 0**: take every displayed level with Edge > 0 against Fair value, best first, within the room | a higher k only drops positive-Edge units: TRIO 1,338,845 / 1,385,436 at k = 0 falls to 1,181,990 / 1,221,201 at k = 4, PLUS 979,671 / 817,014 to 735,258 / 605,184 (F-03, filter-chosen, scored on the true NAV); C2 probe 2 found the same. No cost per trade exists to offset |
| λ (Fair = NAV + λ·Premium for the take decision) | **TRIO λ = -0.3, PLUS λ = -0.1**, on Open ticks | held-out take Edge against NAV +2.8% (483,661 vs 470,324) and +1.3% (305,771 vs 301,752), so it passes the Edge keep rule (F-06). A one-tick effect: keep 2 falls at every λ < 0. On Closed ticks (Premium = Mid - filtered NAV) and for Quotes it is untested: use λ = 0 there unless bench shows held-out does not fall |
| Exit | **no separate exit rule**: each tick the same rule takes and quotes against Fair value with the Position carried, so a Position comes back when the other side offers Edge | the greedy floor is this rule with each tick's Bot orders known before it quotes (Quotes at the Bot's own price) and reaches 95% / 94% of the ceiling (F-07). Take value comes on odd horizons: keep_1 TRIO +19.5 / +20.2, keep_2 +0.3 / -0.1, keep_3 +15.6 / +16.7 (A-08). Taking back at h = 1 always (the overlay's yardstick) gives up the exit spread (A-08). Passive exit at NAV (C2 §4: +8.1 / +9.3 at h = 2, 60-66% fills) is untested |
| Quote Offsets | **Offset 1 on every product, only on a side whose price has Edge > 0 against Fair value; the room left after Takes**. TRIO Offset 2 is a bench capture test | Offset 1 fills 0.15-0.18 of ticks a side everywhere (A-04). TRIO Offset 2 Edge vs NAV holds both sides (buy +2.90 / +1.80, sell +2.03 / +2.53) at fill 0.05-0.07; PLUS and Stock Offset 2 fill 0.002-0.02. The MM Ceiling prices each Bot order at its own price, so the Offset choice is a capture question, closed by bench capture against the ceiling, not by a new ceiling. C2 §5(ii) guessed 10-25k a Half |
| Hedge | **off** | priced (A-09): cost a unit round trip TRIO 12, PLUS 16. Variance removed at a 1-tick hold TRIO 0.02 / 0.02, PLUS 0.12 / 0.18; sd removed passes the cost only at 50-tick holds. Positions turn over within ticks under k = 0. Adopt only under the risk-control keep rule, on the Trader's own Inventory PnL |
| Stacking TRIO and PLUS | **trade both to their own limit of 40** | the limit is per product (round doc). The take rule's own sides stack only slightly: netting -0.04 / -0.08 on Premium changes, Premium change corr +0.27 / +0.21 (A-09) |
| Room within a tick | Takes first, best Edge first, then Quotes on what is left on each side: buy room = limit - Position, sell room = limit + Position | limit lost within a tick from flat: taking 52-55%, PLUS vs TRIO + NVDA 40-41%, market making 0% (A-05); the shared limit between Takes and Quotes costs 209,438 / 206,187 in the DP (F-07); book priority 27,616 / 28,175. Fills beyond the limit are clipped, not rejected (round doc) |
| Skew / Shade | **none** | C2 §3 probe: inventory-aware thresholds gained nothing (c = 0 chosen). Untested here; a risk control, so the keep rule applies |

### Rules the Trader must follow

- **Read the limit from the state** (`state.pos_limit[product]`), never hard-code 40. No Round 3 document states 40; it comes from the launch deck and the simulator (round doc). C2 §5(iii)'s live probe of the limit is dropped: the state gives it.
- **Detect Closed by the zero-volume rule** (zero volume at every level on both sides), never by tick ranges. The scored data comes from the same generator, so its closures can fall elsewhere. Never take or Quote a Closed Stock.
- **Handle one, two and three Stocks Closed.**
  - ANT and GOOG enter both ETFs only as their sum, so with both Closed, filter ANT + GOOG as one state: error sd 2.57 / 2.61, retained TRIO 0.983 / 0.987, PLUS 0.962 / 0.954.
  - With NVDA and another Stock Closed, filter both: retained TRIO 0.989-0.994, PLUS 0.888-0.929.
  - With all three Closed (NVDA and ANT + GOOG): TRIO 0.973 / 0.979, PLUS 0.909 / 0.865.
  - The real GOOG + NVDA window (1501-1575) takes 2,710 TRIO units at +24.6 and 3,375 PLUS units at +12.5 (F-05).
  - `closed_filter` in `analysis.py` asserts against ANT + GOOG and only `filtered_price` handles it, so the Trader must not copy that assert.
- **Standalone single file**: standard library plus `from datamodel import Order`, no numpy. The Kalman step is at most a 4-state update with a 2×2 innovation inverse, written out by hand.
- **Constant time per tick**: keep only the filter state (estimate, covariance), the last Mids and the Positions; never recompute over the history.
- **Bench**: report in-sample and held-out `total_pnl`, breaches (0 in both), and capture % against the ceiling under the estimator per product (CLAUDE.md).

### Open unknowns

| unknown | what would settle it |
|---|---|
| Where the scored file's closures fall, or whether it has any | Nothing before scoring. The method does not depend on it: every window length 49-1,249, the first 20 ticks after onset, one to three Stocks Closed, and parameters off by phi ±0.1 or sd ×0.7 / ×1.5 all keep 0.86-1.00 of the true-NAV Edge (F-05). With no closures, the Closed half of the ceiling is simply absent |
| The scored limit | read from the state at run time |
| λ on Closed ticks and for Quotes | a bench run of the Trader with λ ≠ 0 there against λ = 0, under the Edge keep rule |
| Quote Offset 2 on TRIO, passive exits | bench capture against the ceiling under the estimator |
| PLUS's estimator gap (2.9% / 4.5% of the true-NAV DP, at most 9,505 / 15,782) | the deferred extensions (correlated-step prior, sizing by filter variance, filter noise in the DP), only if the deadline allows (F-07) |
| Per-iteration time limit, allowed imports | not stated; covered by the standalone, constant-time rules |
| Final mark | not open: PnL = cash + Positions at each product's final Mid (round doc). A Position held at the end carries the ETF Premium (sd 12.7 TRIO, 7.7 PLUS a unit) on top of NAV |

### Council ledger

Every claim, idea, sizing and warning in C1 §3-§7 and C2 §1-§6 gets a row; C1 §1-§2 and §8 are context, and §2's file facts are in the re-check group. Verdicts:
Each row gets one of six verdicts:
- holds: our numbers agree.
- fails: they don't.
- priced: measured as a cost against what it removes.
- dropped: not pursued, with the reason.
- moved to Trader: a capture question for bench.
- untested: not measured here.

**C1 §2-§3, the 47-claim re-check (A-10, *Council claims re-checked*): 32 hold.**

| group | claims | verdict | do not trust |
|---|---|---|---|
| File description (§2) | shape, products, spreads 4 / 10, first Mids, ranges, fixed ladder, depth 19 / 96 | holds | top-of-book mean "17" (ours 19.0) |
| Stocks (§3.1) | random walks: sd 1.8-2.1, lag-1 ~0, VR(10) ~1 | holds | return correlations "0.1-0.17" (ours up to 0.214) |
| Closed windows (§3.1) | GOOG 751-2000 frozen 930 then +63, ANT 2501-3750 frozen 2209, NVDA 1501-1575, half the ticks; TRIO and PLUS share the ANT-window error | holds | the implied GOOG path (one point 10 off), the ANT block means (ours -13.9, -3.8, -18.2, -12.3), "true ANT about 20 lower" (ours -12.0) |
| ETF identity (§3.2) | NAV 4500 / 6000 at tick 1, PLUS - TRIO = NVDA (sd 13), PLUS - TRIO - NVDA ~0.2 flat, level regressions unstable, integer Premiums, unmasked offset +1.8 / +2.0 as a file mean | holds | 10-tick difference regressions (PLUS GOOG 0.44 ± 0.12), masked offset "-4.8" (ours -0.17 / +0.08) |
| ETF noise, CHAIR (§3.3) | TRIO Mid-change sd 24, lag-1 -0.87 / -0.78, VR(10) 0.08 / 0.18, "deviation from a 21-tick centred rolling median" 14 / 11, no parity, lead-lag and imbalance ~0 | holds | - |
| ETF noise, ADVISOR (§3.3) | TRIO ACF on ticks 0-750, 0.26 change correlation, noise uncorrelated with Stock moves | holds | AR(2) and "lag-1 ~0 / lag-2 +0.77", the even-lag ACFs, innovation sd 10.5 / 6.5 (ours 7.7 / 4.5), AR(4) R² 0.47 / 0.57 and "60% / 70% predictable" (ours 0.630 / 0.627), level correlation 0.6 (ours 0.26 / 0.21), the sign flip (a stale-NAV artefact) |

**C1 §4, measured trade results** (council PnL not reproduced; compared with our Ceilings):

| claim | ours | verdict | for the Trader |
|---|---|---|---|
| Crude TRIO Premium test, k 10-40, +5 to +14 a unit, look-ahead weights | published weights hold; k = 0 beats any k > 0 (F-03) | dropped: superseded by k = 0 and the published weights | k = 0 |
| Own-Mid trailing-20 deviation, +23 to +34 a unit TRIO | the smoothed Mid is a worse Fair value than NAV: Premium sd 14.5 / 15.0 against 12.7 / 12.8 (A-03) | fails | NAV |
| Premium flip against pinned NAV, EWMA half-life 5 baseline, +24.8 TRIO / +21.7 PLUS a unit | NAV needs no baseline (offset t -0.5 / 0.2); take keep_1 +19.5 / +20.2 TRIO, +12.6 / +12.1 PLUS (A-08) | holds (size); the baseline is unneeded | NAV, no EWMA |
| Executor backtest, k = 10, caps 20-100: TRIO 124k-663k, PLUS 56k-246k a Half; level-1 volume binds | at 40 with Takes and Quotes: TRIO 1,040,262 / 1,059,004, PLUS 716,466 / 691,091 under the estimator; the limit, not volume, binds (52-55% lost) | dropped: superseded by the Feasible Ceiling (its method holds: displayed volume, Closed masked) | read the limit; Takes and Quotes share it |
| Stack TRIO + PLUS 826k / 874k at cap 100, independent limits | limits are per product; both ETFs 1,756,728 / 1,750,095 under the estimator at 40 | dropped: superseded at the per-product limit | trade both |
| Unmasked 971k / 1.02M partly stale-NAV; stale GOOG unfillable | stale NAV inflates PLUS's Closed taking Ceiling to 1,585,078 against 174,577 filtered; a Closed book has 0 volume | holds | never use stale NAV |
| Contrarian PLUS +8 / +11 a unit at dev 25 / 35; corr(deviation, next change) -0.70 TRIO, -0.40 PLUS | not measured; the smoothed Mid loses to NAV as a Fair value (A-03) | untested | NAV |
| Contrarian slow baseline (half-life 200): +10 TRIO / +5 PLUS a unit | not measured; NAV needs no baseline | untested | NAV, no EWMA |
| Executor k = 20: +40-43 (TRIO) / +32 (PLUS) a unit, totals cut 2.5x; k = 30 too thin | k = 0 maximises total Edge (F-03) | dropped: superseded by k = 0 | k = 0 |
| Expansionist level 1 alone: 6.4 / 5.7 a unit a tick, ~57k per unit of limit | not measured | untested | - |
| Expansionist hindsight take ceiling ~4.8M, causal AR(4) flip | raw, no limit: 2,419,422 / 2,414,655 (Takes and Quotes, every tick); the overlay fails net of the exit spread (A-08) | dropped: superseded by the raw ceiling; the AR(4) timing fails | no AR timing |
| Prize ranges by limit (0.4M to 8M), Executor's 0.85M a half-file | Feasible at 40: 1.78M / 1.77M a Half under the estimator, greedy floor 1.69M / 1.67M | dropped: superseded by the Feasible Ceiling | target the ceiling above |
| First Principles "flip every tick" ~100k per unit of limit | not computed | untested (the Feasible Ceiling replaces it) | - |

**C1 §5, ideas** (A-10, *Opportunity checklist*):

| idea | verdict | for the Trader |
|---|---|---|
| 1 Depth-aware taking around NAV | holds: the largest tactic, TRIO 271,952 / 286,268, PLUS 209,762 / 184,914 Open | core: k = 0, every level |
| 2 Noise-timing overlay | fails net of the exit spread (TRIO -20.9 / -18.5 a tick); only λ's one-tick part survives (F-06) | λ TRIO -0.3, PLUS -0.1 |
| 3 Passive makers on the ETFs | holds: TRIO 120,218 / 119,341, PLUS 100,603 / 88,471; Bots do fill Quotes | Quote the room left after Takes |
| 3a Passive makers add +30% to +50% on top of taking (an advisor's guess) | holds as a ratio of Ceilings: market making is 42-44% (TRIO) and 48% (PLUS) of the taking Ceiling, but the two share the limit (shared limit 209,438 / 206,187 in the DP) | Quote the room left after Takes |
| 4 Fast vs slow baseline, exit rule | facts: NAV beats the smoothed Mid; value at h = 1 and 3, ~0 at h = 2 | no baseline; no separate exit |
| 5 Generic Closed flag | holds and needed; the council's "rebuild from PLUS - TRIO or stand down" loses to the Filtered price (F-04) | zero-volume rule + Filtered price |
| 6 Stacking TRIO and PLUS | priced: same-sign books stack (netting -0.25 / -0.18), the take rule's sides -0.04 / -0.08 | both at their own 40 |
| 7 "Hedged inventory" (a Hedge of the ETF Position) | priced: removes 2% (TRIO) to 18% (PLUS) of the variance at h = 1 for a 12-16 cost; pays only at 50-tick holds | off |
| 8 PLUS vs TRIO + NVDA | holds on its own line (153,841 / 164,984) but uses the PLUS volume of PLUS taking; inside NAV taking | not a separate tactic |
| 9 Closure information as a signal | holds on the ETFs through the Filtered price (Closed part 835,749 / 859,134); fails on live Stocks (-80.6 / -83.2 a tick) | ETFs only |
| 10 Generator structure | constants found (spreads 4 / 10, gaps 1, integer Mids and Premiums); no repeating path | fixed book geometry, nothing to exploit |
| 11 Dead ideas | still dead: lead-lag, imbalance, GOOG shock (it is the reopening), Stock directional, fitted weights | none |

**C1 §6, disputes:**

| dispute | settled by | answer |
|---|---|---|
| Size of the prize | F-07 | 1.78M / 1.77M a Half under the estimator at 40 |
| Form of the noise | A-08 | AR(1), phi -0.80 to -0.83, BIC picks p = 1; no sign flip on Open ticks |
| Fast vs slow baseline | A-03, A-08 | neither: NAV, no offset |
| TRIO and PLUS noise independent or shared | A-08 | weakly shared: +0.26 / +0.21 in levels and changes alike; the 0.6 fails |
| NAV offset +1.8 or -4.8 | A-10 | neither on Open ticks: -0.17 / +0.08 (TRIO), not significant |
| An ETF Fair value beyond NAV | A-03, A-10, C2 §4 | none found: Premium mean 0, book features and imbalance predict nothing |

**C1 §7, risks:**

| risk | how it is handled |
|---|---|
| One file, thresholds chosen on it | Halves: tune in-sample only; filter parameters frozen from in-sample; k and λ chosen in-sample, kept only if held-out does not fall |
| Limits, fill rules, time limit unknown | limit read from the state; fill rules read from the engine (Takes first in order, rest this tick only, clipped at the limit); constant time per tick |
| Regenerated data (windows, seed, offsets) | zero-volume rule, never tick ranges; F-05 stress; published weights, no fitted offset |
| Mid-based or non-causal backtests | Edge at Fill prices against Fair value from the books up to the tick; the greedy floor looks at no later tick, but its Quotes know the tick's Bot orders, so only its Takes are causal (Look 1) |
| Cost of recycling the Position | the limit lost within a tick (52-55%) and the shared limit (209k / 206k) are in the DP |
| Advisor figures not like for like | A-10 re-checked each claim under one rule |

**C2 §1-§2, the filter and its probes:**

| claim | ours | verdict | for the Trader |
|---|---|---|---|
| All advisors: a causal estimate of the Closed Stock is the first idea; the Closed deduction is a missing estimator | Closed ticks add 835,749 / 859,134 to the Feasible Ceiling (F-07) | holds | Filtered price |
| The old Closed deduction is 962k / 1,026k | 962,549 / 1,025,938 (A-06) | holds | replaced by the Filtered price (F-07) |
| Detect closures by zero volume, not tick ranges | adopted (A-03) | holds | rule |
| Basket arbitrage, PLUS vs TRIO + NVDA and Closed PLUS edge share one Position with taking | the Feasible Ceiling counts each unit once; those lines are reported apart | holds | do not add them |
| Reviewers: filter error is a random walk and persists across a window | error sd flat at 2.0-2.2 (ANT, GOOG) and 1.4-1.6 (NVDA) over 1,249 ticks (F-03) | holds: it persists, but does not grow | no size taper needed for window length |
| Reviewers: only three closures, so use pseudo windows | 15 pseudo cases a Half, plus 75-case stress (F-03, F-05) | holds | - |
| Reviewers: scored against the true NAV or the ETF Mid? | final Mid (round doc) | holds: the Mid | end-of-round Positions carry the Premium |
| Reviewers: Open Stocks' Mid-change correlation +0.12 to +0.21 as a prior | correlation holds (A-10); the prior is not built | untested (deferred, F-07) | - |
| Observation model: ETF Mid less Open Stocks = Closed Stock + AR(1) Premium; phi -0.8, sd 7.7 / 4.5, corr +0.22, step 2.05 | phi -0.798 / -0.828, sd 7.66 / 4.53, corr +0.218, step 2.06 / 2.03 / 1.99 (F-02) | holds | the frozen parameters |
| Earlier tests used the raw one-tick implied value, and the PLUS rebuild carries TRIO's Premium | raw implied and PLUS rebuild are one Fair value (max diff 0, F-04); root-mean-square error over every pseudo-Closed tick, raw 12.82 / 13.00 against the Kalman's 1.91 / 1.96 (F-02) | holds | Kalman, not raw |
| Probe 1: est - truth sd ANT 2.13, GOOG 2.17, NVDA 1.55; z sd 1.00-1.02 | 2.10 / 2.10, 2.09 / 2.16, 1.48 / 1.55; z 0.98-1.03 | holds | - |
| Probe 1: 2-tick average error 2.6; EWMA 2.7-3.1 | 2-tick mean 4.18-4.43 (F-02); EWMA not run | fails (2-tick); EWMA untested | Kalman |
| Probe 1: the AR(1) Premium's low-frequency noise sd about 4 | the 2-tick mean's error sd is 4.2-4.4 (F-02), about this | holds | - |
| Probe 1: Fair error against true NAV TRIO 2.1 / 1.5, PLUS 2.1 / 3.0; PLUS rebuild 12.8 | not measured as NAV error; the Stock error sd × weight gives the same (2.1, 1.5; PLUS NVDA 2 × 1.5 = 3.0) | untested (consistent by arithmetic) | - |
| Probe 1: pseudo retained TRIO 0.90-0.98, PLUS 0.75-0.91 (0.57-0.84 NVDA hidden) | TRIO 0.997 / 0.999, PLUS 0.971 / 0.955 (NVDA pseudo-Closed 0.942 / 0.906) (F-03) | holds, above the council's range | - |
| Probe 1: real windows per Closed tick TRIO 642-889, PLUS 410-504 | TRIO 807 / 809, PLUS 503 / 566 (F-04) | holds (PLUS held-out above) | - |
| Probe 1: reopen GOOG 995.0 vs 993, NVDA 1515.5 vs 1516, ANT 2203.7 vs 2203 | +2.04 (z +0.69), -0.68 (z -0.22), +0.67 (z +0.23) (F-04) | holds | - |
| Probe 1: Open benchmark at k = 2, TRIO 867 / 825, PLUS 572 / 516 a tick | k = 0 is kept (F-03); the Open Feasible a tick is TRIO 425 / 441, PLUS 312 / 272 (Takes and Quotes, after the limit) | dropped: superseded by k = 0 | - |
| Probe 1: posterior sd with GOOG + NVDA Closed, NVDA 2.4, GOOG 3.9 | pseudo GOOG + NVDA error sd: GOOG 3.88 / 3.97, NVDA 2.31 / 2.37 (F-05) | holds | - |
| Probe 1: GOOG + NVDA Closed together is identifiable | real window: TRIO 2,710 units at +24.6, PLUS 3,375 at +12.5; pseudo retained 0.888-0.994 (F-05) | holds | filter both |
| Probe 1 not done: standard errors, k < 2 | bootstrap intervals over cases; k 0-4 swept, k = 0 chosen (F-03) | holds: now done | k = 0 |
| Probe 1 not done: Gaussian approximation of the integer Premium, only 5 windows a Half | ours shares both: a Gaussian Kalman and 5 windows a Half (F-03); stress adds 75-case windows and wrong parameters (F-05) | untested (a shared limitation; the stress results bound it) | - |
| Size: +1.2-1.4M over the round, 1.86M → 2.9-3.2M; advisors 90-600k a half | 1.86M → 3.55M under the estimator, 3.51-3.53M truth-scored (F-07) | direction holds; the council's range is too low | target the new ceiling |
| Open: Premium dynamics on Closed ticks match Open | Premium against filtered NAV on Closed ticks sd 12.4 / 12.0 (TRIO), 7.1 / 7.4 (PLUS), as on Open ticks; three reopens inside one sd | holds | same filter, same λ question |
| Extension: filter ANT + GOOG as one quantity | built: error 2.57 / 2.61, retained TRIO 0.983 / 0.987, PLUS 0.962 / 0.954 (F-05) | holds | required when both are Closed |
| Extensions: correlated-step prior, size by filter variance, filter noise in the DP | TRIO gap 0.3% / 0.1%, PLUS 2.9% / 4.5% (at most 9,505 / 15,782) (F-07) | dropped for now: deferred to the deadline | revive for PLUS only if time allows |

**C2 §3, limit sensitivity: dropped.** The limit is read from the state and no live run is planned. Its facts, for the record:

| claim | ours | verdict |
|---|---|---|
| Greedy k = 0 at L = 20-150, 923k TRIO / 646k PLUS at 40 (all-Open ticks, from flat) | k = 0 best (F-03); our Open taking Ceilings are 271,952 / 286,268 and 209,762 / 184,914 a Half | holds (k); totals untested |
| The two limit interpretations (per tick, end of tick) give identical results | not run; our DP binds only the end Position (F-07) | untested | Takes kept inside the limit as they are sent |
| Greedy with a carried Position on Open ticks: TRIO 453k / 470k, PLUS 344k / 302k a Half (Takes only) | our greedy floor on Open ticks with Takes and Quotes: TRIO 512,135 / 527,760, PLUS 379,204 / 329,610 (A-06) | untested (not like for like: ours adds Quotes) | - |
| Marginal 41st unit ~2%, knee near 50-60; limit 60 about +16-17% | not measured | untested (moot at the state's limit) |
| 31% / 29% of takeable volume blocked at 40 | our within-tick loss is 52-55% of Edge, a different measure | untested (not like for like) |
| "Inventory-aware thresholds" (k rising with \|Position\|): no gain | not measured | untested; Skew / Shade off by default |
| Shared gross limit -42%, net -20% | the limit is per product (round doc) | dropped: limits are per product |
| Premium sd 12.75 / 7.73, not 8.1 | 12.7 / 12.8, 8.1 / 7.4 per Half | holds; 8.1 is the in-sample Half |
| Greedy can swing +40 to -40 in one tick | the DP binds only the end Position: an upper bound (F-07) | holds; the Trader's order of Takes keeps it inside the limit |

**C2 §4, things that add no edge:**

| claim | ours | verdict |
|---|---|---|
| Premium innovations near-Gaussian iid, no variance regime | AR(1) fits, BIC picks p = 1 (A-08); squared-innovation ACF and Levene not run | untested (consistent) |
| Non-linear reversion: no held-out gain | not run | untested |
| Next-Premium forecast: own lag R² 0.63; extra features add ≤ 0.0014 | AR(1) held-out 0.630 / 0.627, higher orders add ≤ 0.003 (A-08); lead-lag, imbalance 0 (A-10) | holds |
| ETF book fixed 5 / 2 from the Mid, gaps 1; book features flip sign | spreads 10 / 4, gaps 1 every tick; imbalance 0 of 5 (A-08, A-10) | holds |
| Exit: crossing at h = 1 +19.7 / +20.3, h = 2 ~-4, h = 3 +14.8 / +16.4 (TRIO, k = 4) | keep_1 +19.5 / +20.2, keep_2 +0.3 / -0.1, keep_3 +15.6 / +16.7 (A-08, k = 0) | holds (h = 2 ~0 rather than -4) |
| Passive exit at NAV: +8.1 / +9.3 at h = 2, fills 10% / 60-66% | not run | untested; no exit rule by default |

**C2 §5, smaller ideas and warnings:**

| idea | verdict | for the Trader |
|---|---|---|
| (i) Fair = NAV + λ·Premium, 10-20k a Half | holds and priced: TRIO λ = -0.3 held-out +13,337 (+2.8%), PLUS λ = -0.1 +4,019 (+1.3%) on Open ticks (F-06) | λ TRIO -0.3, PLUS -0.1 |
| (ii) Quote Offsets beyond 1, 10-25k a Half | moved to Trader: TRIO Offset 2 has Edge on both sides at fill 0.05-0.07 (A-04); others barely fill | bench capture test |
| (iii) Read the limit and fill rule in a live run | dropped: the state gives the limit; the engine source gives the fill rule | read `state.pos_limit` |
| Warning: double counting basket arbitrage, PLUS vs TRIO + NVDA, Closed PLUS on top of taking | holds: reported apart, never added | one rule per ETF |
| Warning: hindsight NAV | holds: the filter is causal with parameters frozen from in-sample; the DP's Fair value uses the books up to the tick | same in the Trader |
| Warning: windows move in regenerated data | holds | zero-volume rule |

**C2 §6, disputes:**

| dispute | answer |
|---|---|
| Filter size, 90k-600k a half | 835,749 / 859,134 a Half of Closed-tick ceiling (TRIO 509,119 / 507,759, PLUS 326,631 / 351,375): above the top of the range (F-07) |
| Was PLUS's old Closed edge phantom? | yes: the rebuild keeps +1.6 / +1.8 a unit against the Filtered price's +11.5 / +12.4 (F-04) |

## Summary (round-3-analysis stop point)

Hand-written from the generated block below (`just analyse 3`) and the ticket sections; every pair of numbers is in-sample / held-out unless labelled. Open = every Stock open; Closed = any Stock Closed. Ticks with any Stock Closed: 1,250 / 1,250 (GOOG 751-2000 and NVDA 1501-1575 in-sample, ANT 2501-3750 held-out). 497 tests, 91 hold in both Halves. Updated for the Filtered price (filtered-price tickets 01-07): on Closed ticks NAV uses the Filtered price, and the Feasible Ceiling counts Closed ticks. Verdict and numbers in "Filtered price for Closed Stocks" below. No strategy yet.

### Per product

| product | behaviour | Fair value (Open; Closed after the full stop) | tactics the evidence supports |
|---|---|---|---|
| ANT | Random walk: lag-1 ACF +0.017 / -0.005, VR(10) 1.07 / 1.06 (no \|z\| above 1.5), no drift (t 2.0 / 0.6). Spread always 4, levels 1 apart, best level always 2 off the Mid. Closed 2501-3750 held-out, frozen at 2209, reopened -6 (9 off the ETF-implied value) | Mid. Closed: not tradeable (Bots never trade a Closed Stock: 0 Bot rows on 2,575 Closed ticks over all Stocks); its Fair value inside NAV is the Filtered price (error sd 2.10 / 2.10 on pseudo windows; reopen +0.67, z +0.23) | **Market making.** Offset 1 fills 0.155-0.175 of ticks a side at 1 tick of Edge: +3.80 / +4.15 Edge per Open tick, keep +3.76 / +1.56 (no keep holds). Offset 2 earns 0.05 a tick. No taking (no displayed level ever beats the Mid: Ceiling 0). No directional (0 of 78 Stock dynamics tests hold) |
| GOOG | Same as ANT: lag-1 -0.009 / -0.025, VR(10) 1.15 / 0.98 (z 1.5 / -0.3), no drift (t 0.2 / -1.0). Closed 751-2000 in-sample, frozen at 930, reopened +63 at 993: the value the ETFs had priced (miss vs implied -10) | Mid. Closed: Filtered price inside NAV (error sd 2.09 / 2.16; reopen +2.04, z +0.69) | **Market making.** Offset 1: +4.20 / +4.06 per Open tick, keep +4.84 / +4.11 (not holding). No taking, no directional |
| NVDA | Same: lag-1 +0.018 / -0.004, VR(10) 1.03 / 1.06, no drift (t -0.4 / 1.4). Closed 1501-1575 in-sample (75 ticks), reopened +18 (miss +8) | Mid. Closed: Filtered price inside NAV (error sd 1.48 / 1.55; reopen -0.68, z -0.22) | **Market making.** Offset 1: +4.09 / +4.09 per Open tick, keep +3.59 / +4.06 (not holding). No taking, no directional |
| ETF_AI_TRIO | Mid = NAV + Premium; NAV = ANT + GOOG + NVDA (published weights; the in-sample fit lands on them, 1.006 / 0.995 / 0.991). Premium is integer AR(1): phi -0.798 / -0.795 (t -46), sd 12.7 / 12.8, half-life 3.1 / 3.0 ticks, no offset (t -0.5 / 0.2), flips sign each tick. Mid lag-1 ACF -0.866 / -0.870, VR(10) 0.08 / 0.08. Spread always 10 | Rebuilt NAV (= stale on Open ticks). Closed: **NAV at the Filtered price** (Premium sd 12.4 / 12.0, as on Open ticks). Comparators: rebuilt NAV is TRIO's own Mid (no independent Fair value); stale drifts (Premium mean +19.4 / -12.0, sd 38.9 / 18.3); smoothed Mid is noisier than NAV on Open ticks (Premium sd 14.5 / 15.0 vs 12.7 / 12.8) | **Taking against NAV, the largest tactic.** Ceiling (Open) 271,952 / 286,268, 54% / 55% lost to the limit within a tick. Take at the touch keep_1 +19.5 / +20.2 (t 36 / 38), keep_2 ~0, keep_3 +15.6 / +16.7. **Market making** inside the 10-wide book: Ceiling 120,218 / 119,341; Edge vs NAV holds at Offset 1 buy (+1.14 / +0.98) and Offset 2 both sides; no keep holds. Bots ignore NAV (slope 0.00). **Basket arbitrage** 102,315 / 105,378 apart |
| ETF_NVDA_PLUS | NAV = ANT + GOOG + 2 NVDA (fit 1.002 / 0.997 / 1.997). Premium AR(1) phi -0.828 / -0.794, sd 8.1 / 7.4, half-life 3.7 / 3.0, no offset. Mid lag-1 ACF -0.783 / -0.775, VR(10) 0.18 / 0.19. Spread always 4. PLUS - TRIO - NVDA mean +0.18 / +0.06, sd 13.1 / 13.4 | Rebuilt NAV. Closed: **NAV at the Filtered price** (Premium sd 7.1 / 7.4, as on Open ticks). Comparators: rebuilt = TRIO + NVDA (Premium mean -0.05 / +0.20, sd 12.3 / 12.5: carries TRIO's Premium); stale drifts (+19.8 / -11.8, sd 38.5 / 15.6); smoothed sd 14.4 / 14.2 | **Taking against NAV.** Ceiling (Open) 209,762 / 184,914, 52% / 52% lost to the limit. Closed, rebuilt 362,921 / 389,461, which is the same PLUS volume as PLUS vs TRIO + NVDA. keep_1 +12.6 / +12.1 (t 34). **Market making:** Ceiling 100,603 / 88,471; Edge vs NAV holds only at Offset 1 sell (+1.73 / +1.51); no keep holds. **PLUS vs TRIO + NVDA** on its own line: 153,841 / 164,984 Open, 136,081 / 142,139 Closed. Basket arbitrage only 15,576 / 10,622 (NVDA's weight 2 caps it at 20) |

Bots: every product's Bots trade in a fixed band of -8 to +5 around the Mid, mean -1 tick of Edge to a Quote at their own price (holds on all 10 product-sides). Edge at the Bot's price is positive on 18-21% of Stock orders, 31-33% of TRIO's, 43-44% of PLUS's.

### Ceilings (Edge in ticks per Half, limit 40, against the chosen Fair value)

Open = every Stock open. Closed = any Stock Closed (for a Stock, its own closure zeroes it). ETF Closed rows: the Filtered price (NAV at the Filtered price, filtered-price ticket 07) is the Fair value; rebuilt and stale (in brackets) are kept as comparators. Stale inflates every Closed ETF Ceiling and is not a real prize; rebuilt TRIO is 0 by construction and rebuilt PLUS carries TRIO's Premium. Stocks' Closed rows are the other Stocks' Closed ticks (a Stock's own closure zeroes it), so one value.

| product | tactic | Open | Closed: Filtered price | Closed: rebuilt (stale) |
|---|---|---|---|---|
| ANT | market making | 6,671 / 7,704 | 7,178 / 0 | same |
| GOOG | market making | 8,060 / 7,164 | 0 / 7,960 | same |
| NVDA | market making | 7,572 / 7,359 | 6,935 / 7,728 | same |
| Stocks | taking | 0 / 0 | 0 / 0 | same |
| ETF_AI_TRIO | taking | 271,952 / 286,268 | **259,589 / 257,585** | 0 / 0 (1,474,560 / 633,341) |
| ETF_AI_TRIO | market making | 120,218 / 119,341 | **109,875 / 111,578** | 7,736 / 6,728 (415,174 / 215,028) |
| ETF_AI_TRIO | basket arbitrage | 102,315 / 105,378 | 0 / 0 (no Fair value; a Closed leg has no volume) | 0 / 0 |
| ETF_NVDA_PLUS | taking | 209,762 / 184,914 | **174,577 / 186,356** | 362,921 / 389,461 (1,585,078 / 658,496) |
| ETF_NVDA_PLUS | market making | 100,603 / 88,471 | **89,247 / 90,553** | 155,351 / 158,107 (588,280 / 257,085) |
| ETF_NVDA_PLUS | basket arbitrage | 15,576 / 10,622 | 0 / 0 | 0 / 0 |
| ETF_NVDA_PLUS | PLUS vs TRIO + NVDA | 153,841 / 164,984 | 136,081 / 142,139 (no Fair value) | 136,081 / 142,139 |
| all | directional (scale only) | Stocks 78-83k each; TRIO 158,640 / 167,360; PLUS 219,440 / 236,400 | TRIO 158,446 / 158,288; PLUS 222,636 / 219,599 | rebuilt TRIO and PLUS ~0.93-0.97M track TRIO's Mid noise, not value |

- With the Filtered price, a Closed tick offers the ETFs about what an Open tick does: TRIO taking 95% / 90% of its Open Ceiling, PLUS 83% / 101%; market making 91% / 93% and 89% / 102%.
- Limit lost within one tick from flat: taking 52-55%, basket arbitrage 19-35%, PLUS vs TRIO + NVDA 40-41%, market making 0%.
- Tactics on one product share its Position and Bot volume: the rows overlap and do not add. The Feasible Ceiling below counts each unit once.
- Baseline, the simulator example algo: +33,555 / +14,425, 0 breaches, all of it Inventory PnL from sitting at +40 everywhere; its Edge is -555 / -560 (-0.06% / -0.06% of the Feasible Ceiling).

### Feasible Ceiling (Edge in ticks per Half, limit 40)

Dynamic-programming optimum over Position -40 to +40, Takes at displayed prices and Quotes on Bot volume sharing one Position, Fair value from that tick's book. The deduction "volume beyond the 3 displayed levels or Bot volume" is 0 on every row and is left out.

| product | raw | − Closed | − limit per tactic | − shared limit | − book priority | **Feasible** | greedy floor | look-ahead |
|---|---|---|---|---|---|---|---|---|
| ANT | 13,849 / 7,704 | 0 / 0 | 1,055 / 667 | 0 / 0 | 4,300 / 2,509 | **8,494 / 4,528** | 8,466 / 4,518 | 28 / 10 |
| GOOG | 8,060 / 15,124 | 0 / 0 | 935 / 1,396 | 0 / 0 | 2,778 / 4,885 | **4,347 / 8,843** | 4,326 / 8,808 | 21 / 35 |
| NVDA | 14,507 / 15,087 | 0 / 0 | 1,626 / 1,327 | 0 / 0 | 4,537 / 4,830 | **8,344 / 8,930** | 8,306 / 8,898 | 38 / 32 |
| ETF_AI_TRIO | 720,527 / 755,431 | 7,736 / 6,728 | 122,943 / 138,160 | 58,472 / 59,061 | 233 / 237 | **531,143 / 551,245** | 512,135 / 527,760 | 19,008 / 23,485 |
| ETF_NVDA_PLUS | 1,495,415 / 1,492,858 | 954,813 / 1,019,210 | 89,053 / 77,469 | 53,511 / 48,604 | 8,203 / 7,859 | **389,835 / 339,716** | 379,204 / 329,610 | 10,631 / 10,106 |
| **all five** | **2,252,358 / 2,286,204** | **962,549 / 1,025,938** | **215,612 / 219,019** | **111,983 / 107,665** | **20,051 / 20,320** | **942,163 / 913,262** | **912,437 / 879,594** | **29,726 / 33,668** |

- The round's prize is **942,163 / 913,262 ticks of Edge**, 42% / 40% of raw. The ETFs are 98% of it: TRIO 56% / 60%, PLUS 41% / 37%. The Stocks add 21,185 / 22,301.
- The greedy floor (no look-ahead across ticks; its Quotes know each tick's Bot orders) gets 96.8% / 96.3% of it. Look-ahead is worth 29,726 / 33,668, nearly all on the ETFs.
- The Closed deduction is almost all PLUS on Closed ticks, where rebuilt NAV is TRIO + NVDA and carries TRIO's Premium noise. It overlaps the PLUS vs TRIO + NVDA trade (Closed Ceiling 136,081 / 142,139, a fraction of the deduction), which is reported on its own line and not counted here.
- Book priority costs the Stocks about a third of their Edge (their Bots fill the book's levels first) and the ETFs under 2%.
- Basket arbitrage is reported apart and not added: TRIO 102,315 / 105,378, PLUS 15,576 / 10,622.
- Upper bound: within a tick buys and sells may interleave, so only the end Position is bound.
- The table above is the old Feasible Ceiling (Closed ticks deducted). It is superseded by the new maximum below.

**New maximum Feasible Ceiling (filtered-price ticket 07).** The same waterfall with ETF NAV on Closed ticks at the Filtered price, so "− Closed" is replaced by "− estimator error". Three forms: **under the estimator** (the DP choosing and scored on the Filtered price's NAV: on Closed ticks the filter grades itself), **truth-scored** (old Feasible + ticket 03's pseudo-Closed DP retained, 5th / point / 95th, × the Closed-tick part of the estimator's ceiling) and the **greedy floor** (the same scaling with greedy retained). Generated block: "New maximum Feasible Ceiling".

| product | raw | − limit per tactic | − shared limit | − book priority | **under the estimator** | of which Closed | − estimator error | **truth-scored range (point)** | greedy floor | old Feasible |
|---|---|---|---|---|---|---|---|---|---|---|
| ANT, GOOG, NVDA | unchanged | | | | **21,185 / 22,301** | 0 / 0 | 0 / 0 | 21,185 / 22,301 | 21,098 / 22,224 | 21,185 / 22,301 |
| ETF_AI_TRIO | 1,393,209 / 1,426,162 | 243,669 / 256,904 | 108,811 / 109,630 | 467 / 624 | **1,040,262 / 1,059,004** | 509,119 / 507,759 | 1,591 / 438 | 1,036,460-1,040,988 (1,038,670) / 1,057,326-1,059,795 (1,058,566) | 995,538 / 1,008,323 | 531,143 / 551,245 |
| ETF_NVDA_PLUS | 989,797 / 950,579 | 157,170 / 147,604 | 100,627 / 96,557 | 15,534 / 15,327 | **716,466 / 691,091** | 326,631 / 351,375 | 9,505 / 15,782 | 703,523-710,181 (706,961) / 669,892-680,375 (675,309) | 677,768 / 638,826 | 389,835 / 339,716 |
| **all five** | **2,419,422 / 2,414,655** | **404,455 / 407,898** | **209,438 / 206,187** | **27,616 / 28,175** | **1,777,912 / 1,772,396** | **835,749 / 859,134** | **11,096 / 16,220** | **1,761,168-1,772,354 (1,766,816) / 1,749,520-1,762,471 (1,756,176)** | **1,694,403 / 1,669,373** | **942,163 / 913,262** |

- The round's prize is now **1,777,912 / 1,772,396 ticks of Edge** under the estimator, 1.89x / 1.94x the old 942,163 / 913,262; scored against the truth **1.76-1.77M / 1.75-1.76M**. Over the round (both Halves): 3.55M under the estimator, 3.51-3.53M truth-scored, against the old 1.86M.
- Closed ticks add 835,749 / 859,134, all of it the ETFs: 669 / 687 per Closed tick, against 737 / 713 per Open tick (the ETFs' old Feasible / 1,250). The estimator error costs 11,096 / 16,220 (1.3% / 1.9% of the Closed part), nearly all PLUS.
- The greedy floor keeps 95.3% / 94.2% of the ceiling under the estimator.
- The range leans low: on pseudo windows the DP on the filter reaches 0.95-0.99 of the DP on the true NAV, and the scaling uses the filter's DP in place of the true one.
- Bench `--attribution` on Round 3 now reports capture against the ceiling under the estimator per product (every tick, Takes and Quotes after book priority), with Edge measured against the same NAV.

### Opportunity checklist

| item | verdict |
|---|---|
| Stable / drifting assets | absent: no drift holds in both Halves (largest t 2.0, ANT in-sample; 0.6 held-out) |
| Wide fills | absent: 0 empty book sides on Open ticks; Bots trade in a fixed band of -8 to +5 around the Mid |
| Predictable Bots | absent: 10 periodicity tests and 10 across-Half correlations, none holds |
| Mean reversion to a fixed level | absent: no ADF holds. The ETFs revert to a moving NAV instead (Premium phi -0.80 to -0.83) |
| Options | absent |
| Named counterparties | absent: the Bot file has no buyer or seller IDs |
| Product groups | the baskets only. The Stocks share a weak common factor (Mid-change corr +0.12 to +0.21, all hold): no constant sum, mirror or snap-back |
| Baskets | found: TRIO = ANT + GOOG + NVDA and PLUS = ANT + GOOG + 2 NVDA to integer noise, no offset (t -0.5 / 0.2 and 0.1 / 0.7) |
| Market making | found on all five products (Bots fill Quotes at Offset 1); no keep holds after Markouts on any product |

Council ideas (Round3_council_notes.md §5):

| idea | verdict |
|---|---|
| 1 Depth-aware taking around NAV | viable, the largest: TRIO 271,952 / 286,268, PLUS 209,762 / 184,914 (Open) |
| 2 Noise-timing overlay (AR forecast) | fails: marked at the next Mid it gains TRIO +15.4 / +13.3 and PLUS +13.1 / +8.7 a tick (both hold), but net of the exit spread TRIO -20.9 / -18.5 (holds negative) and PLUS +0.4 / -2.9 (does not hold) |
| 3 Passive makers on both ETFs | viable: TRIO 120,218 / 119,341, PLUS 100,603 / 88,471; the council's "no fill model" is wrong |
| 4 Fast vs slow baseline, exit rule | facts only: NAV beats the smoothed Mid; Take value peaks at h = 1 (keep_1 TRIO +19.5 / +20.2, PLUS +12.6 / +12.1), is ~0 at h = 2 and returns at h = 3 |
| 5 Generic Closed flag | needed: the rule finds every window; stale NAV inflates PLUS's Closed taking Ceiling to 1,585,078 against 362,921 rebuilt. With the flag, NAV takes the Filtered price for the Closed Stock (not the council's "rebuild from PLUS - TRIO" or "stand down"): Closed taking Ceiling TRIO 259,589 / 257,585, PLUS 174,577 / 186,356 |
| 6 Stacking TRIO and PLUS | priced: Premium change corr +0.27 / +0.21; same-sign books stack (netting -0.25 / -0.18), opposite books net (+0.25 / +0.18), the taking rule's own sides stack slightly (-0.04 / -0.08) |
| 7 Hedged inventory | priced: cost a unit round trip TRIO 12, PLUS 16; removes TRIO 2% / 2%, PLUS 12% / 18% of variance at a 1-tick hold, TRIO 64% / 74%, PLUS 90% / 95% at 50 ticks; sd removed passes cost only at 50 ticks. PLUS hedgeable to 20 |
| 8 PLUS vs TRIO + NVDA | viable on its own line: 153,841 / 164,984 Open, 136,081 / 142,139 Closed; uses the same PLUS volume as PLUS taking |
| 9 Closure information as a signal | split. On the ETFs, which still quote, it holds through the Filtered price: the take rule keeps +20.4 / +19.1 a unit on TRIO and +11.5 / +12.4 on PLUS at h = 1, and beats each comparator in both Halves; Closed ticks add 835,749 / 859,134 to the Feasible Ceiling. Trading live Stocks against the one-tick implied value still fails (NVDA -80.6 / -83.2 a tick): the raw implied value carries ETF Premium noise, which the filter averages out |
| 10 Generator structure | constants found (fixed spreads 4 / 10, level gaps 1, integer Mids and Premiums); no repeating path |
| Dead ideas | still dead: lead-lag 0 of 12 hold, book imbalance 0 of 5, the GOOG +63 is the reopening, Stock directional 0 of 78, fitted weights give the same held-out Premium sd (12.85, 7.39) as the published ones |

Council claims re-checked: **32 of 47 hold**. Trust: the file description (shape, spreads, first Mids, ranges, fixed ladder), the Closed windows and their timing, the ETF identities, the CHAIR's ETF noise facts (TRIO Mid-change sd 24; lag-1 TRIO -0.87, PLUS -0.78; VR(10) TRIO 0.08, PLUS 0.18) and the "about 0" lead-lag and imbalance claims. Do not trust: the ADVISOR's noise process (AR(2), lag-1 ~0 / lag-2 +0.77, held-out R² TRIO 0.47, PLUS 0.57 where ours is 0.630, 0.627, level correlation 0.6 where ours is 0.26 / 0.21, the sign flip), the masked offset -4.8 (ours -0.17 / +0.08) and "true ANT about 20 lower" (ours -12.0).

### Tests that hold in both Halves: 91 of 497

The Filtered price tickets (01-07) add no tests to this count. Their claims are judged by stated bars in their own tables (retained at least 75%, keep over each comparator, reopen z), not by the in-sample / held-out t rule.

- ETF dynamics, 64: Premium ACF lags 1-10 (19 of 20), AR(1) phi (2), Mid ACF (TRIO lags 1-11, PLUS 1-12: 23) and VR (8), Take keep at h = 1, 5, 10 (both) and 20 (TRIO) (7), the overlay marked and net (3), TRIO-PLUS Premium correlation in levels and changes (2).
- Mid-change correlations, 10: all 10 pairs (7 with an ETF, 3 between Stocks).
- Bots and Quotes, 14: Bot Edge at its own price -1 on all 10 product-sides; Quote Edge vs NAV at TRIO Offset 1 buy, Offset 2 buy and sell, PLUS Offset 1 sell.
- Closure signal, 3: negative on all three Stocks.
- Stocks: none of the 78 dynamics tests, no Markout, no keep, no lead-lag, no imbalance, no Bot periodicity.

### Facts the strategy choice will need (nothing chosen here)

- Read the limit from the state: 40 per product is from the launch deck and the simulator, not a Round 3 document.
- Closed detection must use the rule (zero volume at every level on both sides), never tick ranges. On Closed ticks both ETFs keep a Fair value: NAV with the Closed Stock at its Filtered price (Kalman over the ETF Mids, parameters fitted in-sample and frozen; filtered-price tickets 02-07). It also handles two and three Stocks Closed (ticket 05). The PLUS rebuild (TRIO + NVDA) is a worse Fair value.
- The limit, not the chances, binds the ETFs: half the taking Edge within a tick is lost to 40, and the shared limit between Takes and Quotes costs another 112k / 108k (209k / 206k with Closed ticks counted).
- The target is the new maximum Feasible Ceiling: 1,777,912 / 1,772,396 under the estimator, truth-scored 1.76-1.77M / 1.75-1.76M; nearly half of it is on Closed ticks.
- Fair = NAV + λ·Premium (§5(i)): λ = -0.3 for TRIO and -0.1 for PLUS pass the Edge keep rule (held-out +2.8% / +1.3% on the take rule's Edge against NAV), but only at h = 1 (keep 2 falls at every λ < 0).
- The Premium flips sign each tick (phi -0.8): a Take's value comes on odd horizons and is given back on even ones; the exit is the open question.
- The greedy floor is within 4% of the old Feasible Ceiling and within 6% of the new one. On Takes a causal rule reaches it (v1's Takes match the Takes-only floor); its Quote part knows each tick's Bot orders and is not causal (Look 1).

## Data and bench (ticket 01)

- Simulator submodule moved 4ab3037 → a0fdda6 with `git submodule update --remote vendor/dufs-sim`. The only change adds `Data/Round_3.csv` and `Data/Round_3_bots.csv`; no engine code changed.
- Round 1 and Round 2 bench output is byte-identical before and after the update: Round 1 trader +124,764 / +129,397, Round 2 trader (`--fx`) +236,026.98 / +419,605.34 USD, 0 breaches.
- `just bench --round 3` runs in normal mode with limit 40 on all five products with no bench change. Closed Stock rows keep their prices at volume 0, so bench's Mid is defined on every tick.

### Baseline: simulator example algo per Half

`just bench --round 3 --algo vendor/dufs-sim/examplealgo.py`. It sells 5 at the best bid above 10000 and buys 5 at the best ask below 10000; every Round 3 price is below 10000, so it only buys and sits at +40 on all five products. Its PnL is a directional bet, not Edge.

| Half | total_pnl | max \|Position\| (every product) | breaches |
|---|---|---|---|
| in-sample (1-2500) | +33,555 | 40 | 0 |
| held-out (2501-5000) | +14,425 | 40 | 0 |

### Baseline with attribution (ticket 07)

`just bench --round 3 --attribution --algo vendor/dufs-sim/examplealgo.py` (15 s). Edge against Fair value (Mid for Stocks; NAV for ETFs, at the Filtered price on Closed ticks), mark term = (Mid - Fair value) x Lots, Inventory PnL = Position into each tick x its Mid change. Edge + mark + Inventory = total_pnl exactly in both Halves: in-sample -555 + 35 + 34,075 = 33,555; held-out -532.8 + 12.8 + 14,945 = 14,425. Breaches 0 / 0. Tactic Ceilings (ticket 05) are Open-tick only, rebuilt NAV. Rerun for filtered-price ticket 07: the ETF Fair value on Closed ticks is now NAV at the Filtered price, and the Feasible column is the new maximum Feasible Ceiling (every tick, ceiling under the estimator). Edge counts every tick, against the same NAV. Only the held-out ETF rows moved: their first ticks are ANT Closed (2501-), so their Edge and mark changed (was TRIO -200 / 0, PLUS -120 / +40).

| product | Half | Take Lots | Take Edge | mark | Quote Edge | taking Ceiling | MM Ceiling | Feasible | capture of Feasible | Inventory PnL | Limit-blocked Lots / Edge (BUY) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ANT | in-sample | 40 | -80 | 0 | 0 | 0 | 6,671 | 8,494 | -0.94% | +8,630 | 8,579 / -17,158 |
| ANT | held-out | 40 | -80 | 0 | 0 | 0 | 7,704 | 4,528 | -1.77% | +1,690 | 4,260 / -8,520 |
| GOOG | in-sample | 40 | -80 | 0 | 0 | 0 | 8,060 | 4,347 | -1.84% | +3,280 | 4,242 / -8,484 |
| GOOG | held-out | 40 | -80 | 0 | 0 | 0 | 7,164 | 8,843 | -0.90% | -4,185 | 8,645 / -17,290 |
| NVDA | in-sample | 40 | -80 | 0 | 0 | 0 | 7,572 | 8,344 | -0.96% | -655 | 8,546 / -17,092 |
| NVDA | held-out | 40 | -80 | 0 | 0 | 0 | 7,359 | 8,930 | -0.90% | +5,780 | 8,457 / -16,914 |
| ETF_AI_TRIO | in-sample | 40 | -215 | +15 | 0 | 271,952 | 120,218 | 1,040,262 | -0.02% | +12,360 | 10,628 / -52,847 |
| ETF_AI_TRIO | held-out | 40 | -186 | -14 | 0 | 286,268 | 119,341 | 1,059,004 | -0.02% | +2,960 | 10,566 / -52,303 |
| ETF_NVDA_PLUS | in-sample | 40 | -100 | +20 | 0 | 209,762 | 100,603 | 716,466 | -0.01% | +10,460 | 8,545 / -17,390 |
| ETF_NVDA_PLUS | held-out | 40 | -106 | +26 | 0 | 184,914 | 88,471 | 691,091 | -0.02% | +8,700 | 8,459 / -17,683 |

Capture against the tactic Ceiling: Takes -0.08% / -0.07% of TRIO's taking Ceiling, -0.05% / -0.06% of PLUS's; Stocks have a taking Ceiling of 0 (no displayed level ever beats the Mid), so no %; Quotes 0% of market making everywhere. The capture-of-Feasible column divides each product's whole Edge by its Feasible Ceiling. Book priority: 0 Lots everywhere. The baseline takes 40 at the ask on the first ticks and pays half the spread (Stocks 2 a Lot, TRIO ~5): negative Edge, ~0% capture; all its PnL is Inventory PnL, a directional bet. Its resting bids at the ask keep being crossed by Bot sells once at +40, hence the large Limit-blocked Lots; their Edge is negative because those bids sit above Fair value.

## Premium noise structure and the timing overlay (ticket 08)

Generated section "Premium noise structure". Premium = ETF Mid - rebuilt NAV on Open ticks (any Closed Stock masked), in-sample / held-out.

- **The noise is AR(1) with phi near -0.8.** Lag-1 ACF TRIO -0.797 / -0.795, PLUS -0.828 / -0.794; lags 2-10 follow phi^k with alternating sign (TRIO lag 2 +0.641 / +0.648). 19 of 20 lag tests hold (PLUS lag 10 misses on held-out t 1.93). AR(1) phi fitted on each Half alone holds for both ETFs.
- **Council dispute settled.** "lag 1 ~0, lag 2 ~+0.77" (AR(2)) and "-0.13 / +0.77" fail. No sign flip is seen on Open ticks: lag-1 ACF is -0.858 to -0.738 in every 500-tick block that has Open ticks, including 2001-2500 and 3501-4000 on either side of the reported window. Blocks 2501-3500 have no Open ticks (ANT is Closed), so the window itself can't be tested on Open ticks. With stale NAV on every tick, Closed ones included (the frozen Stock's drift enters the Premium), lag 1 turns +0.14 to +0.64 in the GOOG and ANT windows. That is the likely source of the council's flip: an inference, not a measurement of the council's own mask.
- **TRIO-PLUS correlation** is +0.264 / +0.214 in levels and +0.270 / +0.213 in changes (both hold). The council's ~0.6 in levels fails; ~0.26 in changes matches.
- **Forecastable out of sample.** AR(1) fitted in-sample: held-out R² of the next Premium TRIO 0.630, PLUS 0.627; of its change 0.897 / 0.896. Higher orders add at most 0.003 R² in-sample and at most 0.003 held-out (PLUS p = 3: 0.630). BIC on one common sample picks p = 1 for both ETFs, and the overlay uses AR(1). Held-out R² has no t, so it is a table, not a finding. The council's AR(4) 0.47 / 0.57 understated it.
- **Half-life** ln 0.5 / ln|phi| = 3.07 / 3.01 ticks (TRIO), 3.68 / 3.00 (PLUS). The Premium flips sign every tick while it shrinks.
- **No repetition within a Half** (a scan across Halves would break blindness, so it isn't run). The best exact-match share over all shifts is 0.05-0.07 against chance 0.02-0.04, and the largest |corr| beyond lag 10 is 0.25-0.43. Those maxima come from thousands of shifts, some with only 200 pairs, so no path repeats. Generator constants hold on every product and Half: spreads fixed (Stocks and PLUS 4, TRIO 10), level gaps always 1, Mids and Premiums all integer.
- **Take Markouts (whole touch, when it beats NAV).** keep_h = side x (Mid at t+h - price). TRIO keep_1 +19.5 / +20.2, keep_2 +0.3 / -0.1, keep_3 +15.6 / +16.7, keep_20 +8.3 / +11.1. PLUS keep_1 +12.6 / +12.1, keep_2 +0.2 / +1.4, keep_3 +10.3 / +9.6. Value comes on odd horizons; even horizons give it back as the Premium flips. keep is largest at h = 1, a fact for the exit-rule choice; no rule is chosen here.
- **Overlay taking Ceiling, marked at the next tick's Mid.** Forecast rule (NAV + AR(1) forecast) minus current-Premium rule (NAV): TRIO +19,232 / +16,655, PLUS +16,325 / +10,894, per tick +15.4 / +13.3 and +13.1 / +8.7 (holds). The next Mid is the AR's own target, so this yardstick favours the forecast rule. Net of crossing back at the next half spread the gain is gone: TRIO 436,583 vs 462,606 (-26,023) / 463,958 vs 487,103 (-23,145), which holds negative per tick; PLUS 383,906 vs 383,371 (+535) / 336,472 vs 340,118 (-3,646), which does not hold. The forecast rule takes ~25% more units at thin margins, and the exit spread eats them. Foresight net (upper bound): TRIO 502,685 / 534,277, PLUS 449,667 / 413,582. shortcut: within a tick from flat with exit at the next touch, so displayed exit volume and carried Positions are not modelled. An exit-aware rule is the strategy's job, not this ticket's.

## Opportunity checklist and council re-check (ticket 10)

Generated sections "Opportunity checklist" and "Council claims re-checked". 29 new tests (Bot periodicity, lead-lag, book imbalance, parity); none holds in both Halves.

- **Checklist patterns.** Found: baskets only (TRIO = ANT + GOOG + NVDA, PLUS = ANT + GOOG + 2 NVDA to integer noise, offset not significant; PLUS - TRIO - NVDA mean +0.18 / +0.06). Absent: drift (no product holds), wide fills (0 empty book sides on Open ticks; Bots trade in a fixed band -8 to +5 of the Mid), predictable Bots (no Fisher-g period holds, no repeat across Halves), mean reversion to a fixed level (no ADF holds; the ETFs revert to a moving NAV), options, named counterparties. Product groups: only the baskets; the Stocks share a weak common factor (Mid-change corr +0.12 to +0.21, all hold, so beta ~0.2 not 0.6), no constant sum, mirror or snap-back (Stock lag-1 ACF ~0).
- **Council ideas.** Viable, with Ceilings: 1 taking (TRIO 271,952 / 286,268, PLUS 209,762 / 184,914 on Open ticks), 3 market making (TRIO 120,218 / 119,341, PLUS 100,603 / 88,471), 8 PLUS vs TRIO + NVDA on its own line (153,841 / 164,984 Open), 5 the Closed rule (needed: stale NAV inflates PLUS's Closed taking Ceiling 1,585,078 vs 362,921 rebuilt in-sample). Priced: 6 stacking, 7 Hedge. Fail: 2 the overlay (net of exit spread, TRIO -20.9 / -18.5 per tick), 9 the closure signal (NVDA -80.6 / -83.2 per tick). 4 gives facts only: NAV beats the smoothed Mid (Premium sd 12.7 vs 14.5 TRIO in-sample), value at h = 1 (keep_1 +19.5 / +20.2 TRIO), none at h = 2. 10: constants found, no repeating path.
- **Dead ideas stay dead.** Lead-lag: none of 12 next-tick correlations holds (|r| <= 0.060). Book imbalance: none of 5 (|r| <= 0.028). The GOOG +63 is the reopening to the value the ETFs priced (miss vs implied -10); the largest Open Stock move is 9. Directional Stock bets: 0 of 78 Stock dynamics tests hold. Fitted weights: the in-sample fit lands on the published weights (TRIO 1.006 / 0.995 / 0.991, PLUS 1.002 / 0.997 / 1.997) and gives the same held-out Premium sd (12.85, 7.39).
- **Council claims: 32 of 47 hold.** What to trust: the file description (§2: shape, spreads, first Mids, ranges, fixed ladder), the Closed windows and their timing, the ETF identities, the unmasked offsets as a file-wide mean only (+1.8 / +2.0 is the mean of our two Halves' stale Premiums, +9.6 and -6.0: per Half the offset is large and of opposite sign, driven by the Closed windows), TRIO and PLUS sharing the ANT-window error, the 'about 0' lead-lag, imbalance and Stock-move correlations, and the CHAIR's ETF noise facts (Mid-change sd 24, lag-1 -0.87 / -0.78, VR(10) 0.08 / 0.18). What fails: every ADVISOR noise-process claim except the 0.26 change correlation and the TRIO ACF on ticks 0-750 (lags 1-4 "-0.13 / +0.77", AR(2), even lags, innovation sd, AR(4) R² 0.47 / 0.57, "60% / 70% predictable" (ours 0.630 / 0.627), level correlation 0.6, sign flip), the masked offset -4.8 (ours -0.17 / +0.08), "true ANT about 20 lower" (ours -12.0) and the ANT-window block values (-7.3, -19.2, -0.4, -22.2; ours -13.9, -3.8, -18.2, -12.3), the 10-tick difference regressions (in-sample PLUS GOOG 0.44 +- 0.12 is 4.7 se off 1), Stock return correlations "0.1 to 0.17" (ours up to 0.214), top-of-book mean "17" (ours 19.0), the implied GOOG path (one point 10 off, at tick 1501 where NVDA is also Closed).
- Verdict rules are in each row's last column: exact for counts and identities, 10% for "about" magnitudes, 0.05 for correlations, ACFs and R². "No effect" claims hold unless the effect holds in both Halves (findings rule).

## Filtered price for Closed Stocks (filtered-price tickets 01-07)

Generated sections "Filtered price", "Pseudo-Closed retained fraction", "Real Closed windows", "Stress scenarios", "§5(i)" and "New maximum Feasible Ceiling". The council's claim (`Round3_hidden_stock_filter_findings.md`): the Closed-tick deduction is a missing estimator, not a physical loss.

**Verdict: the claim holds on every measure, in both Halves.** The council's own ranges are too low, not too high.

- **(a) Pseudo-Closed retained fraction (the main measure, bar about 75%).** Trades chosen on the Filtered price and scored on the true NAV, over the DP on the true NAV, 15 cases per Half. TRIO **0.997 (0.993-1.001) / 0.999 (0.997-1.002)**, PLUS **0.971 (0.960-0.981) / 0.955 (0.940-0.970)**; pass at the 5th percentile too. The weakest case is PLUS with NVDA hidden, 0.942 / 0.906. The greedy floor keeps 0.987 / 0.991 (TRIO) and 0.952 / 0.914 (PLUS). The filter's error shrinks the Edge it sees (DP gap chosen − scored < 0 on the totals: TRIO -9,708 / -12,360, PLUS -25,828 / -5,511), so there is no winner's curse. k = 0 is kept: a higher k only drops positive-Edge units.
- **(b) Real Closed windows (bar: Filtered price minus each comparator's keep, positive in both Halves).** Take rule at k = 0, keep at the ETF Mid at h = 1. Filtered price: TRIO +20.36 / +19.14 a unit (1,008,167 / 1,011,753 in total), PLUS +11.54 / +12.39 (629,302 / 707,089). It beats every comparator in both Halves: **pass for both ETFs**.
  - The PLUS rebuild and the raw implied value are one Fair value. They take nothing on TRIO and keep only +1.6 / +1.8 on PLUS, with h = 2 flagged at -2.1 / -2.3.
  - Stale NAV keeps more per unit (TRIO +25.6 / +24.7) but takes only 12-38% of the units: the Filtered price wins on volume. The Filtered price's own h = 2 is near zero (|t| < 1.3), as Premium reversion predicts.
  - The DP here is the ceiling under the estimator only: TRIO 509,127 / 507,274, PLUS 325,607 / 351,246 on Closed ticks.
- **(c) Reopen check (supporting only).** Error against the first reopen Mid: GOOG +2.04 (z +0.69), NVDA -0.68 (z -0.22), ANT +0.67 (z +0.23). All three fall inside one predicted sd.
- **Stress (ticket 05).** No pseudo row falls under 75%.
  - Window length: 49 / 249 / 1,249 hidden ticks and the first 20 after onset give TRIO 0.992-0.999 and PLUS 0.954-0.971.
  - Two Stocks hidden: PLUS down to 0.888 (GOOG + NVDA, held-out). All three hidden: TRIO 0.973 / 0.979, PLUS 0.909 / 0.865.
  - Wrong parameters (phi ±0.1, innovation sd ×0.7 / ×1.5) move retained by at most 0.010 and the error sd by at most 0.11.
  - On the real GOOG + NVDA window (1501-1575), the Filtered price takes 2,710 TRIO units at +24.6 and 3,375 PLUS units at +12.5. The rebuild solves both Stocks from the two ETFs exactly, so it takes nothing.
- **§5(i), Fair = NAV + λ·Premium (ticket 06).** Chosen on in-sample by the take rule's Edge against NAV: TRIO λ = -0.3, PLUS λ = -0.1. Held-out does not fall (+2.8% / +1.3%), so **λ ≠ 0 passes the Edge keep rule**.
  - The gain is a one-tick effect: keep at h = 1 rises, keep at h = 2 falls at every λ < 0.
  - λ = -0.8 (about the AR(1) forecast, ticket 08's overlay) earns less against NAV than the chosen λ (TRIO 455,023 vs 459,017, PLUS 351,858 vs 353,149, in-sample) and gives back more at h = 2.

**Our numbers against the council's.**

| claim | council | ours (in-sample / held-out) | holds? |
|---|---|---|---|
| estimator error sd | ANT 2.13, GOOG 2.17, NVDA 1.55 (both Halves fitted) | 2.10 / 2.10, 2.09 / 2.16, 1.48 / 1.55 (fit in-sample, frozen); z sd 0.98-1.03 | holds |
| filter parameters | phi about -0.8, sd 7.7 / 4.5, corr +0.22, step 2.05 | phi -0.798 / -0.828, sd 7.66 / 4.53, corr +0.218, step 2.06 / 2.03 / 1.99 | holds |
| retained, TRIO | 0.90-0.98 | 0.997 / 0.999 (intervals 0.993-1.002) | holds, and above the council's range |
| retained, PLUS | 0.75-0.91 (0.57-0.84 with NVDA hidden) | 0.971 / 0.955 (NVDA hidden 0.942 / 0.906) | holds, and above the council's range |
| real-window per Closed tick (keep at h = 1) | TRIO 642-889, PLUS 410-504 | TRIO 807 / 809, PLUS 503 / 566 | TRIO holds; PLUS holds in-sample, held-out above |
| reopen errors | +2.0, -0.5, +0.7 | +2.04, -0.68, +0.67 | holds |
| round ceiling | about 1.86M → 2.9-3.2M | 1.86M → 3.55M under the estimator, 3.51-3.53M truth-scored | the direction holds; the council's range is too low |

The council's lower ranges come from resetting Positions per window, fitting across both Halves and having no comparator. Our method fixes all three, and the numbers rise.

**New maximum Feasible Ceiling.** The table is in the Summary's Feasible Ceiling section: **1,777,912 / 1,772,396** under the estimator, truth-scored **1,761,168-1,772,354 / 1,749,520-1,762,471**, greedy floor 1,694,403 / 1,669,373, against the old 942,163 / 913,262. Bench capture is reported against the ceiling under the estimator. Departure from the ticket: it defines "− estimator error" as the chosen-on-filter vs scored-on-truth gap, but that gap is negative on every pseudo-window total (scored above chosen), so it would add to the ceiling. The table uses (1 − DP retained) × the Closed part instead: the Edge lost against a Trader who knows the true NAV.

**Remaining unknown.** Whether the scored file closes Stocks in the same windows, or at all. Ticket 05 is the evidence that the method does not depend on where closures fall:
- every window length from 49 to 1,249 ticks;
- the first 20 ticks after onset;
- one, two or three Stocks Closed;
- parameters off by phi ±0.1 or sd ×0.7 / ×1.5.

All of these keep 0.86-1.00 of the true-NAV Edge. A Trader must find Closed ticks by the zero-volume rule and start each filter from the last Open Mid (or its own estimate when the Closed set changes). If the scored file has no closures, the Closed half of the ceiling is simply absent.

**Extensions deferred** (correlated-step prior, sizing by filter variance, filter noise in the DP): revive if the gap against the true-NAV DP passes 1%; TRIO's is 0.3% / 0.1%, PLUS's 2.9% / 4.5% already passes, so for PLUS they wait on the deadline, not on evidence (at most 9,505 / 15,782 ticks to recover).

## Trader v1 on Open ticks (strategy ticket 01)

`trader.py` v1: Closed by the zero-volume rule; Fair value = Stock Mid, ETF NAV at the published weights; ETF Takes at every level with Edge > 0 (k = 0, λ = 0), best first, within the room; Quotes at Mid ± 1 on each side with Edge > 0, sized to the room left after Takes; limit from `state.pos_limit`. While any Stock is Closed the ETFs stand down (Filtered price is ticket 02) and a Closed Stock gets no orders.

`just bench --round 3 --attribution`, **in-sample only** (held-out not read: held-out budget look 1 is ticket 03):

- `total_pnl` 815,925; `position_limit_breaches` 0; max |Position| 40 on all five products.
- Edge and capture against the Feasible Ceiling (product, all tactics): TRIO 458,888 of 1,040,262 (44.1%: Takes 453,835, Quotes 5,053); PLUS 347,905 of 716,466 (48.6%: Takes 345,070, Quotes 2,835); ANT 8,452 (99.5%), GOOG 4,326 (99.5%), NVDA 8,296 (99.4%).
- ETF gap named: the stand-down on Closed ticks, where nearly half the ETF Ceiling sits (F-07). Ticket 02 closes it; no parameter added here.

## Filtered price on Closed ticks (strategy ticket 02)

`trader.py`: the ETFs now trade through every Closed window. `fair_step` (module function, called by `run` every tick) runs a hand-written Kalman filter (at most 4 states, 2 x 2 innovation inverse, no numpy) with the frozen in-sample parameters at full precision. It restarts whenever the Closed set changes, from last tick's values (Open Mids, or the estimate for a Stock still Closed), covariance 0; ANT + GOOG are one summed state when both are Closed, split back per Stock by step variance when one reopens; a reopened Stock is back at its live Mid. On a Trader's very first tick a Closed Stock starts at its frozen book's Mid (bench's held-out run starts on ANT's first Closed tick).

- Matches the analysis's numpy `filtered_price` / `closed_filter` within 1e-9 on the real GOOG, NVDA and ANT windows and on pseudo windows for every one, two and three Closed Stocks (ANT + GOOG included). Premium innovations on Open ticks: unit sd and lag-1 ACF within the ticket's bands per ETF and Half. Masked Open Stock: RMSE near 2 / 2 / 1.5, z sd near 1, per Stock and Half.
- Live-feed robustness (after review): a Stock book that is missing, empty, unreadable or zero-volume on both sides is Closed (the live engine may send no depth where the CSV sends zero volumes); a missing ETF gets no Fair value or orders; each product's orders are built under their own guard, and a filter fault stands down only the ETFs for the tick. Bench unchanged (in-sample 1,556,214, 0 breaches). Limit: while any Stock is Closed the filter needs both ETF Mids, so one missing ETF stands both down that tick.
- Found on the way: the covariance update `P - K H P` written with `(P H')'` in place of `H P` loses symmetry and the rounding grows about 100x per 100 ticks; it blew up inside ANT's 1,250-tick window (checked against a 60-digit run). The Trader symmetrises P every step.

`just bench --round 3 --attribution`, **in-sample only** (held-out not read: look 1 is ticket 03):

- `total_pnl` 1,556,214 (v1 815,925); `position_limit_breaches` 0; max |Position| 40 on all five products.
- Edge and capture against the Feasible Ceiling: TRIO 897,917 of 1,040,262 (86.3%: Takes 889,045, Quotes 8,872); PLUS 633,660 of 716,466 (88.4%: Takes 627,207, Quotes 6,453); ANT 8,452 (99.5%), GOOG 4,326 (99.5%), NVDA 8,296 (99.4%). All five 1,552,651 of 1,777,912 (87.3%).
- Gap to the greedy floor (95.3%): TRIO 97,621 (995,538), PLUS 44,108 (677,768). Not yet attributed. Part was already there on Open ticks in v1 (TRIO 458,888 against the Open-tick floor 512,135; PLUS 347,905 against 379,204), where only the Quote rule differs in kind; to be named before ticket 05 adds a parameter.

## Look 1 of 3: v1 held-out baseline (strategy ticket 03)

**Baseline: v1 = commit `5f22492`** (tickets 01-02 plus live-feed robustness). Look 2 compares against this run. One bench run, the only held-out read so far: `just bench --round 3 --attribution --algo trading/rounds/round_3/trader.py`. No parameter is changed from what it shows.

- `total_pnl` **1,556,214 / 1,556,731**; `position_limit_breaches` **0 / 0**; max |Position| 40 on all five products in both Halves.
- Edge against the ceiling under the estimator, all five: 1,552,651 of 1,777,912 (87.3%) / 1,543,058 of 1,772,396 (87.1%). Edge + mark + Inventory = `total_pnl` in both Halves.

| product | Edge (capture) | Takes | Quotes (Lots) | mark + Inventory |
|---|---|---|---|---|
| ETF_AI_TRIO | 897,917 (86.3%) / 905,697 (85.5%) | 889,045 / 899,411 | 8,872 (2,013) / 6,287 (1,513) | -4,631 / -2,803 |
| ETF_NVDA_PLUS | 633,660 (88.4%) / 615,140 (89.0%) | 627,207 / 608,245 | 6,453 (2,448) / 6,894 (2,535) | +1,668 / +22,569 |
| ANT | 8,452 (99.5%) / 4,516 (99.7%) | 0 / 0 | 8,452 / 4,516 | +980 / -2,369 |
| GOOG | 4,326 (99.5%) / 8,807 (99.6%) | 0 / 0 | 4,326 / 8,807 | +3,215 / -2,569 |
| NVDA | 8,296 (99.4%) / 8,898 (99.6%) | 0 / 0 | 8,296 / 8,898 | +2,331 / -1,155 |

The ETFs' mark and Inventory terms are each about ±1.5M (TRIO) and ±0.95M (PLUS) a Half and cancel to the column shown: Takes buy below NAV while the Mid flips with the Premium.

**Gap to the greedy floor, attributed.** Like for like, the floor is the greedy rule scored under the estimator: TRIO 1,002,139 / 1,012,570, PLUS 692,843 / 667,776. The Summary's 995,538 / 1,008,323 and 677,768 / 638,826 are scaled to the truth and sit below what the bench measures. The floor is split by rerunning it on Takes only: `feasible_ceiling(g.query("kind == 'Take'"))`, with `g` one ETF's rows of `half_chances(half, bots, filtered_fairs(halves)[half], fvs)`, Closed set False, as in `max_feasible_section`. The floor's Quote leg = all − Takes only, a residual that includes how Takes and Quotes share room:

| ETF | gap to floor | Takes: floor on Takes only − Trader Takes | Quotes: floor's Quote leg − Trader Quotes | floor's Quote leg |
|---|---|---|---|---|
| TRIO | 104,222 (10.4%) / 106,873 (10.6%) | -2,766 / -2,598 (Trader 100.3% / 100.3%) | 106,988 / 109,470 | 115,860 / 115,757 |
| PLUS | 59,183 (8.5%) / 52,636 (7.9%) | -2,016 / -1,801 (Trader 100.3% / 100.3%) | 61,199 / 54,438 | 67,652 / 61,332 |

- Takes: no gap against the Takes-only floor. The k = 0 Take rule is that rule, and the Trader's Takes come out 0.3% above it in both Halves. That is not like for like: the Trader's Quote Fills move its Position and free room the Takes-only run does not have.
- Quotes, the whole gap. Main named cause: **Quote-price foresight in the floor**. `tick_chances` puts each floor Quote at the incoming Bot's own price, or one tick through whatever is ahead of it. So the floor knows that tick's Bot orders before it quotes, and the Trader cannot. The Trader posts blind at Mid ± 1 and gets 8,872 / 6,287 (TRIO) and 6,453 / 6,894 (PLUS), 1.3-2.4k Lots a Half. The floor also gets help the Trader lacks: within a tick, buys and sells interleave and only the end Position is bound; Takes and Quotes are ranked together on Edge, where the Trader sizes Quotes to the room Takes leave; and book priority is read from the displayed book before our Takes. So the floor's Quote leg is not a causal bar for Quotes. The DP's Quote leg (DP all − DP Takes only: TRIO 117,401 / 117,829, PLUS 69,593 / 63,302) bounds it with look-ahead. How much of the 104k / 59k a causal Quote rule can win back is unmeasured. That is ticket 05's in-sample question.
- Stocks: within 0.2% of the floor in both Halves (ANT 8,452 vs 8,466 / 4,516 vs 4,518; GOOG 4,326 vs 4,326 / 8,807 vs 8,808; NVDA 8,296 vs 8,306 / 8,898 vs 8,898). No gap over 1%.
- This closes ticket 02's "Not yet attributed" line.

## Covariance reset check (strategy ticket 04)

**Verdict: reset stays.** In-sample windows only; no held-out read. Bench can't judge this (it scores Edge against the reset filter's own NAV), so it is truth-scored on pseudo windows: table and method in "Covariance reset check" in the generated block (`covariance_section`).

- `trader.py` gains the `CARRY` switch, off: `just bench --round 3`, **in-sample only** (held-out not printed), `total_pnl` 1,556,214 unchanged, 0 breaches.
- Arms: the Trader's own `fair_step` both times, reset (v1) and carry (`CARRY = True`: each still-Closed group's variance kept on the diagonal at a restart). `CARRY` stays `False` in `trader.py`.
- Cases: the 5 in-sample 250-row pseudo windows × 6 ordered pairs (F-05's pairs, both orders), the second Stock hidden for 75 ticks inside the first's window, so each case has an onset and a reopen with one Stock still Closed. 'GOOG then NVDA' stands in for the real 1501/1576 change, which has no truth (GOOG is Closed throughout).
- Ticks 1-10 after each change, pooled: z sd 1.051 reset / 1.003 carry; DP retained 0.998 / 0.998; greedy retained 0.987 / 0.986.
- Rule (both needed), applied to the pooled total (the decision is one switch for every change): reset z sd over 1.3 (it is 1.051), and carry improves retained Edge, read as DP retained, ticket 03's main measure (0.998 both, it does not). Per cell, two pass both tests: the ANT + GOOG reopens (ANT then GOOG: z 1.438, DP 1.006 reset vs 1.010 carry; GOOG then ANT: 1.359, 1.020 vs 1.025), where greedy retained is mixed (0.985 vs 0.980, 1.000 vs 1.006). Gains of 0.004-0.005 on 10-tick cases, on the one change that uses carry's split of a summed group's variance (a shortcut), don't justify a switch; no real window has ANT + GOOG Closed together.

## In-sample variant selection (strategy ticket 05)

**Chosen: λ on Open-tick Takes only (TRIO −0.3, PLUS −0.1, F-06's in-sample choice, no refit).** Every other switch stays at v1. In-sample only: each run was `just bench --round 3 --attribution` on a copy of `trader.py` with the switch changed, and only `.in_sample` was printed. Held-out was neither printed nor read; look 2 is ticket 06.

The switches are module constants in `trader.py`: `LAMBDA` (per ETF), `LAMBDA_CLOSED`, `LAMBDA_QUOTES`, `OFFSET` (per product, 1 if unlisted) and `CLAMP`. Each step is judged against the last kept step by the keep rule on in-sample: `total_pnl` and Edge (all five products, against bench's NAV, which λ does not set) do not fall, and breaches stay 0. Breaches were 0 and max |Position| 40 in every run.

| step | variant (on top of the last kept step) | `total_pnl` | Edge | breaches | verdict |
|---|---|---|---|---|---|
| v1 | (5f22492, `CARRY` off) | 1,556,214 | 1,552,651 | 0 | base |
| 1 | λ on Open-tick Takes | 1,568,797 (+12,583) | 1,564,352 (+11,702) | 0 | **kept** |
| 2 | + λ on Closed ticks | 1,567,524 (−1,273) | 1,564,893 (+541) | 0 | dropped: `total_pnl` falls |
| 3 | + λ on Quotes | 1,568,797 (0) | 1,564,352 (0) | 0 | dropped: a tie, so no evidence; the simpler v1 setting stays |
| 4 | + TRIO Offset 2 Quotes | 1,564,486 (−4,311) | 1,559,603 (−4,749) | 0 | dropped: both fall |
| 5 | + Quote clamped to Fair value | 1,568,669 (−128) | 1,564,304 (−48) | 0 | dropped: both fall |

- Step 1, per tactic (they share the ETFs): TRIO Takes 889,045 → 895,345 (+6,300), Quotes 8,872 → 6,438 (−2,434, Lots 2,013 → 1,656); PLUS Takes 627,207 → 635,569 (+8,362), Quotes 6,453 → 5,927 (−526). The extra Takes use room the Quotes had. Capture against the Feasible Ceiling: TRIO 86.7% (v1 86.3%), PLUS 89.5% (88.4%), all five 88.0% (87.3%). Stocks unchanged: ANT 8,452, GOOG 4,326, NVDA 8,296.
- Step 2: TRIO Edge +598, PLUS −57, but `total_pnl` falls, so λ stays off on Closed ticks (notes' "use λ = 0 there unless bench shows" default stands).
- Step 3: identical to the unit, and it has to be. On Open ticks NAV is a sum of Mids (a multiple of 0.5). At Offset 1, with |λ| ≤ 0.3, a Quote price never lands between NAV and NAV + λ·Premium. With λ off on Closed ticks, the switch never acts.
- Step 4: TRIO Quote Edge 6,438 → 3,095 and Takes −1,406. Offset 2's per-Fill Edge (A-04) does not make up for its lower fill rate. This closes the brief's TRIO Offset 2 capture question in-sample.
- Step 5: Quotes gain a little (TRIO +14, PLUS +9) and the rest gives back more. A side with no Edge at Mid ± 1 rarely fills one tick through Fair value.
- Tuned constant: `LAMBDA` is F-06's in-sample choice ("§5(i): Fair = NAV + λ·Premium" in the generated block), carried over without a refit. No other number was tuned.
- Tests: each switch has a hand-built tick in `test_round_3_trader.py`. The v1 order tests run with λ = 0 to pin the rules at NAV.

## Look 2 of 3: held-out check of the chosen combination (strategy ticket 06)

**Verdict: adopted.** Ticket 05's combination (λ on Open-tick Takes only, commit `3caa582`) against the v1 baseline from Look 1 (`5f22492`). It is the second held-out read: one run, `just bench --round 3 --attribution --algo trading/rounds/round_3/trader.py`. Rule: `total_pnl` and Edge (all five) do not fall in either Half and breaches stay 0. Every one holds, so `trader.py` is unchanged and there is no further tuning.

| Half | `total_pnl` v1 → chosen | Edge, all five, v1 → chosen (capture) | breaches |
|---|---|---|---|
| in-sample | 1,556,214 → **1,568,797** (+12,583) | 1,552,651 (87.3%) → **1,564,352** (88.0%) (+11,702) | 0 / 0 |
| held-out | 1,556,731 → **1,572,712** (+15,981) | 1,543,058 (87.1%) → **1,557,685** (87.9%) (+14,627) | 0 / 0 |

Max |Position| 40 on all five products in both Halves. Per product, chosen run, in-sample / held-out (v1 in Look 1's table):

| product | Edge (capture) | Takes | Quotes (Lots) | mark + Inventory |
|---|---|---|---|---|
| ETF_AI_TRIO | 901,782 (86.7%) / 917,265 (86.6%) | 895,345 / 912,332 | 6,438 (1,656) / 4,934 (1,330) | -2,442 / -2,879 |
| ETF_NVDA_PLUS | 641,496 (89.5%) / 618,199 (89.5%) | 635,569 / 612,186 | 5,927 (2,341) / 6,012 (2,350) | +361 / +23,999 |
| ANT | 8,452 (99.5%) / 4,516 (99.7%) | 0 / 0 | 8,452 / 4,516 | +980 / -2,369 |
| GOOG | 4,326 (99.5%) / 8,807 (99.6%) | 0 / 0 | 4,326 / 8,807 | +3,215 / -2,569 |
| NVDA | 8,296 (99.4%) / 8,898 (99.6%) | 0 / 0 | 8,296 / 8,898 | +2,331 / -1,155 |

- Held-out, per tactic against v1 (they share the ETFs): TRIO Takes +12,921 (899,411 → 912,332), Quotes −1,353 (6,287 → 4,934, Lots 1,513 → 1,330); PLUS Takes +3,941 (608,245 → 612,186), Quotes −882 (6,894 → 6,012, Lots 2,535 → 2,350). The same shape as in-sample: the λ Takes use room the Quotes had and win more than the Quotes lose. Stocks identical to v1, as they must be (λ only acts on ETF Takes).
- Capture against the Feasible Ceiling held-out: TRIO 85.5% → 86.6%, PLUS 89.0% → 89.5%. The Quote-leg gap to the greedy floor named in Look 1 stays; nothing here closes it.
- Looks used: 2 of 3. Look 3 is ticket 07's final write-up and zip.

## Look 3 of 3: final write-up (strategy ticket 07)

**trader.py PnL: in-sample 1,568,797, held-out 1,572,712.**

This is the last held-out read: one run, `just bench --round 3 --attribution --algo trading/rounds/round_3/trader.py`, on `trader.py` as of commit `811f135`. Nothing changed in `trader.py` after Look 2, and it does not change after this run. The numbers match Look 2 exactly.

- `position_limit_breaches`: **0 / 0**. Max |Position| is 40 on all five products in both Halves, so no product breached its limit.
- `just check` passes, including the Python 3.11 compile of `trader.py`.
- Edge against the Feasible Ceiling, all five products: 1,564,352 of 1,777,912 (88.0%) / 1,557,685 of 1,772,396 (87.9%).

| product | Edge (capture), in-sample / held-out |
|---|---|
| ETF_AI_TRIO | 901,782 (86.7%) / 917,265 (86.6%) |
| ETF_NVDA_PLUS | 641,496 (89.5%) / 618,199 (89.5%) |
| ANT | 8,452 (99.5%) / 4,516 (99.7%) |
| GOOG | 4,326 (99.5%) / 8,807 (99.6%) |
| NVDA | 8,296 (99.4%) / 8,898 (99.6%) |

Choices in the submitted `trader.py`:
- **v1 defaults** (tickets 01-02): Closed is found by the zero-volume rule. Fair value is the Stock Mid, and the ETF NAV at the published weights. The ETFs take every level with Edge > 0, best level first. Quotes sit at Mid ± 1 when that side has Edge > 0, sized to the room left after Takes. On Closed ticks the Filtered price (Kalman filter) stands in for the Closed Stocks, so the ETFs keep trading. Limits come from `state.pos_limit`.
- **Ticket 04: reset stays** (`CARRY = False`). The covariance restarts at 0 whenever the Closed set changes.
- **Ticket 06: adopted** λ on Open-tick Takes only (TRIO −0.3, PLUS −0.1). It is off on Closed ticks and on Quotes, and every other switch stays at v1.
- Gap still open: the ETF Quote leg against the greedy floor (Look 1). It is not closed in this submission.

**Fill model checked against Look 3's Fills.** This is a reread of the Look 3 run; it decides nothing and `trader.py` is unchanged. Each Look 3 order that rested and did not cross the book was put through `tick_chances`'s Quote rule. The rule: the Bot on the other side reaches our price q, and market volume at q or better fills first. The prediction was compared with the vendor engine's Quote Fills per tick, product, side and price.
- They match exactly in both Halves: 2,149 / 2,188 Fills, 0 Lots over or under on any product, and the Quote Edge is identical (TRIO 6,438 / 4,934, PLUS 5,927 / 6,012).
- Every Take Fill (8,955 / 9,063) is at a displayed price and within that price's displayed volume. No Quote Lots were Limit-blocked.
- Not tested: the Trader always quotes inside the spread, so nothing is ever ahead of it. The rule's book-priority branch, and its shortcut of reading priority from the book before our Takes, never ran. That branch is where many of the floor's Quotes, set at the Bot's own price, would sit.
- Ground truth here is the vendor engine. No real scored Fills exist.

Looks used: 3 of 3. The submission zip is `submissions/Miles_round_3.zip`, holding `trader.py` only. It is committed only after the user confirms it was sent.

<!-- analysis:start -->
## Analysis (generated)

| product | Half | ticks | mean spread | spread range | share no Mid change | Mid change sd | Mid change range |
|---|---|---|---|---|---|---|---|
| ANT | in_sample | 2500 | 4.000 | 4-4 | 0.192 | 2.05 | -9 to +6 |
| ANT | held_out | 1250 | 4.000 | 4-4 | 0.189 | 2.02 | -6 to +7 |
| ETF_AI_TRIO | in_sample | 2500 | 10.000 | 10-10 | 0.016 | 24.16 | -108 to +91 |
| ETF_AI_TRIO | held_out | 2500 | 10.000 | 10-10 | 0.016 | 24.07 | -74 to +72 |
| ETF_NVDA_PLUS | in_sample | 2500 | 4.000 | 4-4 | 0.029 | 15.87 | -57 to +51 |
| ETF_NVDA_PLUS | held_out | 2500 | 4.000 | 4-4 | 0.021 | 15.66 | -48 to +52 |
| GOOG | in_sample | 1250 | 4.000 | 4-4 | 0.187 | 2.03 | -6 to +6 |
| GOOG | held_out | 2500 | 4.000 | 4-4 | 0.186 | 2.07 | -8 to +7 |
| NVDA | in_sample | 2425 | 4.000 | 4-4 | 0.193 | 2.03 | -7 to +6 |
| NVDA | held_out | 2500 | 4.000 | 4-4 | 0.208 | 2.07 | -7 to +7 |

Figures: `figures/<product>.png` (grey: Closed ticks), `figures/dynamics.png`, `figures/markouts.png`,
`figures/take_markouts.png`.

Closed Stock ticks are left out of the table above and the book levels, distributions and dynamics below.

### Closed Stocks

Closed = zero volume at every level on both sides (the rule, never tick ranges). Windows end at the Half's
edge. last open Mid = the Mid on the tick before the window (blank at a Half's first tick); reopen Mid = the
first tick after it. implied = the rebuilt Stock value (from the ETFs and open Stocks) on the window's last
tick. jump = reopen - last open (or frozen when blank); miss = reopen - implied.

| Stock | Half | start | end | length | last open Mid | frozen Mid | reopen Mid | implied | jump | miss |
|---|---|---|---|---|---|---|---|---|---|---|
| ANT | held_out | 2501 | 3750 | 1250 |  | 2209 | 2203 | 2212 | -6 | -9 |
| GOOG | in_sample | 751 | 2000 | 1250 | 930 | 930 | 993 | 1003 | +63 | -10 |
| NVDA | in_sample | 1501 | 1575 | 75 | 1498 | 1498 | 1516 | 1508 | +18 | +8 |

ANT and GOOG Closed together (rebuilt NAV unknown): in_sample 0 ticks of 2500, held_out 0 ticks of 2500.

Bots on Closed Stocks (Bot rows on a Closed tick with size > 0 on either side; prices and sizes of those):

| Stock | Half | Closed ticks | Bot rows with size > 0 | bid prices | ask prices | sizes |
|---|---|---|---|---|---|---|
| ANT | in_sample | 0 | 0 | - | - | - |
| ANT | held_out | 1250 | 0 | - | - | - |
| GOOG | in_sample | 1250 | 0 | - | - | - |
| GOOG | held_out | 0 | 0 | - | - | - |
| NVDA | in_sample | 75 | 0 | - | - | - |
| NVDA | held_out | 0 | 0 | - | - | - |

### Fair value candidates

Premium = ETF Mid - NAV, per candidate: stale (Closed Stock at its frozen Mid), rebuilt (Closed Stock solved
from the ETFs and open Stocks), smoothed (the ETF's own Mid, exponential weight 0.1 on the current tick,
restarted each Half), filtered (Closed Stock at its Filtered price: in-sample fit, frozen; ticket 07).
Open = every Stock open; Closed = any Stock Closed. On Open ticks stale = rebuilt = filtered.
When TRIO solves the Closed Stock its rebuilt Premium is 0 by construction. mean = constant offset;
integer = share of Premiums that are whole ticks; unknown = ticks where rebuilt is NaN.

| ETF | Half | ticks | candidate | n | unknown | mean | sd | integer | p1 | p50 | p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | Open | stale | 1250 | 0 | -0.168 | 12.658 | 1.000 | -29.5 | +0.0 | +30.0 |
| ETF_AI_TRIO | in_sample | Open | rebuilt | 1250 | 0 | -0.168 | 12.658 | 1.000 | -29.5 | +0.0 | +30.0 |
| ETF_AI_TRIO | in_sample | Open | smoothed | 1250 | 0 | +0.147 | 14.465 | 0.001 | -33.5 | +0.5 | +33.3 |
| ETF_AI_TRIO | in_sample | Open | filtered | 1250 | 0 | -0.168 | 12.658 | 1.000 | -29.5 | +0.0 | +30.0 |
| ETF_AI_TRIO | in_sample | Closed | stale | 1250 | 0 | +19.438 | 38.866 | 1.000 | -46.0 | +10.0 | +94.0 |
| ETF_AI_TRIO | in_sample | Closed | rebuilt | 1250 | 0 | +0.000 | 0.000 | 1.000 | +0.0 | +0.0 | +0.0 |
| ETF_AI_TRIO | in_sample | Closed | smoothed | 1250 | 0 | +1.798 | 14.877 | 0.000 | -32.9 | +1.8 | +37.4 |
| ETF_AI_TRIO | in_sample | Closed | filtered | 1250 | 0 | +0.103 | 12.376 | 0.000 | -27.9 | +0.2 | +29.8 |
| ETF_AI_TRIO | in_sample | all | stale | 2500 | 0 | +9.635 | 30.516 | 1.000 | -42.0 | +2.0 | +89.0 |
| ETF_AI_TRIO | in_sample | all | rebuilt | 2500 | 0 | -0.084 | 8.949 | 1.000 | -26.0 | +0.0 | +26.0 |
| ETF_AI_TRIO | in_sample | all | smoothed | 2500 | 0 | +0.972 | 14.693 | 0.000 | -33.7 | +1.1 | +35.2 |
| ETF_AI_TRIO | in_sample | all | filtered | 2500 | 0 | -0.033 | 12.516 | 0.500 | -29.0 | +0.0 | +30.0 |
| ETF_AI_TRIO | held_out | Open | stale | 1250 | 0 | +0.085 | 12.845 | 1.000 | -30.0 | +0.0 | +29.0 |
| ETF_AI_TRIO | held_out | Open | rebuilt | 1250 | 0 | +0.085 | 12.845 | 1.000 | -30.0 | +0.0 | +29.0 |
| ETF_AI_TRIO | held_out | Open | smoothed | 1250 | 0 | +0.392 | 15.027 | 0.000 | -32.9 | +0.2 | +34.9 |
| ETF_AI_TRIO | held_out | Open | filtered | 1250 | 0 | +0.085 | 12.845 | 1.000 | -30.0 | +0.0 | +29.0 |
| ETF_AI_TRIO | held_out | Closed | stale | 1250 | 0 | -12.031 | 18.324 | 1.000 | -53.0 | -12.0 | +31.0 |
| ETF_AI_TRIO | held_out | Closed | rebuilt | 1250 | 0 | +0.000 | 0.000 | 1.000 | +0.0 | +0.0 | +0.0 |
| ETF_AI_TRIO | held_out | Closed | smoothed | 1250 | 0 | +0.312 | 14.539 | 0.001 | -31.9 | +0.1 | +33.7 |
| ETF_AI_TRIO | held_out | Closed | filtered | 1250 | 0 | -0.193 | 12.031 | 0.000 | -27.8 | -0.2 | +26.6 |
| ETF_AI_TRIO | held_out | all | stale | 2500 | 0 | -5.973 | 16.941 | 1.000 | -49.0 | -5.0 | +29.0 |
| ETF_AI_TRIO | held_out | all | rebuilt | 2500 | 0 | +0.042 | 9.081 | 1.000 | -26.0 | +0.0 | +26.0 |
| ETF_AI_TRIO | held_out | all | smoothed | 2500 | 0 | +0.352 | 14.782 | 0.000 | -32.3 | +0.2 | +34.6 |
| ETF_AI_TRIO | held_out | all | filtered | 2500 | 0 | -0.054 | 12.443 | 0.500 | -28.9 | +0.0 | +28.0 |
| ETF_NVDA_PLUS | in_sample | Open | stale | 1250 | 0 | +0.014 | 8.068 | 1.000 | -20.0 | +0.0 | +18.5 |
| ETF_NVDA_PLUS | in_sample | Open | rebuilt | 1250 | 0 | +0.014 | 8.068 | 1.000 | -20.0 | +0.0 | +18.5 |
| ETF_NVDA_PLUS | in_sample | Open | smoothed | 1250 | 0 | -0.425 | 13.185 | 0.001 | -31.5 | -0.6 | +29.0 |
| ETF_NVDA_PLUS | in_sample | Open | filtered | 1250 | 0 | +0.014 | 8.068 | 1.000 | -20.0 | +0.0 | +18.5 |
| ETF_NVDA_PLUS | in_sample | Closed | stale | 1250 | 0 | +19.846 | 38.539 | 1.000 | -42.0 | +8.0 | +99.0 |
| ETF_NVDA_PLUS | in_sample | Closed | rebuilt | 1250 | 0 | -0.053 | 12.324 | 1.000 | -29.0 | +0.0 | +29.5 |
| ETF_NVDA_PLUS | in_sample | Closed | smoothed | 1250 | 0 | +2.224 | 14.405 | 0.000 | -30.4 | +1.7 | +35.8 |
| ETF_NVDA_PLUS | in_sample | Closed | filtered | 1250 | 0 | -0.004 | 7.084 | 0.000 | -16.0 | +0.1 | +16.1 |
| ETF_NVDA_PLUS | in_sample | all | stale | 2500 | 0 | +9.930 | 29.550 | 1.000 | -38.0 | +2.0 | +87.0 |
| ETF_NVDA_PLUS | in_sample | all | rebuilt | 2500 | 0 | -0.020 | 10.414 | 1.000 | -26.0 | +0.0 | +25.0 |
| ETF_NVDA_PLUS | in_sample | all | smoothed | 2500 | 0 | +0.899 | 13.869 | 0.000 | -31.2 | +0.7 | +32.6 |
| ETF_NVDA_PLUS | in_sample | all | filtered | 2500 | 0 | +0.005 | 7.591 | 0.500 | -18.0 | +0.0 | +18.0 |
| ETF_NVDA_PLUS | held_out | Open | stale | 1250 | 0 | +0.146 | 7.385 | 1.000 | -17.5 | +0.0 | +16.0 |
| ETF_NVDA_PLUS | held_out | Open | rebuilt | 1250 | 0 | +0.146 | 7.385 | 1.000 | -17.5 | +0.0 | +16.0 |
| ETF_NVDA_PLUS | held_out | Open | smoothed | 1250 | 0 | +1.260 | 14.434 | 0.000 | -33.9 | +2.0 | +31.4 |
| ETF_NVDA_PLUS | held_out | Open | filtered | 1250 | 0 | +0.146 | 7.385 | 1.000 | -17.5 | +0.0 | +16.0 |
| ETF_NVDA_PLUS | held_out | Closed | stale | 1250 | 0 | -11.829 | 15.611 | 1.000 | -47.0 | -11.0 | +23.5 |
| ETF_NVDA_PLUS | held_out | Closed | rebuilt | 1250 | 0 | +0.202 | 12.542 | 1.000 | -27.0 | +0.0 | +29.5 |
| ETF_NVDA_PLUS | held_out | Closed | smoothed | 1250 | 0 | +0.178 | 14.176 | 0.001 | -32.9 | -0.1 | +32.6 |
| ETF_NVDA_PLUS | held_out | Closed | filtered | 1250 | 0 | +0.009 | 7.393 | 0.000 | -16.6 | -0.1 | +17.5 |
| ETF_NVDA_PLUS | held_out | all | stale | 2500 | 0 | -5.841 | 13.599 | 1.000 | -44.0 | -4.0 | +20.0 |
| ETF_NVDA_PLUS | held_out | all | rebuilt | 2500 | 0 | +0.174 | 10.290 | 1.000 | -25.0 | +0.0 | +26.0 |
| ETF_NVDA_PLUS | held_out | all | smoothed | 2500 | 0 | +0.719 | 14.313 | 0.000 | -33.2 | +0.9 | +31.9 |
| ETF_NVDA_PLUS | held_out | all | filtered | 2500 | 0 | +0.078 | 7.388 | 0.500 | -17.0 | +0.0 | +17.1 |

### Bots against Fair value

Fair value: Mid for Stocks, rebuilt NAV for ETFs. Of ticket 03's candidates, stale drifts on Closed ticks
(Premium mean +19 in-sample, -12 held-out) and smoothed is the ETF's own past Mid. On Open ticks rebuilt =
stale; on Closed ticks TRIO's rebuilt NAV is its own Mid (TRIO solves the Closed Stock), so TRIO's Edge FV
there is Edge against its Mid. Edge FV = side x (Bot price - Fair value): the Edge a Quote at the Bot's own
price would earn, positive when the Bot buys above or sells below Fair value. vs Mid = side x (Bot price -
Mid). crosses = the Bot's price reaches the opposite best level (buy >= best ask, sell <= best bid). Sizes
per order; zero-volume sides dropped.

| product | side | Half | orders | size mean | size range | vs Mid mean | vs Mid range | Edge FV mean | Edge FV sd | Edge FV p1 | Edge FV p99 | share Edge FV > 0 | crosses share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ANT | buy | in_sample | 2113 | 12.01 | 2-25 | -0.96 | -8 to +4 | -0.96 | 1.71 | -5.0 | +3.0 | 0.193 | 0.071 |
| ANT | buy | held_out | 1069 | 11.93 | 2-25 | -0.99 | -7 to +3 | -0.99 | 1.72 | -5.0 | +3.0 | 0.196 | 0.070 |
| ANT | sell | in_sample | 2143 | 12.02 | 3-25 | -1.07 | -7 to +5 | -1.07 | 1.69 | -5.0 | +3.0 | 0.181 | 0.060 |
| ANT | sell | held_out | 1070 | 12.04 | 2-26 | -0.97 | -6 to +4 | -0.97 | 1.74 | -5.0 | +3.0 | 0.205 | 0.074 |
| ETF_AI_TRIO | buy | in_sample | 2123 | 12.08 | 2-26 | -0.91 | -7 to +5 | -1.10 | 9.18 | -28.0 | +26.0 | 0.328 | 0.000 |
| ETF_AI_TRIO | buy | held_out | 2115 | 11.97 | 2-25 | -1.08 | -6 to +4 | -1.02 | 9.23 | -27.0 | +25.0 | 0.323 | 0.000 |
| ETF_AI_TRIO | sell | in_sample | 2144 | 12.03 | 2-24 | -1.07 | -6 to +5 | -1.02 | 9.17 | -28.0 | +25.0 | 0.327 | 0.000 |
| ETF_AI_TRIO | sell | held_out | 2127 | 12.02 | 2-28 | -0.97 | -7 to +4 | -0.92 | 9.16 | -27.0 | +24.0 | 0.313 | 0.000 |
| ETF_NVDA_PLUS | buy | in_sample | 2094 | 17.10 | 5-34 | -1.02 | -6 to +5 | -0.96 | 10.56 | -27.0 | +25.0 | 0.436 | 0.072 |
| ETF_NVDA_PLUS | buy | held_out | 2058 | 17.01 | 6-33 | -1.01 | -6 to +5 | -0.96 | 10.32 | -26.0 | +25.0 | 0.428 | 0.069 |
| ETF_NVDA_PLUS | sell | in_sample | 2129 | 16.82 | 5-31 | -1.01 | -7 to +4 | -1.02 | 10.49 | -27.0 | +24.7 | 0.437 | 0.073 |
| ETF_NVDA_PLUS | sell | held_out | 2103 | 17.11 | 4-33 | -1.04 | -7 to +4 | -1.16 | 10.29 | -26.0 | +24.0 | 0.430 | 0.069 |
| GOOG | buy | in_sample | 1066 | 12.13 | 2-25 | -1.02 | -6 to +4 | -1.02 | 1.77 | -5.0 | +3.0 | 0.196 | 0.078 |
| GOOG | buy | held_out | 2115 | 12.08 | 3-27 | -1.00 | -6 to +4 | -1.00 | 1.73 | -5.0 | +3.0 | 0.191 | 0.074 |
| GOOG | sell | in_sample | 1058 | 11.95 | 4-23 | -0.96 | -7 to +4 | -0.96 | 1.80 | -5.0 | +3.0 | 0.212 | 0.093 |
| GOOG | sell | held_out | 2146 | 12.03 | 3-24 | -0.99 | -7 to +5 | -0.99 | 1.75 | -5.0 | +3.0 | 0.199 | 0.072 |
| NVDA | buy | in_sample | 2087 | 11.99 | 2-27 | -1.05 | -7 to +4 | -1.05 | 1.73 | -5.0 | +3.0 | 0.195 | 0.065 |
| NVDA | buy | held_out | 2124 | 11.98 | 3-25 | -0.99 | -7 to +5 | -0.99 | 1.74 | -5.0 | +3.0 | 0.194 | 0.074 |
| NVDA | sell | in_sample | 2081 | 11.94 | 3-23 | -0.95 | -6 to +5 | -0.95 | 1.71 | -5.0 | +3.0 | 0.203 | 0.080 |
| NVDA | sell | held_out | 2140 | 12.15 | 3-26 | -1.02 | -6 to +5 | -1.02 | 1.78 | -5.0 | +3.0 | 0.205 | 0.077 |

Tolerance: Bot price - Mid (side-signed) stays within -8 to +5 over every product, side and Half;
crosses share per row 0.000 to 0.093. Pooled over products, share per value:

- in_sample vs Mid: -8: 0.000, -7: 0.000, -6: 0.003, -5: 0.016, -4: 0.054, -3: 0.120, -2: 0.195, -1: 0.229, +0: 0.190, +1: 0.122, +2: 0.052, +3: 0.016, +4: 0.002, +5: 0.000
- held_out vs Mid: -7: 0.000, -6: 0.003, -5: 0.016, -4: 0.054, -3: 0.122, -2: 0.194, -1: 0.225, +0: 0.190, +1: 0.124, +2: 0.053, +3: 0.015, +4: 0.003, +5: 0.000

Do ETF Bots price off NAV or off Mid? OLS of (Bot price - Mid) on (NAV - Mid) per ETF and side: slope 0 = the
Bots ignore NAV, 1 = they move one for one with it. Open ticks only (on Closed ticks TRIO's NAV - Mid is 0).

| ETF | side | Half | slope | t | n |
|---|---|---|---|---|---|
| ETF_AI_TRIO | buy | in_sample | -0.0056 | -1.37 | 1061 |
| ETF_AI_TRIO | buy | held_out | +0.0031 | 0.73 | 1055 |
| ETF_AI_TRIO | sell | in_sample | +0.0014 | 0.34 | 1086 |
| ETF_AI_TRIO | sell | held_out | +0.0022 | 0.53 | 1064 |
| ETF_NVDA_PLUS | buy | in_sample | +0.0010 | 0.15 | 1054 |
| ETF_NVDA_PLUS | buy | held_out | +0.0123 | 1.75 | 1036 |
| ETF_NVDA_PLUS | sell | in_sample | -0.0018 | -0.27 | 1051 |
| ETF_NVDA_PLUS | sell | held_out | +0.0092 | 1.25 | 1063 |

### Quote Fills and Markouts at Offsets 1-5

Offset k: bid floor(Mid - k), ask ceil(Mid + k), size above any Bot, no limit, each product alone through
vendor process_tick (Bots reach our Quote after the book's volume at the same price). fill prob = share of
the product's Open ticks in the Half with a Fill on that side. Edge per unit against the Mid; Edge FV against
Fair value (rebuilt NAV; ETFs only, a Stock's is its Mid). Markout_h = side x (Mid at Fill - Mid at t+h),
h in (1, 5, 10): positive = the Mid moved against us. keep = Edge - Markout(10) = side x (Mid at t+10 -
price). Size-weighted; t divided by sqrt(h) for overlapping windows; Markouts past the Half's last tick or
into a Closed window dropped. No Fill: row absent.

| product | side | Offset | Half | fill prob | size | Edge | Edge FV (t) | M1 (t) | M5 (t) | M10 (t) | keep (t) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ANT | buy | 1 | held_out | 0.175 | 12.24 | +1.00 | - | -0.09 (-0.6) | -0.11 (-0.1) | +0.20 (0.1) | +0.80 (0.5) |
| ANT | buy | 1 | in_sample | 0.155 | 11.93 | +1.00 | - | -0.20 (-1.8) | -0.74 (-1.3) | -0.71 (-0.6) | +1.71 (1.5) |
| ANT | buy | 2 | held_out | 0.006 | 1.71 | +2.00 | - | -0.50 (-0.5) | -0.08 (-0.0) | +0.42 (0.1) | +1.58 (0.2) |
| ANT | buy | 2 | in_sample | 0.004 | 4.11 | +2.00 | - | -0.30 (-0.9) | -2.35 (-1.1) | -1.19 (-0.2) | +3.19 (0.4) |
| ANT | sell | 1 | held_out | 0.167 | 11.97 | +1.00 | - | +0.07 (0.5) | +0.57 (0.8) | +1.07 (0.7) | -0.07 (-0.0) |
| ANT | sell | 1 | in_sample | 0.163 | 11.99 | +1.00 | - | -0.05 (-0.4) | +0.32 (0.6) | +0.69 (0.6) | +0.31 (0.3) |
| ANT | sell | 2 | held_out | 0.005 | 2.83 | +2.00 | - | +0.29 (0.4) | -0.94 (-0.2) | -2.12 (-0.2) | +4.12 (0.3) |
| ANT | sell | 2 | in_sample | 0.002 | 4.60 | +2.00 | - | -1.22 (-1.2) | -2.35 (-0.5) | -2.43 (-0.6) | +4.43 (1.1) |
| ETF_AI_TRIO | buy | 1 | held_out | 0.167 | 11.88 | +1.00 | +0.98 (2.1) | +1.11 (0.9) | +1.80 (0.7) | +0.56 (0.2) | +0.44 (0.1) |
| ETF_AI_TRIO | buy | 1 | in_sample | 0.160 | 12.04 | +1.00 | +1.14 (2.4) | -0.66 (-0.6) | -1.02 (-0.4) | -0.08 (-0.0) | +1.08 (0.3) |
| ETF_AI_TRIO | buy | 2 | held_out | 0.062 | 11.90 | +2.00 | +1.80 (2.7) | +0.35 (0.2) | +3.05 (0.7) | +0.18 (0.0) | +1.82 (0.3) |
| ETF_AI_TRIO | buy | 2 | in_sample | 0.050 | 11.94 | +2.00 | +2.90 (3.2) | -2.02 (-0.9) | -1.66 (-0.4) | -1.21 (-0.2) | +3.21 (0.5) |
| ETF_AI_TRIO | buy | 3 | held_out | 0.013 | 11.33 | +3.00 | +4.24 (2.7) | -2.02 (-0.5) | +1.71 (0.2) | -4.39 (-0.3) | +7.39 (0.6) |
| ETF_AI_TRIO | buy | 3 | in_sample | 0.015 | 12.13 | +3.00 | +4.07 (2.0) | -7.82 (-1.8) | -9.60 (-1.0) | -6.63 (-0.7) | +9.63 (1.0) |
| ETF_AI_TRIO | buy | 4 | held_out | 0.002 | 10.20 | +4.00 | +4.00 (inf) | -9.76 (-1.0) | -12.02 (-0.4) | -0.41 (-0.0) | +4.41 (0.1) |
| ETF_AI_TRIO | buy | 4 | in_sample | 0.004 | 10.33 | +4.00 | +1.89 (1.3) | -4.34 (-0.7) | -19.91 (-1.1) | -8.46 (-0.3) | +12.46 (0.5) |
| ETF_AI_TRIO | sell | 1 | held_out | 0.158 | 12.15 | +1.00 | +1.26 (2.5) | -0.24 (-0.2) | -0.19 (-0.1) | -0.84 (-0.2) | +1.84 (0.5) |
| ETF_AI_TRIO | sell | 1 | in_sample | 0.172 | 12.37 | +1.00 | +0.87 (1.8) | +1.18 (0.9) | +0.87 (0.3) | +2.39 (0.6) | -1.39 (-0.4) |
| ETF_AI_TRIO | sell | 2 | held_out | 0.056 | 12.23 | +2.00 | +2.53 (3.6) | -0.88 (-0.5) | -1.39 (-0.3) | -3.33 (-0.6) | +5.33 (0.9) |
| ETF_AI_TRIO | sell | 2 | in_sample | 0.067 | 12.45 | +2.00 | +2.03 (3.2) | +2.14 (1.1) | +0.49 (0.1) | +4.01 (0.7) | -2.01 (-0.3) |
| ETF_AI_TRIO | sell | 3 | held_out | 0.012 | 13.72 | +3.00 | +2.46 (1.6) | +1.76 (0.4) | +2.20 (0.3) | -2.37 (-0.2) | +5.37 (0.4) |
| ETF_AI_TRIO | sell | 3 | in_sample | 0.018 | 11.56 | +3.00 | +2.97 (2.9) | -0.95 (-0.3) | -1.92 (-0.3) | -0.69 (-0.1) | +3.69 (0.3) |
| ETF_AI_TRIO | sell | 4 | held_out | 0.003 | 12.62 | +4.00 | +4.79 (2.5) | -6.55 (-1.3) | -8.58 (-0.8) | -5.59 (-0.3) | +9.59 (0.6) |
| ETF_AI_TRIO | sell | 4 | in_sample | 0.004 | 11.22 | +4.00 | +2.23 (0.8) | -4.15 (-0.6) | -9.61 (-0.5) | +0.79 (0.1) | +3.21 (0.3) |
| ETF_NVDA_PLUS | buy | 1 | held_out | 0.168 | 17.04 | +1.00 | +0.20 (0.4) | +0.79 (1.0) | -0.06 (-0.0) | -1.11 (-0.3) | +2.11 (0.6) |
| ETF_NVDA_PLUS | buy | 1 | in_sample | 0.163 | 16.75 | +1.00 | +1.05 (1.9) | -0.46 (-0.6) | -1.22 (-0.6) | -0.92 (-0.3) | +1.92 (0.6) |
| ETF_NVDA_PLUS | buy | 2 | held_out | 0.022 | 3.96 | +2.00 | -0.11 (-0.1) | +1.17 (0.4) | -1.21 (-0.2) | -0.22 (-0.0) | +2.22 (0.2) |
| ETF_NVDA_PLUS | buy | 2 | in_sample | 0.022 | 4.35 | +2.00 | +1.32 (0.6) | +0.94 (0.4) | -0.67 (-0.1) | -2.18 (-0.2) | +4.18 (0.5) |
| ETF_NVDA_PLUS | sell | 1 | held_out | 0.156 | 16.84 | +1.00 | +1.51 (2.7) | +1.10 (1.4) | +0.66 (0.3) | +1.69 (0.5) | -0.69 (-0.2) |
| ETF_NVDA_PLUS | sell | 1 | in_sample | 0.160 | 17.11 | +1.00 | +1.73 (3.2) | -0.74 (-0.9) | -0.68 (-0.3) | +0.92 (0.3) | +0.08 (0.0) |
| ETF_NVDA_PLUS | sell | 2 | held_out | 0.016 | 4.12 | +2.00 | +2.85 (1.7) | +1.03 (0.4) | -0.44 (-0.1) | +0.16 (0.0) | +1.84 (0.2) |
| ETF_NVDA_PLUS | sell | 2 | in_sample | 0.021 | 4.42 | +2.00 | +0.23 (0.1) | -0.94 (-0.5) | -0.79 (-0.1) | -4.20 (-0.4) | +6.20 (0.7) |
| GOOG | buy | 1 | held_out | 0.171 | 12.15 | +1.00 | - | -0.09 (-0.9) | +0.07 (0.1) | +0.27 (0.3) | +0.73 (0.7) |
| GOOG | buy | 1 | in_sample | 0.179 | 12.26 | +1.00 | - | -0.14 (-1.0) | -0.31 (-0.4) | -0.58 (-0.4) | +1.58 (1.0) |
| GOOG | buy | 2 | held_out | 0.005 | 2.62 | +2.00 | - | +0.03 (0.0) | -1.21 (-0.4) | +1.06 (0.1) | +0.94 (0.1) |
| GOOG | buy | 2 | in_sample | 0.004 | 2.80 | +2.00 | - | -0.93 (-1.2) | +1.21 (0.2) | +4.00 (0.6) | -2.00 (-0.3) |
| GOOG | sell | 1 | held_out | 0.162 | 12.26 | +1.00 | - | -0.00 (-0.0) | -0.31 (-0.6) | -0.32 (-0.3) | +1.32 (1.2) |
| GOOG | sell | 1 | in_sample | 0.167 | 11.99 | +1.00 | - | -0.16 (-1.1) | +0.14 (0.2) | +0.29 (0.2) | +0.71 (0.4) |
| GOOG | sell | 2 | held_out | 0.005 | 2.25 | +2.00 | - | +0.33 (0.3) | +1.04 (0.2) | +1.19 (0.3) | +0.81 (0.2) |
| GOOG | sell | 2 | in_sample | 0.006 | 2.71 | +2.00 | - | -0.68 (-1.4) | +1.26 (0.5) | +3.42 (0.5) | -1.42 (-0.2) |
| NVDA | buy | 1 | held_out | 0.175 | 12.16 | +1.00 | - | -0.26 (-2.4) | -0.33 (-0.7) | -0.52 (-0.5) | +1.52 (1.5) |
| NVDA | buy | 1 | in_sample | 0.174 | 11.95 | +1.00 | - | +0.08 (0.8) | +0.29 (0.6) | +0.42 (0.4) | +0.58 (0.6) |
| NVDA | buy | 2 | held_out | 0.005 | 1.92 | +2.00 | - | +0.65 (1.6) | -0.04 (-0.0) | -3.00 (-0.6) | +5.00 (1.0) |
| NVDA | buy | 2 | in_sample | 0.005 | 2.33 | +2.00 | - | -0.21 (-0.3) | +0.04 (0.0) | -0.79 (-0.1) | +2.79 (0.4) |
| NVDA | sell | 1 | held_out | 0.165 | 11.90 | +1.00 | - | +0.12 (1.2) | +0.29 (0.5) | +0.58 (0.5) | +0.42 (0.4) |
| NVDA | sell | 1 | in_sample | 0.167 | 11.99 | +1.00 | - | -0.08 (-0.8) | +0.01 (0.0) | -0.20 (-0.2) | +1.20 (1.2) |
| NVDA | sell | 2 | held_out | 0.004 | 3.27 | +2.00 | - | +0.50 (0.5) | +3.67 (0.9) | +1.94 (0.3) | +0.06 (0.0) |
| NVDA | sell | 2 | in_sample | 0.007 | 3.00 | +2.00 | - | -0.74 (-1.4) | -1.15 (-0.5) | -3.24 (-0.7) | +5.24 (1.1) |

- Adverse selection (positive Markout holding in both Halves): none.
- Markouts in our favour that hold: none.
- Positive keep that holds in both Halves: none.
- Negative keep that holds in both Halves: none.

Does Quoting pay? Both sides together, per Open tick, no limit (so an upper bound on what one Position can
take): Edge FV per tick = sum of size x Edge FV / Open ticks; keep per tick = sum of size x keep(10) /
Open ticks. Offsets inside the book: TRIO (10 wide) 1-4, the 4-wide books 1; at the touch: TRIO 5, others 2.

| product | Offset | in-sample Edge FV / tick | keep / tick | held-out Edge FV / tick | keep / tick |
|---|---|---|---|---|---|
| ANT | 1 | +3.80 | +3.76 | +4.15 | +1.56 |
| ANT | 2 | +0.05 | +0.09 | +0.05 | +0.07 |
| ANT | 3 | +0.00 | +0.00 | +0.00 | +0.00 |
| ANT | 4 | +0.00 | +0.00 | +0.00 | +0.00 |
| ANT | 5 | +0.00 | +0.00 | +0.00 | +0.00 |
| ETF_AI_TRIO | 1 | +4.03 | -0.86 | +4.36 | +4.39 |
| ETF_AI_TRIO | 2 | +3.42 | +0.20 | +3.05 | +4.96 |
| ETF_AI_TRIO | 3 | +1.37 | +2.48 | +1.03 | +1.96 |
| ETF_AI_TRIO | 4 | +0.16 | +0.59 | +0.28 | +0.48 |
| ETF_AI_TRIO | 5 | +0.00 | +0.00 | +0.00 | +0.00 |
| ETF_NVDA_PLUS | 1 | +7.59 | +5.43 | +4.52 | +4.23 |
| ETF_NVDA_PLUS | 2 | +0.15 | +0.95 | +0.18 | +0.32 |
| ETF_NVDA_PLUS | 3 | +0.00 | +0.00 | +0.00 | +0.00 |
| ETF_NVDA_PLUS | 4 | +0.00 | +0.00 | +0.00 | +0.00 |
| ETF_NVDA_PLUS | 5 | +0.00 | +0.00 | +0.00 | +0.00 |
| GOOG | 1 | +4.20 | +4.84 | +4.06 | +4.11 |
| GOOG | 2 | +0.05 | -0.04 | +0.05 | +0.02 |
| GOOG | 3 | +0.00 | +0.00 | +0.00 | +0.00 |
| GOOG | 4 | +0.00 | +0.00 | +0.00 | +0.00 |
| GOOG | 5 | +0.00 | +0.00 | +0.00 | +0.00 |
| NVDA | 1 | +4.09 | +3.59 | +4.09 | +4.06 |
| NVDA | 2 | +0.06 | +0.13 | +0.05 | +0.05 |
| NVDA | 3 | +0.00 | +0.00 | +0.00 | +0.00 |
| NVDA | 4 | +0.00 | +0.00 | +0.00 | +0.00 |
| NVDA | 5 | +0.00 | +0.00 | +0.00 | +0.00 |

Figure: `figures/markouts.png` (against the Mid; solid in-sample, dashed held-out).

### Ceilings per tactic

Edge in ticks summed over the Half, limit 40 per product. Market making: every Bot order at its own
price; taking: every displayed level (3 a side) better than Fair value; both positive Edge only, best first,
at most 40 units per side per tick from a flat Position (carried Positions: the Feasible Ceiling).
Basket arbitrage: the ETF Take hedged with Stock Takes at displayed prices, unit by unit while a unit
profits, every leg within 40 (NVDA caps PLUS at 20); the crossed Stock spreads are the Hedge cost,
already netted; no Fair value. PLUS vs TRIO + NVDA: the same at tradeable prices. Directional: |Fair value
change| x 40, perfect foresight, scale only; on Closed ticks TRIO's rebuilt NAV is its own noisy
Mid, so its directional row there tracks the Mid's noise, not NAV. Fair value: Mid for Stocks, NAV for
ETFs. Open = every Stock open; Closed = any Stock Closed, with each Fair value candidate for the ETFs'
Fair-value tactics (stale, rebuilt, smoothed, filtered = NAV at the Filtered price, filtered-price ticket 07;
rebuilt unknown when ANT and GOOG are Closed together adds 0).
lost to limit = 1 - Edge at the limit / Edge with no limit, within a tick from flat: a lower bound, since
carried Positions bind more (ticket 06). On Closed ticks TRIO's rebuilt NAV is TRIO's own Mid, so its rebuilt
taking is 0 by construction and market making is Edge against the Mid: not like for like with stale or
smoothed. PLUS rebuilt there is TRIO + NVDA, so it overlaps PLUS vs TRIO + NVDA. Each tactic on its own line.

| product | tactic | Half | Open / Closed | Fair value | n ticks | Edge at limit | units | Edge no limit | lost to limit |
|---|---|---|---|---|---|---|---|---|---|
| ANT | market making | in_sample | Open | - | 1250 | 6671 | 4676 | 6671 | 0.000 |
| ANT | market making | in_sample | Closed | - | 1250 | 7178 | 4831 | 7178 | 0.000 |
| ANT | market making | held_out | Open | - | 1250 | 7704 | 5183 | 7704 | 0.000 |
| ANT | market making | held_out | Closed | - | 1250 | 0 | 0 | 0 | - |
| ANT | taking | in_sample | Open | - | 1250 | 0 | 0 | 0 | - |
| ANT | taking | in_sample | Closed | - | 1250 | 0 | 0 | 0 | - |
| ANT | taking | held_out | Open | - | 1250 | 0 | 0 | 0 | - |
| ANT | taking | held_out | Closed | - | 1250 | 0 | 0 | 0 | - |
| ANT | directional | in_sample | Open | - | 1250 | 81280 | - | - | - |
| ANT | directional | in_sample | Closed | - | 1250 | 80040 | - | - | - |
| ANT | directional | held_out | Open | - | 1250 | 79760 | - | - | - |
| ANT | directional | held_out | Closed | - | 1250 | 240 | - | - | - |
| ETF_AI_TRIO | market making | in_sample | Open | rebuilt | 1250 | 120218 | 11802 | 120218 | 0.000 |
| ETF_AI_TRIO | market making | in_sample | Closed | stale | 1250 | 415174 | 12069 | 415174 | 0.000 |
| ETF_AI_TRIO | market making | in_sample | Closed | rebuilt | 1250 | 7736 | 5171 | 7736 | 0.000 |
| ETF_AI_TRIO | market making | in_sample | Closed | smoothed | 1250 | 138152 | 11837 | 138152 | 0.000 |
| ETF_AI_TRIO | market making | in_sample | Closed | filtered | 1250 | 109875 | 11696 | 109875 | 0.000 |
| ETF_AI_TRIO | market making | held_out | Open | rebuilt | 1250 | 119341 | 11415 | 119341 | 0.000 |
| ETF_AI_TRIO | market making | held_out | Closed | stale | 1250 | 215028 | 11986 | 215028 | 0.000 |
| ETF_AI_TRIO | market making | held_out | Closed | rebuilt | 1250 | 6728 | 4639 | 6728 | 0.000 |
| ETF_AI_TRIO | market making | held_out | Closed | smoothed | 1250 | 133766 | 12080 | 133766 | 0.000 |
| ETF_AI_TRIO | market making | held_out | Closed | filtered | 1250 | 111578 | 12027 | 111578 | 0.000 |
| ETF_AI_TRIO | taking | in_sample | Open | rebuilt | 1250 | 271952 | 31095 | 592573 | 0.541 |
| ETF_AI_TRIO | taking | in_sample | Closed | stale | 1250 | 1474560 | 43483 | 3461528 | 0.574 |
| ETF_AI_TRIO | taking | in_sample | Closed | rebuilt | 1250 | 0 | 0 | 0 | - |
| ETF_AI_TRIO | taking | in_sample | Closed | smoothed | 1250 | 361845 | 35567 | 813234 | 0.555 |
| ETF_AI_TRIO | taking | in_sample | Closed | filtered | 1250 | 259589 | 31929 | 570543 | 0.545 |
| ETF_AI_TRIO | taking | held_out | Open | rebuilt | 1250 | 286268 | 31975 | 629362 | 0.545 |
| ETF_AI_TRIO | taking | held_out | Closed | stale | 1250 | 633341 | 39718 | 1453947 | 0.564 |
| ETF_AI_TRIO | taking | held_out | Closed | rebuilt | 1250 | 0 | 0 | 0 | - |
| ETF_AI_TRIO | taking | held_out | Closed | smoothed | 1250 | 346361 | 35689 | 774698 | 0.553 |
| ETF_AI_TRIO | taking | held_out | Closed | filtered | 1250 | 257585 | 33723 | 565880 | 0.545 |
| ETF_AI_TRIO | basket arbitrage | in_sample | Open | - | 1250 | 102315 | 13720 | 156970 | 0.348 |
| ETF_AI_TRIO | basket arbitrage | in_sample | Closed | - | 1250 | 0 | 0 | 0 | - |
| ETF_AI_TRIO | basket arbitrage | held_out | Open | - | 1250 | 105378 | 15161 | 155586 | 0.323 |
| ETF_AI_TRIO | basket arbitrage | held_out | Closed | - | 1250 | 0 | 0 | 0 | - |
| ETF_AI_TRIO | directional | in_sample | Open | rebuilt | 1250 | 158640 | - | - | - |
| ETF_AI_TRIO | directional | in_sample | Closed | stale | 1250 | 127800 | - | - | - |
| ETF_AI_TRIO | directional | in_sample | Closed | rebuilt | 1250 | 938560 | - | - | - |
| ETF_AI_TRIO | directional | in_sample | Closed | smoothed | 1250 | 66376 | - | - | - |
| ETF_AI_TRIO | directional | in_sample | Closed | filtered | 1250 | 158446 | - | - | - |
| ETF_AI_TRIO | directional | held_out | Open | rebuilt | 1250 | 167360 | - | - | - |
| ETF_AI_TRIO | directional | held_out | Closed | stale | 1250 | 125720 | - | - | - |
| ETF_AI_TRIO | directional | held_out | Closed | rebuilt | 1250 | 955920 | - | - | - |
| ETF_AI_TRIO | directional | held_out | Closed | smoothed | 1250 | 64828 | - | - | - |
| ETF_AI_TRIO | directional | held_out | Closed | filtered | 1250 | 158288 | - | - | - |
| ETF_NVDA_PLUS | market making | in_sample | Open | rebuilt | 1250 | 100603 | 15762 | 100603 | 0.000 |
| ETF_NVDA_PLUS | market making | in_sample | Closed | stale | 1250 | 588280 | 17152 | 588280 | 0.000 |
| ETF_NVDA_PLUS | market making | in_sample | Closed | rebuilt | 1250 | 155351 | 15606 | 155351 | 0.000 |
| ETF_NVDA_PLUS | market making | in_sample | Closed | smoothed | 1250 | 193946 | 16965 | 193946 | 0.000 |
| ETF_NVDA_PLUS | market making | in_sample | Closed | filtered | 1250 | 89247 | 15902 | 89247 | 0.000 |
| ETF_NVDA_PLUS | market making | held_out | Open | rebuilt | 1250 | 88471 | 14585 | 88471 | 0.000 |
| ETF_NVDA_PLUS | market making | held_out | Closed | stale | 1250 | 257085 | 16487 | 257085 | 0.000 |
| ETF_NVDA_PLUS | market making | held_out | Closed | rebuilt | 1250 | 158107 | 15913 | 158107 | 0.000 |
| ETF_NVDA_PLUS | market making | held_out | Closed | smoothed | 1250 | 185859 | 16659 | 185859 | 0.000 |
| ETF_NVDA_PLUS | market making | held_out | Closed | filtered | 1250 | 90553 | 15852 | 90553 | 0.000 |
| ETF_NVDA_PLUS | taking | in_sample | Open | rebuilt | 1250 | 209762 | 35384 | 439999 | 0.523 |
| ETF_NVDA_PLUS | taking | in_sample | Closed | stale | 1250 | 1585078 | 46084 | 3732246 | 0.575 |
| ETF_NVDA_PLUS | taking | in_sample | Closed | rebuilt | 1250 | 362921 | 38144 | 799462 | 0.546 |
| ETF_NVDA_PLUS | taking | in_sample | Closed | smoothed | 1250 | 466660 | 42799 | 1043978 | 0.553 |
| ETF_NVDA_PLUS | taking | in_sample | Closed | filtered | 1250 | 174577 | 35677 | 359948 | 0.515 |
| ETF_NVDA_PLUS | taking | held_out | Open | rebuilt | 1250 | 184914 | 33442 | 385177 | 0.520 |
| ETF_NVDA_PLUS | taking | held_out | Closed | stale | 1250 | 658496 | 43442 | 1499340 | 0.561 |
| ETF_NVDA_PLUS | taking | held_out | Closed | rebuilt | 1250 | 389461 | 40645 | 861103 | 0.548 |
| ETF_NVDA_PLUS | taking | held_out | Closed | smoothed | 1250 | 449667 | 43127 | 1005789 | 0.553 |
| ETF_NVDA_PLUS | taking | held_out | Closed | filtered | 1250 | 186356 | 37093 | 386378 | 0.518 |
| ETF_NVDA_PLUS | basket arbitrage | in_sample | Open | - | 1250 | 15576 | 3589 | 19776 | 0.212 |
| ETF_NVDA_PLUS | basket arbitrage | in_sample | Closed | - | 1250 | 0 | 0 | 0 | - |
| ETF_NVDA_PLUS | basket arbitrage | held_out | Open | - | 1250 | 10622 | 2887 | 13148 | 0.192 |
| ETF_NVDA_PLUS | basket arbitrage | held_out | Closed | - | 1250 | 0 | 0 | 0 | - |
| ETF_NVDA_PLUS | PLUS vs TRIO + NVDA | in_sample | Open | - | 1250 | 153841 | 19308 | 260862 | 0.410 |
| ETF_NVDA_PLUS | PLUS vs TRIO + NVDA | in_sample | Closed | - | 1250 | 136081 | 17520 | 230422 | 0.409 |
| ETF_NVDA_PLUS | PLUS vs TRIO + NVDA | held_out | Open | - | 1250 | 164984 | 20829 | 279555 | 0.410 |
| ETF_NVDA_PLUS | PLUS vs TRIO + NVDA | held_out | Closed | - | 1250 | 142139 | 19738 | 235992 | 0.398 |
| ETF_NVDA_PLUS | directional | in_sample | Open | rebuilt | 1250 | 219440 | - | - | - |
| ETF_NVDA_PLUS | directional | in_sample | Closed | stale | 1250 | 195360 | - | - | - |
| ETF_NVDA_PLUS | directional | in_sample | Closed | rebuilt | 1250 | 932600 | - | - | - |
| ETF_NVDA_PLUS | directional | in_sample | Closed | smoothed | 1250 | 64804 | - | - | - |
| ETF_NVDA_PLUS | directional | in_sample | Closed | filtered | 1250 | 222636 | - | - | - |
| ETF_NVDA_PLUS | directional | held_out | Open | rebuilt | 1250 | 236400 | - | - | - |
| ETF_NVDA_PLUS | directional | held_out | Closed | stale | 1250 | 195480 | - | - | - |
| ETF_NVDA_PLUS | directional | held_out | Closed | rebuilt | 1250 | 970400 | - | - | - |
| ETF_NVDA_PLUS | directional | held_out | Closed | smoothed | 1250 | 63096 | - | - | - |
| ETF_NVDA_PLUS | directional | held_out | Closed | filtered | 1250 | 219599 | - | - | - |
| GOOG | market making | in_sample | Open | - | 1250 | 8060 | 5251 | 8060 | 0.000 |
| GOOG | market making | in_sample | Closed | - | 1250 | 0 | 0 | 0 | - |
| GOOG | market making | held_out | Open | - | 1250 | 7164 | 4724 | 7164 | 0.000 |
| GOOG | market making | held_out | Closed | - | 1250 | 7960 | 5417 | 7960 | 0.000 |
| GOOG | taking | in_sample | Open | - | 1250 | 0 | 0 | 0 | - |
| GOOG | taking | in_sample | Closed | - | 1250 | 0 | 0 | 0 | - |
| GOOG | taking | held_out | Open | - | 1250 | 0 | 0 | 0 | - |
| GOOG | taking | held_out | Closed | - | 1250 | 0 | 0 | 0 | - |
| GOOG | directional | in_sample | Open | - | 1250 | 80040 | - | - | - |
| GOOG | directional | in_sample | Closed | - | 1250 | 2520 | - | - | - |
| GOOG | directional | held_out | Open | - | 1250 | 80000 | - | - | - |
| GOOG | directional | held_out | Closed | - | 1250 | 82360 | - | - | - |
| NVDA | market making | in_sample | Open | - | 1250 | 7572 | 5085 | 7572 | 0.000 |
| NVDA | market making | in_sample | Closed | - | 1250 | 6935 | 4825 | 6935 | 0.000 |
| NVDA | market making | held_out | Open | - | 1250 | 7359 | 4947 | 7359 | 0.000 |
| NVDA | market making | held_out | Closed | - | 1250 | 7728 | 5278 | 7728 | 0.000 |
| NVDA | taking | in_sample | Open | - | 1250 | 0 | 0 | 0 | - |
| NVDA | taking | in_sample | Closed | - | 1250 | 0 | 0 | 0 | - |
| NVDA | taking | held_out | Open | - | 1250 | 0 | 0 | 0 | - |
| NVDA | taking | held_out | Closed | - | 1250 | 0 | 0 | 0 | - |
| NVDA | directional | in_sample | Open | - | 1250 | 78480 | - | - | - |
| NVDA | directional | in_sample | Closed | - | 1250 | 76520 | - | - | - |
| NVDA | directional | held_out | Open | - | 1250 | 83040 | - | - | - |
| NVDA | directional | held_out | Closed | - | 1250 | 78080 | - | - | - |

### Feasible Ceiling

Edge in ticks against Fair value (Mid for Stocks, rebuilt NAV for ETFs), summed per Half, limit 40.
Chances per tick: Takes at every displayed level, Quotes on each Bot order; Takes and Quotes share one
Position, carried tick to tick, and each unit counts once. raw = every positive-Edge unit with no limit,
Quotes at the Bot's own price (the Ceilings' taking + market making, no limit). Deductions, in order:
volume beyond the 3 displayed levels or Bot volume (never seen in the data: 0); Closed ticks (a Stock's
own; any Stock's for an ETF, whose NAV is then rebuilt); the limit of 40 on each tactic alone; the
shared limit (Takes and Quotes each given the room under the one limit: room counted twice); book priority
(the Bot fills the market's levels at each price before ours, so a Quote rests at the Bot's price behind
them or inside them for more units at less Edge; one price per Bot order, the best one chosen).
Feasible = the dynamic-programming optimum, which knows the order of chances but not price
direction. greedy = no look-ahead across ticks: each tick's best as it comes, but knowing that tick's Bot
orders (Quotes at the Bot's own price), so only its Takes are causal. look-ahead = Feasible - greedy.
Within a tick buys and sells may interleave, so only the end Position is bound: an upper bound. On Closed
ticks PLUS's rebuilt NAV is TRIO + NVDA, so its Closed raw carries TRIO's Mid noise: large, and deducted.

| product | Half | raw | beyond levels | Closed | limit per tactic | shared limit (double counted room) | book priority | Feasible | greedy | look-ahead |
|---|---|---|---|---|---|---|---|---|---|---|
| ANT | in_sample | 13849 | 0 | 0 | 1055 | 0 | 4300 | 8494 | 8466 | 28 |
| ETF_AI_TRIO | in_sample | 720527 | 0 | 7736 | 122943 | 58472 | 233 | 531143 | 512135 | 19008 |
| ETF_NVDA_PLUS | in_sample | 1495415 | 0 | 954813 | 89053 | 53511 | 8203 | 389835 | 379204 | 10631 |
| GOOG | in_sample | 8060 | 0 | 0 | 935 | 0 | 2778 | 4347 | 4326 | 21 |
| NVDA | in_sample | 14507 | 0 | 0 | 1626 | 0 | 4537 | 8344 | 8306 | 38 |
| ANT | held_out | 7704 | 0 | 0 | 667 | 0 | 2509 | 4528 | 4518 | 10 |
| ETF_AI_TRIO | held_out | 755431 | 0 | 6728 | 138160 | 59061 | 237 | 551245 | 527760 | 23485 |
| ETF_NVDA_PLUS | held_out | 1492858 | 0 | 1019210 | 77469 | 48604 | 7859 | 339716 | 329610 | 10106 |
| GOOG | held_out | 15124 | 0 | 0 | 1396 | 0 | 4885 | 8843 | 8808 | 35 |
| NVDA | held_out | 15087 | 0 | 0 | 1327 | 0 | 4830 | 8930 | 8898 | 32 |
| **all five** | in_sample | **2252358** | **0** | **962549** | **215612** | **111983** | **20051** | **942163** | **912437** | **29726** |
| **all five** | held_out | **2286204** | **0** | **1025938** | **219019** | **107665** | **20320** | **913262** | **879594** | **33668** |

Basket arbitrage, apart (hedged at displayed prices, not added into the Feasible Ceiling):

- in_sample: ETF_AI_TRIO 102315, ETF_NVDA_PLUS 15576
- held_out: ETF_AI_TRIO 105378, ETF_NVDA_PLUS 10622

### Premium noise structure

Premium = ETF Mid - rebuilt NAV, Open ticks only (any Stock Closed: masked; pairs across a gap dropped).
Autocorrelation at lags 1-10; AR(1) with phi = lag-1 ACF would give phi^k at lag k.

| ETF | Half | n | sd | lag 1 | lag 2 | lag 3 | lag 4 | lag 5 | lag 6 | lag 7 | lag 8 | lag 9 | lag 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | 1250 | 12.66 | -0.797 | +0.641 | -0.515 | +0.404 | -0.314 | +0.237 | -0.176 | +0.133 | -0.095 | +0.078 |
| ETF_AI_TRIO | held_out | 1250 | 12.85 | -0.795 | +0.648 | -0.542 | +0.456 | -0.387 | +0.325 | -0.272 | +0.228 | -0.181 | +0.133 |
| ETF_NVDA_PLUS | in_sample | 1250 | 8.07 | -0.828 | +0.691 | -0.586 | +0.494 | -0.409 | +0.330 | -0.259 | +0.200 | -0.157 | +0.110 |
| ETF_NVDA_PLUS | held_out | 1250 | 7.39 | -0.794 | +0.618 | -0.482 | +0.376 | -0.297 | +0.231 | -0.182 | +0.138 | -0.091 | +0.055 |

TRIO-PLUS Premium correlation (pairwise Open ticks; t = r sqrt(n-2) / sqrt(1-r^2)):

| Half | levels r | levels n | changes r | changes n |
|---|---|---|---|---|
| in_sample | +0.264 | 1250 | +0.270 | 1248 |
| held_out | +0.214 | 1250 | +0.213 | 1249 |

AR(p) with an intercept, fitted on in-sample Open ticks only; R^2 of the next tick's Premium (level) and of
its change (forecast - current against actual - current), in-sample and on held-out with in-sample
coefficients. BIC on in-sample picks p for the overlay.

| ETF | p | phi_1..phi_p | BIC | in-sample R^2 level | held-out R^2 level | in-sample R^2 change | held-out R^2 change |
|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | 1 | -0.798 | 5024 | 0.634 | 0.630 | 0.898 | 0.897 |
| ETF_AI_TRIO | 2 | -0.784, +0.018 | 5031 | 0.635 | 0.631 | 0.898 | 0.897 |
| ETF_AI_TRIO | 3 | -0.785, +0.022, +0.006 | 5038 | 0.636 | 0.631 | 0.899 | 0.898 |
| ETF_AI_TRIO | 4 | -0.781, +0.026, -0.013, -0.024 | 5045 | 0.636 | 0.629 | 0.899 | 0.897 |
| ETF_AI_TRIO | 5 | -0.780, +0.026, -0.014, -0.017, +0.010 | 5052 | 0.635 | 0.628 | 0.898 | 0.896 |
| ETF_AI_TRIO | 6 | -0.780, +0.025, -0.014, -0.015, -0.005, -0.019 | 5058 | 0.634 | 0.626 | 0.898 | 0.896 |
| ETF_AI_TRIO | 7 | -0.779, +0.025, -0.013, -0.015, -0.006, -0.012, +0.010 | 5065 | 0.633 | 0.626 | 0.898 | 0.896 |
| ETF_AI_TRIO | 8 | -0.780, +0.024, -0.013, -0.015, -0.005, -0.012, +0.017, +0.010 | 5072 | 0.633 | 0.626 | 0.898 | 0.896 |
| ETF_AI_TRIO | 9 | -0.779, +0.026, -0.013, -0.015, -0.006, -0.011, +0.019, +0.020, +0.012 | 5079 | 0.633 | 0.626 | 0.898 | 0.896 |
| ETF_AI_TRIO | 10 | -0.781, +0.025, -0.012, -0.014, -0.007, -0.011, +0.018, +0.019, +0.038, +0.033 | 5085 | 0.634 | 0.626 | 0.898 | 0.896 |
| ETF_AI_TRIO | **BIC picks 1** | | | | | | |
| ETF_NVDA_PLUS | 1 | -0.828 | 3734 | 0.685 | 0.627 | 0.914 | 0.896 |
| ETF_NVDA_PLUS | 2 | -0.813, +0.018 | 3741 | 0.685 | 0.627 | 0.914 | 0.896 |
| ETF_NVDA_PLUS | 3 | -0.812, -0.006, -0.031 | 3747 | 0.686 | 0.630 | 0.914 | 0.897 |
| ETF_NVDA_PLUS | 4 | -0.812, -0.006, -0.037, -0.008 | 3754 | 0.685 | 0.629 | 0.914 | 0.897 |
| ETF_NVDA_PLUS | 5 | -0.812, -0.006, -0.035, +0.011, +0.021 | 3760 | 0.686 | 0.629 | 0.914 | 0.897 |
| ETF_NVDA_PLUS | 6 | -0.813, -0.007, -0.037, +0.012, -0.002, -0.031 | 3766 | 0.686 | 0.627 | 0.914 | 0.896 |
| ETF_NVDA_PLUS | 7 | -0.812, -0.008, -0.039, +0.012, -0.001, -0.010, +0.025 | 3773 | 0.687 | 0.626 | 0.914 | 0.896 |
| ETF_NVDA_PLUS | 8 | -0.812, -0.007, -0.038, +0.013, -0.001, -0.011, +0.018, -0.008 | 3780 | 0.687 | 0.624 | 0.914 | 0.895 |
| ETF_NVDA_PLUS | 9 | -0.813, -0.007, -0.037, +0.015, -0.000, -0.010, +0.016, -0.018, -0.010 | 3787 | 0.687 | 0.624 | 0.914 | 0.895 |
| ETF_NVDA_PLUS | 10 | -0.815, -0.010, -0.036, +0.017, +0.003, -0.007, +0.016, -0.020, -0.042, -0.038 | 3792 | 0.688 | 0.623 | 0.915 | 0.895 |
| ETF_NVDA_PLUS | **BIC picks 1** | | | | | | |

Mean reversion: AR(1) fitted on each Half alone (stats.ols of Premium on the last tick's). Half-life =
ln 0.5 / ln |phi| ticks of the Premium's size; a negative phi flips its sign every tick. first |ACF| < 0.5
= the first lag where the measured ACF falls under half.

| ETF | Half | phi | t | half-life (ticks) | first lag with \|ACF\| < 0.5 |
|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | -0.798 | -46.5 | 3.07 | 4 |
| ETF_AI_TRIO | held_out | -0.795 | -46.2 | 3.01 | 4 |
| ETF_NVDA_PLUS | in_sample | -0.828 | -52.0 | 3.68 | 4 |
| ETF_NVDA_PLUS | held_out | -0.794 | -46.0 | 3.00 | 3 |

Autocorrelation by block of 500 ticks (the council's sign flip around ticks 2000-3500). Open: rebuilt
Premium, Open ticks; blank when the block has under 50 Open pairs. stale all: stale NAV on every tick,
Closed ones included (a frozen Stock leaves its drift in the Premium), the unmasked view.

| ETF | ticks | Open n | Open lag 1 | Open lag 2 | stale all lag 1 | stale all lag 2 |
|---|---|---|---|---|---|---|
| ETF_AI_TRIO | 1-500 | 499 | -0.790 | +0.653 | -0.790 | +0.653 |
| ETF_AI_TRIO | 501-1000 | 249 | -0.858 | +0.725 | -0.420 | +0.750 |
| ETF_AI_TRIO | 1001-1500 | 0 |  |  | +0.135 | +0.772 |
| ETF_AI_TRIO | 1501-2000 | 0 |  |  | +0.135 | +0.800 |
| ETF_AI_TRIO | 2001-2500 | 499 | -0.761 | +0.570 | -0.761 | +0.570 |
| ETF_AI_TRIO | 2501-3000 | 0 |  |  | +0.275 | +0.832 |
| ETF_AI_TRIO | 3001-3500 | 0 |  |  | +0.286 | +0.835 |
| ETF_AI_TRIO | 3501-4000 | 249 | -0.800 | +0.635 | -0.324 | +0.715 |
| ETF_AI_TRIO | 4001-4500 | 499 | -0.831 | +0.704 | -0.831 | +0.704 |
| ETF_AI_TRIO | 4501-5000 | 499 | -0.738 | +0.573 | -0.738 | +0.573 |
| ETF_NVDA_PLUS | 1-500 | 499 | -0.840 | +0.713 | -0.840 | +0.713 |
| ETF_NVDA_PLUS | 501-1000 | 249 | -0.828 | +0.687 | -0.064 | +0.808 |
| ETF_NVDA_PLUS | 1001-1500 | 0 |  |  | +0.566 | +0.870 |
| ETF_NVDA_PLUS | 1501-2000 | 0 |  |  | +0.643 | +0.889 |
| ETF_NVDA_PLUS | 2001-2500 | 499 | -0.814 | +0.668 | -0.814 | +0.668 |
| ETF_NVDA_PLUS | 2501-3000 | 0 |  |  | +0.598 | +0.917 |
| ETF_NVDA_PLUS | 3001-3500 | 0 |  |  | +0.614 | +0.912 |
| ETF_NVDA_PLUS | 3501-4000 | 249 | -0.791 | +0.600 | +0.103 | +0.807 |
| ETF_NVDA_PLUS | 4001-4500 | 499 | -0.776 | +0.576 | -0.776 | +0.576 |
| ETF_NVDA_PLUS | 4501-5000 | 499 | -0.814 | +0.670 | -0.814 | +0.670 |

Open lag-1 ACF over every block with Open ticks: -0.858 to -0.738.

Repetition: does the Premium path repeat? Within an ETF: Premium at t against t + L, L = 1 to the Half's
length (at least 200 Open pairs); between ETFs: TRIO at t against PLUS at t + L, L of either sign. best match
= the largest share of exactly equal pairs; chance = sum over values of share^2 (two independent draws
equal). largest |corr| beyond lag 10 = past the AR's reach. A repeating path shows a match share or |corr|
near 1.

| series | Half | best match share | at L | chance | largest \|corr\| beyond lag 10 | at L | verdict |
|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | 0.050 | 2282 | 0.023 | 0.350 | 1452 | absent |
| ETF_NVDA_PLUS | in_sample | 0.074 | 547 | 0.036 | 0.362 | 2269 | absent |
| TRIO vs PLUS | in_sample | 0.061 | -2271 | 0.028 | 0.369 | 1450 | absent |
| ETF_AI_TRIO | held_out | 0.051 | 935 | 0.023 | 0.319 | 1005 | absent |
| ETF_NVDA_PLUS | held_out | 0.074 | 1007 | 0.039 | 0.246 | 826 | absent |
| TRIO vs PLUS | held_out | 0.059 | -1031 | 0.029 | 0.430 | 962 | absent |

Generator structure per product and Half on Open ticks (a Stock's own; any Stock's for an ETF): distinct
values of the spread and of the gaps between levels (bid 1-2, 2-3, ask 1-2, 2-3); share of integer Mids and
of integer Premiums.

| product | Half | spreads | level gaps | integer Mid | integer Premium |
|---|---|---|---|---|---|
| ANT | in_sample | [4.0] | [1.0] | 1.000 | - |
| ANT | held_out | [4.0] | [1.0] | 1.000 | - |
| ETF_AI_TRIO | in_sample | [10.0] | [1.0] | 1.000 | 1.000 |
| ETF_AI_TRIO | held_out | [10.0] | [1.0] | 1.000 | 1.000 |
| ETF_NVDA_PLUS | in_sample | [4.0] | [1.0] | 1.000 | 1.000 |
| ETF_NVDA_PLUS | held_out | [4.0] | [1.0] | 1.000 | 1.000 |
| GOOG | in_sample | [4.0] | [1.0] | 1.000 | - |
| GOOG | held_out | [4.0] | [1.0] | 1.000 | - |
| NVDA | in_sample | [4.0] | [1.0] | 1.000 | - |
| NVDA | held_out | [4.0] | [1.0] | 1.000 | - |

Take Markouts: on every Open tick where an ETF's best ask is below NAV (buy) or best bid above it (sell),
take the whole best level. keep_h = side x (Mid at t+h - price): what the Take is worth marked at the Mid h
ticks later (Edge - Markout_h). Size-weighted, t divided by sqrt(h); horizons into a Closed window or past
the Half dropped. Edge NAV = side x (NAV - price).

| ETF | Half | Takes | units | Edge NAV | keep 1 (t) | keep 2 (t) | keep 3 (t) | keep 5 (t) | keep 10 (t) | keep 20 (t) |
|---|---|---|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | 819 | 15565 | +8.76 | +19.48 (35.7) | +0.26 (0.5) | +15.56 (14.9) | +12.90 (8.9) | +7.70 (3.6) | +8.27 (2.2) |
| ETF_NVDA_PLUS | in_sample | 955 | 18237 | +6.00 | +12.57 (34.0) | +0.18 (0.4) | +10.29 (12.7) | +9.04 (7.6) | +4.62 (2.3) | +5.24 (1.4) |
| ETF_AI_TRIO | held_out | 828 | 15775 | +9.24 | +20.23 (37.8) | -0.10 (-0.2) | +16.73 (16.2) | +14.41 (10.0) | +7.82 (3.6) | +11.11 (2.8) |
| ETF_NVDA_PLUS | held_out | 894 | 16934 | +5.70 | +12.06 (33.7) | +1.42 (2.9) | +9.55 (12.0) | +8.10 (6.8) | +5.70 (2.5) | +6.40 (1.4) |

Figure: `figures/take_markouts.png` (keep_h at h = 1-20).

Noise-timing overlay, taking Ceiling (tick_ceiling's taking rule: every displayed level better than the
Fair value, at most 40 a side per tick from flat). Three Fair values pick the units: current = NAV
(the current-Premium Ceiling: expects the Premium to vanish), forecast = NAV + the AR forecast of the next
tick's Premium (in-sample coefficients, BIC's p, on both Halves), foresight = the next tick's Mid (an
upper bound). Each is judged on one yardstick: the units marked at the next tick's Mid (marked), and net
of crossing back at the next tick's half spread (net). own = Edge against the rule's own Fair value. The
overlay's worth = forecast - current. Same ticks for all three: tick, next tick and the forecast's lags
Open.

| ETF | Half | rule | ticks | units | own | marked | net | marked / tick |
|---|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | current | 1248 | 31055 | 271044 | 617881 | 462606 | +495.10 |
| ETF_AI_TRIO | in_sample | forecast | 1248 | 40106 | 647289 | 637113 | 436583 | +510.51 |
| ETF_AI_TRIO | in_sample | foresight | 1248 | 39881 | 702090 | 702090 | 502685 | +562.57 |
| ETF_AI_TRIO | in_sample | **forecast - current** | | | | **19232** | **-26023** | +15.41 |
| ETF_NVDA_PLUS | in_sample | current | 1248 | 35328 | 209407 | 454027 | 383371 | +363.80 |
| ETF_NVDA_PLUS | in_sample | forecast | 1248 | 43223 | 468432 | 470352 | 383906 | +376.88 |
| ETF_NVDA_PLUS | in_sample | foresight | 1248 | 42529 | 534725 | 534725 | 449667 | +428.47 |
| ETF_NVDA_PLUS | in_sample | **forecast - current** | | | | **16325** | **535** | +13.08 |
| ETF_AI_TRIO | held_out | current | 1249 | 31975 | 286268 | 646978 | 487103 | +518.00 |
| ETF_AI_TRIO | held_out | forecast | 1249 | 39935 | 676419 | 663633 | 463958 | +531.33 |
| ETF_AI_TRIO | held_out | foresight | 1249 | 39677 | 732662 | 732662 | 534277 | +586.60 |
| ETF_AI_TRIO | held_out | **forecast - current** | | | | **16655** | **-23145** | +13.33 |
| ETF_NVDA_PLUS | held_out | current | 1249 | 33442 | 184914 | 407002 | 340118 | +325.86 |
| ETF_NVDA_PLUS | held_out | forecast | 1249 | 40712 | 418658 | 417896 | 336472 | +334.58 |
| ETF_NVDA_PLUS | held_out | foresight | 1249 | 42776 | 499134 | 499134 | 413582 | +399.63 |
| ETF_NVDA_PLUS | held_out | **forecast - current** | | | | **10894** | **-3646** | +8.72 |

### Hedge, priced

One ETF unit held h ticks, Open ticks at both ends. Unhedged risk: sd of the ETF Mid change. Hedged (the
ETF's Stocks sold at its weights): sd of the Premium change. Cost: crossing each Stock Take in and out,
sum of weight x the Stock's mean spread on Open ticks (a full spread per Stock unit). var removed: share
of the unhedged variance; p5: 5th percentile of the change. sd removed > cost is a scale check, not the
CLAUDE.md keep rule, which needs a strategy's Inventory PnL. Scales linearly in units; a Closed Stock
can't be hedged. Max hedged: ETF units whose Stocks fit the Stock limit of 40 (NVDA's weight 2 caps
PLUS at 20).

| ETF | Half | cost / unit | max hedged | h | n | sd unhedged | sd hedged | sd removed | var removed | p5 unhedged | p5 hedged | removed / cost | sd removed > cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | 12.00 | 40 | 1 | 1248 | 24.24 | 23.99 | 0.25 | 0.021 | -40.0 | -40.0 | 0.02 | no |
| ETF_AI_TRIO | in_sample | 12.00 | 40 | 3 | 1244 | 23.11 | 22.05 | 1.06 | 0.090 | -39.0 | -36.0 | 0.09 | no |
| ETF_AI_TRIO | in_sample | 12.00 | 40 | 10 | 1230 | 21.38 | 17.21 | 4.17 | 0.352 | -34.0 | -29.0 | 0.35 | no |
| ETF_AI_TRIO | in_sample | 12.00 | 40 | 50 | 1150 | 31.60 | 18.86 | 12.74 | 0.644 | -48.0 | -31.0 | 1.06 | yes |
| ETF_NVDA_PLUS | in_sample | 16.00 | 20 | 1 | 1248 | 16.47 | 15.43 | 1.04 | 0.122 | -27.0 | -26.0 | 0.06 | no |
| ETF_NVDA_PLUS | in_sample | 16.00 | 20 | 3 | 1244 | 17.39 | 14.38 | 3.01 | 0.317 | -28.8 | -25.0 | 0.19 | no |
| ETF_NVDA_PLUS | in_sample | 16.00 | 20 | 10 | 1230 | 19.98 | 10.79 | 9.19 | 0.708 | -34.0 | -18.0 | 0.57 | no |
| ETF_NVDA_PLUS | in_sample | 16.00 | 20 | 50 | 1150 | 33.95 | 10.92 | 23.02 | 0.896 | -56.0 | -17.0 | 1.44 | yes |
| ETF_AI_TRIO | held_out | 12.00 | 40 | 1 | 1249 | 24.60 | 24.34 | 0.25 | 0.020 | -40.0 | -40.0 | 0.02 | no |
| ETF_AI_TRIO | held_out | 12.00 | 40 | 3 | 1247 | 23.54 | 22.54 | 1.00 | 0.083 | -39.0 | -37.0 | 0.08 | no |
| ETF_AI_TRIO | held_out | 12.00 | 40 | 10 | 1240 | 21.51 | 16.89 | 4.63 | 0.384 | -34.0 | -28.0 | 0.39 | no |
| ETF_AI_TRIO | held_out | 12.00 | 40 | 50 | 1200 | 36.37 | 18.45 | 17.92 | 0.743 | -59.0 | -30.0 | 1.49 | yes |
| ETF_NVDA_PLUS | held_out | 16.00 | 20 | 1 | 1249 | 15.42 | 13.99 | 1.43 | 0.176 | -25.6 | -23.0 | 0.09 | no |
| ETF_NVDA_PLUS | held_out | 16.00 | 20 | 3 | 1247 | 16.46 | 12.71 | 3.75 | 0.403 | -26.0 | -20.7 | 0.23 | no |
| ETF_NVDA_PLUS | held_out | 16.00 | 20 | 10 | 1240 | 21.62 | 10.12 | 11.50 | 0.781 | -35.0 | -17.0 | 0.72 | no |
| ETF_NVDA_PLUS | held_out | 16.00 | 20 | 50 | 1200 | 45.28 | 10.66 | 34.62 | 0.945 | -71.0 | -18.0 | 2.16 | yes |

### Stacking TRIO and PLUS, priced

Both ETFs held at 40 units each over one tick (Open ticks at both ends), per Half. Mid: unhedged
(ETF Mid changes); Premium: each ETF hedged (Premium changes). Books: same sign (+40, +40), opposite
(+40, -40), signal (each short 40 where its Premium > 0, long where < 0, the taking rule's side).
separate = sd if the two were independent; both = sd of the pair; netting = 1 - var both / var separate
(> 0: the Positions partly cancel; < 0: they stack). Holding both costs no Edge; the limit is per product.

| Half | view | corr of changes | book | sd separate | sd both | netting |
|---|---|---|---|---|---|---|
| in_sample | Mid | +0.303 | same sign | 1172.2 | 1327.1 | -0.282 |
| in_sample | Mid | +0.303 | opposite | 1172.2 | 993.5 | +0.282 |
| in_sample | Mid | +0.303 | signal | 803.0 | 826.3 | -0.059 |
| in_sample | Premium | +0.270 | same sign | 1141.0 | 1273.5 | -0.246 |
| in_sample | Premium | +0.270 | opposite | 1141.0 | 990.8 | +0.246 |
| in_sample | Premium | +0.270 | signal | 755.6 | 771.8 | -0.043 |
| held_out | Mid | +0.248 | same sign | 1161.2 | 1284.4 | -0.223 |
| held_out | Mid | +0.248 | opposite | 1161.2 | 1023.4 | +0.223 |
| held_out | Mid | +0.248 | signal | 784.3 | 813.5 | -0.076 |
| held_out | Premium | +0.213 | same sign | 1123.2 | 1222.0 | -0.184 |
| held_out | Premium | +0.213 | opposite | 1123.2 | 1014.8 | +0.184 |
| held_out | Premium | +0.213 | signal | 728.9 | 755.7 | -0.075 |

### Closure signal (council idea 9), sized

Each open Stock against its ETF-implied value (NVDA = PLUS - TRIO; ANT, GOOG = TRIO - NVDA - the other,
unknown when the other is Closed), never its own Mid. Ticks: the Stock open now and next tick, implied known.
signal: Mid off implied by more than half the spread. units / Edge vs implied: tick_ceiling's taking rule
against the implied value (every displayed level better than it, at most 40 a side, from flat).
marked: those units valued at the Stock's next Mid; net: less crossing back at the next half spread.
Rows: all Stocks open, and any Stock Closed (the closure windows idea 9 is about). With ANT or GOOG Closed
the ETFs give only ANT + GOOG, so the other one has no implied value: idea 9 is measurable on NVDA only.

| Stock | Half | when | ticks | signal ticks | share | units | Edge vs implied | marked | net | marked / tick |
|---|---|---|---|---|---|---|---|---|---|---|
| ANT | in_sample | all open | 1249 | 1045 | 0.837 | 40081 | 382207 | -100093 | -180255 | -80.14 |
| ANT | in_sample | any Closed | 0 | | | | | | | |
| GOOG | in_sample | all open | 1248 | 1044 | 0.837 | 40120 | 382346 | -98230 | -178470 | -78.71 |
| GOOG | in_sample | any Closed | 0 | | | | | | | |
| NVDA | in_sample | all open | 1249 | 1052 | 0.842 | 40675 | 399682 | -100344 | -181694 | -80.34 |
| NVDA | in_sample | any Closed | 1174 | 992 | 0.845 | 38055 | 362706 | -95062 | -171172 | -80.97 |
| ANT | held_out | all open | 1249 | 1031 | 0.825 | 39918 | 398042 | -98168 | -178004 | -78.60 |
| ANT | held_out | any Closed | 0 | | | | | | | |
| GOOG | held_out | all open | 1249 | 1031 | 0.825 | 39944 | 398026 | -99570 | -179458 | -79.72 |
| GOOG | held_out | any Closed | 0 | | | | | | | |
| NVDA | held_out | all open | 1249 | 1063 | 0.851 | 41083 | 419504 | -108320 | -190486 | -86.73 |
| NVDA | held_out | any Closed | 1250 | 1051 | 0.841 | 40661 | 389201 | -99600 | -180922 | -79.68 |

### Book levels

Gap k = |price at level k - price at level k+1| in ticks, per side; usual gap = the most common gap 1 and
gap 2 over the product's Half. Departure = gap 1 or gap 2 differs from the usual gap on that tick.
Distance = |best level - Mid| (not an Offset: no Quote). Closed Stock ticks are left out.

| product | Half | side | usual gap | departure share | gap 1 range | gap 2 range | usual distance | distance share | distance range | vol L1 | vol L2 | vol L3 | depth (3 levels) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ANT | in_sample | bid | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 18.8 | 30.9 | 46.0 | 95.7 |
| ANT | in_sample | ask | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 18.9 | 30.9 | 46.1 | 95.9 |
| ANT | held_out | bid | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 18.9 | 30.8 | 45.7 | 95.4 |
| ANT | held_out | ask | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.1 | 30.9 | 46.1 | 96.1 |
| ETF_AI_TRIO | in_sample | bid | 1 | 0.000 | 1-1 | 1-1 | 5 | 1.000 | 5-5 | 19.1 | 30.9 | 46.1 | 96.1 |
| ETF_AI_TRIO | in_sample | ask | 1 | 0.000 | 1-1 | 1-1 | 5 | 1.000 | 5-5 | 19.1 | 30.9 | 46.1 | 96.1 |
| ETF_AI_TRIO | held_out | bid | 1 | 0.000 | 1-1 | 1-1 | 5 | 1.000 | 5-5 | 19.0 | 31.2 | 46.0 | 96.1 |
| ETF_AI_TRIO | held_out | ask | 1 | 0.000 | 1-1 | 1-1 | 5 | 1.000 | 5-5 | 19.0 | 31.0 | 46.0 | 96.0 |
| ETF_NVDA_PLUS | in_sample | bid | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.0 | 31.1 | 45.9 | 96.0 |
| ETF_NVDA_PLUS | in_sample | ask | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.1 | 31.0 | 46.0 | 96.2 |
| ETF_NVDA_PLUS | held_out | bid | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.0 | 31.0 | 46.3 | 96.3 |
| ETF_NVDA_PLUS | held_out | ask | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.1 | 31.0 | 46.0 | 96.1 |
| GOOG | in_sample | bid | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.0 | 30.8 | 46.2 | 96.0 |
| GOOG | in_sample | ask | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.0 | 31.2 | 46.0 | 96.2 |
| GOOG | held_out | bid | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.1 | 31.0 | 45.8 | 95.8 |
| GOOG | held_out | ask | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.0 | 31.2 | 46.1 | 96.2 |
| NVDA | in_sample | bid | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 18.9 | 30.9 | 45.9 | 95.7 |
| NVDA | in_sample | ask | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.0 | 31.1 | 46.0 | 96.0 |
| NVDA | held_out | bid | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 18.9 | 30.9 | 45.9 | 95.8 |
| NVDA | held_out | ask | 1 | 0.000 | 1-1 | 1-1 | 2 | 1.000 | 2-2 | 19.1 | 31.0 | 46.2 | 96.3 |

Council claim (fixed-offset ladder: levels 1 apart, best level a fixed distance from Mid): holds; largest departure share 0.000, smallest distance share 1.000 over every product, side and Half.

### Spread and Mid-change distributions

Share of the Half's ticks per value, in ticks; with more than 20 distinct values, percentiles instead.

- ANT in_sample spread: 4: 1.000
- ANT in_sample Mid change: -9: 0.000, -7: 0.000, -6: 0.002, -5: 0.010, -4: 0.025, -3: 0.068, -2: 0.109, -1: 0.172, +0: 0.192, +1: 0.171, +2: 0.128, +3: 0.076, +4: 0.034, +5: 0.010, +6: 0.002
- ANT held_out spread: 4: 1.000
- ANT held_out Mid change: -6: 0.003, -5: 0.007, -4: 0.026, -3: 0.070, -2: 0.118, -1: 0.177, +0: 0.189, +1: 0.171, +2: 0.126, +3: 0.074, +4: 0.026, +5: 0.010, +7: 0.002
- ETF_AI_TRIO in_sample spread: 10: 1.000
- ETF_AI_TRIO in_sample Mid change: p1: -59, p5: -40, p25: -16, p50: +1, p75: +16, p95: +40, p99: +59; share 0: 0.016
- ETF_AI_TRIO held_out spread: 10: 1.000
- ETF_AI_TRIO held_out Mid change: p1: -54, p5: -39, p25: -17, p50: +0, p75: +17, p95: +40, p99: +55.02; share 0: 0.016
- ETF_NVDA_PLUS in_sample spread: 4: 1.000
- ETF_NVDA_PLUS in_sample Mid change: p1: -37, p5: -27, p25: -10, p50: +0, p75: +11, p95: +26, p99: +37; share 0: 0.029
- ETF_NVDA_PLUS held_out spread: 4: 1.000
- ETF_NVDA_PLUS held_out Mid change: p1: -36, p5: -26, p25: -11, p50: +0, p75: +11, p95: +25, p99: +37; share 0: 0.021
- GOOG in_sample spread: 4: 1.000
- GOOG in_sample Mid change: -6: 0.002, -5: 0.010, -4: 0.026, -3: 0.068, -2: 0.123, -1: 0.183, +0: 0.187, +1: 0.166, +2: 0.127, +3: 0.067, +4: 0.027, +5: 0.014, +6: 0.002
- GOOG held_out spread: 4: 1.000
- GOOG held_out Mid change: -8: 0.000, -7: 0.000, -6: 0.004, -5: 0.008, -4: 0.035, -3: 0.066, -2: 0.127, -1: 0.174, +0: 0.186, +1: 0.173, +2: 0.119, +3: 0.067, +4: 0.027, +5: 0.012, +6: 0.001, +7: 0.001
- NVDA in_sample spread: 4: 1.000
- NVDA in_sample Mid change: -7: 0.000, -6: 0.002, -5: 0.007, -4: 0.028, -3: 0.072, -2: 0.121, -1: 0.183, +0: 0.193, +1: 0.169, +2: 0.112, +3: 0.072, +4: 0.028, +5: 0.009, +6: 0.003
- NVDA held_out spread: 4: 1.000
- NVDA held_out Mid change: -7: 0.000, -6: 0.003, -5: 0.010, -4: 0.032, -3: 0.063, -2: 0.113, -1: 0.163, +0: 0.208, +1: 0.161, +2: 0.130, +3: 0.074, +4: 0.028, +5: 0.012, +6: 0.003, +7: 0.000

### Price dynamics

| product | Half | mean Mid | sd Mid | VR(2,5,10,20) | z* | ADF coef | ADF t | ADF p | Hurst | lag-1 ACF |
|---|---|---|---|---|---|---|---|---|---|---|
| ANT | in_sample | 2045.0 | 68.4 | 1.017, 1.068, 1.074, 1.006 | 0.8, 1.5, 1.1, 0.1 | 0.0005 | 0.84 | 0.992 | 0.494 | +0.017 |
| ANT | held_out | 2224.7 | 15.8 | 0.996, 1.015, 1.062, 1.080 | -0.1, 0.2, 0.7, 0.6 | -0.0083 | -2.29 | 0.175 | 0.522 | -0.005 |
| ETF_AI_TRIO | in_sample | 4504.9 | 124.9 | 0.134, 0.172, 0.079, 0.056 | -25.4, -11.8, -9.2, -7.1 | 0.0008 | 0.42 | 0.982 | 0.212 | -0.866 |
| ETF_AI_TRIO | held_out | 4788.0 | 44.6 | 0.130, 0.175, 0.080, 0.061 | -28.7, -13.3, -10.5, -8.0 | -0.0133 | -2.48 | 0.12 | 0.227 | -0.870 |
| ETF_NVDA_PLUS | in_sample | 5999.5 | 129.4 | 0.217, 0.269, 0.176, 0.150 | -26.1, -11.9, -9.4, -7.1 | -0.0006 | -0.37 | 0.915 | 0.353 | -0.783 |
| ETF_NVDA_PLUS | held_out | 6313.2 | 87.4 | 0.225, 0.272, 0.186, 0.175 | -26.6, -12.1, -9.5, -7.1 | -0.0031 | -1.38 | 0.593 | 0.388 | -0.775 |
| GOOG | in_sample | 981.9 | 68.1 | 0.992, 1.037, 1.145, 1.322 | -0.3, 0.6, 1.5, 2.2 | -0.0000 | -0.01 | 0.957 | 0.537 | -0.009 |
| GOOG | held_out | 1052.0 | 34.8 | 0.976, 0.977, 0.978, 0.982 | -1.2, -0.5, -0.3, -0.2 | -0.0009 | -0.78 | 0.824 | 0.503 | -0.025 |
| NVDA | in_sample | 1494.2 | 18.5 | 1.018, 1.038, 1.025, 1.021 | 0.9, 0.9, 0.4, 0.2 | -0.0061 | -2.69 | 0.0751 | 0.495 | +0.018 |
| NVDA | held_out | 1525.1 | 49.9 | 0.997, 1.004, 1.056, 1.082 | -0.2, 0.1, 0.8, 0.8 | -0.0003 | -0.40 | 0.91 | 0.520 | -0.004 |

Correlation of Mid changes across products (t = r sqrt(n-2) / sqrt(1-r^2)):

in_sample:

| | ANT | ETF_AI_TRIO | ETF_NVDA_PLUS | GOOG | NVDA |
|---|---|---|---|---|---|
| ANT | +1.000 | +0.111 | +0.215 | +0.176 | +0.202 |
| ETF_AI_TRIO | +0.111 | +1.000 | +0.298 | +0.061 | +0.125 |
| ETF_NVDA_PLUS | +0.215 | +0.298 | +1.000 | +0.182 | +0.323 |
| GOOG | +0.176 | +0.061 | +0.182 | +1.000 | +0.119 |
| NVDA | +0.202 | +0.125 | +0.323 | +0.119 | +1.000 |

held_out:

| | ANT | ETF_AI_TRIO | ETF_NVDA_PLUS | GOOG | NVDA |
|---|---|---|---|---|---|
| ANT | +1.000 | +0.084 | +0.204 | +0.180 | +0.207 |
| ETF_AI_TRIO | +0.084 | +1.000 | +0.287 | +0.120 | +0.127 |
| ETF_NVDA_PLUS | +0.204 | +0.287 | +1.000 | +0.237 | +0.357 |
| GOOG | +0.180 | +0.120 | +0.237 | +1.000 | +0.214 |
| NVDA | +0.207 | +0.127 | +0.357 | +0.214 | +1.000 |

Step sizes in ticks (up/down counts):

- ANT in_sample: 1: 427/429, 2: 321/273, 3: 189/171, 4: 84/63, 5: 25/24, 6: 4/6, 7: 0/1, 9: 0/1
- ANT held_out: 1: 214/221, 2: 157/147, 3: 93/88, 4: 33/32, 5: 13/9, 6: 0/4, 7: 2/0
- ETF_AI_TRIO in_sample: 1: 54/43, 2: 44/48, 3: 36/39, 4: 48/35, 5: 38/45, 6: 39/46, 7: 45/42, 8: 34/40, 9: 49/32, 10: 42/35, 11: 37/40, 12: 36/27, 13: 46/46, 14: 27/27, 15: 34/33, 16: 45/39, 17: 39/34, 18: 33/33, 19: 32/29, 20: 40/21, 21: 18/25, 22: 34/25, 23: 21/23, 24: 25/27, 25: 31/20, 26: 25/21, 27: 20/27, 28: 19/18, 29: 14/17, 30: 16/15, 31: 11/19, 32: 14/21, 33: 14/14, 34: 11/17, 35: 11/14, 36: 10/12, 37: 11/9, 38: 9/11, 39: 12/6, 40: 6/11, 41: 12/8, 42: 6/11, 43: 1/5, 44: 12/5, 45: 11/11, 46: 3/8, 47: 5/6, 48: 4/2, 49: 4/7, 50: 6/6, 51: 7/2, 52: 5/6, 53: 2/5, 54: 4/3, 55: 4/5, 56: 2/1, 57: 4/2, 58: 4/1, 59: 2/3, 60: 2/4, 61: 1/1, 62: 6/1, 63: 1/1, 64: 0/2, 65: 2/1, 66: 3/2, 67: 1/0, 68: 0/3, 69: 0/2, 71: 1/1, 72: 1/0, 73: 1/1, 75: 1/0, 77: 2/0, 78: 0/1, 82: 1/0, 84: 0/1, 88: 0/1, 91: 1/0, 108: 0/1
- ETF_AI_TRIO held_out: 1: 51/32, 2: 38/41, 3: 39/39, 4: 48/33, 5: 52/41, 6: 36/38, 7: 46/31, 8: 41/36, 9: 31/40, 10: 30/25, 11: 38/37, 12: 34/48, 13: 29/38, 14: 40/31, 15: 34/29, 16: 31/30, 17: 28/32, 18: 45/42, 19: 22/30, 20: 27/24, 21: 21/28, 22: 27/25, 23: 28/33, 24: 28/31, 25: 26/26, 26: 36/20, 27: 29/29, 28: 14/17, 29: 12/19, 30: 19/23, 31: 22/22, 32: 16/14, 33: 20/17, 34: 14/14, 35: 17/12, 36: 8/18, 37: 14/14, 38: 11/17, 39: 14/9, 40: 12/13, 41: 8/8, 42: 7/11, 43: 16/8, 44: 14/8, 45: 9/8, 46: 7/4, 47: 8/12, 48: 5/8, 49: 3/1, 50: 3/4, 51: 4/6, 52: 4/3, 53: 3/3, 54: 2/4, 55: 3/3, 56: 3/3, 57: 7/2, 58: 3/0, 59: 0/1, 60: 3/1, 61: 1/1, 62: 0/1, 63: 2/1, 65: 1/1, 66: 1/1, 67: 0/3, 68: 2/0, 69: 1/2, 72: 1/0, 73: 0/2, 74: 0/1
- ETF_NVDA_PLUS in_sample: 1: 68/55, 2: 59/60, 3: 59/70, 4: 64/60, 5: 62/58, 6: 61/56, 7: 69/61, 8: 51/61, 9: 50/45, 10: 54/44, 11: 60/56, 12: 45/37, 13: 42/38, 14: 45/40, 15: 39/37, 16: 44/41, 17: 32/40, 18: 34/24, 19: 30/29, 20: 28/24, 21: 34/30, 22: 18/26, 23: 18/21, 24: 15/23, 25: 20/16, 26: 22/12, 27: 11/23, 28: 11/9, 29: 10/8, 30: 15/10, 31: 11/11, 32: 5/10, 33: 5/13, 34: 7/5, 35: 5/6, 36: 4/4, 37: 7/7, 38: 3/1, 39: 4/2, 40: 2/4, 41: 0/2, 42: 0/2, 43: 2/0, 44: 3/4, 46: 2/2, 47: 1/1, 48: 2/1, 49: 1/0, 50: 1/0, 51: 1/0, 53: 0/1, 57: 0/1
- ETF_NVDA_PLUS held_out: 1: 70/58, 2: 57/64, 3: 64/68, 4: 58/67, 5: 70/60, 6: 50/48, 7: 55/67, 8: 48/64, 9: 52/52, 10: 49/49, 11: 48/40, 12: 59/47, 13: 38/45, 14: 54/36, 15: 33/51, 16: 47/51, 17: 31/49, 18: 44/22, 19: 34/35, 20: 34/20, 21: 14/20, 22: 23/22, 23: 21/21, 24: 24/20, 25: 22/20, 26: 15/18, 27: 13/10, 28: 6/11, 29: 14/10, 30: 9/7, 31: 7/13, 32: 10/12, 33: 3/9, 34: 6/7, 35: 7/4, 36: 7/5, 37: 3/6, 38: 1/4, 39: 3/2, 40: 8/3, 41: 3/1, 42: 3/0, 43: 0/1, 44: 3/2, 45: 1/2, 47: 1/0, 48: 0/1, 52: 1/0
- GOOG in_sample: 1: 207/228, 2: 158/153, 3: 84/85, 4: 34/33, 5: 17/12, 6: 2/2
- GOOG held_out: 1: 433/435, 2: 297/317, 3: 168/164, 4: 67/87, 5: 29/21, 6: 3/9, 7: 2/1, 8: 0/1
- NVDA in_sample: 1: 410/443, 2: 272/292, 3: 174/175, 4: 69/67, 5: 23/17, 6: 7/6, 7: 0/1
- NVDA held_out: 1: 402/408, 2: 324/282, 3: 184/158, 4: 70/79, 5: 31/25, 6: 7/8, 7: 1/1

Figure: `figures/dynamics.png` (bands are +-1.96/sqrt(n)). Closed ticks masked; correlations pairwise.
Hurst has no valid t (its lagged differences overlap), so it is shown but not counted as a test.


### Opportunity checklist

Every item found or absent, numbers in-sample / held-out. Found needs the effect to hold in both Halves
(findings rule) unless the evidence says otherwise. Checklist patterns from docs/COMPETITION_BRIEF.md;
council ideas and dead ideas from Round3_council_notes.md §5, each pointing at its Ceiling or priced table.

| pattern | verdict | evidence (in-sample / held-out) |
|---|---|---|
| Stable / drifting assets | absent: no product's drift holds in both Halves | drift per tick: ANT +0.0836 (t 2.0) / +0.0336 (t 0.6); ETF_AI_TRIO +0.118 (t 0.2) / +0.0444 (t 0.1); ETF_NVDA_PLUS +0.0968 (t 0.3) / +0.086 (t 0.3); GOOG +0.012 (t 0.2) / -0.0428 (t -1.0); NVDA -0.0161 (t -0.4) / +0.0576 (t 1.4). An ETF's Fair value is its NAV, which moves with the Stocks |
| Wide fills | absent: no book side is ever empty on Open ticks, so no wider Bot fill exists to catch | empty best levels on Open ticks 0 / 0; Bot price - Mid (side-signed) -8 to +5 / -7 to +5: a fixed band around the Mid; ETF Bots ignore NAV (Bots against Fair value) |
| Predictable Bots | absent: no period holds, no repeat across Halves | 10 periodicity tests, 10 across-Half correlations; see Predictable Bots |
| Mean reversion to a fixed level | absent: no product's ADF holds in both Halves | ADF coef: ANT +0.000505 (t 0.0) / -0.00829 (t -0.9); ETF_AI_TRIO +0.000781 (t 0.0) / -0.0133 (t -1.2); ETF_NVDA_PLUS -0.000565 (t 0.0) / -0.00313 (t 0.0); GOOG -1.6e-05 (t 0.0) / -0.000932 (t 0.0); NVDA -0.00609 (t -1.4) / -0.000332 (t 0.0). The ETFs revert to their NAV, a moving level: Premium AR(1) phi ETF_AI_TRIO -0.798 (t -46.5) / -0.795 (t -46.2); ETF_NVDA_PLUS -0.828 (t -52.0) / -0.794 (t -46.0) |
| Options | absent | the only products are ANT, ETF_AI_TRIO, ETF_NVDA_PLUS, GOOG, NVDA; no strike or expiry |
| Named counterparties | absent | Bot file columns: bid_price_1, bid_volume_1, ask_price_1, ask_volume_1, product, timestamp; no buyer or seller IDs |
| Product groups | found only as the ETFs (next row); among the Stocks no constant sum, mirror, snap-back or beta relationship, a weak common factor | lowest sd(Stock +- Stock) / smaller sd 0.420 / 0.869 (0 = constant); Stock Mid-change correlations (equal sds, so beta = r, far from 0.6) ANT/GOOG +0.176 (t 6.3) / +0.18 (t 6.4) holds; ANT/NVDA +0.202 (t 10.1) / +0.207 (t 7.5) holds; GOOG/NVDA +0.119 (t 4.2) / +0.214 (t 10.9) holds; Stock lag-1 ACF (snap-back would be negative) ANT +0.0171 (t 0.9) / -0.00538 (t -0.2); GOOG -0.00918 (t -0.3) / -0.0248 (t -1.2); NVDA +0.0176 (t 0.9) / -0.00414 (t -0.2); the ETFs' Mid snap-back is the Premium reverting to NAV (Baskets) |
| Baskets | found: TRIO = ANT + GOOG + NVDA and PLUS = ANT + GOOG + 2 NVDA hold to integer noise with no offset | Premium on Open ticks (mean, sd) TRIO -0.17 sd 12.7, PLUS +0.01 sd 8.1, PLUS - TRIO - NVDA +0.18 sd 13.1 / TRIO +0.08 sd 12.8, PLUS +0.15 sd 7.4, PLUS - TRIO - NVDA +0.06 sd 13.4; basket arbitrage Ceiling TRIO 102,315, PLUS 15,576 / TRIO 105,378, PLUS 10,622; constant offset tests: -0.168 (t -0.5) / +0.0848 (t 0.2); +0.0136 (t 0.1) / +0.146 (t 0.7) |

#### Council ideas 1-10

| idea | verdict | table | numbers (in-sample / held-out) |
|---|---|---|---|
| 1 Depth-aware taking around NAV | viable: the largest ETF Ceiling | Ceilings per tactic (taking), Feasible Ceiling | taking Ceiling, Open ticks TRIO 271,952, PLUS 209,762 / TRIO 286,268, PLUS 184,914 |
| 2 Noise-timing overlay | fails net of the exit spread | Premium noise structure (overlay) | forecast - current per tick, marked: TRIO +15.4 (t 3.7) / +13.3 (t 3.6); PLUS +13.1 (t 4.6) / +8.72 (t 2.7); net: TRIO -20.9 (t -4.9) / -18.5 (t -4.8); PLUS +0.429 (t 0.2) / -2.92 (t -0.9) |
| 3 Passive makers on both ETFs | viable: Bots fill Quotes (the council's 'no fill model' is wrong) | Ceilings per tactic (market making), Quote Fills and Markouts | market making Ceiling, Open ticks TRIO 120,218, PLUS 100,603 / TRIO 119,341, PLUS 88,471; Offset 1 Edge vs Fair value TRIO buy +1.14 (t 2.4) / +0.978 (t 2.1); TRIO sell +0.866 (t 1.8) / +1.26 (t 2.5); PLUS buy +1.05 (t 1.9) / +0.199 (t 0.4); PLUS sell +1.73 (t 3.2) / +1.51 (t 2.7) |
| 4 Fast vs slow baseline, exit rule | facts only (no rule chosen): NAV beats the ETF's own smoothed Mid | Fair value candidates, Take Markouts | Premium sd Open ticks, rebuilt vs smoothed TRIO 12.7 vs 14.5, PLUS 8.1 vs 13.2 / TRIO 12.8 vs 15.0, PLUS 7.4 vs 14.4; Take keep(1) TRIO +19.5 (t 35.7) / +20.2 (t 37.8); PLUS +12.6 (t 34.0) / +12.1 (t 33.7); keep(2) TRIO +0.259 (t 0.5) / -0.0998 (t -0.2); PLUS +0.178 (t 0.4) / +1.42 (t 2.9) |
| 5 Generic Closed flag | found: needed; the rule finds every window | Closed Stocks, Fair value candidates | ticks with a Stock Closed 1250 / 1250; stale Premium on Closed ticks TRIO +19.4, PLUS +19.8 / TRIO -12.0, PLUS -11.8; PLUS taking Ceiling on Closed ticks, stale vs rebuilt 1,585,078 vs 362,921 / 658,496 vs 389,461 |
| 6 Stacking TRIO and PLUS | priced: same-side Positions add risk, opposite ones net; the limit is 40 per product (round doc), so both ETFs trade at 40 | Stacking TRIO and PLUS, priced | Premium change correlation +0.27 (t 9.9) / +0.213 (t 7.7) |
| 7 Hedged inventory | priced: removes little at a 1-tick hold, most at 50; sd removed passes the spread cost only at 50 (a scale check, not the keep rule) | Hedge, priced | variance removed at h = 1 TRIO 0.02, PLUS 0.12 / TRIO 0.02, PLUS 0.18; at h = 50 TRIO 0.64, PLUS 0.90 / TRIO 0.74, PLUS 0.94 |
| 8 PLUS vs TRIO + NVDA | viable on its own line; overlaps PLUS taking (same PLUS volume) | Ceilings per tactic (PLUS vs TRIO + NVDA) | Ceiling Open 153,841, Closed 136,081 / Open 164,984, Closed 142,139 |
| 9 Closure information as a signal | fails: the implied value carries ETF Premium noise | Closure signal, sized | NVDA taking vs implied, marked at next Mid per tick -80.6 (t -48.6) / -83.2 (t -49.8) |
| 10 Generator structure | constants found (fixed spreads, gaps of 1, integer Mids and noise); no repeating path | Premium noise structure (repetition, generator structure) | in-sample: spreads ANT [4], ETF_AI_TRIO [10], ETF_NVDA_PLUS [4], GOOG [4], NVDA [4]; level gaps [1]; integer Mid 1.000, integer Premium 1.000; TRIO best match 0.050, |corr| beyond lag 10 0.350, PLUS best match 0.074, |corr| beyond lag 10 0.362. held-out: spreads ANT [4], ETF_AI_TRIO [10], ETF_NVDA_PLUS [4], GOOG [4], NVDA [4]; level gaps [1]; integer Mid 1.000, integer Premium 1.000; TRIO best match 0.051, |corr| beyond lag 10 0.319, PLUS best match 0.074, |corr| beyond lag 10 0.246 |

#### Dead ideas re-tested

| idea | verdict | evidence (in-sample / held-out) |
|---|---|---|
| Lead-lag (ETF and Stocks) | dead: none of 12 holds | |r| at most 0.060; see Lead-lag |
| Book imbalance | dead: none of 5 holds | |r| at most 0.028; see Book imbalance |
| Scheduled GOOG shock | dead: the +63 is GOOG reopening at the value the ETFs already priced | GOOG in_sample jump +63, miss vs implied -10; NVDA in_sample jump +18, miss vs implied +8; ANT held_out jump -6, miss vs implied -9; largest Open Mid change per Stock ANT 9, GOOG 6, NVDA 7 / ANT 7, GOOG 8, NVDA 7 |
| Directional Stock bets | dead: no Stock dynamics test holds | 78 drift, autocorrelation, VR and ADF tests on the Stocks; 0 hold |
| Fitted weights | dead: the in-sample fit does no better on held-out than the published weights | see Fitted weights |

#### Predictable Bots

Per tick and product, the product's Open ticks only: activity = live Bot sides (0-2), direction = buy - sell
size. Period = the largest periodogram peak, tested by Fisher's g (findings t = normal quantile of p, p >= .5
-> 0; effect = the period). Across Halves: the i-th Open tick in-sample against the i-th held-out, t = r
sqrt(n-2)/sqrt(1-r^2) (one number, not a findings test; |t| >= 2 counts as a repeat).

| product | series | in-sample period | g | p | held-out period | g | p | across-Halves r (t) |
|---|---|---|---|---|---|---|---|---|
| ANT | activity | 2.4 | 0.0060 | 0.677 | 7.4 | 0.0085 | 1 | +0.001 (0.0) |
| ANT | direction | 4.7 | 0.0079 | 0.0625 | 2.8 | 0.0151 | 0.0468 | +0.032 (1.1) |
| ETF_AI_TRIO | activity | 4.5 | 0.0073 | 0.141 | 52.1 | 0.0095 | 0.00811 | -0.018 (-0.9) |
| ETF_AI_TRIO | direction | 5.9 | 0.0052 | 1 | 9.7 | 0.0055 | 1 | -0.018 (-0.9) |
| ETF_NVDA_PLUS | activity | 5.0 | 0.0064 | 0.392 | 2.2 | 0.0050 | 1 | +0.000 (0.0) |
| ETF_NVDA_PLUS | direction | 6.4 | 0.0053 | 1 | 9.0 | 0.0060 | 0.643 | +0.017 (0.8) |
| GOOG | activity | 2.6 | 0.0115 | 0.45 | 8.7 | 0.0067 | 0.271 | +0.009 (0.3) |
| GOOG | direction | 3.4 | 0.0128 | 0.207 | 5.1 | 0.0058 | 0.87 | -0.000 (-0.0) |
| NVDA | activity | 6.2 | 0.0053 | 1 | 4.1 | 0.0056 | 1 | -0.021 (-1.0) |
| NVDA | direction | 2.1 | 0.0066 | 0.393 | 5.3 | 0.0080 | 0.0569 | -0.007 (-0.3) |

#### Lead-lag

Next-tick correlation (_lead, pairs where both ticks are present, t = r sqrt(n-2)/sqrt(1-r^2)): the Premium
(Open ticks) against the Stock's next Mid change (does the ETF lead?), and the Stock's Mid change against the
ETF's next Premium change (does the Stock lead the ETF beyond NAV?).

| leader | follower | in-sample r (t) | held-out r (t) | verdict |
|---|---|---|---|---|
| ETF_AI_TRIO Premium | ANT Mid change | +0.006 (0.2) | +0.029 (1.0) | does not hold |
| ANT Mid change | ETF_AI_TRIO Premium change | +0.008 (0.3) | +0.027 (0.9) | does not hold |
| ETF_AI_TRIO Premium | GOOG Mid change | +0.039 (1.4) | -0.014 (-0.5) | does not hold |
| GOOG Mid change | ETF_AI_TRIO Premium change | +0.060 (2.1) | -0.010 (-0.3) | does not hold |
| ETF_AI_TRIO Premium | NVDA Mid change | -0.013 (-0.5) | +0.042 (1.5) | does not hold |
| NVDA Mid change | ETF_AI_TRIO Premium change | -0.013 (-0.5) | +0.026 (0.9) | does not hold |
| ETF_NVDA_PLUS Premium | ANT Mid change | +0.014 (0.5) | +0.018 (0.6) | does not hold |
| ANT Mid change | ETF_NVDA_PLUS Premium change | -0.013 (-0.5) | -0.008 (-0.3) | does not hold |
| ETF_NVDA_PLUS Premium | GOOG Mid change | +0.002 (0.1) | -0.026 (-0.9) | does not hold |
| GOOG Mid change | ETF_NVDA_PLUS Premium change | -0.006 (-0.2) | -0.031 (-1.1) | does not hold |
| ETF_NVDA_PLUS Premium | NVDA Mid change | +0.002 (0.1) | -0.051 (-1.8) | does not hold |
| NVDA Mid change | ETF_NVDA_PLUS Premium change | -0.023 (-0.8) | -0.048 (-1.7) | does not hold |

#### Book imbalance

Level-1 imbalance (bid volume - ask volume) / (bid + ask) on Open ticks against the next tick's Mid change.

| product | in-sample r (t) | held-out r (t) | verdict |
|---|---|---|---|
| ANT | +0.006 (0.3) | +0.012 (0.4) | does not hold |
| ETF_AI_TRIO | +0.021 (1.0) | -0.028 (-1.4) | does not hold |
| ETF_NVDA_PLUS | +0.028 (1.4) | +0.004 (0.2) | does not hold |
| GOOG | +0.005 (0.2) | +0.014 (0.7) | does not hold |
| NVDA | -0.006 (-0.3) | +0.019 (0.9) | does not hold |

#### Fitted weights

OLS of ETF Mid on the three Stock Mids with an intercept, Open ticks, each Half fitted alone (weights +- se,
se assumes independent ticks). held-out Premium sd: ETF Mid - fitted NAV on held-out with the in-sample fit
(intercept included) against ETF Mid - published NAV.

| ETF | Half | ANT | GOOG | NVDA | published | held-out Premium sd, in-sample fit | published |
|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | 1.006 +- 0.013 | 0.995 +- 0.015 | 0.991 +- 0.026 | 1/1/1 |  |  |
| ETF_AI_TRIO | held_out | 0.990 +- 0.024 | 0.998 +- 0.016 | 0.997 +- 0.012 | 1/1/1 | 12.85 | 12.85 |
| ETF_NVDA_PLUS | in_sample | 1.002 +- 0.009 | 0.997 +- 0.010 | 1.997 +- 0.017 | 1/1/2 |  |  |
| ETF_NVDA_PLUS | held_out | 0.994 +- 0.014 | 1.000 +- 0.009 | 1.998 +- 0.007 | 1/1/2 | 7.39 | 7.39 |

### Council claims re-checked

Every [CHAIR] and [ADVISOR] claim in Round3_council_notes.md §2-§3, measured here per Half. Council ticks
count from 0, ours from 1. holds = within the rule in the last column; '-' = the claim covers ticks of
the other Half only. Council PnL figures (§4) are not reproduced. 32 of 47 hold.

| § | tag | claim | in-sample | held-out | verdict | rule |
|---|---|---|---|---|---|---|
| 2 | CHAIR | 5 products, 5,000 ticks each, timestamps 100 to 500,000 in steps of 100, 3 levels, no NaN | 5 products, ticks [2500], timestamps 100-250000, steps [100], NaN 0 | 5 products, ticks [2500], timestamps 250100-500000, steps [100], NaN 0 | holds | exact; 2,500 a Half |
| 2 | CHAIR | Products ANT, GOOG, NVDA, ETF_AI_TRIO, ETF_NVDA_PLUS | ANT, ETF_AI_TRIO, ETF_NVDA_PLUS, GOOG, NVDA | ANT, ETF_AI_TRIO, ETF_NVDA_PLUS, GOOG, NVDA | holds | exact |
| 2 | CHAIR | Constant spread: ANT, GOOG, NVDA 4, TRIO 10, PLUS 4 | ANT [4], GOOG [4], NVDA [4], TRIO [10], PLUS [4] | ANT [4], GOOG [4], NVDA [4], TRIO [10], PLUS [4] | holds | exact, every tick |
| 2 | CHAIR | First row Mids ANT 2000, GOOG 1000, NVDA 1500, TRIO 4500, PLUS 6000 | ANT 2000, GOOG 1000, NVDA 1500, TRIO 4500, PLUS 6000 | ANT 2209, GOOG 1082, NVDA 1476, TRIO 4728, PLUS 6244 | holds | exact, in-sample's first tick |
| 2 | CHAIR | Mid ranges about ANT 1951-2260, GOOG 881-1121, NVDA 1450-1626, TRIO 4320-4908, PLUS 5797-6520 | ANT 1951-2217, GOOG 881-1102, NVDA 1450-1545, TRIO 4320-4802, PLUS 5797-6294 | ANT 2190-2260, GOOG 958-1121, NVDA 1452-1626, TRIO 4676-4908, PLUS 6133-6520 | holds | file min and max within 2 ticks |
| 2 | ADVISOR | Levels sit at steps of 1 from the best level on every product and side (a fixed ladder) | share of Open ticks with every gap 1: 1.000 | share of Open ticks with every gap 1: 1.000 | holds | every Open tick; distance from Mid fixed too (Book levels), so the whole ladder moves with the best level |
| 2 | CHAIR | Top-of-book volume roughly 10 to 60, mean about 17 | level 1 5-41, mean 19.0 | level 1 4-37, mean 19.0 | fails | mean within 10% |
| 2 | ADVISOR | About 19 at level 1 and about 96 over three levels per side | level 1 19.0, 3 levels (bid) 95.9 | level 1 19.0, 3 levels (bid) 95.9 | holds | within 10% |
| 3.1 | CHAIR | Stocks: tick-change sd about 1.8 to 2.1 | ANT 2.05, GOOG 2.03, NVDA 2.03 | ANT 2.02, GOOG 2.07, NVDA 2.07 | holds | every Stock in 1.8-2.1 |
| 3.1 | CHAIR | Stocks: lag-1 autocorrelation of Mid changes about 0 | ANT +0.017, GOOG -0.009, NVDA +0.018 | ANT -0.005, GOOG -0.025, NVDA -0.004 | holds | |r| <= 0.05 |
| 3.1 | CHAIR | Stocks: 10-tick variance ratio about 1.0 | ANT 1.074 (z 1.1), GOOG 1.145 (z 1.5), NVDA 1.025 (z 0.4) | ANT 1.062 (z 0.7), GOOG 0.978 (z -0.3), NVDA 1.056 (z 0.8) | holds | |z| < 2 (a random walk) |
| 3.1 | CHAIR | Stocks: return correlations 0.1 to 0.17 | ANT/GOOG +0.176, ANT/NVDA +0.202, GOOG/NVDA +0.119 | ANT/GOOG +0.180, ANT/NVDA +0.207, GOOG/NVDA +0.214 | fails | every pair in 0.09-0.19 |
| 3.1 | CHAIR | GOOG Closed ticks 750-1999, frozen at 930, then jumps +63 to about 993/994 | ticks 751-2000, frozen 930, jump +63 | - | holds | window exact (council tick + 1); jump within 1; ANT: jump within the largest Open move |
| 3.1 | CHAIR | ANT Closed ticks 2500-3749, frozen at 2209, no jump after (largest ANT tick move 9) | - | ticks 2501-3750, frozen 2209, jump -6 | holds | window exact (council tick + 1); jump within 1; ANT: jump within the largest Open move |
| 3.1 | CHAIR | NVDA Closed ticks 1500-1574 | ticks 1501-1575, frozen 1498, jump +18 | - | holds | window exact (council tick + 1); jump within 1; ANT: jump within the largest Open move |
| 3.1 | CHAIR | Roughly half the ticks have a Stock Closed | 0.500 | 0.500 | holds | within 0.05 of 0.5 |
| 3.1 | CHAIR | ETF-implied GOOG (25-tick smoothed) moved while GOOG was frozen: 931, 943, 921, 897, 934, 989, 995 | 931, 946, 917, 900, 924, 990, 995 | - | fails | each within 5 ticks |
| 3.1 | ADVISOR | ANT window: TRIO and PLUS stale Premium block means nearly identical (-7.3/-7.0, -19.2/-19.0, -0.4/-0.1, -22.2/-22.1), a shared mis-specified leg | - | -13.9/-13.5, -3.8/-3.6, -18.2/-17.8, -12.3/-12.5 | holds | TRIO and PLUS within 1 tick in each quarter of the window |
| 3.1 | ADVISOR | ANT window: those block means are -7.3, -19.2, -0.4, -22.2 (TRIO) | - | -13.9, -3.8, -18.2, -12.3 | fails | each within 1 (our quarters of the window; the council's blocks are unstated) |
| 3.1 | ADVISOR | ANT window: true ANT wandered about 20 below the frozen 2209 | - | ETF-implied - frozen ANT, window mean -12.0 | fails | within 10% |
| 3.2 | CHAIR | Tick 1: NAV TRIO = 4500, NAV PLUS = 6000 exactly | TRIO 4500, PLUS 6000 | - | holds | exact |
| 3.2 | CHAIR | TRIO level regression, all ticks: H1 1.45/0.51/1.23, H2 1.11/0.98/1.09 (unstable) | 1.45/0.51/1.23 | 1.11/0.98/1.09 | holds | each weight within 0.1; the council's full-file fit (1.21/0.61/0.87) not run: it would pool the Halves |
| 3.2 | CHAIR | 10-tick difference regressions TRIO 1.06/0.74/1.21, PLUS 1.14/0.72/2.12, se 0.08-0.14, consistent with integer weights | TRIO 1.09+-0.17/0.51+-0.18/1.26+-0.16; PLUS 1.24+-0.12/0.44+-0.12/2.15+-0.11 | TRIO 1.01+-0.24/0.97+-0.18/1.09+-0.18; PLUS 0.94+-0.14/1.02+-0.11/2.04+-0.11 | fails | every published weight within 2 se (non-overlapping 10-tick changes, all ticks) |
| 3.2 | CHAIR | PLUS - TRIO = 0.999 NVDA + 2.0, residual sd about 13 | 1.002 +- 0.014 NVDA -2.4, sd of the rest 12.9 | 0.999 +- 0.005 NVDA +1.9, sd of the rest 13.0 | holds | slope within 2 se of 1, sd within 10% (NVDA Open ticks); the level intercept is not judged |
| 3.2 | ADVISOR | PLUS - TRIO - NVDA about 0.2, flat in every 1000-tick block | +0.16, -0.02, +0.04 | +0.28, +0.17, +0.01 | holds | every block (cut at the Half) within 1 tick of 0 |
| 3.2 | CHAIR | Premium vs pinned NAV, unmasked: mean about +1.8 TRIO, +2.0 PLUS | TRIO +9.63, PLUS +9.93 | TRIO -5.97, PLUS -5.84 | holds | file mean (mean of the equal Halves) within 0.5 |
| 3.2 | CHAIR | TRIO unmasked 1000-tick block means 1.7, 22.5, -6.7, -8.4, 0.1 (sd 14, 42, 17, 18, 13) | +1.7 (sd 14), +22.5 (sd 42), -0.1 (sd 12) | -13.3 (sd 19), -8.4 (sd 18), +0.1 (sd 13) | holds | blocks 1, 2, 4, 5 mean within 1, sd within 10%; block 3 straddles the Halves |
| 3.2 | ADVISOR | Masked Premium mean about -4.8 TRIO, -4.7 PLUS | TRIO -0.17, PLUS +0.01 | TRIO +0.08, PLUS +0.15 | fails | within 1 (Open ticks, rebuilt = stale) |
| 3.2 | ADVISOR | Masked Premiums are integers | TRIO 1.000, PLUS 1.000 | TRIO 1.000, PLUS 1.000 | holds | share 1 (Open ticks; ours are 2,500 Open ticks, the council masked 3,076) |
| 3.3 | CHAIR | ETF Mid tick-change sd about 24 (TRIO) against about 2 for Stocks | TRIO 24.16, NVDA 2.03 | TRIO 24.07, NVDA 2.07 | holds | within 10% |
| 3.3 | CHAIR | ETF lag-1 autocorrelation of Mid changes: TRIO -0.87, PLUS -0.78 | TRIO -0.866, PLUS -0.783 | TRIO -0.870, PLUS -0.775 | holds | within 0.05 |
| 3.3 | CHAIR | ETF 10-tick variance ratio: TRIO 0.08, PLUS 0.18 | TRIO +0.079, PLUS +0.176 | TRIO +0.080, PLUS +0.186 | holds | within 10% |
| 3.3 | CHAIR | Deviation from a 21-tick centred rolling median: sd about 14 TRIO, 11 PLUS | TRIO 14.0, PLUS 10.9 | TRIO 13.8, PLUS 10.6 | holds | within 10% (window inside the Half) |
| 3.3 | CHAIR | No parity (odd/even tick) mean effect | TRIO +0.99 (t 1.4), PLUS +0.35 (t 0.8) | TRIO -0.02 (t -0.0), PLUS +1.13 (t 2.7) | holds | no parity test holds (findings rule; Premium, Open ticks) |
| 3.3 | CHAIR | corr(Premium, next NVDA change) about -0.02 | TRIO -0.013, PLUS +0.002 | TRIO +0.042, PLUS -0.051 | holds | an 'about 0' claim: holds unless the test holds in both Halves (Lead-lag) |
| 3.3 | CHAIR | Level-1 imbalance against the next ETF Mid change about 0 (-0.004 to -0.007) | TRIO +0.021, PLUS +0.028 | TRIO -0.028, PLUS +0.004 | holds | |r| <= 0.05 |
| 3.3 | ADVISOR | TRIO Premium ACF lags 1-5, ticks 0-750: -0.82, +0.68, -0.55, +0.44, -0.36 | -0.82, +0.68, -0.55, +0.44, -0.36 | - | holds | each within 0.05 |
| 3.3 | ADVISOR | Premium ACF lags 1-4: TRIO -0.13/+0.77/+0.04/+0.62, PLUS +0.29/+0.86/+0.39/+0.77 | TRIO -0.80/+0.64/-0.52/+0.40; PLUS -0.83/+0.69/-0.59/+0.49 | TRIO -0.79/+0.65/-0.54/+0.46; PLUS -0.79/+0.62/-0.48/+0.38 | fails | each within 0.05 |
| 3.3 | ADVISOR | AR(2): lag-1 coefficient about 0, lag-2 about 0.77 TRIO / 0.85 PLUS | TRIO -0.78, +0.02; PLUS -0.81, +0.02 | TRIO -0.76, +0.05; PLUS -0.82, -0.03 | fails | each within 0.05 (each Half fitted alone) |
| 3.3 | ADVISOR | Even-lag ACF 2, 4, 6, 8: TRIO 0.77, 0.64, 0.55, 0.48; PLUS 0.87, 0.78, 0.72, 0.68 | TRIO +0.64, +0.40, +0.24, +0.13; PLUS +0.69, +0.49, +0.33, +0.20 | TRIO +0.65, +0.46, +0.33, +0.23; PLUS +0.62, +0.38, +0.23, +0.14 | fails | each within 0.05 |
| 3.3 | ADVISOR | Innovation sd about 10.5 TRIO / 6.5 PLUS against marginal sd about 16 / 13 | TRIO 7.7 / 12.7; PLUS 4.5 / 8.1 | TRIO 7.8 / 12.8; PLUS 4.5 / 7.4 | fails | within 10% (AR(1) innovation) |
| 3.3 | ADVISOR | AR(4) fitted before tick 2500, held-out R^2 about 0.47 TRIO, 0.57 PLUS | - | TRIO 0.629, PLUS 0.629 | fails | within 0.05 |
| 3.3 | ADVISOR | About 60% (TRIO) and 70% (PLUS) of the noise variance predictable | - | TRIO 0.630, PLUS 0.627 | fails | held-out R^2 of AR(1) fitted in-sample, within 0.05 |
| 3.3 | ADVISOR | TRIO/PLUS noise correlation about 0.62 in levels | +0.264 | +0.214 | fails | within 0.05 |
| 3.3 | ADVISOR | TRIO/PLUS noise correlation about 0.26 in changes | +0.270 | +0.213 | holds | within 0.05 |
| 3.3 | ADVISOR | Noise correlation with Stock moves about 0 | TRIO ANT -0.010, GOOG -0.048, NVDA +0.013; PLUS ANT +0.001, GOOG +0.008, NVDA +0.011 | TRIO ANT -0.031, GOOG +0.010, NVDA -0.033; PLUS ANT -0.009, GOOG +0.024, NVDA +0.051 | holds | an 'about 0' claim: holds unless r holds in both Halves (findings rule; Premium change against same-tick Stock change) |
| 3.3 | ADVISOR | Autocorrelation sign flip around ticks 2000-3500 | lag-1 per 500-tick block with Open ticks: -0.858 to -0.761 | lag-1 per 500-tick block with Open ticks: -0.831 to -0.738 | fails | some Open block with lag-1 > 0 |

### Filtered price (filtered-price ticket 02)

Parameters fitted on in-sample Open ticks only (Premium = ETF Mid - NAV at the Stock Mids; AR(1) with an
intercept, mean = intercept / (1 - phi); step = Stock Mid change per tick), frozen for held-out.
Council figures from `Round3_hidden_stock_filter_findings.md` §2 (fitted across both Halves).

| parameter | ours | council |
|---|---|---|
| phi TRIO / PLUS | -0.798 / -0.828 | about -0.8 |
| mean TRIO / PLUS | -0.175 / +0.011 | - |
| innovation sd TRIO / PLUS | 7.66 / 4.53 | 7.7 / 4.5 |
| innovation correlation | +0.218 | +0.22 |
| step sd ANT / GOOG / NVDA | 2.06 / 2.03 / 1.99 | 2.05 |

Pseudo-Closed windows: non-overlapping 250-tick windows inside each Half's Open stretches (every
Stock open), from each stretch's first tick; row 0 is the last Open tick, the next 249 are scored
with the Stock hidden (its book never read), each Stock in turn. raw = one tick's implied value
(`implied_stocks`: ANT, GOOG from TRIO - NVDA - the other; NVDA = PLUS - TRIO); 2-tick = mean of raw on the
tick and the one before (row 0's raw included); Kalman = `filtered_price`. error = estimate - the Stock's
actual Mid; z = error / Kalman predicted sd. Council: Kalman error sd ANT 2.13, GOOG 2.17, NVDA 1.55
(500-tick windows, both Halves).

| Stock | Half | windows | estimator | n | mean | sd | z sd | council sd |
|---|---|---|---|---|---|---|---|---|
| ANT | in_sample | 5 | raw | 1245 | -0.16 | 12.68 | - | - |
| ANT | in_sample | 5 | 2-tick | 1245 | -0.21 | 4.18 | - | - |
| ANT | in_sample | 5 | Kalman | 1245 | -0.08 | 2.10 | 0.98 | 2.13 |
| ANT | held_out | 5 | raw | 1245 | +0.09 | 12.83 | - | - |
| ANT | held_out | 5 | 2-tick | 1245 | +0.06 | 4.23 | - | - |
| ANT | held_out | 5 | Kalman | 1245 | +0.12 | 2.10 | 0.98 | 2.13 |
| GOOG | in_sample | 5 | raw | 1245 | -0.16 | 12.68 | - | - |
| GOOG | in_sample | 5 | 2-tick | 1245 | -0.18 | 4.19 | - | - |
| GOOG | in_sample | 5 | Kalman | 1245 | -0.02 | 2.09 | 0.98 | 2.17 |
| GOOG | held_out | 5 | raw | 1245 | +0.09 | 12.83 | - | - |
| GOOG | held_out | 5 | 2-tick | 1245 | +0.11 | 4.24 | - | - |
| GOOG | held_out | 5 | Kalman | 1245 | +0.23 | 2.16 | 1.02 | 2.17 |
| NVDA | in_sample | 5 | raw | 1245 | +0.18 | 13.12 | - | - |
| NVDA | in_sample | 5 | 2-tick | 1245 | +0.22 | 4.31 | - | - |
| NVDA | in_sample | 5 | Kalman | 1245 | +0.04 | 1.48 | 0.98 | 1.55 |
| NVDA | held_out | 5 | raw | 1245 | +0.06 | 13.36 | - | - |
| NVDA | held_out | 5 | 2-tick | 1245 | +0.01 | 4.43 | - | - |
| NVDA | held_out | 5 | Kalman | 1245 | +0.01 | 1.55 | 1.03 | 1.55 |

Error sd by ticks since closure:

| Stock | Half | estimator | 1 | 2-5 | 6-20 | 21-100 | 101-249 |
|---|---|---|---|---|---|---|---|
| ANT | in_sample | raw | 4.72 | 16.05 | 10.70 | 13.30 | 12.48 |
| ANT | in_sample | 2-tick | 2.02 | 3.84 | 4.60 | 4.23 | 4.14 |
| ANT | in_sample | Kalman | 2.09 | 2.40 | 2.31 | 2.03 | 2.11 |
| ANT | held_out | raw | 15.93 | 18.71 | 12.28 | 12.27 | 13.00 |
| ANT | held_out | 2-tick | 5.81 | 5.03 | 4.55 | 4.17 | 4.21 |
| ANT | held_out | Kalman | 1.51 | 2.18 | 2.17 | 2.08 | 2.11 |
| GOOG | in_sample | raw | 4.72 | 16.05 | 10.70 | 13.30 | 12.48 |
| GOOG | in_sample | 2-tick | 1.56 | 4.01 | 4.51 | 4.27 | 4.12 |
| GOOG | in_sample | Kalman | 1.93 | 1.82 | 2.39 | 2.22 | 2.00 |
| GOOG | held_out | raw | 15.93 | 18.71 | 12.28 | 12.27 | 13.00 |
| GOOG | held_out | 2-tick | 6.49 | 5.15 | 4.61 | 4.15 | 4.22 |
| GOOG | held_out | Kalman | 0.63 | 2.28 | 2.35 | 2.10 | 2.18 |
| NVDA | in_sample | raw | 6.66 | 14.90 | 9.33 | 13.42 | 13.28 |
| NVDA | in_sample | 2-tick | 2.17 | 3.72 | 4.26 | 4.41 | 4.29 |
| NVDA | in_sample | Kalman | 1.27 | 1.39 | 1.42 | 1.37 | 1.55 |
| NVDA | held_out | raw | 18.12 | 14.74 | 11.14 | 13.58 | 13.40 |
| NVDA | held_out | 2-tick | 7.66 | 4.92 | 4.34 | 4.57 | 4.31 |
| NVDA | held_out | Kalman | 0.86 | 1.70 | 1.45 | 1.56 | 1.55 |

Root mean square error over every hidden tick of all three Stocks: in_sample raw 12.82, 2-tick 4.23, Kalman 1.91; held_out raw 13.00, 2-tick 4.30, Kalman 1.96. Kept (the simplest within 1% of the best on in-sample): **Kalman**.

### Pseudo-Closed retained fraction (filtered-price ticket 03)

The 250-tick pseudo-Closed windows of ticket 02 (5 per Half, each Stock hidden in turn: 15 cases per
Half). Per case and ETF, from a flat Position carried through the window's hidden ticks: Takes and Quotes
after book priority (the Feasible Ceiling's chances), limit 40. chosen = the DP (or greedy floor) choosing
on NAV with the hidden Stock at its Filtered price (the Kalman, parameters fitted in-sample, frozen), in
that NAV's own Edge; scored = the same trades against the true NAV (every Stock at its Mid); gap = chosen -
scored, what estimator error costs; true = the DP (greedy) choosing on the true NAV. DP retained = DP
scored / DP true (the main measure); greedy retained = greedy scored / greedy true. Totals are summed over
cases before dividing. Interval: 5th-95th percentile over 2,000 resamples of whole cases (seed 0).
The DP considers positive-Edge units only, so DP true is not a bound on every path: a filter path holding a
unit at a small negative true Edge that frees room can beat it, and retained can pass 1.

| ETF | Half | hidden | DP chosen | DP scored | gap | DP true | DP retained | 5-95% | greedy chosen | greedy scored | gap | greedy true | greedy retained | bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | all | 1578160 | 1587868 | -9708 | 1592847 | 0.997 | 0.993-1.001 | 1517899 | 1515724 | 2175 | 1536423 | 0.987 | pass |
| ETF_AI_TRIO | in_sample | ANT | 522873 | 527247 | -4374 | 530949 | 0.993 |  | 502654 | 502477 | 177 | 512141 | 0.981 |  |
| ETF_AI_TRIO | in_sample | GOOG | 522481 | 528438 | -5957 | 530949 | 0.995 |  | 501388 | 501522 | -134 | 512141 | 0.979 |  |
| ETF_AI_TRIO | in_sample | NVDA | 532806 | 532183 | 623 | 530949 | 1.002 |  | 513857 | 511725 | 2132 | 512141 | 0.999 |  |
| ETF_AI_TRIO | held_out | all | 1624398 | 1636758 | -12360 | 1638171 | 0.999 | 0.997-1.002 | 1555570 | 1556253 | -683 | 1570005 | 0.991 | pass |
| ETF_AI_TRIO | held_out | ANT | 536862 | 544415 | -7553 | 546057 | 0.997 |  | 515673 | 517213 | -1540 | 523335 | 0.988 |  |
| ETF_AI_TRIO | held_out | GOOG | 541678 | 545208 | -3530 | 546057 | 0.998 |  | 519509 | 517916 | 1593 | 523335 | 0.990 |  |
| ETF_AI_TRIO | held_out | NVDA | 545858 | 547135 | -1277 | 546057 | 1.002 |  | 520388 | 521124 | -736 | 523335 | 0.996 |  |
| ETF_NVDA_PLUS | in_sample | all | 1110548 | 1136376 | -25828 | 1170435 | 0.971 | 0.960-0.981 | 1077844 | 1084195 | -6351 | 1138938 | 0.952 | pass |
| ETF_NVDA_PLUS | in_sample | ANT | 375239 | 382101 | -6862 | 390145 | 0.979 |  | 363577 | 364766 | -1189 | 379646 | 0.961 |  |
| ETF_NVDA_PLUS | in_sample | GOOG | 379815 | 386896 | -7081 | 390145 | 0.992 |  | 368794 | 369319 | -525 | 379646 | 0.973 |  |
| ETF_NVDA_PLUS | in_sample | NVDA | 355493 | 367379 | -11886 | 390145 | 0.942 |  | 345473 | 350110 | -4637 | 379646 | 0.922 |  |
| ETF_NVDA_PLUS | held_out | all | 965227 | 970738 | -5511 | 1016388 | 0.955 | 0.940-0.970 | 928264 | 902009 | 26255 | 986460 | 0.914 | pass |
| ETF_NVDA_PLUS | held_out | ANT | 323692 | 332352 | -8660 | 338796 | 0.981 |  | 313031 | 313498 | -467 | 328820 | 0.953 |  |
| ETF_NVDA_PLUS | held_out | GOOG | 327101 | 331388 | -4287 | 338796 | 0.978 |  | 314617 | 309397 | 5220 | 328820 | 0.941 |  |
| ETF_NVDA_PLUS | held_out | NVDA | 314434 | 306998 | 7436 | 338796 | 0.906 |  | 300616 | 279114 | 21502 | 328820 | 0.849 |  |

Bar: DP retained at least 75% per ETF in both Halves: ETF_AI_TRIO **pass**, ETF_NVDA_PLUS **pass**; at the 5th percentile too: ETF_AI_TRIO **pass**, ETF_NVDA_PLUS **pass**. gap < 0 (scored above chosen): the filter's error shrank the Edge it saw rather than inflating it
(no winner's curse; the mechanism is not checked). Council: TRIO 0.90-0.98, PLUS 0.75-0.91 (0.57-0.84
with NVDA hidden), positions reset per window, no comparator, fitted across both Halves.

Take rule: take every displayed level with Edge over k against the decision NAV, within the limit, the
Position carried (the greedy floor on Takes over k). scored = filter-chosen, against the true NAV; true =
the same rule on the true NAV; rule retained = scored / true (not the main measure's DP-true denominator).
k chosen per ETF on in-sample scored; held-out at that k. With no cost per trade a higher k only drops
positive-Edge units, so total scored favours k=0 by construction: the sweep tests k > 0, it cannot pick it.

| ETF | Half | k=0 scored / true / rule retained | k=1 scored / true / rule retained | k=2 scored / true / rule retained | k=3 scored / true / rule retained | k=4 scored / true / rule retained |
|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | **1338845 / 1357698 / 0.986** | 1309733 / 1328481 / 0.986 | 1272388 / 1286301 / 0.989 | 1232049 / 1244331 / 0.990 | 1181990 / 1184982 / 0.997 |
| ETF_AI_TRIO | held_out | **1385436 / 1398153 / 0.991** | 1358794 / 1367082 / 0.994 | 1326272 / 1334784 / 0.994 | 1280010 / 1278861 / 1.001 | 1221201 / 1213791 / 1.006 |
| ETF_NVDA_PLUS | in_sample | **979671 / 1032738 / 0.949** | 939458 / 985815 / 0.953 | 876397 / 922857 / 0.950 | 808970 / 843993 / 0.959 | 735258 / 758391 / 0.969 |
| ETF_NVDA_PLUS | held_out | **817014 / 904083 / 0.904** | 790497 / 870198 / 0.908 | 745164 / 806523 / 0.924 | 682133 / 731286 / 0.933 | 605184 / 638877 / 0.947 |

k chosen on in-sample (bold): ETF_AI_TRIO k=0, ETF_NVDA_PLUS k=0; held-out at that k: ETF_AI_TRIO 1385436, ETF_NVDA_PLUS 817014.

Full-length pseudo window: the held-out Open stretch 3751-5000, tick 3751 its last Open
tick and 3752-5000 hidden (1249 ticks), each Stock hidden. Evaluation only: the
filter is the in-sample fit. Kalman error sd per 250 ticks since closure, and DP retained on the
window's first n hidden ticks (each its own DP from flat, so a later column is not the earlier plus more).

| Stock | 1-250 | 251-500 | 501-750 | 751-1000 | 1001-1249 |
|---|---|---|---|---|---|
| ANT | 2.14 | 2.09 | 2.20 | 2.01 | 2.10 |
| GOOG | 2.05 | 2.16 | 2.26 | 2.15 | 2.19 |
| NVDA | 1.54 | 1.60 | 1.62 | 1.44 | 1.58 |

| Stock | ETF | n=250 | n=500 | n=750 | n=1000 | n=1249 |
|---|---|---|---|---|---|---|
| ANT | ETF_AI_TRIO | 0.995 | 1.000 | 0.998 | 0.997 | 0.997 |
| ANT | ETF_NVDA_PLUS | 0.987 | 0.978 | 0.979 | 0.978 | 0.980 |
| GOOG | ETF_AI_TRIO | 0.998 | 0.999 | 0.997 | 0.996 | 0.998 |
| GOOG | ETF_NVDA_PLUS | 0.981 | 0.977 | 0.980 | 0.976 | 0.977 |
| NVDA | ETF_AI_TRIO | 0.998 | 1.003 | 1.001 | 1.002 | 1.002 |
| NVDA | ETF_NVDA_PLUS | 0.892 | 0.891 | 0.903 | 0.910 | 0.908 |

Scaled Closed-tick range: DP retained (5th / point / 95th) x Open Feasible Ceiling per Open tick x the
Half's Closed ticks (any Stock Closed). Assumes a Closed tick offers the Open per-tick Edge and the filter
keeps the pseudo-window fraction of it; real Closed windows (two Stocks at once, 75 to 1,250 ticks) are
tickets 04-05.

| ETF | Half | Open Feasible per tick | Closed ticks | 5th | point | 95th |
|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | 424.9 | 1250 | 527176 | 529483 | 531901 |
| ETF_AI_TRIO | held_out | 441.0 | 1250 | 549423 | 550770 | 552104 |
| ETF_NVDA_PLUS | in_sample | 311.9 | 1250 | 374388 | 378491 | 382334 |
| ETF_NVDA_PLUS | held_out | 271.8 | 1250 | 319221 | 324458 | 329356 |

Per case:

| Half | Stock | start | ETF | DP chosen | DP scored | gap | DP true | greedy chosen | greedy scored | gap | greedy true |
|---|---|---|---|---|---|---|---|---|---|---|---|
| in_sample | ANT | 1 | ETF_AI_TRIO | 95509 | 96695 | -1186 | 95640 | 92642 | 92756 | -114 | 91308 |
| in_sample | ANT | 1 | ETF_NVDA_PLUS | 78760 | 79479 | -719 | 80984 | 76616 | 76946 | -330 | 78557 |
| in_sample | GOOG | 1 | ETF_AI_TRIO | 94996 | 96354 | -1358 | 95640 | 91528 | 91968 | -440 | 91308 |
| in_sample | GOOG | 1 | ETF_NVDA_PLUS | 79535 | 80826 | -1291 | 80984 | 77396 | 77806 | -410 | 78557 |
| in_sample | NVDA | 1 | ETF_AI_TRIO | 94984 | 95763 | -779 | 95640 | 91302 | 91811 | -509 | 91308 |
| in_sample | NVDA | 1 | ETF_NVDA_PLUS | 75677 | 76554 | -877 | 80984 | 73622 | 73867 | -245 | 78557 |
| in_sample | ANT | 251 | ETF_AI_TRIO | 118409 | 120834 | -2425 | 122955 | 113382 | 113983 | -601 | 119766 |
| in_sample | ANT | 251 | ETF_NVDA_PLUS | 76899 | 76879 | 20 | 78514 | 74868 | 73584 | 1284 | 76690 |
| in_sample | GOOG | 251 | ETF_AI_TRIO | 117068 | 120328 | -3260 | 122955 | 111761 | 112631 | -870 | 119766 |
| in_sample | GOOG | 251 | ETF_NVDA_PLUS | 76084 | 77821 | -1737 | 78514 | 73586 | 73459 | 127 | 76690 |
| in_sample | NVDA | 251 | ETF_AI_TRIO | 121938 | 122512 | -574 | 122955 | 118252 | 118119 | 133 | 119766 |
| in_sample | NVDA | 251 | ETF_NVDA_PLUS | 72412 | 72280 | 132 | 78514 | 70853 | 70647 | 206 | 76690 |
| in_sample | ANT | 501 | ETF_AI_TRIO | 123031 | 123755 | -724 | 124879 | 119844 | 119682 | 162 | 121529 |
| in_sample | ANT | 501 | ETF_NVDA_PLUS | 68842 | 71759 | -2917 | 74412 | 66330 | 68301 | -1971 | 73210 |
| in_sample | GOOG | 501 | ETF_AI_TRIO | 123547 | 124437 | -890 | 124879 | 120694 | 120652 | 42 | 121529 |
| in_sample | GOOG | 501 | ETF_NVDA_PLUS | 72498 | 74355 | -1857 | 74412 | 70421 | 71390 | -969 | 73210 |
| in_sample | NVDA | 501 | ETF_AI_TRIO | 124929 | 124999 | -70 | 124879 | 121124 | 121030 | 94 | 121529 |
| in_sample | NVDA | 501 | ETF_NVDA_PLUS | 65079 | 70509 | -5430 | 74412 | 63964 | 68921 | -4957 | 73210 |
| in_sample | ANT | 2001 | ETF_AI_TRIO | 96924 | 96904 | 20 | 98506 | 92785 | 92527 | 258 | 94937 |
| in_sample | ANT | 2001 | ETF_NVDA_PLUS | 80433 | 83606 | -3173 | 84275 | 78089 | 78964 | -875 | 81418 |
| in_sample | GOOG | 2001 | ETF_AI_TRIO | 97039 | 97359 | -320 | 98506 | 93248 | 93270 | -22 | 94937 |
| in_sample | GOOG | 2001 | ETF_NVDA_PLUS | 80202 | 82518 | -2316 | 84275 | 77775 | 78267 | -492 | 81418 |
| in_sample | NVDA | 2001 | ETF_AI_TRIO | 100212 | 98600 | 1612 | 98506 | 96345 | 94732 | 1613 | 94937 |
| in_sample | NVDA | 2001 | ETF_NVDA_PLUS | 78733 | 81359 | -2626 | 84275 | 75878 | 75280 | 598 | 81418 |
| in_sample | ANT | 2251 | ETF_AI_TRIO | 89000 | 89059 | -59 | 88969 | 84002 | 83529 | 473 | 84601 |
| in_sample | ANT | 2251 | ETF_NVDA_PLUS | 70305 | 70378 | -73 | 71960 | 67674 | 66971 | 703 | 69771 |
| in_sample | GOOG | 2251 | ETF_AI_TRIO | 89831 | 89960 | -129 | 88969 | 84156 | 83001 | 1155 | 84601 |
| in_sample | GOOG | 2251 | ETF_NVDA_PLUS | 71496 | 71376 | 120 | 71960 | 69615 | 68397 | 1218 | 69771 |
| in_sample | NVDA | 2251 | ETF_AI_TRIO | 90744 | 90309 | 435 | 88969 | 86834 | 86033 | 801 | 84601 |
| in_sample | NVDA | 2251 | ETF_NVDA_PLUS | 63592 | 66677 | -3085 | 71960 | 61156 | 61395 | -239 | 69771 |
| held_out | ANT | 3751 | ETF_AI_TRIO | 105780 | 107333 | -1553 | 107898 | 100487 | 100159 | 328 | 102235 |
| held_out | ANT | 3751 | ETF_NVDA_PLUS | 63587 | 63940 | -353 | 64788 | 61144 | 59660 | 1484 | 63023 |
| held_out | GOOG | 3751 | ETF_AI_TRIO | 106826 | 107699 | -873 | 107898 | 101512 | 101465 | 47 | 102235 |
| held_out | GOOG | 3751 | ETF_NVDA_PLUS | 63957 | 63535 | 422 | 64788 | 61669 | 59460 | 2209 | 63023 |
| held_out | NVDA | 3751 | ETF_AI_TRIO | 107093 | 107675 | -582 | 107898 | 99538 | 100105 | -567 | 102235 |
| held_out | NVDA | 3751 | ETF_NVDA_PLUS | 61274 | 57784 | 3490 | 64788 | 59202 | 53568 | 5634 | 63023 |
| held_out | ANT | 4001 | ETF_AI_TRIO | 118306 | 120553 | -2247 | 120022 | 115065 | 116866 | -1801 | 116113 |
| held_out | ANT | 4001 | ETF_NVDA_PLUS | 57241 | 58059 | -818 | 59874 | 55208 | 55186 | 22 | 58045 |
| held_out | GOOG | 4001 | ETF_AI_TRIO | 119759 | 120094 | -335 | 120022 | 114569 | 114881 | -312 | 116113 |
| held_out | GOOG | 4001 | ETF_NVDA_PLUS | 57644 | 58304 | -660 | 59874 | 56204 | 55159 | 1045 | 58045 |
| held_out | NVDA | 4001 | ETF_AI_TRIO | 121214 | 120913 | 301 | 120022 | 115634 | 115907 | -273 | 116113 |
| held_out | NVDA | 4001 | ETF_NVDA_PLUS | 56606 | 53481 | 3125 | 59874 | 53493 | 47482 | 6011 | 58045 |
| held_out | ANT | 4251 | ETF_AI_TRIO | 129551 | 130867 | -1316 | 131445 | 125518 | 125456 | 62 | 126189 |
| held_out | ANT | 4251 | ETF_NVDA_PLUS | 75665 | 79603 | -3938 | 80855 | 72946 | 73893 | -947 | 78259 |
| held_out | GOOG | 4251 | ETF_AI_TRIO | 132202 | 130350 | 1852 | 131445 | 128141 | 125287 | 2854 | 126189 |
| held_out | GOOG | 4251 | ETF_NVDA_PLUS | 77701 | 79689 | -1988 | 80855 | 73986 | 73820 | 166 | 78259 |
| held_out | NVDA | 4251 | ETF_AI_TRIO | 131623 | 131288 | 335 | 131445 | 127109 | 126486 | 623 | 126189 |
| held_out | NVDA | 4251 | ETF_NVDA_PLUS | 74659 | 73927 | 732 | 80855 | 71359 | 65852 | 5507 | 78259 |
| held_out | ANT | 4501 | ETF_AI_TRIO | 80680 | 82718 | -2038 | 83498 | 76214 | 76900 | -686 | 78764 |
| held_out | ANT | 4501 | ETF_NVDA_PLUS | 66105 | 69154 | -3049 | 71066 | 64186 | 65982 | -1796 | 69458 |
| held_out | GOOG | 4501 | ETF_AI_TRIO | 80064 | 82723 | -2659 | 83498 | 76486 | 77690 | -1204 | 78764 |
| held_out | GOOG | 4501 | ETF_NVDA_PLUS | 66867 | 68784 | -1917 | 71066 | 63620 | 63457 | 163 | 69458 |
| held_out | NVDA | 4501 | ETF_AI_TRIO | 82622 | 83698 | -1076 | 83498 | 79178 | 79535 | -357 | 78764 |
| held_out | NVDA | 4501 | ETF_NVDA_PLUS | 64220 | 65972 | -1752 | 71066 | 61364 | 60877 | 487 | 69458 |
| held_out | ANT | 4751 | ETF_AI_TRIO | 102545 | 102944 | -399 | 103194 | 98389 | 97832 | 557 | 100034 |
| held_out | ANT | 4751 | ETF_NVDA_PLUS | 61095 | 61596 | -501 | 62213 | 59548 | 58777 | 771 | 60035 |
| held_out | GOOG | 4751 | ETF_AI_TRIO | 102827 | 104342 | -1515 | 103194 | 98800 | 98593 | 207 | 100034 |
| held_out | GOOG | 4751 | ETF_NVDA_PLUS | 60932 | 61076 | -144 | 62213 | 59138 | 57501 | 1637 | 60035 |
| held_out | NVDA | 4751 | ETF_AI_TRIO | 103306 | 103561 | -255 | 103194 | 98928 | 99091 | -163 | 100034 |
| held_out | NVDA | 4751 | ETF_NVDA_PLUS | 57674 | 55834 | 1840 | 62213 | 55197 | 51335 | 3862 | 60035 |

### Real Closed windows: comparators and reopen check (filtered-price ticket 04)

Every tick with any Stock Closed (in-sample GOOG 751-2000 with NVDA 1501-1575 too; held-out ANT 2501-3750).
Per ETF and Half, the take rule: every displayed level with Edge over k=0 (ticket 03's in-sample
choice) against the decision NAV, best first, within the limit of 40, the Position carried from flat over
the Half's Closed ticks. Decision NAV per Fair value, the Closed Stock(s) at: Filtered price = the Kalman
(in-sample fit, frozen; one causal run over both Halves, so ANT's held-out window starts from its in-sample
Mid at tick 2500; a change in the Closed set restarts it from its own estimate); PLUS rebuild = the rebuilt
NAV (`fair_frame`: TRIO's rebuilt Premium is 0, so TRIO takes nothing); stale NAV = the frozen Mid;
raw implied = `implied_stocks` (one tick's value). Raw implied minus PLUS rebuild NAV, max |diff| on
Closed ticks: ETF_AI_TRIO in_sample 0, ETF_NVDA_PLUS in_sample 0, ETF_AI_TRIO held_out 0, ETF_NVDA_PLUS held_out 0 (0: they are one Fair value
reached two ways). keep at h = Edge - Markout(h) = side x (ETF Mid h ticks later - fill price): the Fill
marked at the ETF Mid, as the score marks (positive = we gained; a Markout's sign is the reverse), per
unit, size-weighted; t divided by sqrt(h) for overlap (`_wmean_t`). total = units x mean, ticks.
shortcut: t treats units as independent, but levels taken on one tick share one later Mid and the Fair
values' Fills overlap, so t overstates; take it as a ranking, cluster by tick if a verdict sits near 2.

| Fair value | ETF | Half | units | h=1 mean (t) | h=2 mean (t) | h=3 mean (t) | h=4 mean (t) | h=10 mean (t) | total h=1 |
|---|---|---|---|---|---|---|---|---|---|
| Filtered price | ETF_AI_TRIO | in_sample | 49510 | +20.36 (51.7) | -0.23 (-0.6) | +15.35 (20.2) | +3.80 (5.0) | +7.30 (4.9) | 1008167 |
| Filtered price | ETF_AI_TRIO | held_out | 52860 | +19.14 (57.5) | -0.30 (-0.8) | +14.92 (22.8) | +3.00 (4.4) | +7.51 (5.5) | 1011753 |
| Filtered price | ETF_NVDA_PLUS | in_sample | 54542 | +11.54 (46.5) | +0.41 (1.3) | +8.73 (16.0) | +2.54 (4.0) | +5.02 (3.5) | 629302 |
| Filtered price | ETF_NVDA_PLUS | held_out | 57052 | +12.39 (51.3) | -0.14 (-0.5) | +10.27 (19.6) | +1.59 (2.6) | +3.53 (2.5) | 707089 |
| PLUS rebuild | ETF_AI_TRIO | in_sample | 0 | - | - | - | - | - | 0 |
| PLUS rebuild | ETF_AI_TRIO | held_out | 0 | - | - | - | - | - | 0 |
| PLUS rebuild | ETF_NVDA_PLUS | in_sample | 60122 | +1.62 (5.0) | -2.12 (-6.5) | +0.73 (1.2) | -1.18 (-1.8) | -1.13 (-0.8) | 97198 |
| PLUS rebuild | ETF_NVDA_PLUS | held_out | 65426 | +1.78 (5.7) | -2.32 (-7.6) | +1.38 (2.4) | -1.62 (-2.7) | -1.15 (-0.8) | 116409 |
| stale NAV | ETF_AI_TRIO | in_sample | 11744 | +25.60 (33.7) | +0.92 (1.1) | +20.12 (13.7) | +4.64 (3.1) | +7.82 (2.8) | 300640 |
| stale NAV | ETF_AI_TRIO | held_out | 19920 | +24.73 (43.1) | -0.92 (-1.5) | +20.20 (18.0) | +3.15 (2.8) | +9.67 (4.2) | 492645 |
| stale NAV | ETF_NVDA_PLUS | in_sample | 6798 | +16.48 (22.0) | +1.18 (1.3) | +13.95 (9.5) | +3.46 (2.0) | +6.05 (1.3) | 112061 |
| stale NAV | ETF_NVDA_PLUS | held_out | 14572 | +15.97 (31.6) | +0.73 (1.1) | +12.87 (12.0) | +3.49 (2.8) | +6.03 (2.2) | 232773 |
| raw implied | ETF_AI_TRIO | in_sample | 0 | - | - | - | - | - | 0 |
| raw implied | ETF_AI_TRIO | held_out | 0 | - | - | - | - | - | 0 |
| raw implied | ETF_NVDA_PLUS | in_sample | 60122 | +1.62 (5.0) | -2.12 (-6.5) | +0.73 (1.2) | -1.18 (-1.8) | -1.13 (-0.8) | 97198 |
| raw implied | ETF_NVDA_PLUS | held_out | 65426 | +1.78 (5.7) | -2.32 (-7.6) | +1.38 (2.4) | -1.62 (-2.7) | -1.15 (-0.8) | 116409 |

Filtered price minus each comparator: total (units x mean, ticks) and per-unit mean difference, t =
difference / sqrt(se^2 + se^2) (se as above; no units: that Fair value's keep counts as 0).

| ETF | Half | comparator | h=1 total / per unit (t) | h=2 total / per unit (t) | h=3 total / per unit (t) | h=4 total / per unit (t) | h=10 total / per unit (t) |
|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | PLUS rebuild | +1008167 / +20.36 (51.7) | -11250 / -0.23 (-0.6) | +760194 / +15.35 (20.2) | +188135 / +3.80 (5.0) | +361639 / +7.30 (4.9) |
| ETF_AI_TRIO | in_sample | stale NAV | +707527 / -5.24 (-6.1) | -22101 / -1.15 (-1.2) | +523899 / -4.77 (-2.9) | +133625 / -0.84 (-0.5) | +269743 / -0.52 (-0.2) |
| ETF_AI_TRIO | in_sample | raw implied | +1008167 / +20.36 (51.7) | -11250 / -0.23 (-0.6) | +760194 / +15.35 (20.2) | +188135 / +3.80 (5.0) | +361639 / +7.30 (4.9) |
| ETF_AI_TRIO | held_out | PLUS rebuild | +1011753 / +19.14 (57.5) | -15878 / -0.30 (-0.8) | +788569 / +14.92 (22.8) | +158486 / +3.00 (4.4) | +396846 / +7.51 (5.5) |
| ETF_AI_TRIO | held_out | stale NAV | +519108 / -5.59 (-8.4) | +2520 / +0.62 (0.9) | +386265 / -5.28 (-4.1) | +95698 / -0.15 (-0.1) | +204131 / -2.17 (-0.8) |
| ETF_AI_TRIO | held_out | raw implied | +1011753 / +19.14 (57.5) | -15878 / -0.30 (-0.8) | +788569 / +14.92 (22.8) | +158486 / +3.00 (4.4) | +396846 / +7.51 (5.5) |
| ETF_NVDA_PLUS | in_sample | PLUS rebuild | +532104 / +9.92 (24.5) | +149314 / +2.52 (5.6) | +432146 / +8.00 (9.8) | +209484 / +3.72 (4.1) | +341624 / +6.15 (3.0) |
| ETF_NVDA_PLUS | in_sample | stale NAV | +517241 / -4.95 (-6.3) | +14089 / -0.78 (-0.8) | +381304 / -5.22 (-3.3) | +115188 / -0.91 (-0.5) | +232723 / -1.03 (-0.2) |
| ETF_NVDA_PLUS | in_sample | raw implied | +532104 / +9.92 (24.5) | +149314 / +2.52 (5.6) | +432146 / +8.00 (9.8) | +209484 / +3.72 (4.1) | +341624 / +6.15 (3.0) |
| ETF_NVDA_PLUS | held_out | PLUS rebuild | +590680 / +10.61 (26.9) | +143380 / +2.17 (5.0) | +495584 / +8.89 (11.3) | +196913 / +3.21 (3.8) | +276528 / +4.68 (2.3) |
| ETF_NVDA_PLUS | held_out | stale NAV | +474316 / -3.58 (-6.4) | -18727 / -0.87 (-1.2) | +398452 / -2.60 (-2.2) | +39851 / -1.90 (-1.4) | +113243 / -2.51 (-0.8) |
| ETF_NVDA_PLUS | held_out | raw implied | +590680 / +10.61 (26.9) | +143380 / +2.17 (5.0) | +495584 / +8.89 (11.3) | +196913 / +3.21 (3.8) | +276528 / +4.68 (2.3) |

h=2 check (near zero = |t| < 2): **flag**: PLUS rebuild ETF_NVDA_PLUS in_sample (-2.12, t -6.5); PLUS rebuild ETF_NVDA_PLUS held_out (-2.32, t -7.6); raw implied ETF_NVDA_PLUS in_sample (-2.12, t -6.5); raw implied ETF_NVDA_PLUS held_out (-2.32, t -7.6).

Bar: Filtered price minus each comparator, total keep at h=1 (what the trades earn, the first odd
horizon), positive in both Halves: ETF_AI_TRIO **pass**, ETF_NVDA_PLUS **pass**. Against a comparator that takes nothing the pass is against 0: PLUS rebuild ETF_AI_TRIO in_sample, PLUS rebuild ETF_AI_TRIO held_out, raw implied ETF_AI_TRIO in_sample, raw implied ETF_AI_TRIO held_out. Passing on volume, with a lower keep per unit than the comparator: stale NAV ETF_AI_TRIO in_sample (-5.24), stale NAV ETF_AI_TRIO held_out (-5.59), stale NAV ETF_NVDA_PLUS in_sample (-4.95), stale NAV ETF_NVDA_PLUS held_out (-3.58).

Ceiling under the estimator (not measured Edge: the DP chooses and is scored on the Filtered price's own
NAV, Takes and Quotes after book priority, on the Half's Closed ticks, from flat, Position carried): ETF_AI_TRIO in_sample 509127 (407.3 per Closed tick); ETF_NVDA_PLUS in_sample 325607 (260.5 per Closed tick); ETF_AI_TRIO held_out 507274 (405.8 per Closed tick); ETF_NVDA_PLUS held_out 351246 (281.0 per Closed tick).

Reopen check: the Filtered price on each window's last Closed tick against the first reopen Mid (the next
tick). error = estimate - reopen Mid; predicted sd = sqrt(filter sd^2 + step sd^2), one Stock step to the
reopen tick; z = error / predicted sd. Council errors: GOOG +2.0, NVDA -0.5, ANT +0.7 (sign unstated).

| Stock | last Closed tick | Filtered price | filter sd | reopen Mid | error | predicted sd | z |
|---|---|---|---|---|---|---|---|
| ANT | 3750 | 2203.67 | 2.14 | 2203 | +0.67 | 2.97 | +0.23 |
| GOOG | 2000 | 995.04 | 2.13 | 993 | +2.04 | 2.94 | +0.69 |
| NVDA | 1575 | 1515.32 | 2.36 | 1516 | -0.68 | 3.09 | -0.22 |

### Stress scenarios (filtered-price ticket 05)

Every table: pseudo-Closed windows inside the Open stretches as in ticket 03 (row 0 the last Open tick,
non-overlapping from each stretch's first tick, flat start, Position carried, Takes and Quotes after book
priority, limit 40), the filter fitted on in-sample and frozen unless stated. error sd = Kalman estimate -
true Mid (of ANT+GOOG when both are hidden) over the hidden ticks, pooled over cases; retained = DP scored /
DP true per ETF, summed over cases (the ticket 03 measure, no interval). A Half with no window that long
shows 0 cases.

**Window length and onset.** Windows of 50, 250 and 1,250 rows (49, 249 and 1,249 hidden ticks), each
Stock hidden in turn. first 20: the 50-row windows' onsets (the most onsets per Half), scored on their
first 20 hidden ticks only (each its own DP from flat).

| window | in_sample cases | in_sample error sd | in_sample TRIO retained | in_sample PLUS retained | held_out cases | held_out error sd | held_out TRIO retained | held_out PLUS retained |
|---|---|---|---|---|---|---|---|---|
| 49 hidden | 75 | ANT 2.09, GOOG 2.09, NVDA 1.48 | 0.997 | 0.969 | 75 | ANT 2.10, GOOG 2.14, NVDA 1.55 | 0.998 | 0.954 |
| 249 hidden | 15 | ANT 2.10, GOOG 2.09, NVDA 1.48 | 0.997 | 0.971 | 15 | ANT 2.10, GOOG 2.16, NVDA 1.55 | 0.999 | 0.955 |
| 1249 hidden | 0 | - | - | - | 3 | ANT 2.11, GOOG 2.16, NVDA 1.56 | 0.999 | 0.955 |
| first 20 hidden | 75 | ANT 2.01, GOOG 2.06, NVDA 1.42 | 0.992 | 0.962 | 75 | ANT 2.15, GOOG 2.16, NVDA 1.59 | 0.999 | 0.957 |

**Two Stocks hidden together** on the 250-row windows (ANT+GOOG enter both ETFs summed, so the filter
estimates their sum). one Stock = ticket 03's cases, for reference.

| hidden | in_sample cases | in_sample error sd | in_sample TRIO retained | in_sample PLUS retained | held_out cases | held_out error sd | held_out TRIO retained | held_out PLUS retained |
|---|---|---|---|---|---|---|---|---|
| one Stock | 15 | ANT 2.10, GOOG 2.09, NVDA 1.48 | 0.997 | 0.971 | 15 | ANT 2.10, GOOG 2.16, NVDA 1.55 | 0.999 | 0.955 |
| ANT + NVDA | 5 | ANT 3.83, NVDA 2.25 | 0.989 | 0.924 | 5 | ANT 3.88, NVDA 2.35 | 0.993 | 0.889 |
| GOOG + NVDA | 5 | GOOG 3.88, NVDA 2.31 | 0.989 | 0.929 | 5 | GOOG 3.97, NVDA 2.37 | 0.994 | 0.888 |
| ANT + GOOG | 5 | ANT+GOOG 2.57 | 0.983 | 0.962 | 5 | ANT+GOOG 2.61 | 0.987 | 0.954 |

**All three Stocks hidden** on the 250-row windows: the filter estimates NVDA (PLUS - TRIO) and ANT+GOOG.

| hidden | in_sample cases | in_sample error sd | in_sample TRIO retained | in_sample PLUS retained | held_out cases | held_out error sd | held_out TRIO retained | held_out PLUS retained |
|---|---|---|---|---|---|---|---|---|
| ANT + GOOG + NVDA | 5 | ANT+GOOG 4.57, NVDA 2.46 | 0.973 | 0.909 | 5 | ANT+GOOG 4.58, NVDA 2.52 | 0.979 | 0.865 |

**Wrong parameters** on the 250-row windows, each Stock hidden in turn: the fitted filter with phi moved
by 0.1 (both ETFs; phi is about -0.8, so +0.1 is weaker reversion) or the Premium innovation sd scaled (both
ETFs; the Stock step sd and the innovation correlation stay fitted).

| parameters | in_sample cases | in_sample error sd | in_sample TRIO retained | in_sample PLUS retained | held_out cases | held_out error sd | held_out TRIO retained | held_out PLUS retained |
|---|---|---|---|---|---|---|---|---|
| fitted | 15 | ANT 2.10, GOOG 2.09, NVDA 1.48 | 0.997 | 0.971 | 15 | ANT 2.10, GOOG 2.16, NVDA 1.55 | 0.999 | 0.955 |
| phi +0.1 | 15 | ANT 2.11, GOOG 2.10, NVDA 1.49 | 0.996 | 0.967 | 15 | ANT 2.11, GOOG 2.17, NVDA 1.55 | 0.999 | 0.952 |
| phi -0.1 | 15 | ANT 2.11, GOOG 2.10, NVDA 1.49 | 0.998 | 0.975 | 15 | ANT 2.11, GOOG 2.17, NVDA 1.57 | 1.000 | 0.956 |
| sd x0.7 | 15 | ANT 2.17, GOOG 2.17, NVDA 1.53 | 0.995 | 0.970 | 15 | ANT 2.18, GOOG 2.22, NVDA 1.58 | 1.000 | 0.952 |
| sd x1.5 | 15 | ANT 2.20, GOOG 2.19, NVDA 1.55 | 0.995 | 0.961 | 15 | ANT 2.18, GOOG 2.27, NVDA 1.65 | 0.997 | 0.949 |

**Two Stocks Closed, real.** Ticket 04's take rule (k=0) and keep at the ETF Mid (keep = side x (ETF Mid
h ticks later - price)), on the real ticks with two Stocks Closed only, from flat at the window's first
tick (ticket 04 carried the Position in from the GOOG window). The Filtered price restarts there from its
own GOOG estimate. units, h=1 mean keep (t) and total h=1; ceiling under the estimator = the DP on the
Filtered price's own NAV (not measured Edge). NVDA's reopen error at 1576 is in ticket 04's reopen table.
PLUS rebuild and raw implied take nothing here: with two Stocks Closed and two ETFs they solve the Closed
Stocks from the ETF Mids exactly, so every ETF NAV sits on its Mid and no displayed level has Edge over 0.

| ETF | Fair value | in_sample units | in_sample h=1 mean (t) | in_sample total h=1 | held_out units | held_out h=1 mean (t) | held_out total h=1 |
|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | Filtered price | 2710 | +24.58 (11.7) | 66608 | - | - | - |
| ETF_AI_TRIO | PLUS rebuild | 0 | - | 0 | - | - | - |
| ETF_AI_TRIO | stale NAV | 360 | +22.28 (3.7) | 8021 | - | - | - |
| ETF_AI_TRIO | raw implied | 0 | - | 0 | - | - | - |
| ETF_NVDA_PLUS | Filtered price | 3375 | +12.50 (10.9) | 42191 | - | - | - |
| ETF_NVDA_PLUS | PLUS rebuild | 0 | - | 0 | - | - | - |
| ETF_NVDA_PLUS | stale NAV | 614 | +19.42 (9.9) | 11924 | - | - | - |
| ETF_NVDA_PLUS | raw implied | 0 | - | 0 | - | - | - |

Windows and ceiling under the estimator: ETF_AI_TRIO in_sample 1501-1575 (GOOG, NVDA): 37131; ETF_NVDA_PLUS in_sample 1501-1575 (GOOG, NVDA): 22375. A Half not listed has no tick with two Stocks Closed.

Pseudo rows under the 75% retained bar: none.

### Covariance reset check (strategy ticket 04)

In-sample only. On each of the 5 in-sample 250-row pseudo windows
(row 0 the last Open tick), the first Stock is hidden from row 1 to the end and the second on rows
100-174 (75 ticks, the real NVDA window inside GOOG's): two changes of the Closed set with
one Stock still Closed.
Both arms run the Trader's own Fair value step: reset (v1: covariance 0 at every restart) and carry (each
still-Closed group's variance kept on the diagonal). Scored on the 10 ticks from each change, the
change tick first: z = (estimate - true Mid, of ANT+GOOG when summed) / the filter's sd, every Closed
group pooled; retained = scored / true, DP and greedy (ticket 03's measure, ETF Takes from flat over the
10 ticks, both ETFs, summed over windows). The real 1501/1576 change itself has no truth (GOOG is
Closed throughout), so 'GOOG then NVDA' stands in for it.

| first then second | change | reset z sd | reset DP retained | reset greedy retained | carry z sd | carry DP retained | carry greedy retained |
|---|---|---|---|---|---|---|---|
| ANT then GOOG | onset | 0.851 | 0.992 | 0.976 | 0.849 | 0.992 | 0.976 |
| ANT then GOOG | reopen | 1.438 | 1.006 | 0.985 | 1.275 | 1.010 | 0.980 |
| ANT then NVDA | onset | 1.061 | 0.954 | 0.953 | 1.020 | 0.957 | 0.957 |
| ANT then NVDA | reopen | 1.266 | 1.021 | 0.982 | 1.236 | 1.019 | 0.981 |
| GOOG then ANT | onset | 0.835 | 0.993 | 0.979 | 0.840 | 0.993 | 0.979 |
| GOOG then ANT | reopen | 1.359 | 1.020 | 1.000 | 1.195 | 1.025 | 1.006 |
| GOOG then NVDA | onset | 0.922 | 0.963 | 0.960 | 0.943 | 0.962 | 0.961 |
| GOOG then NVDA | reopen | 1.069 | 1.031 | 1.011 | 0.957 | 1.026 | 1.005 |
| NVDA then ANT | onset | 0.929 | 0.956 | 0.961 | 0.903 | 0.959 | 0.958 |
| NVDA then ANT | reopen | 0.954 | 1.017 | 1.015 | 0.959 | 1.015 | 1.013 |
| NVDA then GOOG | onset | 1.012 | 0.969 | 0.973 | 0.964 | 0.969 | 0.976 |
| NVDA then GOOG | reopen | 0.958 | 1.015 | 1.021 | 0.955 | 1.011 | 1.009 |
| all | both | 1.051 | 0.998 | 0.987 | 1.003 | 0.998 | 0.986 |

Rule: carry is adopted only if reset's z sd is over 1.3 and carry's DP retained beats reset's. Reset z sd 1.051; DP retained 0.998 reset vs 0.998 carry: **reset stays**.

### §5(i): Fair = NAV + λ·Premium (filtered-price ticket 06)

Open ticks only (every Stock open, so NAV is every Stock at its Mid), per ETF and Half, from flat, the
Position carried, limit 40, Takes and Quotes after book priority. Premium = ETF Mid - NAV. The DP, the
greedy floor and the take rule (every displayed level with Edge over k=0, ticket 03's choice) choose
on Fair = NAV + λ·Premium; scored = the same trades' Edge against NAV (the yardstick λ does not set).
keep h = side x (ETF Mid h ticks later - fill price), summed over the take rule's units (the overlay's
yardstick at h=1, which λ ≈ phi aims at); net 1 = keep 1 less the half spread at h=1 (crossing back, as
ticket 08's overlay). λ chosen per ETF on in-sample take scored (bold); adopted only if held-out take
scored does not fall against λ=0 (the Edge keep rule). λ=0's DP scored equals the NAV DP (asserted); the
DP considers positive-Edge units only, so a λ ≠ 0 path can still pass it.

| ETF | Half | λ | DP scored | greedy scored | take scored | units | keep 1 | keep 2 | keep 3 | keep 4 | net 1 | take scored per Open tick |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ETF_AI_TRIO | in_sample | +0.0 | 531143 | 512135 | 452644 | 48278 | 1028436 | -12473 | 809208 | 169010 | 787446 | 362.1 |
| ETF_AI_TRIO | in_sample | -0.1 | 539003 | 516357 | 458584 | 53442 | 1062884 | -26378 | 831859 | 170603 | 796074 | 366.9 |
| ETF_AI_TRIO | in_sample | -0.2 | 539695 | 514852 | 456999 | 55366 | 1072029 | -35076 | 836417 | 165814 | 795599 | 365.6 |
| ETF_AI_TRIO | in_sample | **-0.3** | 542797 | 516500 | 459017 | 58306 | 1084824 | -42548 | 846272 | 162749 | 793694 | 367.2 |
| ETF_AI_TRIO | in_sample | -0.4 | 542663 | 516400 | 459017 | 58306 | 1084824 | -42548 | 846272 | 162749 | 793694 | 367.2 |
| ETF_AI_TRIO | in_sample | -0.5 | 542914 | 516010 | 458831 | 60110 | 1095785 | -47845 | 852334 | 159386 | 795635 | 367.1 |
| ETF_AI_TRIO | in_sample | -0.6 | 542989 | 515101 | 458209 | 61584 | 1098880 | -53994 | 852571 | 157483 | 791360 | 366.6 |
| ETF_AI_TRIO | in_sample | -0.7 | 542488 | 513878 | 457456 | 62830 | 1103754 | -61070 | 856390 | 151339 | 790004 | 366.0 |
| ETF_AI_TRIO | in_sample | -0.8 | 541588 | 511745 | 455023 | 64186 | 1105979 | -66749 | 854367 | 147356 | 785449 | 364.0 |
| ETF_AI_TRIO | held_out | +0.0 | 551245 | 527760 | 470324 | 49235 | 1065278 | -30756 | 884792 | 128588 | 819103 | 376.3 |
| ETF_AI_TRIO | held_out | -0.1 | 559699 | 535544 | 478981 | 53779 | 1101353 | -45915 | 907478 | 120240 | 832458 | 383.2 |
| ETF_AI_TRIO | held_out | -0.2 | 560505 | 536292 | 480561 | 55390 | 1117007 | -56167 | 918416 | 114290 | 840057 | 384.4 |
| ETF_AI_TRIO | held_out | **-0.3** | 563951 | 539570 | 483661 | 58610 | 1136275 | -69807 | 927415 | 112641 | 843225 | 386.9 |
| ETF_AI_TRIO | held_out | -0.4 | 563797 | 539654 | 483661 | 58610 | 1136275 | -69807 | 927415 | 112641 | 843225 | 386.9 |
| ETF_AI_TRIO | held_out | -0.5 | 563446 | 538867 | 482655 | 60304 | 1142892 | -76216 | 927762 | 111491 | 841372 | 386.1 |
| ETF_AI_TRIO | held_out | -0.6 | 563650 | 539093 | 482918 | 62380 | 1155620 | -91291 | 936699 | 102506 | 843720 | 386.3 |
| ETF_AI_TRIO | held_out | -0.7 | 563744 | 538530 | 482652 | 63270 | 1157105 | -92583 | 938027 | 99828 | 840755 | 386.1 |
| ETF_AI_TRIO | held_out | -0.8 | 562397 | 537234 | 481022 | 65078 | 1168925 | -111362 | 947587 | 86630 | 843535 | 384.8 |
| ETF_NVDA_PLUS | in_sample | +0.0 | 389835 | 379204 | 343896 | 54475 | 760597 | 2975 | 654350 | 89502 | 651679 | 275.1 |
| ETF_NVDA_PLUS | in_sample | **-0.1** | 398070 | 386401 | 353149 | 63291 | 800505 | -17253 | 672944 | 74184 | 674013 | 282.5 |
| ETF_NVDA_PLUS | in_sample | -0.2 | 398070 | 386401 | 353149 | 63291 | 800505 | -17253 | 672944 | 74184 | 674013 | 282.5 |
| ETF_NVDA_PLUS | in_sample | -0.3 | 397994 | 386401 | 353149 | 63291 | 800505 | -17253 | 672944 | 74184 | 674013 | 282.5 |
| ETF_NVDA_PLUS | in_sample | -0.4 | 398046 | 385795 | 352268 | 66510 | 810835 | -29680 | 673126 | 64915 | 677975 | 281.8 |
| ETF_NVDA_PLUS | in_sample | -0.5 | 397913 | 385795 | 352268 | 66510 | 810835 | -29680 | 673126 | 64915 | 677975 | 281.8 |
| ETF_NVDA_PLUS | in_sample | -0.6 | 398329 | 384835 | 351858 | 69668 | 819482 | -37585 | 677376 | 59674 | 680306 | 281.5 |
| ETF_NVDA_PLUS | in_sample | -0.7 | 398155 | 384835 | 351858 | 69668 | 819482 | -37585 | 677376 | 59674 | 680306 | 281.5 |
| ETF_NVDA_PLUS | in_sample | -0.8 | 398155 | 384835 | 351858 | 69668 | 819482 | -37585 | 677376 | 59674 | 680306 | 281.5 |
| ETF_NVDA_PLUS | held_out | +0.0 | 339716 | 329610 | 301752 | 52106 | 679493 | 32264 | 544452 | 138499 | 575281 | 241.4 |
| ETF_NVDA_PLUS | held_out | **-0.1** | 346237 | 333390 | 305771 | 59180 | 700933 | 26285 | 553877 | 138862 | 582573 | 244.6 |
| ETF_NVDA_PLUS | held_out | -0.2 | 346237 | 333390 | 305771 | 59180 | 700933 | 26285 | 553877 | 138862 | 582573 | 244.6 |
| ETF_NVDA_PLUS | held_out | -0.3 | 346206 | 333390 | 305771 | 59180 | 700933 | 26285 | 553877 | 138862 | 582573 | 244.6 |
| ETF_NVDA_PLUS | held_out | -0.4 | 346260 | 332401 | 303871 | 61590 | 703555 | 24259 | 551800 | 135505 | 580375 | 243.1 |
| ETF_NVDA_PLUS | held_out | -0.5 | 346205 | 332401 | 303871 | 61590 | 703555 | 24259 | 551800 | 135505 | 580375 | 243.1 |
| ETF_NVDA_PLUS | held_out | -0.6 | 346377 | 331497 | 303405 | 64872 | 710563 | 19389 | 556871 | 132706 | 580819 | 242.7 |
| ETF_NVDA_PLUS | held_out | -0.7 | 346331 | 331497 | 303405 | 64872 | 710563 | 19389 | 556871 | 132706 | 580819 | 242.7 |
| ETF_NVDA_PLUS | held_out | -0.8 | 346331 | 331497 | 303405 | 64872 | 710563 | 19389 | 556871 | 132706 | 580819 | 242.7 |

λ chosen on in-sample, against λ=0 per Half (chosen minus λ=0, ticks): take scored / keep 1 / keep 2 / keep 3 / keep 4 / net 1. Adoption rests on take scored (NAV) alone; the keep columns are the Markout view.

- ETF_AI_TRIO: λ=-0.3, held-out 483661 vs 470324 (+2.8%): **report λ=-0.3**. in_sample +6373 / +56388 / -30075 / +37064 / -6261 / +6248; held_out +13337 / +70997 / -39051 / +42623 / -15947 / +24122.
- ETF_NVDA_PLUS: λ=-0.1, held-out 305771 vs 301752 (+1.3%): **report λ=-0.1**. in_sample +9253 / +39908 / -20228 / +18594 / -15318 / +22334; held_out +4019 / +21440 / -5979 / +9425 / +363 / +7292.

Against ticket 08's overlay (Premium noise structure section: Fair = NAV + the AR(1) forecast, phi
fitted, gains marked at the next Mid, fails net of the exit spread): λ=-0.8 here is about that rule,
but a take rule with the limit and the Position carried, where 08 took within a tick from flat. λ=-0.8
minus λ=0, per Open tick, keep 1 / net 1 / take scored (NAV): ETF_AI_TRIO in_sample +62.0 / -1.6 / +1.9; ETF_AI_TRIO held_out +82.9 / +19.5 / +8.6; ETF_NVDA_PLUS in_sample +47.1 / +22.9 / +6.4; ETF_NVDA_PLUS held_out +24.9 / +4.4 / +1.3. net 1 positive in 3 of 4 cells: 08's fail does not carry over cell for cell; with the Position carried a Fill need not be crossed back at h=1, so net 1 is a harsher yardstick than the score's, and take scored (NAV) is the test. keep 2 falls at every λ < 0 in every cell (the Premium's two-tick echo): the λ gain is a one-tick effect.

### New maximum Feasible Ceiling (filtered-price ticket 07)

Ticket 06's waterfall (Feasible Ceiling section) rerun with ETF NAV on Closed ticks at the Filtered price
(in-sample fit, frozen, one causal run over both Halves; glossary: NAV is the Stocks at their Fair values),
so the ETFs' Closed ticks are no longer deducted. Limit 40, Takes and Quotes sharing one Position from
flat, Position carried. A Closed Stock has no volume, so the Stocks keep their old rows. Deductions as in
ticket 06 (beyond 3 levels: 0, left out); the old '- Closed' is replaced by '- estimator error':
- ceiling under the estimator = the DP choosing and scored on the Filtered price's NAV, every tick. Not
  measured Edge: on Closed ticks the filter is graded on itself. of which Closed = it minus the DP on Open
  ticks alone (= old Feasible).
- estimator error = (1 - DP retained) x of which Closed: what choosing on the filter instead of the true NAV
  costs, at ticket 03's pseudo-Closed DP retained (trades chosen on the filter, scored on the true NAV, over
  the DP on the true NAV). truth 5th / point / 95th = old Feasible + DP retained (5th / point / 95th) x of
  which Closed. The DP on the filter stands in for the DP on the true NAV, which Closed ticks don't show; on
  pseudo windows it is 0.95-0.99 of it, so the range leans low.
- greedy floor = greedy on Open ticks + greedy retained x (greedy on every tick - greedy on Open ticks).

| product | Half | raw | limit per tactic | shared limit (double counted room) | book priority | ceiling under the estimator | of which Closed | estimator error | truth 5th | truth point | truth 95th | greedy floor | old Feasible |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ANT | in_sample | 13849 | 1055 | 0 | 4300 | 8494 | 0 | 0 | 8494 | 8494 | 8494 | 8466 | 8494 |
| ETF_AI_TRIO | in_sample | 1393209 | 243669 | 108811 | 467 | 1040262 | 509119 | 1591 | 1036460 | 1038670 | 1040988 | 995538 | 531143 |
| ETF_NVDA_PLUS | in_sample | 989797 | 157170 | 100627 | 15534 | 716466 | 326631 | 9505 | 703523 | 706961 | 710181 | 677768 | 389835 |
| GOOG | in_sample | 8060 | 935 | 0 | 2778 | 4347 | 0 | 0 | 4347 | 4347 | 4347 | 4326 | 4347 |
| NVDA | in_sample | 14507 | 1626 | 0 | 4537 | 8344 | 0 | 0 | 8344 | 8344 | 8344 | 8306 | 8344 |
| ANT | held_out | 7704 | 667 | 0 | 2509 | 4528 | 0 | 0 | 4528 | 4528 | 4528 | 4518 | 4528 |
| ETF_AI_TRIO | held_out | 1426162 | 256904 | 109630 | 624 | 1059004 | 507759 | 438 | 1057326 | 1058566 | 1059795 | 1008323 | 551245 |
| ETF_NVDA_PLUS | held_out | 950579 | 147604 | 96557 | 15327 | 691091 | 351375 | 15782 | 669892 | 675309 | 680375 | 638826 | 339716 |
| GOOG | held_out | 15124 | 1396 | 0 | 4885 | 8843 | 0 | 0 | 8843 | 8843 | 8843 | 8808 | 8843 |
| NVDA | held_out | 15087 | 1327 | 0 | 4830 | 8930 | 0 | 0 | 8930 | 8930 | 8930 | 8898 | 8930 |
| **all five** | in_sample | **2419422** | **404455** | **209438** | **27616** | **1777912** | **835749** | **11096** | **1761168** | **1766816** | **1772354** | **1694403** | **942163** |
| **all five** | held_out | **2414655** | **407898** | **206187** | **28175** | **1772396** | **859134** | **16220** | **1749520** | **1756176** | **1762471** | **1669373** | **913262** |

Round total against the old Feasible Ceiling (Open ticks only for the ETFs): in_sample under the estimator 1,777,912 (x1.89), truth 1,761,168-1,772,354 (point 1,766,816), greedy floor 1,694,403, old 942,163; held_out under the estimator 1,772,396 (x1.94), truth 1,749,520-1,762,471 (point 1,756,176), greedy floor 1,669,373, old 913,262.

Tests run: 497, holding: 91

| test | in-sample effect | in-sample t | held-out effect | held-out t | verdict |
|---|---|---|---|---|---|
| ANT drift (mean Mid change per tick) | 0.08363 | 2.04 | 0.03363 | 0.59 | does not hold |
| ETF_AI_TRIO drift (mean Mid change per tick) | 0.1176 | 0.24 | 0.04442 | 0.09 | does not hold |
| ETF_NVDA_PLUS drift (mean Mid change per tick) | 0.09684 | 0.31 | 0.08603 | 0.27 | does not hold |
| GOOG drift (mean Mid change per tick) | 0.01202 | 0.21 | -0.04282 | -1.04 | does not hold |
| NVDA drift (mean Mid change per tick) | -0.0161 | -0.39 | 0.05762 | 1.39 | does not hold |
| ETF_AI_TRIO constant offset Mid - NAV (Open ticks) | -0.168 | -0.47 | 0.0848 | 0.23 | does not hold |
| ETF_NVDA_PLUS constant offset Mid - NAV (Open ticks) | 0.0136 | 0.06 | 0.1464 | 0.70 | does not hold |
| ANT Bot buy Edge vs Fair value at its own price (mean per order) | -0.9588 | -25.80 | -0.9888 | -18.83 | holds |
| ANT Bot sell Edge vs Fair value at its own price (mean per order) | -1.074 | -29.37 | -0.9692 | -18.27 | holds |
| ETF_AI_TRIO Bot buy Edge vs Fair value at its own price (mean per order) | -1.097 | -5.50 | -1.02 | -5.08 | holds |
| ETF_AI_TRIO Bot sell Edge vs Fair value at its own price (mean per order) | -1.021 | -5.15 | -0.9224 | -4.65 | holds |
| ETF_NVDA_PLUS Bot buy Edge vs Fair value at its own price (mean per order) | -0.9565 | -4.14 | -0.9626 | -4.23 | holds |
| ETF_NVDA_PLUS Bot sell Edge vs Fair value at its own price (mean per order) | -1.023 | -4.50 | -1.157 | -5.16 | holds |
| GOOG Bot buy Edge vs Fair value at its own price (mean per order) | -1.023 | -18.87 | -0.9962 | -26.43 | holds |
| GOOG Bot sell Edge vs Fair value at its own price (mean per order) | -0.9603 | -17.32 | -0.9893 | -26.14 | holds |
| NVDA Bot buy Edge vs Fair value at its own price (mean per order) | -1.051 | -27.74 | -0.9915 | -26.32 | holds |
| NVDA Bot sell Edge vs Fair value at its own price (mean per order) | -0.9457 | -25.27 | -1.016 | -26.41 | holds |
| ETF_AI_TRIO Bot buy price - Mid on NAV - Mid (OLS slope) | -0.005585 | -1.37 | 0.003082 | 0.73 | does not hold |
| ETF_AI_TRIO Bot sell price - Mid on NAV - Mid (OLS slope) | 0.00138 | 0.34 | 0.00222 | 0.53 | does not hold |
| ETF_NVDA_PLUS Bot buy price - Mid on NAV - Mid (OLS slope) | 0.0009872 | 0.15 | 0.0123 | 1.75 | does not hold |
| ETF_NVDA_PLUS Bot sell price - Mid on NAV - Mid (OLS slope) | -0.001834 | -0.27 | 0.009151 | 1.25 | does not hold |
| ANT buy Offset 1 Markout(1) vs Mid | -0.2027 | -1.82 | -0.09047 | -0.62 | does not hold |
| ANT buy Offset 1 Markout(5) vs Mid | -0.7446 | -1.33 | -0.1055 | -0.14 | does not hold |
| ANT buy Offset 1 Markout(10) vs Mid | -0.7147 | -0.64 | 0.1981 | 0.13 | does not hold |
| ANT buy Offset 1 Edge - Markout(10) | 1.715 | 1.54 | 0.8019 | 0.53 | does not hold |
| ANT buy Offset 2 Markout(1) vs Mid | -0.2973 | -0.87 | -0.5 | -0.54 | does not hold |
| ANT buy Offset 2 Markout(5) vs Mid | -2.351 | -1.07 | -0.08333 | -0.02 | does not hold |
| ANT buy Offset 2 Markout(10) vs Mid | -1.189 | -0.15 | 0.4167 | 0.06 | does not hold |
| ANT buy Offset 2 Edge - Markout(10) | 3.189 | 0.41 | 1.583 | 0.23 | does not hold |
| ANT sell Offset 1 Markout(1) vs Mid | -0.0453 | -0.43 | 0.07154 | 0.47 | does not hold |
| ANT sell Offset 1 Markout(5) vs Mid | 0.3189 | 0.58 | 0.5675 | 0.79 | does not hold |
| ANT sell Offset 1 Markout(10) vs Mid | 0.6914 | 0.64 | 1.068 | 0.74 | does not hold |
| ANT sell Offset 1 Edge - Markout(10) | 0.3086 | 0.29 | -0.06835 | -0.05 | does not hold |
| ANT sell Offset 2 Markout(1) vs Mid | -1.217 | -1.15 | 0.2941 | 0.36 | does not hold |
| ANT sell Offset 2 Markout(5) vs Mid | -2.348 | -0.47 | -0.9412 | -0.17 | does not hold |
| ANT sell Offset 2 Markout(10) vs Mid | -2.435 | -0.61 | -2.118 | -0.15 | does not hold |
| ANT sell Offset 2 Edge - Markout(10) | 4.435 | 1.11 | 4.118 | 0.30 | does not hold |
| ETF_AI_TRIO buy Offset 1 Edge vs Fair value | 1.14 | 2.37 | 0.9776 | 2.10 | holds |
| ETF_AI_TRIO buy Offset 1 Markout(1) vs Mid | -0.6563 | -0.56 | 1.112 | 0.89 | does not hold |
| ETF_AI_TRIO buy Offset 1 Markout(5) vs Mid | -1.018 | -0.41 | 1.798 | 0.70 | does not hold |
| ETF_AI_TRIO buy Offset 1 Markout(10) vs Mid | -0.0825 | -0.02 | 0.5589 | 0.15 | does not hold |
| ETF_AI_TRIO buy Offset 1 Edge - Markout(10) | 1.082 | 0.30 | 0.4411 | 0.12 | does not hold |
| ETF_AI_TRIO buy Offset 2 Edge vs Fair value | 2.899 | 3.21 | 1.8 | 2.70 | holds |
| ETF_AI_TRIO buy Offset 2 Markout(1) vs Mid | -2.019 | -0.93 | 0.3482 | 0.19 | does not hold |
| ETF_AI_TRIO buy Offset 2 Markout(5) vs Mid | -1.659 | -0.37 | 3.05 | 0.71 | does not hold |
| ETF_AI_TRIO buy Offset 2 Markout(10) vs Mid | -1.212 | -0.20 | 0.1826 | 0.03 | does not hold |
| ETF_AI_TRIO buy Offset 2 Edge - Markout(10) | 3.212 | 0.53 | 1.817 | 0.29 | does not hold |
| ETF_AI_TRIO buy Offset 3 Edge vs Fair value | 4.069 | 1.98 | 4.238 | 2.68 | does not hold |
| ETF_AI_TRIO buy Offset 3 Markout(1) vs Mid | -7.825 | -1.83 | -2.019 | -0.50 | does not hold |
| ETF_AI_TRIO buy Offset 3 Markout(5) vs Mid | -9.596 | -0.96 | 1.714 | 0.17 | does not hold |
| ETF_AI_TRIO buy Offset 3 Markout(10) vs Mid | -6.627 | -0.66 | -4.39 | -0.34 | does not hold |
| ETF_AI_TRIO buy Offset 3 Edge - Markout(10) | 9.627 | 0.96 | 7.39 | 0.57 | does not hold |
| ETF_AI_TRIO buy Offset 4 Edge vs Fair value | 1.892 | 1.33 | 4 | inf | does not hold |
| ETF_AI_TRIO buy Offset 4 Markout(1) vs Mid | -4.344 | -0.75 | -9.765 | -1.02 | does not hold |
| ETF_AI_TRIO buy Offset 4 Markout(5) vs Mid | -19.91 | -1.11 | -12.02 | -0.43 | does not hold |
| ETF_AI_TRIO buy Offset 4 Markout(10) vs Mid | -8.462 | -0.34 | -0.4118 | -0.01 | does not hold |
| ETF_AI_TRIO buy Offset 4 Edge - Markout(10) | 12.46 | 0.51 | 4.412 | 0.12 | does not hold |
| ETF_AI_TRIO sell Offset 1 Edge vs Fair value | 0.8656 | 1.76 | 1.264 | 2.48 | does not hold |
| ETF_AI_TRIO sell Offset 1 Markout(1) vs Mid | 1.18 | 0.94 | -0.2446 | -0.19 | does not hold |
| ETF_AI_TRIO sell Offset 1 Markout(5) vs Mid | 0.867 | 0.33 | -0.1869 | -0.07 | does not hold |
| ETF_AI_TRIO sell Offset 1 Markout(10) vs Mid | 2.39 | 0.65 | -0.8425 | -0.24 | does not hold |
| ETF_AI_TRIO sell Offset 1 Edge - Markout(10) | -1.39 | -0.38 | 1.843 | 0.53 | does not hold |
| ETF_AI_TRIO sell Offset 2 Edge vs Fair value | 2.033 | 3.22 | 2.529 | 3.63 | holds |
| ETF_AI_TRIO sell Offset 2 Markout(1) vs Mid | 2.141 | 1.11 | -0.8765 | -0.45 | does not hold |
| ETF_AI_TRIO sell Offset 2 Markout(5) vs Mid | 0.4945 | 0.12 | -1.392 | -0.31 | does not hold |
| ETF_AI_TRIO sell Offset 2 Markout(10) vs Mid | 4.013 | 0.65 | -3.332 | -0.59 | does not hold |
| ETF_AI_TRIO sell Offset 2 Edge - Markout(10) | -2.013 | -0.33 | 5.332 | 0.94 | does not hold |
| ETF_AI_TRIO sell Offset 3 Edge vs Fair value | 2.971 | 2.90 | 2.46 | 1.58 | does not hold |
| ETF_AI_TRIO sell Offset 3 Markout(1) vs Mid | -0.9519 | -0.26 | 1.764 | 0.43 | does not hold |
| ETF_AI_TRIO sell Offset 3 Markout(5) vs Mid | -1.921 | -0.27 | 2.204 | 0.26 | does not hold |
| ETF_AI_TRIO sell Offset 3 Markout(10) vs Mid | -0.6942 | -0.06 | -2.372 | -0.18 | does not hold |
| ETF_AI_TRIO sell Offset 3 Edge - Markout(10) | 3.694 | 0.33 | 5.372 | 0.40 | does not hold |
| ETF_AI_TRIO sell Offset 4 Edge vs Fair value | 2.228 | 0.77 | 4.792 | 2.51 | does not hold |
| ETF_AI_TRIO sell Offset 4 Markout(1) vs Mid | -4.149 | -0.56 | -6.554 | -1.28 | does not hold |
| ETF_AI_TRIO sell Offset 4 Markout(5) vs Mid | -9.614 | -0.49 | -8.584 | -0.76 | does not hold |
| ETF_AI_TRIO sell Offset 4 Markout(10) vs Mid | 0.7921 | 0.07 | -5.594 | -0.33 | does not hold |
| ETF_AI_TRIO sell Offset 4 Edge - Markout(10) | 3.208 | 0.28 | 9.594 | 0.57 | does not hold |
| ETF_NVDA_PLUS buy Offset 1 Edge vs Fair value | 1.052 | 1.93 | 0.1989 | 0.41 | does not hold |
| ETF_NVDA_PLUS buy Offset 1 Markout(1) vs Mid | -0.4641 | -0.59 | 0.7898 | 0.96 | does not hold |
| ETF_NVDA_PLUS buy Offset 1 Markout(5) vs Mid | -1.223 | -0.62 | -0.06128 | -0.03 | does not hold |
| ETF_NVDA_PLUS buy Offset 1 Markout(10) vs Mid | -0.9161 | -0.28 | -1.113 | -0.33 | does not hold |
| ETF_NVDA_PLUS buy Offset 1 Edge - Markout(10) | 1.916 | 0.59 | 2.113 | 0.64 | does not hold |
| ETF_NVDA_PLUS buy Offset 2 Edge vs Fair value | 1.319 | 0.63 | -0.1055 | -0.07 | does not hold |
| ETF_NVDA_PLUS buy Offset 2 Markout(1) vs Mid | 0.9362 | 0.38 | 1.165 | 0.40 | does not hold |
| ETF_NVDA_PLUS buy Offset 2 Markout(5) vs Mid | -0.6723 | -0.13 | -1.211 | -0.16 | does not hold |
| ETF_NVDA_PLUS buy Offset 2 Markout(10) vs Mid | -2.179 | -0.25 | -0.2248 | -0.02 | does not hold |
| ETF_NVDA_PLUS buy Offset 2 Edge - Markout(10) | 4.179 | 0.48 | 2.225 | 0.19 | does not hold |
| ETF_NVDA_PLUS sell Offset 1 Edge vs Fair value | 1.726 | 3.16 | 1.508 | 2.68 | holds |
| ETF_NVDA_PLUS sell Offset 1 Markout(1) vs Mid | -0.7444 | -0.94 | 1.096 | 1.38 | does not hold |
| ETF_NVDA_PLUS sell Offset 1 Markout(5) vs Mid | -0.6774 | -0.34 | 0.6568 | 0.30 | does not hold |
| ETF_NVDA_PLUS sell Offset 1 Markout(10) vs Mid | 0.9224 | 0.28 | 1.687 | 0.47 | does not hold |
| ETF_NVDA_PLUS sell Offset 1 Edge - Markout(10) | 0.07757 | 0.02 | -0.6868 | -0.19 | does not hold |
| ETF_NVDA_PLUS sell Offset 2 Edge vs Fair value | 0.2265 | 0.13 | 2.852 | 1.67 | does not hold |
| ETF_NVDA_PLUS sell Offset 2 Markout(1) vs Mid | -0.9444 | -0.48 | 1.03 | 0.43 | does not hold |
| ETF_NVDA_PLUS sell Offset 2 Markout(5) vs Mid | -0.7906 | -0.14 | -0.4431 | -0.06 | does not hold |
| ETF_NVDA_PLUS sell Offset 2 Markout(10) vs Mid | -4.197 | -0.44 | 0.1617 | 0.02 | does not hold |
| ETF_NVDA_PLUS sell Offset 2 Edge - Markout(10) | 6.197 | 0.65 | 1.838 | 0.19 | does not hold |
| GOOG buy Offset 1 Markout(1) vs Mid | -0.1406 | -0.97 | -0.08944 | -0.88 | does not hold |
| GOOG buy Offset 1 Markout(5) vs Mid | -0.3103 | -0.44 | 0.0692 | 0.13 | does not hold |
| GOOG buy Offset 1 Markout(10) vs Mid | -0.5777 | -0.38 | 0.275 | 0.26 | does not hold |
| GOOG buy Offset 1 Edge - Markout(10) | 1.578 | 1.04 | 0.725 | 0.69 | does not hold |
| GOOG buy Offset 2 Markout(1) vs Mid | -0.9286 | -1.23 | 0.02941 | 0.04 | does not hold |
| GOOG buy Offset 2 Markout(5) vs Mid | 1.214 | 0.18 | -1.206 | -0.44 | does not hold |
| GOOG buy Offset 2 Markout(10) vs Mid | 4 | 0.57 | 1.059 | 0.12 | does not hold |
| GOOG buy Offset 2 Edge - Markout(10) | -2 | -0.29 | 0.9412 | 0.11 | does not hold |
| GOOG sell Offset 1 Markout(1) vs Mid | -0.1581 | -1.10 | -0.003836 | -0.03 | does not hold |
| GOOG sell Offset 1 Markout(5) vs Mid | 0.1387 | 0.18 | -0.3109 | -0.58 | does not hold |
| GOOG sell Offset 1 Markout(10) vs Mid | 0.2927 | 0.18 | -0.3231 | -0.29 | does not hold |
| GOOG sell Offset 1 Edge - Markout(10) | 0.7073 | 0.43 | 1.323 | 1.20 | does not hold |
| GOOG sell Offset 2 Markout(1) vs Mid | -0.6842 | -1.37 | 0.3333 | 0.31 | does not hold |
| GOOG sell Offset 2 Markout(5) vs Mid | 1.263 | 0.49 | 1.037 | 0.24 | does not hold |
| GOOG sell Offset 2 Markout(10) vs Mid | 3.421 | 0.55 | 1.185 | 0.27 | does not hold |
| GOOG sell Offset 2 Edge - Markout(10) | -1.421 | -0.23 | 0.8148 | 0.19 | does not hold |
| NVDA buy Offset 1 Markout(1) vs Mid | 0.08033 | 0.75 | -0.2624 | -2.44 | does not hold |
| NVDA buy Offset 1 Markout(5) vs Mid | 0.2921 | 0.56 | -0.3341 | -0.65 | does not hold |
| NVDA buy Offset 1 Markout(10) vs Mid | 0.4218 | 0.42 | -0.5207 | -0.51 | does not hold |
| NVDA buy Offset 1 Edge - Markout(10) | 0.5782 | 0.58 | 1.521 | 1.48 | does not hold |
| NVDA buy Offset 2 Markout(1) vs Mid | -0.2143 | -0.32 | 0.6522 | 1.60 | does not hold |
| NVDA buy Offset 2 Markout(5) vs Mid | 0.03571 | 0.01 | -0.04348 | -0.01 | does not hold |
| NVDA buy Offset 2 Markout(10) vs Mid | -0.7857 | -0.11 | -3 | -0.60 | does not hold |
| NVDA buy Offset 2 Edge - Markout(10) | 2.786 | 0.40 | 5 | 1.00 | does not hold |
| NVDA sell Offset 1 Markout(1) vs Mid | -0.07602 | -0.76 | 0.1241 | 1.24 | does not hold |
| NVDA sell Offset 1 Markout(5) vs Mid | 0.01422 | 0.03 | 0.2883 | 0.52 | does not hold |
| NVDA sell Offset 1 Markout(10) vs Mid | -0.201 | -0.19 | 0.5804 | 0.51 | does not hold |
| NVDA sell Offset 1 Edge - Markout(10) | 1.201 | 1.16 | 0.4196 | 0.37 | does not hold |
| NVDA sell Offset 2 Markout(1) vs Mid | -0.7391 | -1.40 | 0.5 | 0.53 | does not hold |
| NVDA sell Offset 2 Markout(5) vs Mid | -1.152 | -0.49 | 3.667 | 0.89 | does not hold |
| NVDA sell Offset 2 Markout(10) vs Mid | -3.239 | -0.70 | 1.944 | 0.31 | does not hold |
| NVDA sell Offset 2 Edge - Markout(10) | 5.239 | 1.13 | 0.05556 | 0.01 | does not hold |
| ETF_AI_TRIO Premium autocorrelation lag 1 | -0.7965 | -28.14 | -0.7945 | -28.08 | holds |
| ETF_AI_TRIO Premium autocorrelation lag 2 | 0.6415 | 22.64 | 0.6484 | 22.91 | holds |
| ETF_AI_TRIO Premium autocorrelation lag 3 | -0.5151 | -18.17 | -0.5421 | -19.14 | holds |
| ETF_AI_TRIO Premium autocorrelation lag 4 | 0.4036 | 14.22 | 0.4556 | 16.08 | holds |
| ETF_AI_TRIO Premium autocorrelation lag 5 | -0.3138 | -11.05 | -0.3869 | -13.65 | holds |
| ETF_AI_TRIO Premium autocorrelation lag 6 | 0.2368 | 8.33 | 0.3252 | 11.47 | holds |
| ETF_AI_TRIO Premium autocorrelation lag 7 | -0.1761 | -6.19 | -0.2722 | -9.60 | holds |
| ETF_AI_TRIO Premium autocorrelation lag 8 | 0.1332 | 4.68 | 0.228 | 8.03 | holds |
| ETF_AI_TRIO Premium autocorrelation lag 9 | -0.09456 | -3.32 | -0.1812 | -6.38 | holds |
| ETF_AI_TRIO Premium autocorrelation lag 10 | 0.07766 | 2.72 | 0.1326 | 4.67 | holds |
| ETF_NVDA_PLUS Premium autocorrelation lag 1 | -0.8276 | -29.24 | -0.7935 | -28.04 | holds |
| ETF_NVDA_PLUS Premium autocorrelation lag 2 | 0.6905 | 24.37 | 0.6182 | 21.84 | holds |
| ETF_NVDA_PLUS Premium autocorrelation lag 3 | -0.5858 | -20.66 | -0.482 | -17.02 | holds |
| ETF_NVDA_PLUS Premium autocorrelation lag 4 | 0.4941 | 17.41 | 0.3761 | 13.28 | holds |
| ETF_NVDA_PLUS Premium autocorrelation lag 5 | -0.4092 | -14.41 | -0.2972 | -10.49 | holds |
| ETF_NVDA_PLUS Premium autocorrelation lag 6 | 0.3298 | 11.60 | 0.2308 | 8.14 | holds |
| ETF_NVDA_PLUS Premium autocorrelation lag 7 | -0.2586 | -9.09 | -0.1823 | -6.43 | holds |
| ETF_NVDA_PLUS Premium autocorrelation lag 8 | 0.2004 | 7.04 | 0.1381 | 4.87 | holds |
| ETF_NVDA_PLUS Premium autocorrelation lag 9 | -0.1573 | -5.52 | -0.09071 | -3.20 | holds |
| ETF_NVDA_PLUS Premium autocorrelation lag 10 | 0.1103 | 3.87 | 0.05488 | 1.93 | does not hold |
| TRIO/PLUS Premium correlation in levels | 0.264 | 9.67 | 0.214 | 7.74 | holds |
| TRIO/PLUS Premium correlation in changes | 0.2702 | 9.91 | 0.2126 | 7.68 | holds |
| ETF_AI_TRIO Premium AR(1) phi (each Half fitted alone) | -0.7981 | -46.50 | -0.7945 | -46.21 | holds |
| ETF_NVDA_PLUS Premium AR(1) phi (each Half fitted alone) | -0.8283 | -52.04 | -0.7935 | -46.04 | holds |
| ETF_AI_TRIO Take at touch beyond NAV keep(1) | 19.48 | 35.67 | 20.23 | 37.82 | holds |
| ETF_AI_TRIO Take at touch beyond NAV keep(2) | 0.2591 | 0.45 | -0.09978 | -0.17 | does not hold |
| ETF_AI_TRIO Take at touch beyond NAV keep(5) | 12.9 | 8.88 | 14.41 | 10.05 | holds |
| ETF_AI_TRIO Take at touch beyond NAV keep(10) | 7.7 | 3.61 | 7.822 | 3.60 | holds |
| ETF_AI_TRIO Take at touch beyond NAV keep(20) | 8.268 | 2.17 | 11.11 | 2.80 | holds |
| ETF_NVDA_PLUS Take at touch beyond NAV keep(1) | 12.57 | 34.04 | 12.06 | 33.68 | holds |
| ETF_NVDA_PLUS Take at touch beyond NAV keep(2) | 0.1781 | 0.37 | 1.417 | 2.92 | does not hold |
| ETF_NVDA_PLUS Take at touch beyond NAV keep(5) | 9.045 | 7.55 | 8.101 | 6.83 | holds |
| ETF_NVDA_PLUS Take at touch beyond NAV keep(10) | 4.618 | 2.25 | 5.698 | 2.52 | holds |
| ETF_NVDA_PLUS Take at touch beyond NAV keep(20) | 5.242 | 1.37 | 6.4 | 1.40 | does not hold |
| ETF_AI_TRIO overlay - current taking, marked at next Mid (per tick) | 15.41 | 3.67 | 13.33 | 3.57 | holds |
| ETF_AI_TRIO overlay - current taking, net at next Mid (per tick) | -20.85 | -4.87 | -18.53 | -4.84 | holds |
| ETF_NVDA_PLUS overlay - current taking, marked at next Mid (per tick) | 13.08 | 4.58 | 8.722 | 2.73 | holds |
| ETF_NVDA_PLUS overlay - current taking, net at next Mid (per tick) | 0.4287 | 0.16 | -2.919 | -0.92 | does not hold |
| ANT closure signal: taking vs implied, marked at next Mid (per tick) | -80.14 | -33.68 | -78.6 | -33.98 | holds |
| GOOG closure signal: taking vs implied, marked at next Mid (per tick) | -78.71 | -34.45 | -79.72 | -34.16 | holds |
| NVDA closure signal: taking vs implied, marked at next Mid (per tick) | -80.65 | -48.61 | -83.2 | -49.78 | holds |
| ANT autocorrelation lag 1 | 0.01713 | 0.86 | -0.005379 | -0.19 | does not hold |
| ANT autocorrelation lag 2 | 0.04452 | 2.23 | 0.0007086 | 0.03 | does not hold |
| ANT autocorrelation lag 3 | -0.01926 | -0.96 | 0.02618 | 0.93 | does not hold |
| ANT autocorrelation lag 4 | 0.009136 | 0.46 | -0.009085 | -0.32 | does not hold |
| ANT autocorrelation lag 5 | -0.003186 | -0.16 | 0.04663 | 1.65 | does not hold |
| ANT autocorrelation lag 6 | 0.01391 | 0.70 | -0.02088 | -0.74 | does not hold |
| ANT autocorrelation lag 7 | -0.0169 | -0.84 | -0.01183 | -0.42 | does not hold |
| ANT autocorrelation lag 8 | -0.02862 | -1.43 | 0.02458 | 0.87 | does not hold |
| ANT autocorrelation lag 9 | -0.003321 | -0.17 | 0.01773 | 0.63 | does not hold |
| ANT autocorrelation lag 10 | -0.03353 | -1.68 | -0.008062 | -0.28 | does not hold |
| ANT autocorrelation lag 11 | 0.004329 | 0.22 | 0.03931 | 1.39 | does not hold |
| ANT autocorrelation lag 12 | 0.02957 | 1.48 | -0.007131 | -0.25 | does not hold |
| ANT autocorrelation lag 13 | -0.0129 | -0.64 | -0.01505 | -0.53 | does not hold |
| ANT autocorrelation lag 14 | -0.007478 | -0.37 | -0.00733 | -0.26 | does not hold |
| ANT autocorrelation lag 15 | -0.03994 | -2.00 | -0.02022 | -0.71 | does not hold |
| ANT autocorrelation lag 16 | -0.01231 | -0.62 | -0.01883 | -0.67 | does not hold |
| ANT autocorrelation lag 17 | 0.001146 | 0.06 | -0.02815 | -0.99 | does not hold |
| ANT autocorrelation lag 18 | -0.003777 | -0.19 | -0.04722 | -1.67 | does not hold |
| ANT autocorrelation lag 19 | -0.03041 | -1.52 | -0.01551 | -0.55 | does not hold |
| ANT autocorrelation lag 20 | -0.004341 | -0.22 | -0.007363 | -0.26 | does not hold |
| ANT VR(2) - 1 | 0.01727 | 0.85 | -0.003991 | -0.14 | does not hold |
| ANT VR(5) - 1 | 0.06786 | 1.53 | 0.01464 | 0.24 | does not hold |
| ANT VR(10) - 1 | 0.07398 | 1.08 | 0.06197 | 0.65 | does not hold |
| ANT VR(20) - 1 | 0.005714 | 0.06 | 0.08045 | 0.58 | does not hold |
| ANT ADF level coefficient (t = normal quantile of ADF p) | 0.0005052 | 0.00 | -0.008294 | -0.94 | does not hold |
| ANT all steps up/down symmetry | 0.04063 | 1.83 | 0.01086 | 0.35 | does not hold |
| ANT step 1 up/down symmetry | -0.002336 | -0.07 | -0.01609 | -0.34 | does not hold |
| ANT step 2 up/down symmetry | 0.08081 | 1.97 | 0.03289 | 0.57 | does not hold |
| ANT step 3 up/down symmetry | 0.05 | 0.95 | 0.02762 | 0.37 | does not hold |
| ANT step 4 up/down symmetry | 0.1429 | 1.73 | 0.01538 | 0.12 | does not hold |
| ANT step 5 up/down symmetry | 0.02041 | 0.14 | 0.1818 | 0.85 | does not hold |
| ANT step 6 up/down symmetry | -0.2 | -0.63 | -1 | -2.00 | does not hold |
| ANT step 7 up/down symmetry | -1 | -1.00 | 1 | 1.41 | does not hold |
| ANT step 9 up/down symmetry | -1 | -1.00 | nan | nan | does not hold |
| ETF_AI_TRIO autocorrelation lag 1 | -0.8656 | -43.27 | -0.8696 | -43.47 | holds |
| ETF_AI_TRIO autocorrelation lag 2 | 0.6818 | 34.08 | 0.6929 | 34.64 | holds |
| ETF_AI_TRIO autocorrelation lag 3 | -0.5342 | -26.71 | -0.5545 | -27.72 | holds |
| ETF_AI_TRIO autocorrelation lag 4 | 0.4161 | 20.80 | 0.4462 | 22.31 | holds |
| ETF_AI_TRIO autocorrelation lag 5 | -0.3268 | -16.34 | -0.3636 | -18.18 | holds |
| ETF_AI_TRIO autocorrelation lag 6 | 0.2596 | 12.98 | 0.2977 | 14.88 | holds |
| ETF_AI_TRIO autocorrelation lag 7 | -0.2099 | -10.49 | -0.2413 | -12.07 | holds |
| ETF_AI_TRIO autocorrelation lag 8 | 0.1706 | 8.53 | 0.1914 | 9.57 | holds |
| ETF_AI_TRIO autocorrelation lag 9 | -0.1408 | -7.04 | -0.1434 | -7.17 | holds |
| ETF_AI_TRIO autocorrelation lag 10 | 0.1197 | 5.98 | 0.0966 | 4.83 | holds |
| ETF_AI_TRIO autocorrelation lag 11 | -0.1102 | -5.51 | -0.05532 | -2.77 | holds |
| ETF_AI_TRIO autocorrelation lag 12 | 0.1009 | 5.04 | 0.02712 | 1.36 | does not hold |
| ETF_AI_TRIO autocorrelation lag 13 | -0.08643 | -4.32 | -0.005361 | -0.27 | does not hold |
| ETF_AI_TRIO autocorrelation lag 14 | 0.07316 | 3.66 | -0.01691 | -0.85 | does not hold |
| ETF_AI_TRIO autocorrelation lag 15 | -0.06329 | -3.16 | 0.038 | 1.90 | does not hold |
| ETF_AI_TRIO autocorrelation lag 16 | 0.05662 | 2.83 | -0.0491 | -2.45 | does not hold |
| ETF_AI_TRIO autocorrelation lag 17 | -0.04696 | -2.35 | 0.0513 | 2.56 | does not hold |
| ETF_AI_TRIO autocorrelation lag 18 | 0.03346 | 1.67 | -0.05068 | -2.53 | does not hold |
| ETF_AI_TRIO autocorrelation lag 19 | -0.03092 | -1.55 | 0.0499 | 2.49 | does not hold |
| ETF_AI_TRIO autocorrelation lag 20 | 0.03248 | 1.62 | -0.05487 | -2.74 | does not hold |
| ETF_AI_TRIO VR(2) - 1 | -0.8655 | -25.39 | -0.8697 | -28.74 | holds |
| ETF_AI_TRIO VR(5) - 1 | -0.828 | -11.76 | -0.825 | -13.31 | holds |
| ETF_AI_TRIO VR(10) - 1 | -0.9206 | -9.20 | -0.9197 | -10.50 | holds |
| ETF_AI_TRIO VR(20) - 1 | -0.9442 | -7.13 | -0.9395 | -8.02 | holds |
| ETF_AI_TRIO ADF level coefficient (t = normal quantile of ADF p) | 0.0007807 | 0.00 | -0.01328 | -1.18 | does not hold |
| ETF_AI_TRIO all steps up/down symmetry | 0.01871 | 0.93 | 0.01627 | 0.81 | does not hold |
| ETF_AI_TRIO step 1 up/down symmetry | 0.1134 | 1.12 | 0.2289 | 2.09 | does not hold |
| ETF_AI_TRIO step 2 up/down symmetry | -0.04348 | -0.42 | -0.03797 | -0.34 | does not hold |
| ETF_AI_TRIO step 3 up/down symmetry | -0.04 | -0.35 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 4 up/down symmetry | 0.1566 | 1.43 | 0.1852 | 1.67 | does not hold |
| ETF_AI_TRIO step 5 up/down symmetry | -0.08434 | -0.77 | 0.1183 | 1.14 | does not hold |
| ETF_AI_TRIO step 6 up/down symmetry | -0.08235 | -0.76 | -0.02703 | -0.23 | does not hold |
| ETF_AI_TRIO step 7 up/down symmetry | 0.03448 | 0.32 | 0.1948 | 1.71 | does not hold |
| ETF_AI_TRIO step 8 up/down symmetry | -0.08108 | -0.70 | 0.06494 | 0.57 | does not hold |
| ETF_AI_TRIO step 9 up/down symmetry | 0.2099 | 1.89 | -0.1268 | -1.07 | does not hold |
| ETF_AI_TRIO step 10 up/down symmetry | 0.09091 | 0.80 | 0.09091 | 0.67 | does not hold |
| ETF_AI_TRIO step 11 up/down symmetry | -0.03896 | -0.34 | 0.01333 | 0.12 | does not hold |
| ETF_AI_TRIO step 12 up/down symmetry | 0.1429 | 1.13 | -0.1707 | -1.55 | does not hold |
| ETF_AI_TRIO step 13 up/down symmetry | 0 | 0.00 | -0.1343 | -1.10 | does not hold |
| ETF_AI_TRIO step 14 up/down symmetry | 0 | 0.00 | 0.1268 | 1.07 | does not hold |
| ETF_AI_TRIO step 15 up/down symmetry | 0.01493 | 0.12 | 0.07937 | 0.63 | does not hold |
| ETF_AI_TRIO step 16 up/down symmetry | 0.07143 | 0.65 | 0.01639 | 0.13 | does not hold |
| ETF_AI_TRIO step 17 up/down symmetry | 0.06849 | 0.59 | -0.06667 | -0.52 | does not hold |
| ETF_AI_TRIO step 18 up/down symmetry | 0 | 0.00 | 0.03448 | 0.32 | does not hold |
| ETF_AI_TRIO step 19 up/down symmetry | 0.04918 | 0.38 | -0.1538 | -1.11 | does not hold |
| ETF_AI_TRIO step 20 up/down symmetry | 0.3115 | 2.43 | 0.05882 | 0.42 | does not hold |
| ETF_AI_TRIO step 21 up/down symmetry | -0.1628 | -1.07 | -0.1429 | -1.00 | does not hold |
| ETF_AI_TRIO step 22 up/down symmetry | 0.1525 | 1.17 | 0.03846 | 0.28 | does not hold |
| ETF_AI_TRIO step 23 up/down symmetry | -0.04545 | -0.30 | -0.08197 | -0.64 | does not hold |
| ETF_AI_TRIO step 24 up/down symmetry | -0.03846 | -0.28 | -0.05085 | -0.39 | does not hold |
| ETF_AI_TRIO step 25 up/down symmetry | 0.2157 | 1.54 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 26 up/down symmetry | 0.08696 | 0.59 | 0.2857 | 2.14 | does not hold |
| ETF_AI_TRIO step 27 up/down symmetry | -0.1489 | -1.02 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 28 up/down symmetry | 0.02703 | 0.16 | -0.09677 | -0.54 | does not hold |
| ETF_AI_TRIO step 29 up/down symmetry | -0.09677 | -0.54 | -0.2258 | -1.26 | does not hold |
| ETF_AI_TRIO step 30 up/down symmetry | 0.03226 | 0.18 | -0.09524 | -0.62 | does not hold |
| ETF_AI_TRIO step 31 up/down symmetry | -0.2667 | -1.46 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 32 up/down symmetry | -0.2 | -1.18 | 0.06667 | 0.37 | does not hold |
| ETF_AI_TRIO step 33 up/down symmetry | 0 | 0.00 | 0.08108 | 0.49 | does not hold |
| ETF_AI_TRIO step 34 up/down symmetry | -0.2143 | -1.13 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 35 up/down symmetry | -0.12 | -0.60 | 0.1724 | 0.93 | does not hold |
| ETF_AI_TRIO step 36 up/down symmetry | -0.09091 | -0.43 | -0.3846 | -1.96 | does not hold |
| ETF_AI_TRIO step 37 up/down symmetry | 0.1 | 0.45 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 38 up/down symmetry | -0.1 | -0.45 | -0.2143 | -1.13 | does not hold |
| ETF_AI_TRIO step 39 up/down symmetry | 0.3333 | 1.41 | 0.2174 | 1.04 | does not hold |
| ETF_AI_TRIO step 40 up/down symmetry | -0.2941 | -1.21 | -0.04 | -0.20 | does not hold |
| ETF_AI_TRIO step 41 up/down symmetry | 0.2 | 0.89 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 42 up/down symmetry | -0.2941 | -1.21 | -0.2222 | -0.94 | does not hold |
| ETF_AI_TRIO step 43 up/down symmetry | -0.6667 | -1.63 | 0.3333 | 1.63 | does not hold |
| ETF_AI_TRIO step 44 up/down symmetry | 0.4118 | 1.70 | 0.2727 | 1.28 | does not hold |
| ETF_AI_TRIO step 45 up/down symmetry | 0 | 0.00 | 0.05882 | 0.24 | does not hold |
| ETF_AI_TRIO step 46 up/down symmetry | -0.4545 | -1.51 | 0.2727 | 0.90 | does not hold |
| ETF_AI_TRIO step 47 up/down symmetry | -0.09091 | -0.30 | -0.2 | -0.89 | does not hold |
| ETF_AI_TRIO step 48 up/down symmetry | 0.3333 | 0.82 | -0.2308 | -0.83 | does not hold |
| ETF_AI_TRIO step 49 up/down symmetry | -0.2727 | -0.90 | 0.5 | 1.00 | does not hold |
| ETF_AI_TRIO step 50 up/down symmetry | 0 | 0.00 | -0.1429 | -0.38 | does not hold |
| ETF_AI_TRIO step 51 up/down symmetry | 0.5556 | 1.67 | -0.2 | -0.63 | does not hold |
| ETF_AI_TRIO step 52 up/down symmetry | -0.09091 | -0.30 | 0.1429 | 0.38 | does not hold |
| ETF_AI_TRIO step 53 up/down symmetry | -0.4286 | -1.13 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 54 up/down symmetry | 0.1429 | 0.38 | -0.3333 | -0.82 | does not hold |
| ETF_AI_TRIO step 55 up/down symmetry | -0.1111 | -0.33 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 56 up/down symmetry | 0.3333 | 0.58 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 57 up/down symmetry | 0.3333 | 0.82 | 0.5556 | 1.67 | does not hold |
| ETF_AI_TRIO step 58 up/down symmetry | 0.6 | 1.34 | 1 | 1.73 | does not hold |
| ETF_AI_TRIO step 59 up/down symmetry | -0.2 | -0.45 | -1 | -1.00 | does not hold |
| ETF_AI_TRIO step 60 up/down symmetry | -0.3333 | -0.82 | 0.5 | 1.00 | does not hold |
| ETF_AI_TRIO step 61 up/down symmetry | 0 | 0.00 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 62 up/down symmetry | 0.7143 | 1.89 | -1 | -1.00 | does not hold |
| ETF_AI_TRIO step 63 up/down symmetry | 0 | 0.00 | 0.3333 | 0.58 | does not hold |
| ETF_AI_TRIO step 64 up/down symmetry | -1 | -1.41 | nan | nan | does not hold |
| ETF_AI_TRIO step 65 up/down symmetry | 0.3333 | 0.58 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 66 up/down symmetry | 0.2 | 0.45 | 0 | 0.00 | does not hold |
| ETF_AI_TRIO step 67 up/down symmetry | 1 | 1.00 | -1 | -1.73 | does not hold |
| ETF_AI_TRIO step 68 up/down symmetry | -1 | -1.73 | 1 | 1.41 | does not hold |
| ETF_AI_TRIO step 69 up/down symmetry | -1 | -1.41 | -0.3333 | -0.58 | does not hold |
| ETF_AI_TRIO step 71 up/down symmetry | 0 | 0.00 | nan | nan | does not hold |
| ETF_AI_TRIO step 72 up/down symmetry | 1 | 1.00 | 1 | 1.00 | does not hold |
| ETF_AI_TRIO step 73 up/down symmetry | 0 | 0.00 | -1 | -1.41 | does not hold |
| ETF_AI_TRIO step 74 up/down symmetry | nan | nan | -1 | -1.00 | does not hold |
| ETF_AI_TRIO step 75 up/down symmetry | 1 | 1.00 | nan | nan | does not hold |
| ETF_AI_TRIO step 77 up/down symmetry | 1 | 1.41 | nan | nan | does not hold |
| ETF_AI_TRIO step 78 up/down symmetry | -1 | -1.00 | nan | nan | does not hold |
| ETF_AI_TRIO step 82 up/down symmetry | 1 | 1.00 | nan | nan | does not hold |
| ETF_AI_TRIO step 84 up/down symmetry | -1 | -1.00 | nan | nan | does not hold |
| ETF_AI_TRIO step 88 up/down symmetry | -1 | -1.00 | nan | nan | does not hold |
| ETF_AI_TRIO step 91 up/down symmetry | 1 | 1.00 | nan | nan | does not hold |
| ETF_AI_TRIO step 108 up/down symmetry | -1 | -1.00 | nan | nan | does not hold |
| ETF_NVDA_PLUS autocorrelation lag 1 | -0.7833 | -39.16 | -0.7749 | -38.74 | holds |
| ETF_NVDA_PLUS autocorrelation lag 2 | 0.6406 | 32.03 | 0.6266 | 31.32 | holds |
| ETF_NVDA_PLUS autocorrelation lag 3 | -0.523 | -26.15 | -0.5091 | -25.45 | holds |
| ETF_NVDA_PLUS autocorrelation lag 4 | 0.4306 | 21.52 | 0.4155 | 20.77 | holds |
| ETF_NVDA_PLUS autocorrelation lag 5 | -0.3586 | -17.93 | -0.3401 | -17.00 | holds |
| ETF_NVDA_PLUS autocorrelation lag 6 | 0.2872 | 14.36 | 0.2793 | 13.96 | holds |
| ETF_NVDA_PLUS autocorrelation lag 7 | -0.2274 | -11.37 | -0.2248 | -11.24 | holds |
| ETF_NVDA_PLUS autocorrelation lag 8 | 0.1725 | 8.62 | 0.1907 | 9.53 | holds |
| ETF_NVDA_PLUS autocorrelation lag 9 | -0.1397 | -6.98 | -0.1666 | -8.33 | holds |
| ETF_NVDA_PLUS autocorrelation lag 10 | 0.09764 | 4.88 | 0.1379 | 6.89 | holds |
| ETF_NVDA_PLUS autocorrelation lag 11 | -0.07234 | -3.62 | -0.1086 | -5.43 | holds |
| ETF_NVDA_PLUS autocorrelation lag 12 | 0.06168 | 3.08 | 0.09781 | 4.89 | holds |
| ETF_NVDA_PLUS autocorrelation lag 13 | -0.03867 | -1.93 | -0.08826 | -4.41 | does not hold |
| ETF_NVDA_PLUS autocorrelation lag 14 | 0.01804 | 0.90 | 0.07843 | 3.92 | does not hold |
| ETF_NVDA_PLUS autocorrelation lag 15 | -0.004693 | -0.23 | -0.06387 | -3.19 | does not hold |
| ETF_NVDA_PLUS autocorrelation lag 16 | -0.001822 | -0.09 | 0.05973 | 2.99 | does not hold |
| ETF_NVDA_PLUS autocorrelation lag 17 | -0.003858 | -0.19 | -0.05011 | -2.51 | does not hold |
| ETF_NVDA_PLUS autocorrelation lag 18 | 0.01167 | 0.58 | 0.04043 | 2.02 | does not hold |
| ETF_NVDA_PLUS autocorrelation lag 19 | -0.009923 | -0.50 | -0.03453 | -1.73 | does not hold |
| ETF_NVDA_PLUS autocorrelation lag 20 | 0.002878 | 0.14 | 0.02297 | 1.15 | does not hold |
| ETF_NVDA_PLUS VR(2) - 1 | -0.7831 | -26.08 | -0.7747 | -26.59 | holds |
| ETF_NVDA_PLUS VR(5) - 1 | -0.7309 | -11.85 | -0.7283 | -12.09 | holds |
| ETF_NVDA_PLUS VR(10) - 1 | -0.8245 | -9.39 | -0.814 | -9.48 | holds |
| ETF_NVDA_PLUS VR(20) - 1 | -0.8505 | -7.15 | -0.8246 | -7.12 | holds |
| ETF_NVDA_PLUS ADF level coefficient (t = normal quantile of ADF p) | -0.0005652 | 0.00 | -0.003134 | 0.00 | does not hold |
| ETF_NVDA_PLUS all steps up/down symmetry | 0.01854 | 0.91 | -0.0004087 | -0.02 | does not hold |
| ETF_NVDA_PLUS step 1 up/down symmetry | 0.1057 | 1.17 | 0.09375 | 1.06 | does not hold |
| ETF_NVDA_PLUS step 2 up/down symmetry | -0.008403 | -0.09 | -0.05785 | -0.64 | does not hold |
| ETF_NVDA_PLUS step 3 up/down symmetry | -0.08527 | -0.97 | -0.0303 | -0.35 | does not hold |
| ETF_NVDA_PLUS step 4 up/down symmetry | 0.03226 | 0.36 | -0.072 | -0.80 | does not hold |
| ETF_NVDA_PLUS step 5 up/down symmetry | 0.03333 | 0.37 | 0.07692 | 0.88 | does not hold |
| ETF_NVDA_PLUS step 6 up/down symmetry | 0.04274 | 0.46 | 0.02041 | 0.20 | does not hold |
| ETF_NVDA_PLUS step 7 up/down symmetry | 0.06154 | 0.70 | -0.09836 | -1.09 | does not hold |
| ETF_NVDA_PLUS step 8 up/down symmetry | -0.08929 | -0.94 | -0.1429 | -1.51 | does not hold |
| ETF_NVDA_PLUS step 9 up/down symmetry | 0.05263 | 0.51 | 0 | 0.00 | does not hold |
| ETF_NVDA_PLUS step 10 up/down symmetry | 0.102 | 1.01 | 0 | 0.00 | does not hold |
| ETF_NVDA_PLUS step 11 up/down symmetry | 0.03448 | 0.37 | 0.09091 | 0.85 | does not hold |
| ETF_NVDA_PLUS step 12 up/down symmetry | 0.09756 | 0.88 | 0.1132 | 1.17 | does not hold |
| ETF_NVDA_PLUS step 13 up/down symmetry | 0.05 | 0.45 | -0.08434 | -0.77 | does not hold |
| ETF_NVDA_PLUS step 14 up/down symmetry | 0.05882 | 0.54 | 0.2 | 1.90 | does not hold |
| ETF_NVDA_PLUS step 15 up/down symmetry | 0.02632 | 0.23 | -0.2143 | -1.96 | does not hold |
| ETF_NVDA_PLUS step 16 up/down symmetry | 0.03529 | 0.33 | -0.04082 | -0.40 | does not hold |
| ETF_NVDA_PLUS step 17 up/down symmetry | -0.1111 | -0.94 | -0.225 | -2.01 | does not hold |
| ETF_NVDA_PLUS step 18 up/down symmetry | 0.1724 | 1.31 | 0.3333 | 2.71 | does not hold |
| ETF_NVDA_PLUS step 19 up/down symmetry | 0.01695 | 0.13 | -0.01449 | -0.12 | does not hold |
| ETF_NVDA_PLUS step 20 up/down symmetry | 0.07692 | 0.55 | 0.2593 | 1.91 | does not hold |
| ETF_NVDA_PLUS step 21 up/down symmetry | 0.0625 | 0.50 | -0.1765 | -1.03 | does not hold |
| ETF_NVDA_PLUS step 22 up/down symmetry | -0.1818 | -1.21 | 0.02222 | 0.15 | does not hold |
| ETF_NVDA_PLUS step 23 up/down symmetry | -0.07692 | -0.48 | 0 | 0.00 | does not hold |
| ETF_NVDA_PLUS step 24 up/down symmetry | -0.2105 | -1.30 | 0.09091 | 0.60 | does not hold |
| ETF_NVDA_PLUS step 25 up/down symmetry | 0.1111 | 0.67 | 0.04762 | 0.31 | does not hold |
| ETF_NVDA_PLUS step 26 up/down symmetry | 0.2941 | 1.71 | -0.09091 | -0.52 | does not hold |
| ETF_NVDA_PLUS step 27 up/down symmetry | -0.3529 | -2.06 | 0.1304 | 0.63 | does not hold |
| ETF_NVDA_PLUS step 28 up/down symmetry | 0.1 | 0.45 | -0.2941 | -1.21 | does not hold |
| ETF_NVDA_PLUS step 29 up/down symmetry | 0.1111 | 0.47 | 0.1667 | 0.82 | does not hold |
| ETF_NVDA_PLUS step 30 up/down symmetry | 0.2 | 1.00 | 0.125 | 0.50 | does not hold |
| ETF_NVDA_PLUS step 31 up/down symmetry | 0 | 0.00 | -0.3 | -1.34 | does not hold |
| ETF_NVDA_PLUS step 32 up/down symmetry | -0.3333 | -1.29 | -0.09091 | -0.43 | does not hold |
| ETF_NVDA_PLUS step 33 up/down symmetry | -0.4444 | -1.89 | -0.5 | -1.73 | does not hold |
| ETF_NVDA_PLUS step 34 up/down symmetry | 0.1667 | 0.58 | -0.07692 | -0.28 | does not hold |
| ETF_NVDA_PLUS step 35 up/down symmetry | -0.09091 | -0.30 | 0.2727 | 0.90 | does not hold |
| ETF_NVDA_PLUS step 36 up/down symmetry | 0 | 0.00 | 0.1667 | 0.58 | does not hold |
| ETF_NVDA_PLUS step 37 up/down symmetry | 0 | 0.00 | -0.3333 | -1.00 | does not hold |
| ETF_NVDA_PLUS step 38 up/down symmetry | 0.5 | 1.00 | -0.6 | -1.34 | does not hold |
| ETF_NVDA_PLUS step 39 up/down symmetry | 0.3333 | 0.82 | 0.2 | 0.45 | does not hold |
| ETF_NVDA_PLUS step 40 up/down symmetry | -0.3333 | -0.82 | 0.4545 | 1.51 | does not hold |
| ETF_NVDA_PLUS step 41 up/down symmetry | -1 | -1.41 | 0.5 | 1.00 | does not hold |
| ETF_NVDA_PLUS step 42 up/down symmetry | -1 | -1.41 | 1 | 1.73 | does not hold |
| ETF_NVDA_PLUS step 43 up/down symmetry | 1 | 1.41 | -1 | -1.00 | does not hold |
| ETF_NVDA_PLUS step 44 up/down symmetry | -0.1429 | -0.38 | 0.2 | 0.45 | does not hold |
| ETF_NVDA_PLUS step 45 up/down symmetry | nan | nan | -0.3333 | -0.58 | does not hold |
| ETF_NVDA_PLUS step 46 up/down symmetry | 0 | 0.00 | nan | nan | does not hold |
| ETF_NVDA_PLUS step 47 up/down symmetry | 0 | 0.00 | 1 | 1.00 | does not hold |
| ETF_NVDA_PLUS step 48 up/down symmetry | 0.3333 | 0.58 | -1 | -1.00 | does not hold |
| ETF_NVDA_PLUS step 49 up/down symmetry | 1 | 1.00 | nan | nan | does not hold |
| ETF_NVDA_PLUS step 50 up/down symmetry | 1 | 1.00 | nan | nan | does not hold |
| ETF_NVDA_PLUS step 51 up/down symmetry | 1 | 1.00 | nan | nan | does not hold |
| ETF_NVDA_PLUS step 52 up/down symmetry | nan | nan | 1 | 1.00 | does not hold |
| ETF_NVDA_PLUS step 53 up/down symmetry | -1 | -1.00 | nan | nan | does not hold |
| ETF_NVDA_PLUS step 57 up/down symmetry | -1 | -1.00 | nan | nan | does not hold |
| GOOG autocorrelation lag 1 | -0.009184 | -0.32 | -0.02481 | -1.24 | does not hold |
| GOOG autocorrelation lag 2 | 0.02916 | 1.03 | 0.02183 | 1.09 | does not hold |
| GOOG autocorrelation lag 3 | 0.01223 | 0.43 | -0.01795 | -0.90 | does not hold |
| GOOG autocorrelation lag 4 | 0.01262 | 0.45 | 0.01029 | 0.51 | does not hold |
| GOOG autocorrelation lag 5 | 0.01633 | 0.58 | -0.006285 | -0.31 | does not hold |
| GOOG autocorrelation lag 6 | 0.03807 | 1.34 | 0.02683 | 1.34 | does not hold |
| GOOG autocorrelation lag 7 | 0.01501 | 0.53 | -0.03486 | -1.74 | does not hold |
| GOOG autocorrelation lag 8 | 0.02185 | 0.77 | 0.02204 | 1.10 | does not hold |
| GOOG autocorrelation lag 9 | 0.04736 | 1.67 | -0.01057 | -0.53 | does not hold |
| GOOG autocorrelation lag 10 | -0.006545 | -0.23 | 0.02856 | 1.43 | does not hold |
| GOOG autocorrelation lag 11 | 0.04681 | 1.65 | -0.007735 | -0.39 | does not hold |
| GOOG autocorrelation lag 12 | -0.01755 | -0.62 | 0.01211 | 0.61 | does not hold |
| GOOG autocorrelation lag 13 | 0.05588 | 1.97 | -0.01218 | -0.61 | does not hold |
| GOOG autocorrelation lag 14 | 0.02173 | 0.77 | 0.0205 | 1.02 | does not hold |
| GOOG autocorrelation lag 15 | -0.01309 | -0.46 | -0.01068 | -0.53 | does not hold |
| GOOG autocorrelation lag 16 | 0.0008802 | 0.03 | -0.03732 | -1.87 | does not hold |
| GOOG autocorrelation lag 17 | -0.01843 | -0.65 | -0.02473 | -1.24 | does not hold |
| GOOG autocorrelation lag 18 | 0.01012 | 0.36 | 0.001333 | 0.07 | does not hold |
| GOOG autocorrelation lag 19 | -0.04504 | -1.59 | -0.04408 | -2.20 | does not hold |
| GOOG autocorrelation lag 20 | 0.031 | 1.09 | 0.008733 | 0.44 | does not hold |
| GOOG VR(2) - 1 | -0.008079 | -0.28 | -0.02426 | -1.24 | does not hold |
| GOOG VR(5) - 1 | 0.03701 | 0.58 | -0.02279 | -0.53 | does not hold |
| GOOG VR(10) - 1 | 0.1447 | 1.47 | -0.02153 | -0.32 | does not hold |
| GOOG VR(20) - 1 | 0.3218 | 2.23 | -0.01791 | -0.18 | does not hold |
| GOOG ADF level coefficient (t = normal quantile of ADF p) | -1.601e-05 | 0.00 | -0.0009324 | 0.00 | does not hold |
| GOOG all steps up/down symmetry | -0.01084 | -0.35 | -0.0177 | -0.80 | does not hold |
| GOOG step 1 up/down symmetry | -0.04828 | -1.01 | -0.002304 | -0.07 | does not hold |
| GOOG step 2 up/down symmetry | 0.01608 | 0.28 | -0.03257 | -0.81 | does not hold |
| GOOG step 3 up/down symmetry | -0.005917 | -0.08 | 0.01205 | 0.22 | does not hold |
| GOOG step 4 up/down symmetry | 0.01493 | 0.12 | -0.1299 | -1.61 | does not hold |
| GOOG step 5 up/down symmetry | 0.1724 | 0.93 | 0.16 | 1.13 | does not hold |
| GOOG step 6 up/down symmetry | 0 | 0.00 | -0.5 | -1.73 | does not hold |
| GOOG step 7 up/down symmetry | nan | nan | 0.3333 | 0.58 | does not hold |
| GOOG step 8 up/down symmetry | nan | nan | -1 | -1.00 | does not hold |
| NVDA autocorrelation lag 1 | 0.01755 | 0.86 | -0.004136 | -0.21 | does not hold |
| NVDA autocorrelation lag 2 | 0.000741 | 0.04 | -0.0061 | -0.30 | does not hold |
| NVDA autocorrelation lag 3 | 0.002467 | 0.12 | 0.01796 | 0.90 | does not hold |
| NVDA autocorrelation lag 4 | 0.02094 | 1.03 | 0.0008158 | 0.04 | does not hold |
| NVDA autocorrelation lag 5 | -0.03285 | -1.62 | 0.04793 | 2.40 | does not hold |
| NVDA autocorrelation lag 6 | -0.01199 | -0.59 | 0.008738 | 0.44 | does not hold |
| NVDA autocorrelation lag 7 | 0.008141 | 0.40 | -0.002737 | -0.14 | does not hold |
| NVDA autocorrelation lag 8 | -0.007037 | -0.35 | -0.01282 | -0.64 | does not hold |
| NVDA autocorrelation lag 9 | -0.0003626 | -0.02 | -0.03727 | -1.86 | does not hold |
| NVDA autocorrelation lag 10 | -0.02608 | -1.28 | 0.01149 | 0.57 | does not hold |
| NVDA autocorrelation lag 11 | 0.02001 | 0.99 | 0.02578 | 1.29 | does not hold |
| NVDA autocorrelation lag 12 | 0.01394 | 0.69 | 0.006054 | 0.30 | does not hold |
| NVDA autocorrelation lag 13 | -0.01333 | -0.66 | -0.0504 | -2.52 | does not hold |
| NVDA autocorrelation lag 14 | 0.005529 | 0.27 | 0.02651 | 1.33 | does not hold |
| NVDA autocorrelation lag 15 | 0.001571 | 0.08 | 0.002223 | 0.11 | does not hold |
| NVDA autocorrelation lag 16 | -0.01171 | -0.58 | 0.02722 | 1.36 | does not hold |
| NVDA autocorrelation lag 17 | 0.01527 | 0.75 | -0.0007856 | -0.04 | does not hold |
| NVDA autocorrelation lag 18 | 0.01863 | 0.92 | -0.00154 | -0.08 | does not hold |
| NVDA autocorrelation lag 19 | 0.006757 | 0.33 | 0.004987 | 0.25 | does not hold |
| NVDA autocorrelation lag 20 | -0.01101 | -0.54 | -0.03133 | -1.57 | does not hold |
| NVDA VR(2) - 1 | 0.01773 | 0.85 | -0.00339 | -0.17 | does not hold |
| NVDA VR(5) - 1 | 0.03836 | 0.85 | 0.003827 | 0.09 | does not hold |
| NVDA VR(10) - 1 | 0.02497 | 0.36 | 0.0565 | 0.83 | does not hold |
| NVDA VR(20) - 1 | 0.02145 | 0.21 | 0.08187 | 0.82 | does not hold |
| NVDA ADF level coefficient (t = normal quantile of ADF p) | -0.006094 | -1.44 | -0.0003316 | 0.00 | does not hold |
| NVDA all steps up/down symmetry | -0.02352 | -1.04 | 0.02929 | 1.30 | does not hold |
| NVDA step 1 up/down symmetry | -0.03869 | -1.13 | -0.007407 | -0.21 | does not hold |
| NVDA step 2 up/down symmetry | -0.03546 | -0.84 | 0.06931 | 1.71 | does not hold |
| NVDA step 3 up/down symmetry | -0.002865 | -0.05 | 0.07602 | 1.41 | does not hold |
| NVDA step 4 up/down symmetry | 0.01471 | 0.17 | -0.0604 | -0.74 | does not hold |
| NVDA step 5 up/down symmetry | 0.15 | 0.95 | 0.1071 | 0.80 | does not hold |
| NVDA step 6 up/down symmetry | 0.07692 | 0.28 | -0.06667 | -0.26 | does not hold |
| NVDA step 7 up/down symmetry | -1 | -1.00 | 0 | 0.00 | does not hold |
| ANT/ETF_AI_TRIO Mid change correlation | 0.1112 | 5.59 | 0.08439 | 2.99 | holds |
| ANT/ETF_NVDA_PLUS Mid change correlation | 0.2147 | 10.98 | 0.2036 | 7.34 | holds |
| ANT/GOOG Mid change correlation | 0.1761 | 6.31 | 0.1797 | 6.45 | holds |
| ANT/NVDA Mid change correlation | 0.2015 | 10.12 | 0.2068 | 7.46 | holds |
| ETF_AI_TRIO/ETF_NVDA_PLUS Mid change correlation | 0.2979 | 15.60 | 0.2871 | 14.98 | holds |
| ETF_AI_TRIO/GOOG Mid change correlation | 0.06094 | 2.16 | 0.1204 | 6.06 | holds |
| ETF_AI_TRIO/NVDA Mid change correlation | 0.1247 | 6.18 | 0.1274 | 6.42 | holds |
| ETF_NVDA_PLUS/GOOG Mid change correlation | 0.1819 | 6.53 | 0.2365 | 12.17 | holds |
| ETF_NVDA_PLUS/NVDA Mid change correlation | 0.3226 | 16.77 | 0.3568 | 19.09 | holds |
| GOOG/NVDA Mid change correlation | 0.1192 | 4.24 | 0.2136 | 10.92 | holds |
| ANT Bot activity periodicity (Fisher g; effect = peak period in ticks) | 2.372 | 0.00 | 7.353 | 0.00 | does not hold |
| ANT Bot direction periodicity (Fisher g; effect = peak period in ticks) | 4.682 | 1.53 | 2.809 | 1.68 | does not hold |
| ETF_AI_TRIO Bot activity periodicity (Fisher g; effect = peak period in ticks) | 4.472 | 1.08 | 52.08 | 2.40 | does not hold |
| ETF_AI_TRIO Bot direction periodicity (Fisher g; effect = peak period in ticks) | 5.938 | 0.00 | 9.69 | 0.00 | does not hold |
| ETF_NVDA_PLUS Bot activity periodicity (Fisher g; effect = peak period in ticks) | 5.01 | 0.27 | 2.236 | 0.00 | does not hold |
| ETF_NVDA_PLUS Bot direction periodicity (Fisher g; effect = peak period in ticks) | 6.41 | 0.00 | 8.961 | 0.00 | does not hold |
| GOOG Bot activity periodicity (Fisher g; effect = peak period in ticks) | 2.588 | 0.13 | 8.651 | 0.61 | does not hold |
| GOOG Bot direction periodicity (Fisher g; effect = peak period in ticks) | 3.434 | 0.82 | 5.081 | 0.00 | does not hold |
| NVDA Bot activity periodicity (Fisher g; effect = peak period in ticks) | 6.25 | 0.00 | 4.085 | 0.00 | does not hold |
| NVDA Bot direction periodicity (Fisher g; effect = peak period in ticks) | 2.127 | 0.27 | 5.342 | 1.58 | does not hold |
| ETF_AI_TRIO Premium leads ANT Mid change (next-tick corr) | 0.005776 | 0.20 | 0.02907 | 1.03 | does not hold |
| ANT Mid change leads ETF_AI_TRIO Premium change (next-tick corr) | 0.008373 | 0.30 | 0.02674 | 0.94 | does not hold |
| ETF_AI_TRIO Premium leads GOOG Mid change (next-tick corr) | 0.03904 | 1.38 | -0.01374 | -0.49 | does not hold |
| GOOG Mid change leads ETF_AI_TRIO Premium change (next-tick corr) | 0.05986 | 2.11 | -0.009532 | -0.34 | does not hold |
| ETF_AI_TRIO Premium leads NVDA Mid change (next-tick corr) | -0.01314 | -0.46 | 0.04174 | 1.48 | does not hold |
| NVDA Mid change leads ETF_AI_TRIO Premium change (next-tick corr) | -0.01302 | -0.46 | 0.02586 | 0.91 | does not hold |
| ETF_NVDA_PLUS Premium leads ANT Mid change (next-tick corr) | 0.01374 | 0.49 | 0.01832 | 0.65 | does not hold |
| ANT Mid change leads ETF_NVDA_PLUS Premium change (next-tick corr) | -0.01316 | -0.46 | -0.007946 | -0.28 | does not hold |
| ETF_NVDA_PLUS Premium leads GOOG Mid change (next-tick corr) | 0.001806 | 0.06 | -0.02642 | -0.93 | does not hold |
| GOOG Mid change leads ETF_NVDA_PLUS Premium change (next-tick corr) | -0.00612 | -0.22 | -0.03132 | -1.11 | does not hold |
| ETF_NVDA_PLUS Premium leads NVDA Mid change (next-tick corr) | 0.001861 | 0.07 | -0.05134 | -1.82 | does not hold |
| NVDA Mid change leads ETF_NVDA_PLUS Premium change (next-tick corr) | -0.02258 | -0.80 | -0.04846 | -1.71 | does not hold |
| ANT level-1 imbalance leads Mid change (next-tick corr) | 0.006391 | 0.32 | 0.01238 | 0.44 | does not hold |
| ETF_AI_TRIO level-1 imbalance leads Mid change (next-tick corr) | 0.0207 | 1.03 | -0.02828 | -1.41 | does not hold |
| ETF_NVDA_PLUS level-1 imbalance leads Mid change (next-tick corr) | 0.02817 | 1.41 | 0.004128 | 0.21 | does not hold |
| GOOG level-1 imbalance leads Mid change (next-tick corr) | 0.004873 | 0.17 | 0.0138 | 0.69 | does not hold |
| NVDA level-1 imbalance leads Mid change (next-tick corr) | -0.005612 | -0.28 | 0.01899 | 0.95 | does not hold |
| ETF_AI_TRIO Premium mean on odd minus even ticks | 0.992 | 1.39 | -0.0192 | -0.03 | does not hold |
| ETF_NVDA_PLUS Premium mean on odd minus even ticks | 0.3536 | 0.77 | 1.131 | 2.71 | does not hold |
<!-- analysis:end -->
