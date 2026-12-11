# 02: Shade Fills differ from "off" on real data

**What to build:** A test that a Shade variant can never silently run as "off". On the first N in-sample Round 2
ticks, a bench run with FX accounting shows the shipped Trader's Fill log differs from the Trader with the Shade at 0,
and the variance report's "shade 1/100" variant's Fill log differs from its "off". N is the smallest slice where EUR or
GBP passes 100 Lots, so the Shade actually moves a price. It is measured once and written as a literal with a one-line
reason. Spec: `.scratch/round-2-shade/spec.md`.

**Blocked by:** 01 (Shade in the Trader, with the report's "off" pinned).

**Status:** resolved

- [x] Shipped Trader vs Shade-at-0 Trader: Fill logs differ on the same N ticks
- [x] Report "shade 1/100" vs report "off": Fill logs differ on the same N ticks (catches a bench patch that stops
      taking effect)
- [x] The slice and its reason are written in the test (whole in-sample Half; smallest is 129 ticks), and it runs fast enough for `just check`
- [x] `just check` passes

**Done:** `test_shade_fills_differ_from_off_on_round_2` in `trading/tests/test_round_2_variance.py` runs the whole
in-sample Half (2,500 ticks, ~0.7s). The smallest slice where the Fills differ is 129 ticks: in the Shade-at-0 run
EUR reaches 100 Lots on the 112th tick, but a shaded Quote first fills differently on the 129th, and the test fails at
128. N was first set to 129. It was then raised to the whole Half for margin, because a change that only delayed the
first shaded Fill would otherwise fail the test. "off" is `variance_report.shade_off`, shared by the report and the
test, so the test checks the report's own off rather than a copy.
