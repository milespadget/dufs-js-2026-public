# Round 2 strategy (FX)

Status: ready-for-agent

## Problem Statement

Round 2 is due Sat 6 Dec 17:00 UK and there is no Trader yet. The analysis (Round 2 notes, summary above the generated block) found market making on all six Pairs, taking on EUR_GBP and EUR_JPY against their Cross rates, and small triangle arbitrage. After Markouts, only USD_JPY quoting keeps its Edge. The round total Ceiling is loose: 942k in-sample and 990k held-out USD.

In Round 1 we lost PnL by managing inventory too hard: Skew paid for a risk the score does not charge for (Round 1 lesson 3). In Round 2 the only limit that can bind is JPY. 1,000M JPY is about 6.7M USD, or about 67 Lots of USD_JPY, 62 of EUR_JPY and 52 of GBP_JPY, shared across all three. EUR, GBP and USD have room for 10,000 Lots each, which no Fill path comes near. I want a Trader that gets as close to the Ceilings as possible with as few fitted numbers as possible. It must never breach a limit, and it may manage inventory only where that measurably adds expected PnL.

Tracing raises in bench's FX mode, so we cannot yet split PnL by Pair, by tactic or into Limit-blocked Edge. Without that split, CLAUDE.md's per-tactic reporting and gap attribution are impossible.

## Solution

Two pieces, built in this order:

1. **FX gap attribution in bench.** Every Fill is logged with its Pair, tactic (Take or Quote), price and Lots. From that log, per Pair, per tactic and per Half, in USD:
   - Edge against Fair value;
   - Inventory PnL per currency;
   - Limit-blocked Edge;
   - capture % against the analysis Ceilings.

   The parts add up exactly to bench's USD PnL.
2. **A Round 2 Trader built only from zero-parameter rules.**
   - Fair value: the Mid on EUR_USD, GBP_USD and USD_JPY; the Cross rate on EUR_GBP and EUR_JPY. GBP_JPY is not quoted.
   - Takes: every book level better than Fair value on the crosses.
   - Quotes: one tick inside the book, never at or through Fair value; USD_JPY at a fixed Offset in pips.
   - Size: unlimited (the simulator clips Fills to the limit).
   - Inventory: no Skew, Shade or Hedge.
   - Order: Takes first, sorted by USD Edge per unit of JPY room.

The attribution then decides each remaining choice by measurement against a rule written down beforehand: USD_JPY Offset 1 vs 2 pips, quoting GBP_JPY only on the JPY-reducing side, and Skew, Shade or Hedge. Everything is logged against the per-round parameter budget (cap 2) in the Round 2 notes.

## User Stories

### Measurement

1. As a competitor, I want bench in FX mode to log every Fill with its Pair, tactic (Take or Quote), price, Lots and tick, so that each tactic's contribution can be reported separately.
2. As a competitor, I want each Fill's Edge against Fair value converted to USD at that tick's USD-Pair Mids, so that Pairs are compared on the score's scale.
3. As a competitor, I want Fair value in the attribution to match the analysis's choice (Mid on USD Pairs and GBP_JPY, Cross rate on EUR_GBP and EUR_JPY), so that capture % is measured against the same reference as the Ceilings.
4. As a competitor, I want Inventory PnL reported per currency, so that I can see where EUR and GBP Balance variance lands and confirm JPY's is small.
5. As a competitor, I want Edge against Fair value, the term for Fair value differing from the Mid, and Inventory PnL to sum to bench's USD PnL to within rounding, so that no PnL goes unexplained.
6. As a competitor, I want Limit-blocked Edge per Pair, side and Half in USD, counting Bot volume that crossed our Quote but was clipped because a Balance was at its limit, so that I know what the JPY limit actually costs.
7. As a competitor, I want capture % per Pair and tactic against the analysis's market-making and taking Ceilings, so that every bench run says how far from the Ceiling we are.
8. As a competitor, I want cross Takes credited against the triangle Ceiling as well, so that triangle capture is reported with no triangle code.
9. As a competitor, I want the attribution available for each Half separately and both Halves reported in every run, so that in-sample and held-out are never mixed.
10. As a competitor, I want bench to keep reporting max |Balance| and breaches per currency, and every Trader test run to assert 0 breaches, so that a breach can never go unnoticed.
11. As a competitor, I want existing bench output (total PnL, breaches, max Balance) unchanged for a Trader that has no attribution, so that earlier numbers stay comparable.
12. As a competitor, I want the attribution to work on any Trader file, the simulator's example FX algo included, so that the baseline can be attributed too.

