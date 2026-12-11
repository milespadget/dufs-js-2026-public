# Round 4 strategy (Options on Spot)

Status: ready-for-agent

## Problem Statement

Round 4 is due Wed 10 Dec 17:00 UK and there is no Trader yet. The analysis is finished: the summary at the top of the Round 4 notes and the council verdict table (ideas 1-88) name every viable tactic, its Ceiling at limit 80 and 40, and the rule risks. The round is Option market making. Per Half, the Options Feasible Ceiling is 2.33M / 2.57M at 80 (in-sample / held-out), the greedy causal floor is 89% / 90% of it, and Penny is 67% / 66%. Spot is small: Penny Edge is about 40k a Half, and Bursts turn that into a loss unless they are handled.

The scored file is unseen data from the same generator. The biggest seed risk is the Bot's Reach. On this file every Bot trades at the opposite L3. If a fresh draw reaches only L1, any Level choice past Penny loses 1.7-1.8M a Half against Penny. The limit (40 or 80) is unresolved, and so is whether the scorer accepts oversized orders.

I want the whole Trader built in one effort: every viable idea from the notes, plus a set of risk controls benched against it. It must never breach a limit, and must never fall below Penny on a draw where the Bot reaches less far than it does here.

## Solution

One standalone Trader file, built in order and benched at each step at limit 80, with 40 beside it:

- **Penny baseline with crash guards.** Penny on the Live Option and on Spot, both sides, oversized (buy up to 2L, sell up to L + q, clipped by the engine). Non-Live books are skipped, prices are whole numbers in [1, 99] for Options, the limit comes from the state, and an oversized-order kill switch (on) falls back to sizes within the room if oversized Quotes get no Fills.
- **Level choice** on the Live Option. Each tick, choose the pair of Levels (one per side, among Penny, Skip-1, Skip-2, Clear-1, Clear-2) with the highest expected Edge against Mid. Score both sides together in the engine's order (our Takes, then the Bot BUY on our sells, then the Bot SELL on our buys), with a constant Bot quantity of 68 at the opposite L3, capped by the room left at each step. Takes on the side that reduces the Position go first. No Fair value.
- **Reach gate.** Per Option and Bot side, Skip-k and Clear-k are allowed only up to the gate's level. The gate opens on Probe hits: 4 Probes at listing (ask Skip-1, bid Skip-1, ask Skip-2, bid Skip-2) and a re-probe every 100 Live ticks, alternating sides. It steps down one level after 2 Misses in the last 10 Skip/Clear ticks on that side.
- **Spot.** Penny both sides. A Burst is detected from our own Penny Fill: a Spot Position change, net of our known Takes, beyond ±22 in one tick. On a buy Burst: pull the sell Quote, buy Spot to +L through the levels, rest the exit sell at a3 − 1 into the continuing Burst after the jump, and flatten at a hold cap tuned in-sample. A sell Burst mirrors this. The jump threshold and hold cap are tuned on two Bursts a Half, so expect little held-out signal.
- **Live Option on a Burst.** On the same detection, Take the Live Option through its levels to the limit in the Burst's direction. Hold it to Settlement, with no Level choice on that Option until Expiry.
- **Risk controls**, each a constant at the top of the Trader and off by default (the **uncontrolled Trader**). Each candidate is benched one at a time against the uncontrolled Trader. Bench reports both keep rules, and Miles decides which to switch on in the submitted file.

Results go into the Round 4 notes; the zip is built for Miles to email.

## User Stories

