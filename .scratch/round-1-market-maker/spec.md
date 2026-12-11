# Round 1 market-making Trader

Status: ready-for-agent

## Problem Statement

Round 1 (ANCHOR and WALK, position limit 40 per product) is due Thu 4 Dec 17:00 UK and is scored on new, unseen data generated the same way as the round's file. The baseline Trader compares every product against the hard-coded price 10000. On WALK (price about 1000) that makes it buy every tick, so it sits at +40 for 99.7% of ticks, and its held-out total PnL is only 189 (WALK -1560). Its ANCHOR profit is Takes against a hard-coded level, which would be punished if the level moved.

The analysis (round notes) shows where the money is: Bots trade every tick at fixed distances from the product's level (ANCHOR Bot buy at +1, sell at -1; WALK at Mid ±3), Markouts after a Fill are flat or explained by ANCHOR reverting to its centre, and Edge minus Markout holds in both Halves. A Quote at the Bot's price keeps about 1 per unit on ANCHOR and about 3 per unit on WALK. I need a Trader that captures this, keeps Position small, never passes 40, and holds no absolute price level, so that it keeps working on data where the level is different.

## Solution

A market-making Trader that, for each product on each tick:

- estimates Fair value as the Wall mid (halfway between the deepest bid and deepest ask the book shows), falling back to the Mid when either side shows fewer than three levels;
- Quotes a bid at floor(Fair value - k) and an ask at ceil(Fair value + k), with k = 1 for ANCHOR and k = 3 for WALK, so the Quotes sit exactly at the Bots' prices;
- on ANCHOR, Takes any book level strictly better than Fair value, up to the room left under the position limit;
- Skews Quote sizes by Position, so Fills tend to bring Position back toward zero, with each side's size capped so that Position stays within ±40 even if everything fills.

It is checked by shift tests (prices moved or mirrored, result identical), by edge-case tests, by tuning only on in-sample ticks, and by at most three logged held-out runs.

## User Stories