### Trader: rules

13. As a competitor, I want the Trader to be one standalone file with one Trader class, standard library plus `from datamodel import Order` only, so that it is a valid submission.
14. As a competitor, I want `run(state)` to be constant-time per tick with no history, so that it fits any time limit.
15. As a competitor, I want Fair value on EUR_USD, GBP_USD and USD_JPY to be the Mid, so that the USD Pairs need no estimator.
16. As a competitor, I want Fair value on EUR_GBP to be EUR_USD ÷ GBP_USD and on EUR_JPY to be EUR_USD × USD_JPY, both from the same tick's Mids at the price scale, so that the crosses use the Cross rate the analysis found best.
17. As a competitor, I want every book level on EUR_GBP and EUR_JPY strictly better than its Cross rate Taken at full size, so that displaced thin levels and triangle mispricings are collected with no threshold.
18. As a competitor, I want EUR_USD and GBP_USD quoted one tick inside the best bid and ask on both sides, so that we take the only Quote price that ever fills.
19. As a competitor, I want EUR_GBP and EUR_JPY quoted one tick inside the book but never at or through the Cross rate (bid < Cross rate < ask), so that a Quote never sells below or buys above Fair value.
20. As a competitor, I want USD_JPY quoted at a fixed Offset in pips from the Mid, starting at 1 pip, so that its Offset can be switched by a rule later.
21. As a competitor, I want GBP_JPY not quoted in the first version, so that its adversely selected Fills don't use JPY room.
22. As a competitor, I want every Quote and Take sized at the most Lots the Pair could ever need, not clipped to the room left, so that the simulator's clipping gives up no Fill (Round 1 lesson 2).
23. As a competitor, I want no Skew, Shade or Hedge in the first version, so that each is added only when the attribution earns it.
24. As a competitor, I want Takes returned before Quotes, so that the immediate Edge on Takes is never pushed out by our own Quotes.
25. As a competitor, I want Takes that use no JPY room returned first, meaning Pairs without JPY and sides that bring |JPY| toward zero, so that free Takes are never blocked by the limit.
26. As a competitor, I want the remaining Takes sorted by USD Edge against Fair value per unit of JPY room they use, so that scarce JPY room goes where it earns the most on the score's scale.
27. As a competitor, I want every returned order to have a positive integer price and a nonzero integer Lot quantity, so that no order is invalid.
28. As a competitor, I want a Pair with an empty book side skipped for that tick, and a cross skipped when a USD Pair it needs is empty, so that the Trader never crashes or prices off a missing Mid.
29. As a competitor, I want the Trader to read Pair names, Lot size, price scale and limits from `state`, so that nothing about the round is hard-coded beyond the Pair roles.

### Decisions settled by measurement