1. As the competitor, I want a single standalone Trader file with one `Trader` class, so that it can be zipped and emailed as the Round 4 submission.
2. As the competitor, I want the Trader to import only the standard library and `Order` from `datamodel`, so that it runs under the competition's unknown library rules.
3. As the competitor, I want the Trader to compile under Python 3.11, so that the competition's interpreter accepts it.
4. As the competitor, I want `run()` to do constant work per tick, so that it can never hit an unknown per-iteration time limit.
5. As the competitor, I want the Trader to count ticks itself, since the state carries no timestamp, so that listing age, Probe schedules and hold caps work.
6. As the competitor, I want the Trader to trade only products in `state.products`, so that an order for a missing product can never raise.
7. As the competitor, I want every size computed from `state.pos_limit[product]`, never a hard-coded 40 or 80, so that it is right whichever limit the scorer uses.
8. As the competitor, I want `position_limit_breaches` to stay 0 in both Halves at both limits, so that no submission is penalised.
9. As the competitor, I want each product's orders built inside its own try/except, so that one product's crash doesn't lose the tick's other orders.
10. As the competitor, I want an Option treated as Live only when its book has volume and more than one price, so that pre-listing, expiry-tick and settled books get no orders.
11. As the competitor, I want no Quote placed on a one-price book with volume, so that the expiry tick, including option_010's tick-early Expiry, is never Quoted.
12. As the competitor, I want every Option price clamped to whole numbers in [1, 99], so that a naive `ask − 1` on a settled-0 book can never become −1 and fill.
13. As the competitor, I want no Quote on a spread of 2 or less, so that Penny never crosses.
14. As the competitor, I want an oversized-order kill switch, on from the Penny baseline (size within the room after 5 Live ticks with oversized Quotes and no Fills), so that a scorer that rejects oversized orders doesn't zero the Trader; the repo engine clips rather than rejects, so bench can only show it costs nothing here.
15. As the competitor, I want each Option's Live-tick count kept from listing, so that the Probe schedule fires on the right ticks.
16. As the competitor, I want a Penny baseline on the Live Option and Spot, both sides, as the first build, so that a benched submission exists before anything riskier is added.
17. As the competitor, I want Penny sized oversized (buy to 2L, sell to L + q), so that the engine's Fill-by-Fill limit check gives full room on both sides (+29k / +28k at 80, +0.59M / +0.64M at 40).
18. As the competitor, I want integer prices and quantities only, so that the rule risks the engine tolerates (non-integer prices, fractional sizes) stay out.
19. As the competitor, I want Level choice per tick on the Live Option among Penny, Skip-1, Skip-2, Clear-1 and Clear-2 on each side, so that the Trader captures the Edge the FC finds in Clear-1 (about half) and Clear-2 (about a quarter).
20. As the competitor, I want both sides scored together in the engine's order (Takes, then the Bot BUY on our sells, then the Bot SELL on our buys), with room recomputed after each step, so that a Take or an ask-side Fill that changes the bid side's room is priced correctly.
21. As the competitor, I want a constant Bot quantity of 68 at the opposite L3, so that the Trader uses the only thing about calm Bot quantity worth learning (calm quantity is white noise; ±6 moves PnL under 0.4%).
22. As the competitor, I want Edge scored against Mid, not Fair value, so that Level choice follows the measured result (greedy on Mid +94k / +52k over greedy on Fair value).
23. As the competitor, I want a Clear-k offered only when its Takes fit within the room, so that a clipped Clear can't eat the room its Quote needs.
24. As the competitor, I want Takes on the side that reduces the Position listed first (sells near +L, buys near −L), so that a Take never uses room the other side needs.
25. As the competitor, I want Takes listed before resting Quotes, so that they match first as the engine processes them.
26. As the competitor, I want a Reach gate per Option and Bot side, so that Skip-k and Clear-k run only where the Bot has been seen reaching past level k.
27. As the competitor, I want 4 Probes at each Option's listing (ask Skip-1, bid Skip-1, ask Skip-2, bid Skip-2), each the only Quote on that Option that tick, so that any Position change shows unambiguously whether the Bot reached it.
28. As the competitor, I want a Probe hit to open that level for that side, with level 2 requiring level 1, so that Clear-2 (resting at a3 − 1) runs only once a3 − 1 has filled.
29. As the competitor, I want a re-probe every 100 Live ticks, one side at a time and alternating, testing the level above the open one, so that a gate that opened early can't stay wrong for 500 ticks.
30. As the competitor, I want a Probe counted only when there was room for it to fill, so that a Probe at the limit isn't read as a Miss.
31. As the competitor, I want each tick's Position change, net of the Takes I know I made, read as a hit for the side it points to, and a zero residual read as a Miss for every side that rested a Skip-k or Clear-k with room, so that the gate learns from normal quoting too.
32. As the competitor, I want a side's gate stepped down one level after 2 Misses in its last 10 Skip/Clear ticks, so that a Bot reaching L1-L3 at random switches the Trader back toward Penny.
33. As the competitor, I want Penny as the fallback on every side whose gate is at 0, so that the Trader is never below Penny on a draw where the Bot reaches only L1.
34. As the competitor, I want Spot Penny on both sides, oversized, so that Spot earns its ~40k a Half of Edge.
35. As the competitor, I want a Spot Burst detected when my Spot Position changes, net of my Takes, by more than 22 in one tick, so that a Burst is caught on its first tick without a separate probe Quote (calm Bot orders never exceed 22).
36. As the competitor, I want the hit side's Spot Quote pulled on detection, so that Penny stops selling into a buy Burst before the jump.
37. As the competitor, I want Spot bought to +L through the levels on a buy-Burst detection (sold to −L on a sell Burst), so that the Trader takes the directional move (Ceiling 118k / 117k at 80 with the Burst + 10-tick window, about 142k / 157k with the 30-tick window the council's detector held).
38. As the competitor, I want an exit sell resting at a3 − 1 once the jump has happened while the Burst continues, so that the long sells into Bot buying at 5 a Lot over Mid (idea 55).
39. As the competitor, I want the Spot position flattened by a hold cap counted from detection, tuned in-sample, so that the directional trade always ends.
40. As the competitor, I want Spot Penny to resume once the hold ends, so that Spot goes back to market making.
41. As the competitor, I want the Live Option Taken through its levels to the limit in the Burst's direction on detection, so that the Trader buys it at 3 / 7 before it reprices to 93 / 97 (+6.5k / +17.3k at 80).
42. As the competitor, I want that Option held to Settlement with Level choice and Probes suspended on it, so that market making doesn't unwind the bet (holding beat exiting on 3 of 4 buy Bursts).
43. As the competitor, I want the submitted file run once through the simulator's own `main.py` on the Round 4 data, so that it is proven to load and trade under the competition's runner, not only under bench.
44. As the competitor, I want every risk control behind a constant, off by default, so that the uncontrolled Trader and each control can be compared from one file.
45. As the competitor, I want Shade by Position (both Quote prices shifted by k × Position / limit) as a candidate, so that idea 22 is measured.
46. As the competitor, I want Skew (shrink the side that adds to the Position) as a candidate, so that size-based inventory control is measured.
47. As the competitor, I want a soft inventory cap (stop adding beyond |Position| = c; c in 30, 50, 60) as a candidate, so that idea 50's Option analogue is measured.
48. As the competitor, I want flatten before Expiry (quote only the reducing side in the last N Live ticks) as a candidate, so that idea 39 is measured on the real Trader rather than the FC path.
49. As the competitor, I want a pin-risk cap near Expiry as a candidate, so that idea 37's variance trade-off is measured rather than assumed.
50. As the competitor, I want a Spot inventory penalty as a candidate, so that idea 57 is measured.
51. As the competitor, I want an inventory penalty in the Level-choice score as a candidate, so that the gap between the myopic choice and a choice that plans the Position is measured before any full planner is built.
52. As the competitor, I want the perturbed-Bot bench rerun on the exact file I submit, so that the check against Penny at L1, L2 and random L1-L3, at 80 and 40, covers every tactic and control in it.
53. As the competitor, I want each candidate's parameters chosen in-sample and scored once on held-out, so that held-out stays untouched by tuning.
54. As the competitor, I want bench to report per candidate: PnL in-sample and held-out, the sd of PnL across Options, the worst single Option, max and mean |Position|, and capture against the Feasible Ceiling, so that I can judge each control on all of these.
55. As the competitor, I want bench to report both keep rules side by side (CLAUDE.md's 5th-percentile rule, and mine: held-out PnL improves, or variance falls clearly for under 1% PnL), so that I can make the call.
56. As the competitor, I want every bench run reported with in-sample and held-out `total_pnl`, breaches, and capture % per Option, pooled and per book side, at 80 and 40, so that each step can be compared with the analysis Ceilings.
57. As the competitor, I want each tactic's contribution reported separately (Option Level choice, Probes, the Burst Option Take, Spot Penny, the Spot directional trade), so that one tactic can't hide another's losses.
58. As the competitor, I want any capture gap over 1% attributed to a named cause before parameters are added, so that complexity follows measured gaps.
59. As the competitor, I want the Probe cost reported (Edge given up on Probe ticks), so that I can check the ~60-70k estimate against the protection it buys.
60. As the competitor, I want a perturbed-Bot bench (Bot at opposite L1, L2, random L1-L3) for the Trader, reusing the analysis perturbation, so that I can see the gate keep the Trader at or above Penny when the Reach changes.
61. As the competitor, I want results and decisions written into the Round 4 notes, so that later rounds can see what was kept and why.
62. As the competitor, I want the exact zip I email committed under submissions, so that the record matches what was sent.

## Implementation Decisions

- **One file, built in layers.** The Trader is one standalone file with one `Trader` class. It is built in this order, each layer benched before the next: Penny baseline and guards, Level choice, Reach gate, Spot (Penny, Burst detection, directional trade), Burst Option Take, bench metrics, risk-control candidates, submission. There is no separate "v1": the uncontrolled Trader is the same file with every risk-control constant off.
- **State the Trader keeps between ticks**: its own tick counter; the Position seen last tick per product; the Takes it sent last tick per product; per Option its Live-tick count, gate level per side, recent Skip/Clear outcomes per side (last 10), and whether it is in a Burst hold; for Spot the Burst state (side, ticks since detection, whether the jump has happened). All are fixed-size.
- **Live detection**: volume > 0 somewhere on the book and more than one distinct price. Only Live Options get orders. The one-price expiry book and option_010's tick-early Expiry are both caught by this rule. No round-length constant.
- **No Strike, σ or Fair value** in the Trader. The Live-tick count is the only per-Option clock.
- **Level-choice scoring**: one function takes the Live Option's book, the Position, the limit, the gate per side and Q = 68. It returns the chosen pair of Levels with their Takes and Quotes. It runs every allowed pair (at most 25) through the engine's order: our Takes (the reducing side first), then a Bot BUY of Q at the opposite L3 against our sell, behind book volume at better prices, then a Bot SELL of Q against our buy. Each step is capped by the room left after the steps before it. Edge is per Lot against the CSV Mid. Clear-k is offered only if its Takes fit the room whole.
- **Reach gate**: per Option, two sides (ask = against Bot BUYs, bid = against Bot SELLs), level 0-2.
  - On listing, the first 4 Live ticks are Probe ticks: ask Skip-1, bid Skip-1, ask Skip-2, bid Skip-2. On a Probe tick that Option has only the Probe Quote. Spot keeps quoting.
  - A hit opens that level on that side. Level 2 counts only if level 1 is open.
  - Re-probe every 100 Live ticks, one side at a time, alternating, at the open level + 1 (or at 2 if 2 is open).
  - A Probe or a Skip/Clear Quote counts only if it had room for at least one Lot.
  - Normal ticks: residual = Position change − our known Takes. Residual > 0 is a hit on the bid; < 0 a hit on the ask; 0 is a Miss for each side that rested a Skip/Clear Quote with room.
  - 2 Misses in the last 10 Skip/Clear ticks on a side step that side down one level. Thresholds are tuned in-sample.
- **Spot Burst**:
  - Detection: residual Spot Position change < −22 is a buy Burst, > +22 a sell Burst.
  - On detection: pull the hit side's Quote, and Take Spot to the limit on the Burst's side through the three levels.
  - Jump: a Spot Mid change in the Burst's direction larger than a threshold tuned in-sample. After the jump, an exit Quote rests at a3 − 1 (buy Burst) or b3 + 1 (sell Burst).
  - At the hold cap (ticks from detection, tuned in-sample; the analysis window was Burst length plus 10), Take Spot flat and resume Penny. A sell Burst has no jump on this seed, so it exits at the cap.
- **Burst Option Take**: on Spot Burst detection, Take the Live Option through its levels to the limit in the Burst's direction. That Option is then in hold until Expiry: no Level choice, no Probes, no Quotes.
- **Risk controls**: constants at the top of the file, all off by default. The candidates:
  - Shade by Position (k)
  - Skew (size factor on the adding side)
  - Soft cap (c)
  - Flatten in the last N Live ticks
  - Pin-risk cap (band and window)
  - Spot inventory penalty
  - Level-choice inventory penalty
- **Variants**: bench variants are copies of the Trader with one constant rewritten, the way the Round 2 offset report builds its variants.
- **Bench additions**: per-Option PnL from the existing per-product trace, then per Half: the sd across Options, the worst Option, mean |Position| (beside the existing max), and both keep-rule verdicts. The CLAUDE.md rule uses Edge given up against the cap, and the Inventory PnL sd and 5th percentile from the existing attribution. Miles's rule uses held-out PnL, and variance down for under 1% PnL.
- **Perturbed-Bot bench**: run the Trader on Bot files from the analysis's `perturb` (L1, L2, random L1-L3), beside Penny, at 80 and 40.
- **Glossary terms used**: Penny, Skip-k, Clear-k, Level choice, Reach, Probe, Reach gate, Miss, Burst, Live, Settlement, Shade, Skew, Feasible Ceiling, Edge, Inventory PnL.
- **CLAUDE.md**: Round 4 risk controls are decided by Miles on both keep rules (line added).

## Testing Decisions

- Good tests check external behaviour: the orders `run()` returns, and the Position and PnL the vendor engine produces from them. They don't check private attributes. Expected values come from literals and hand-worked books, never recomputed the Trader's way. Numeric checks use `np.testing.assert_allclose` with stated tolerances.
- **Seam 1, `run_section` on hand-built multi-tick books and Bot files** (the vendor engine through bench, as the Round 4 engine and bench tests do). This is the main seam, because the Reach gate, Misses and Bursts only show up across ticks and through Fills:
  - Penny prices and oversized sizes on a Live Option and on Spot. A different `pos_limit` changes sizes. 0 breaches.
  - Non-Live books (all zero, one price with volume, settled 100/100 and 0/0) get no orders, and no price is outside [1, 99].
  - Level choice on a worked book picks the pair a hand calculation gives, including one where engine-order room changes the answer, and one where the reducing-side Take goes first.
  - Reach gate: Bot at L3 opens both levels after the 4 Probes. Bot at L1 keeps the gate at 0 and the Trader at Penny. A run of Misses steps the gate down. A Probe at the limit doesn't count.
  - Spot Burst: a Bot BUY of 150 triggers detection on the next tick, the sell Quote is pulled, Spot is bought to +L, the exit rests at a3 − 1 after the jump, and the position is flat at the cap. A calm order of 22 never triggers.
  - Burst Option Take: the Live Option is bought through its levels to +L and gets no further orders until Expiry.
  - Oversized kill switch: Quotes fall back to sizes within the room after 5 Live ticks of oversized Quotes with no Fills.
- **Seam 2, `Trader().run(state)` static checks** (as the Round 3 trader tests): imports only the standard library and `datamodel`, compiles under 3.11, one `Trader` class.
- **Bench on the real files**: numbers are reported, not asserted.
- **Prior art**: the Round 4 engine tests (hand-built books through `run_section`, worked cash and Position in comments), the Round 4 bench tests, and the Round 3 trader tests.
- `just check` after every change.

## Out of Scope

- Fair value (Black-Scholes-style digital pricing, σ, Expiry inference beyond the Live-tick count), the Fair-value guard (idea 28) and the Fair-value tilt (29). Level choice is on Mid.
- The full look-ahead planner over the Position (idea 9). It is built only if the Level-choice inventory penalty candidate leaves a measured gap over 1% to the FC.
- Learning Bot quantity beyond the constant 68 (ideas 8, 13, 14).
- Takes against Fair value, stale-book pick-offs, near-expiry sniping and holding into Expiry (30, 32, 41, 31, 43).
- Spot beyond Penny in calm periods (58, 59, 60), the ramp signal (53, 61), delta hedging (36), ladders (12) and start-of-tick Position games (18, 19).
- Non-integer prices, zero or negative prices, fractional quantities (67-69).
- A round-length constant for option_010's early Expiry.
- The last-Live-tick Take (ideas 40, 42): it needs the Strike-from-listing rule, worth 0.8k / 2.5k, and on a draw where that rule fails it Takes 80 Lots on the wrong side (about −7k an Option).
- Emailing the submission (Miles does it).

## Further Notes

- Due today, Wed 10 Dec 17:00 UK. The Penny baseline is ticketed first so that a benched file exists early.
- The limit (40 vs 80) and whether the scorer accepts oversized orders are unresolved. Both are handled by reading `pos_limit` and by the kill-switch candidate; every bench run reports both limits.
- Ceilings to compare against (in-sample / held-out, at 80):
  - Options FC 2.33M / 2.57M
  - Options greedy floor 2.07M / 2.30M
  - Options Penny 1.57M / 1.69M
  - Spot FC 43k / 45k
  - Spot directional Ceiling 118k / 117k (window: Burst + 10 ticks); about 142k / 157k with a 30-tick window (ticket 08's per-Burst column). Report capture against both: the council's ~146k a Half used the longer hold
  - Burst Option Take 6.5k / 17.3k

  At 40: Options FC 2.13M / 2.32M, Penny 1.52M / 1.64M.
- Tuned numbers (all in-sample only): the Miss window and threshold, the re-probe interval, the Spot jump threshold, the hold cap, and every risk-control parameter. Q = 68 and the Burst threshold 22 are measured facts from the analysis, not tuned.
