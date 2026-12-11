# Round 2: build the Shade into the Trader (EUR_USD, GBP_USD, 1 tick per 100 Lots)

Status: ready-for-agent

## Problem Statement

Ticket 10 (round-2-strategy) priced two ways to cut EUR and GBP Balance variance and adopted **Shade 1 tick per 100
Lots on EUR_USD and GBP_USD** under CLAUDE.md's keep rule for risk controls. It takes slot 1 of the Round 2 parameter
budget. The Shade so far exists only as a scratch subclass inside the variance report: `trader.py`, the file that
gets submitted, still runs v1 with no inventory control. Its Inventory PnL sd is 279k / 102k USD, and its 5th
percentile of total PnL is -434k in-sample.

Three risks come with moving it into the Trader:
- **It drifts from what was priced.** If the built Shade differs from the ticket 10 variant in any way, even Lot
  sizing, its Fills differ and the ticket 10 numbers no longer describe the Trader we submit.
- **A variant silently runs as "off".** The report swaps the Trader in by patching bench. If that patch or a class
  constant stops taking effect, every "variant" quietly reproduces "off" and the table still looks plausible.
- **The report's baseline moves.** The variance report's "off" is whatever `trader.py` does. Once the Shade is in
  `trader.py`, "off" becomes the Shade, every row shifts, and nothing fails.

Ticket 09 (organiser-runner check and final numbers) is open and checks the *final* Trader, so it must wait for this.

## Solution

- **The Trader** gets the Shade as a class constant, Lots of Balance per tick of Shade: 100 when shipped, 0 for off.
  It applies the Shade exactly as ticket 10's variant did, so its Fills equal the "shade 1/100" variant's on every tick.
- **The variance report** pins "off" to the Trader with the Shade set to 0, so the ticket 10 table reproduces unchanged.
  It adds a row for the Trader as shipped and asserts that row equals "shade 1/100" to the dollar.
- **The tests** prove a Shade variant's Fills differ from off's on the same real data, both for the Trader's constant
  and for the report's variant.
- **Bench** confirms the shipped Trader's in-sample and held-out USD PnL, max |Balance| and breaches per currency, and
  capture %. The Round 2 notes get one Bench runs row.

## User Stories

1. As the trader author, I want the Shade in the submitted Trader, so that the score on unseen data carries the
   variance cut ticket 10 measured.
2. As the trader author, I want the Shade to move only the Quote on the side that would grow |Balance|, so that Fills
   that shrink the Balance are never made less likely.
3. As the trader author, I want the Shade size to be floor(|Balance| / (Lot size × Lots per tick)) ticks, so that it
   matches the glossary's Shade and ticket 10's definition exactly.
4. As the trader author, I want the Shade to read the Base currency's Balance (EUR for EUR_USD, GBP for GBP_USD), so
   that a Balance built on the crosses is also shaded on the USD Pair.
5. As the trader author, I want a long Balance to shade only the bid down and a short Balance only the ask up, so
   that the direction can never invert.
6. As the trader author, I want a Balance under one Shade step (under 100 Lots) to leave both Quotes one tick inside
   the book, so that the Shade costs nothing while Balances are small.
7. As the trader author, I want a zero Balance to leave both Quotes unchanged, so that a flat book quotes exactly
   like v1.
8. As the trader author, I want Takes left unchanged, so that cross Takes keep their 95-100% capture.
9. As the trader author, I want EUR_GBP and EUR_JPY Quotes left unchanged, so that the change is exactly the setting
   that was priced.
10. As the trader author, I want USD_JPY Quotes left at the 1-pip Offset, so that ticket 06's decision stands.
11. As the trader author, I want Quote Lots sized at the unshaded price, so that Fills match ticket 10's variant to
    the dollar rather than "close".
12. As the trader author, I want the Lots per tick as a class constant beside the USD_JPY Offset, with 0 meaning off,
    so that off is a one-line subclass and no copy of the Trader exists.
13. As the trader author, I want a comment on the constant naming ticket 10 and budget slot 1, so that whoever reads
    the Trader knows it is a fitted number and where its evidence is.
14. As the trader author, I want the Trader to stay one standalone file importing only `Order` and the standard
    library, so that it still submits.
15. As the trader author, I want `run()` to stay constant-time per tick, so that it fits the unknown time limit.
16. As the trader author, I want a test that the Trader's Fills with the Shade on differ from its Fills with the Shade
    off on the same real Round 2 ticks, so that the constant can't silently stop taking effect.
17. As the trader author, I want the same test to show the variance report's "shade 1/100" Fills differ from its
    "off", so that the report's bench patch can't silently run every variant as off.
18. As the trader author, I want that test to use the smallest slice of in-sample ticks where EUR or GBP passes 100
    Lots, so that the Shade actually moves a price and the test stays fast.
19. As the trader author, I want hand-built State tests of the shaded price on each side, below and above one step and
    for long and short Balances, so that the rule is pinned by worked examples.
20. As the trader author, I want a hand-built test that the shaded Quote's Lots equal the unshaded Quote's Lots, so
    that Q2's sizing decision is enforced.
21. As the trader author, I want a hand-built test that the Shade set to 0 gives v1's Orders exactly, so that off
    really is v1.
22. As the analyst, I want the variance report's "off" pinned to the Trader with the Shade at 0, so that the ticket 10
    table reproduces after the change.