1. As a competitor, I want Fair value estimated at run time from the book on that tick, so that no absolute price level appears in the Trader.
2. As a competitor, I want Fair value to be the Wall mid, so that ANCHOR's Quotes stay at the Bots' prices on the 29% of ticks where the top of the book is off-centre.
3. As a competitor, I want Fair value to fall back to the Mid when either side of the book shows fewer than three levels, so that a thin book does not raise an error.
4. As a competitor, I want Fair value to need no memory between ticks, so that a simulator that rebuilds the Trader or drops its state cannot silently change its behaviour.
5. As a competitor, I want a bid Quote at floor(Fair value - k) and an ask Quote at ceil(Fair value + k), so that half-tick Fair values round away from Fair value consistently.
6. As a competitor, I want k = 1 for ANCHOR, so that my Quotes are at the ANCHOR Bots' prices and earn about 1 per unit.
7. As a competitor, I want k = 3 for WALK, so that I earn 3 per unit instead of 1 or 2 at the same fill probability.
8. As a competitor, I want each product's k recorded in the notes with the Bot price table it came from, so that the choice can be checked against the next round's data.
9. As a competitor, I want ANCHOR to Take any book ask strictly below Fair value and any book bid strictly above it, so that I keep the free Edge the baseline captured without hard-coding 10000.
10. As a competitor, I want each Take sized to the smaller of the volume shown at that price and the room left under the position limit, so that a Take never asks for more than can fill.
11. As a competitor, I want no Takes on WALK, so that I never cross its 8-wide spread at a loss.
12. As a competitor, I want bid size = clip(round(S - g·Position), 0, 40 - Position) and ask size = clip(round(S + g·Position), 0, 40 + Position), so that a long Position shrinks my bid and grows my ask, and vice versa.
13. As a competitor, I want separate S and g for each product, so that WALK, where holding Position is a random-walk bet, can Skew harder than ANCHOR, where holding Position has paid as the price reverts.
14. As a competitor, I want the Skew to be symmetric in Position, so that a mirrored market gives exactly mirrored Fills.
15. As a competitor, I want Take and Quote sizes together never able to move Position past ±40, so that the limit holds by construction and not only because the engine clips Fills.
16. As a competitor, I want S and g chosen by a small grid (S in {10, 20, 30, 40}, g in {S/40, 2S/40, 3S/40}) on in-sample ticks only, ranked by in-sample total PnL, with mean and max |Position| reported and near-ties going to the smaller Position, so that the tuning never sees held-out data.
17. As a competitor, I want the share of ticks on which the position limit stopped a Fill that would otherwise have happened (a Bot reached our Quote price but we showed less because of the limit), so that I know whether a Take at Fair value to unload Position is worth benching.
18. As a competitor, I want a Take at Fair value benched with and without, and kept only under the keep rule, if and only if that share is meaningful, so that zero-Edge trades are added only when they help.
19. As a competitor, I want an empty book side, a book with fewer than three levels, a tick with no Bot order, and the very first call all to run without an exception, so that the submission cannot crash on unseen data.
20. As a competitor, I want a product with an empty side skipped for that tick, so that I never Quote around a Fair value I cannot compute.
21. As a competitor, I want each call's work to be fixed in size, with nothing that grows with the tick count, so that the unknown per-iteration time limit is not a risk.
22. As a competitor, I want the Trader to import only the standard library and `Order` from `datamodel`, so that it runs in the organisers' environment.
23. As a competitor, I want the submitted Trader to be one standalone file with one `Trader` class, so that it meets the submission format.
24. As a competitor, I want a check that the Trader contains no price-level literals (such as 10000 or 1000), so that a hard-coded level cannot slip back in.
25. As a competitor, I want the Trader's PnL and per-tick Position on ANCHOR moved up by 50 to equal the unshifted run, so that I know the Fair value adapts to a level shift.
26. As a competitor, I want the same exact equality on WALK moved up by 500, so that WALK is tested for a level shift too.
27. As a competitor, I want WALK mirrored about 1000 (prices p become 2000 - p, bids and asks swapped, Bot buys and sells swapped) to give equal WALK PnL and Position negated on every tick, so that any buy/sell asymmetry in the Trader shows up.
28. As a competitor, I want ANCHOR moved up by 50 partway through a run to give a quote centre equal to the new Wall mid on the jump tick itself, so that I know there is no lag after a jump.
29. As a competitor, I want the jumped run's PnL to be at least 80% of the unshifted run's, and the PnL over the 20 ticks after the jump reported, so that I know what a jump costs.
30. As a competitor, I want every shift test run on in-sample ticks only, so that the shift tests do not look at held-out data.
31. As a competitor, I want 0 position-limit breaches asserted in every shift test and in both Halves of the bench, so that the limit is never at risk.
32. As a competitor, I want the bench result reported as in-sample and held-out total PnL, breaches, and max |Position| per product, so that every change is judged on the same numbers.
33. As a competitor, I want a change kept only if held-out total PnL does not fall and breaches stay 0 in both Halves, so that I follow the keep rule.
34. As a competitor, I want held-out runs capped at three, each logged in the round notes with its date and the configuration it tested, so that I do not tune on the held-out Half by repeated looks.
35. As a competitor, I want the final Trader's held-out total PnL to beat the baseline's 189, so that the submission is a real improvement.
36. As a competitor, I want each parameter's value (k, S, g per product, and whether Take at Fair value is on) and the reason for it written in the round notes, so that Round 2 can start from a recorded decision rather than a guess.
37. As a competitor, I want the in-sample tuning grid's results table in the round notes, so that the chosen S and g can be seen against their neighbours.
38. As a competitor, I want the PnL split into Spread capture and Inventory PnL per product for the final Trader, so that I can confirm the profit is Edge and not a Position bet.

## Implementation Decisions

