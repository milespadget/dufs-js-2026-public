# 01: Shade in the Trader, with the report's "off" pinned

**What to build:** The Round 2 Trader Shades its EUR_USD and GBP_USD Quotes by 1 tick per 100 Lots of Balance
(ticket 10, parameter budget slot 1), as a class constant beside the USD_JPY Offset: 100 shipped, 0 for off. Only the
Quote on the side whose Fill would grow |Balance| of the Base currency (EUR for EUR_USD, GBP for GBP_USD) moves away
from Fair value, by floor(|Balance| / (Lot size × constant)) ticks. Lots are sized at the unshaded price, so the
Trader's Orders equal ticket 10's "shade 1/100" variant on every tick. Crosses, USD_JPY and Takes are unchanged.

In the same change, the variance report's "off" (and the base every cap and Shade variant is built on) becomes the
Trader with the Shade at 0, so the ticket 10 table does not silently shift. Spec: `.scratch/round-2-shade/spec.md`.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Hand-built State tests through the Trader's run, with hand-worked literals: a long EUR Balance over one step
      Shades only the EUR_USD bid; a short GBP Balance Shades only the GBP_USD ask; under one step changes nothing; the
      step count floors (for example 250 Lots: 2 ticks); shaded Lots equal unshaded Lots; crosses and USD_JPY are unchanged
      under a large Balance; the Shade at 0 gives v1's Orders
- [x] The constant carries a one-line comment naming ticket 10 and budget slot 1
- [x] The variance report's "off" and its variants' base are the Trader with the Shade at 0
- [x] The Trader stays one standalone file: `Order` and the standard library only, constant-time `run()`
- [x] `just check` passes