23. As the analyst, I want a report row for the Trader as shipped, so that the submitted file is measured, not a
    scratch variant.
24. As the analyst, I want the report to assert the shipped row equals "shade 1/100" (Edge, mark term, realised total,
    Inventory PnL sd, 5th and 95th percentiles), so that drift fails loudly.
25. As the analyst, I want the confirmation run to reproduce ticket 10's numbers: Edge given up 7,815 / 5,535,
    Inventory PnL sd 73,598 / 62,593, 5th percentile +107,624 / +205,242 and realised total +236,027 / +419,605 USD,
    so that the adopted setting is the one built.
26. As the analyst, I want a bench run with attribution on the shipped Trader reporting in-sample and held-out
    `total_pnl`, max |Balance| and breaches per currency, and capture %, so that CLAUDE.md's reporting rule is met.
27. As the analyst, I want 0 breaches in every currency in both Halves, so that the change counts at all.
28. As the analyst, I want the Round 2 notes' Bench runs table to gain one "v2 Shade 1/100" row, so that the history
    of Trader versions stays in one place.
29. As the analyst, I want one line beside that row saying held-out falls 11,105 USD against v1, as ticket 10
    predicted, and that the keep rule for risk controls accepts it, so that nobody reads the fall as a failed gate.
30. As the analyst, I want the parameter budget table left as it is, so that slot 1 is not logged twice.
31. As the person running ticket 09, I want it blocked by this work, so that its final numbers and organiser-runner
    check are run on the shaded Trader.
32. As the trader author, I want `just check` to pass, so that lint, format, types and tests hold.

## Implementation Decisions

- **Trader.** A new class constant on `Trader`, Lots of Balance per tick of Shade: 100 shipped, 0 off. In the Quote
  loop, for EUR_USD and GBP_USD only, Lots are worked out first at the unshaded inside price, then that side's price
  moves floor(|Balance| / (Lot size × constant)) ticks away from Fair value. Only the side whose Fill would grow |Balance|
  of the Base currency moves. With 0 the step is skipped. No other Pair, no Take, no ordering change.
- **Equivalence target.** The Trader's Orders must equal those of ticket 10's control applied to v1 with Shade 100 and
  no cap: same price, same Lots, on every tick. An inside Quote is never at or through the book, so the control's Take
  pass-through never applied to these Quotes and needs no counterpart in the Trader. The floor uses the same arithmetic
  as the control, so float Balances give the same step.
- **Variance report.** The base Trader becomes a subclass of the imported Trader with the Shade at 0. Every variant,
  including cap and Shade, is built on that base, so the ticket 10 table is unchanged. A new "trader.py (shipped)" row
  runs the imported Trader as it is. The report asserts that row's Edge, mark term, realised total, Inventory PnL sd and
  5th and 95th percentiles equal the "shade 1/100" row (tight absolute tolerance).
- **Bench.** Unchanged. The confirmation uses the existing `--fx --attribution` run.
- **Parameter budget.** Slot 1 is already logged by ticket 10. No new entry.
- **Ticket 09** gets this work on its **Blocked by** line.

## Testing Decisions

- A good test drives external behaviour only: Orders out of `Trader().run(state)`, or Fills out of a bench run. It
  does not inspect private helpers. Expected values are hand-worked literals (CLAUDE.md), not recomputed the way the
  code does it.
- **Seam 1, `Trader().run(state)` on hand-built FX States.** Prior art: the round 2 Trader tests (hand-built books with
  5-tick spreads, worked Lot sizes in comments). Cases:
  - long EUR over one step shades only the EUR_USD bid;
  - short GBP shades only the GBP_USD ask;
  - a Balance under one step changes nothing;
  - the step count floors (for example 250 Lots: 2 ticks);
  - shaded Lots equal unshaded Lots;
  - crosses and USD_JPY are unchanged under a large Balance;
  - the Shade at 0 gives v1's Orders.
- **Seam 2, bench `run_section` with FX accounting on the first N in-sample Round 2 ticks.** N is the smallest slice
  where the Shade moves a price (EUR or GBP over 100 Lots), measured once and written as a literal with a one-line
  reason. Two assertions:
  - the shipped Trader's Fill log differs from the Shade-at-0 subclass's;
  - the variance report's "shade 1/100" variant's Fill log differs from its "off".

  Prior art: the bench tests and the variance report's use of `run_section`.
- **Seam 3, the variance report's runtime assert** that the shipped row equals "shade 1/100". It is run by hand as the
  confirmation, not in `just check`: both Halves with 1,000 bootstrap draws are too slow for the suite.
- The existing variance tests (bootstrap, cap, Shade control) stay as they are.

## Out of Scope

- Ticket 09: final numbers write-up, capture % per tactic in the notes, organiser-runner check, zip and email.
- Retuning the Shade or adding it to other Pairs (crosses, USD_JPY), Skew, Hedge or a Balance cap.
- Any change to bench.
- Any commit (the user commits).

## Further Notes

- Held-out realised PnL is expected to fall by about 11,105 USD against v1 (+419,605 against +430,710): 5,535 of Edge
  given up and 5,570 of Inventory PnL noise. Under the keep rule for risk controls, that is not the test.
- Ticket 10 records the setting's evidence: "Variance price of a Balance cap and a Shade on EUR and GBP (ticket 10)"
  in the Round 2 notes, and budget table slot 1.
- Round 2 is due Sat 6 Dec 17:00 UK.