- **Trader (the submission).** It replaces the baseline Round 1 Trader in the same file. It is one class whose `run(state)` returns a list of `Order`s and holds no state that changes its decisions between ticks. All constants are distances or sizes (k, S, g per product, and the position limit read from the state), never price levels.
- **Fair value.** Wall mid = (deepest bid shown + deepest ask shown) / 2, using the third level when both sides show three; otherwise the Mid. Measured on the round data: ANCHOR's Wall mid is 10000 on all 5000 ticks while its Mid differs on 29%; WALK's Wall mid equals its Mid on all 5000 ticks. Its weakness: it relies on the simulator's deep levels staying put; if they move on unseen data it becomes a noisier Mid but still follows the level.
- **Prices.** Bid = floor(Fair value - k), ask = ceil(Fair value + k). Orders carry whole-number prices, as `Order` validation requires.
- **Order of a product's orders.** Takes first (ANCHOR only), then Quotes. Quote sizes are computed from the Position the Takes would leave if they fill in full, so Takes and Quotes together cannot pass ±40.
- **Takes.** ANCHOR only, at book prices strictly better than Fair value. Each is sized to the smaller of the volume shown and the room left. A Take at Fair value (zero Edge, to unload Position) is off unless the limit-blocked share (story 17) is meaningful and the keep rule passes it.
- **Skew.** The linear form in story 12, with S and g per product. A side of size 0 is not sent.
- **Limit-blocked measurement.** Computed after a bench run from the per-tick trace plus the Bot file: on each tick, whether a Bot's price reached our Quote price on the side that adds to Position while the size we showed was cut by the room under the limit. Reported as a share of ticks per product and Half. In-sample decides whether Take at Fair value is benched.
- **Tuning.** In-sample ticks only (Round 1 ticks 1-2500). Grid as in story 16. One held-out look for the tuned Trader; a second only if Take at Fair value is benched; a third spare.
- **Bot source.** Bench and vendor main read Bot orders from the round's bots file and the engine adds no Bot logic, so shifting or mirroring both files moves the Bots with the book. The organisers' engine may differ; this cannot be checked here.
- **State between ticks.** Bench and vendor main create the Trader once per run, so instance attributes would persist, but the design does not rely on it.

## Testing Decisions

- A good test checks what the Trader does from outside: its orders, the Fills the vendor engine gives them, PnL, Position and breaches. It does not inspect internal helpers or intermediate values. Expected values come from worked examples or exact invariants (a whole-number price shift leaves cash plus Position × Mid unchanged; an exact mirror of a symmetric Trader gives equal PnL and negated Position), never recomputed the way the Trader computes them. Numeric checks use `np.testing.assert_allclose` with stated tolerances.
- **Seam 1: the bench's section runner** (runs the real Trader file through the vendor engine on any book and Bot data, with an optional per-tick trace). Used for:
  - the shift tests a, c and d on Round 1 in-sample ticks: ANCHOR +50 (PnL and per-tick Position equal, atol 1e-9), WALK mirrored about 1000 (WALK PnL equal, Position negated every tick), WALK +500 (PnL and per-tick Position equal);
  - shift test b's PnL floor: ANCHOR +50 from tick 1250, PnL at least 80% of unshifted, with the 20-tick PnL after the jump printed;
  - 0 breaches in every case;
  - small hand-made books worked by hand: Takes only strictly better than Fair value; Quotes at floor(fair - k) and ceil(fair + k); Skew sizes for given Positions; no order set that could move Position past ±40.
- **Seam 2: the Trader's `run` on a hand-built state**, only for inputs the vendor engine cannot survive or does not expose: an empty book side (the engine's mark-to-market fails on one), fewer than three levels, the first call, and shift test b's jump tick (the quote centre on the tick-1250 state equals the new Wall mid; the section runner does not record orders).
- A static check that the Trader file contains no price-level literals and imports only the standard library and `datamodel`.
- **Prior art:** the existing bench tests drive a Trader written to a temporary file through the section runner on two-tick hand-made books and assert PnL, max |Position|, breaches and the PnL split with `assert_allclose`. New tests follow that style and live in the repo's test path beside them.
- `just check` passes after every change.

## Out of Scope

- Rounds 2-4 and any FX accounting in the bench.
- Price-based Skew: the Bots trade at fixed prices, so moving a Quote inside the Bot's price lowers Edge without more Fills, and moving it outside loses every Fill.
- An EWMA (exponentially weighted moving average) or any other Fair value with memory.
- Using WALK's lag-1 autocorrelation (-0.12): the WALK Bots' price moves with the Mid, so it cannot change our Quote price.
- Shapes of Skew other than linear (dead zone, target band).
- Packaging the submission zip and emailing it.

## Further Notes

- Design agreed in a grilling session on 2026-12-03; glossary terms Fair value, Wall mid, Position and Skew were added then.
- Baseline numbers to beat: in-sample 1451, held-out 189, 0 breaches (round notes, Baseline Trader per Half).
- Risk: the Wall mid works because this simulator's deep book levels never move. If the organisers' engine builds its book or its Bots differently, none of the shift tests can catch it.