30. As a competitor, I want Limit-blocked Edge on USD_JPY and EUR_JPY measured with GBP_JPY never quoted, so that I know whether the JPY limit binds at all.
31. As a competitor, I want GBP_JPY kept unquoted if that Limit-blocked Edge is near zero, since an unwind costs up to 7 USD per Lot and adds only cost when nothing is blocked.
32. As a competitor, I want "quote GBP_JPY only on the JPY-reducing side" benched against "never quote", per Half, if Limit-blocked Edge is large, so that the unwind is kept only if the room it frees earns more than it costs.
33. As a competitor, I want USD_JPY Offset 1 and Offset 2 pips both run under the real limit and reported per Half, so that the earlier no-limit figures (8.0 / 7.4 USD per tick) are replaced by numbers we can actually reach.
34. As a competitor, I want the USD_JPY Offset chosen by a rule written before the run (Offset 2 if the JPY limit binds; if the difference changes sign between Halves, choose on room usage, which favours Offset 2), so that it costs nothing from the parameter budget.
35. As a competitor, I want Skew, Shade, a Balance cap and Hedge each built only if Limit-blocked Edge exceeds that tool's measured cost, cheapest first, or if it passes CLAUDE.md's keep rule for risk controls (the ticket's 5th-percentile rule picks it in-sample; on held-out the Edge given up stays within the cap and both the Inventory PnL sd and the 5th percentile improve), so that an inventory control pays for variance only when the variance it removes is measured and priced (Round 1 lesson 3; ticket 10).
36. As a competitor, I want every risk control's cost reported against the Limit-blocked Edge it recovers, so that CLAUDE.md's pricing of risk controls holds.
37. As a competitor, I want each fitted number logged in the Round 2 notes' parameter budget table with the gap it closes and its in-sample and held-out effect, so that the count can't creep past 2 across sessions.
38. As a competitor, I want a fitted number kept only if its in-sample gain is clearly bigger than the noise between Halves and held-out PnL does not fall, so that luck doesn't pass for skill. A risk control (Skew, Shade, cap, Hedge) is judged instead by CLAUDE.md's keep rule for risk controls, not by realised held-out PnL, since what it buys is less variance, not more PnL.
39. As a competitor, I want a zero-parameter rule that cannot lose kept on the simple test (held-out PnL does not fall, 0 breaches), so that free gains aren't thrown away as noise (Round 1 lesson 1).

### Reporting and submission

40. As a competitor, I want every bench run recorded in the Round 2 notes with in-sample and held-out USD PnL, breaches per currency and capture % per tactic, so that CLAUDE.md's reporting rule holds.
41. As a competitor, I want each tactic's contribution (cross Takes, Quotes per Pair) reported separately, so that one tactic can't hide another's losses.
42. As a competitor, I want any gap over 1% of a Ceiling attributed to a named cause (Quote price, book priority, Limit-blocked Edge, Markout, Inventory PnL) before any parameter is added, so that tuning targets measured gaps only.
43. As a competitor, I want EUR and GBP Inventory PnL reported as variance, not signal, so that a lucky Half isn't mistaken for a better strategy.
44. As a competitor, I want the final Trader zipped into `submissions/` exactly as sent, so that the submission is reproducible. (Done by the user when they submit, not part of the tickets.)
45. As a competitor, I want the final `trader.py` run once before emailing through the organiser's own runner (`main.py --round Data/Round_2.csv --algo <file> --fx` from the simulator folder, Python 3.11, charts off), with its printed USD PnL checked against bench on the same first 1,500 timestamps, so that the file is proven to work the way the organiser will run it. Round 1 never did this.

## Implementation Decisions

- **Objective:** maximise expected USD PnL. No currency's USD value drifts in either Half (|t| ≤ 1.13). JPY held long at the limit would lose at most about 8k USD per Half (t −0.83 / −0.46, not significant). EUR and GBP Balance variance of roughly ±80-160k USD per Half is accepted.
- **Bench is already correct in FX mode.** `run_section(fx=True)` matches the simulator's `main.py --fx` to the cent on its first 1,500 timestamps with the example FX algo (53,647.35 USD). No change to that accounting.
- **Bench FX attribution** is a new option on bench's section runner, next to the existing `balances` option. It returns a Fill log (tick, Pair, tactic, side, price, Lots, and Lots clipped by the limit) plus the attribution tables. The tactic comes from the simulator's two phases: our orders are matched first in the order returned (Take), then Bot orders meet our resting orders (Quote). Bench tags each Fill by wrapping those two phase functions where the simulator's main module looks them up, and records limit clipping by wrapping the FX portfolio's fill capacity. Nothing under `vendor/` is edited.
- **The existing per-product trace stays non-FX only.** The FX attribution replaces it for FX rounds; it does not change it.
- **Attribution identity:** total USD PnL = Σ Fills of USD Edge against Fair value + Σ Fills of the Mark term, (Mark rate − Fair value) in USD (the score values a cross at its Cross rate, not its own Mid, so the literal (Fair value − Mid) cannot close the sum) + Σ currencies of Inventory PnL (each Balance times the change in its USD value per tick). Each Fill's USD value uses that tick's USD-Pair Mids.
- **Limit-blocked Edge** = Lots of a Bot order that crossed our Quote price but went unfilled because of the limit clip, times that Quote's Edge against Fair value, in USD. Bot volume lost to book priority is reported separately and is not counted here.
- **Ceilings** come from the analysis's existing Ceiling functions, per Pair and Half. They are not recomputed differently, and no limit-respecting Ceiling is built: Limit-blocked Edge covers that.
- **Trader structure:** one class with a few class-level constants for structural choices only: the USD_JPY Offset in pips, the GBP_JPY mode (off or JPY-reducing side only) and the unlimited Lot size. A variant is benched by overriding a constant in a scratch subclass, never by tuning a number. Fair value, Take, Quote and ordering are plain functions in the file so tests can call them.
- **Pair roles** (USD Pairs, crosses and how each Cross rate is built) are fixed by Pair name. Everything numeric is read from `state`.
- **Unlimited size** is the most Lots any Balance limit allows on that Pair. The simulator clips, so we never size to the room left.
- **Sort key for Takes:** first, Takes on Pairs without JPY and Takes whose side lowers |JPY Balance|. Then the rest by (USD Edge against Fair value per Lot) ÷ (JPY used per Lot), highest first. Quotes come after all Takes. Return order only affects Takes: Bot Fills on our Quotes happen afterwards in the simulator's own Pair order, which we cannot change.
- **Breach guard:** rely on the simulator's per-Fill clipping (`fill_capacity`, both currencies of a Pair, at the execution price). Every bench run asserts 0 breaches per currency. The Trader checks order validity only.
- **Parameter budget:** cap 2 per round, logged in the Round 2 notes (section "Parameter budget (Round 2)"). Choices fixed by a rule are free. Choices made by comparing results count, discrete ones included.
- **Vocabulary:** Skew (sizes), Shade (prices), Hedge (a Take on another Pair) and Limit-blocked Edge are defined in the glossary. Specs, notes and code names use these terms.

## Testing Decisions

- Tests check external behaviour only: the orders `run(state)` returns for a given `state`, and the attribution bench returns for a given book, Bot file and Trader. No test reaches into private helpers' internals.
- **Seam 1, the Trader:** `Trader().run(state)` on hand-built FX States. Prior art is the Round 1 Trader tests (hand-built books, a `run_once` helper, Takes strictly better than Fair value, the allowed-imports check). Cases are worked by hand:
  - Cross rate Fair value on a book with stated Mids;
  - Takes only strictly better than the Cross rate;
  - Quotes one tick inside but never through the Cross rate;
  - USD_JPY Offset placement;
  - order validity;
  - empty sides skipped;
  - Takes sorted per unit of JPY room on a book where per-Lot and per-room orderings differ (one GBP_JPY level against one USD_JPY level);
  - no GBP_JPY orders;
  - standard library plus `datamodel` only.
- **Seam 1, full-data invariants:** bench on Round 2 data per Half with 0 breaches per currency, following the Round 1 shift and mirror test pattern where it carries over.
- **Seam 2, bench FX attribution:** `run_section(fx=True, …)` with attribution on the existing hand FX book in the bench tests (`fx_book`), plus a small Trader that Takes one level and rests one Quote. Expected Fill tags, USD Edge and Limit-blocked Lots are worked by hand from the book. The identity (parts sum to total USD PnL) is checked with `np.testing.assert_allclose` and stated tolerances. A Trader pushed to the JPY limit checks that clipped Lots are reported as blocked.
- **Pre-submission:** the organiser-runner check (story 45) is a manual step before emailing, not a test. Charts are switched off from outside the simulator folder, never by editing `vendor/`. A bench test already pins that a Trader in FX mode sees the real `currency_pairs`, `price_scale` and `lot_size`.
- **Regression:** existing bench tests and Round 1 numbers (124764 / 129397, 0 breaches) stay unchanged. The attribution leaves non-FX runs untouched.
- Expected values come from literals and hand-worked books, never recomputed the way the code computes them. `just check` after every change. The Trader must also compile under Python 3.11, which `just check` already does.

## Out of Scope

- A separate triangle engine, and Hedge legs on triangles. Cross Takes capture the mispricing; Hedge legs only buy variance.
- Directional trading on GBP_JPY from Bot flow: `state` shows only the book and our Balances, never trades.
- A limit-respecting Ceiling: Limit-blocked Edge stands in for it.
- Risk-adjusted objectives or variance targets on EUR and GBP Balances.
- Fair value estimators with windows or decay on any Pair.
- Ticket breakdown and build order: to be decided separately.
- Any edit under `vendor/`.

## Further Notes

- Facts behind the decisions: JPY room per Lot at tick 1 is 15.0M (USD_JPY), 16.5M (EUR_JPY) and 19.05M (GBP_JPY), at most 1.27× apart. The baseline example algo drove JPY to 999.7M / 999.9M of the 1,000M limit. About 470k of the 768k market-making Ceiling sits on JPY Pairs.
- USD_JPY is the only Pair whose Quote keep holds in both Halves after Markouts: Offset 1 pip +7.4 / +6.5 (buy) and +6.6 / +6.4 (sell) USD per Lot; Offset 2 pips about double that.
- GBP_JPY keep at Offsets 1-2 is about 0 to −8 USD per Lot. As an unwind tool it costs up to about 7 USD per Lot.
- EUR_GBP / EUR_JPY Offset 2-5 losses (210-290 USD per Lot) were measured against the Mid and come from displaced levels. Quoting around the Cross rate has not been measured: the first bench run is its test.
- Takes that use JPY room might push out higher-Edge Quote Fills later in the same tick. If so it shows up as Limit-blocked Edge; it is not handled ahead of the measurement.
