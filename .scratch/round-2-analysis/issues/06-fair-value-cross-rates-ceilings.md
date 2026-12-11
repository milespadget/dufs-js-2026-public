# 06: Fair value, Cross rates and Ceilings

**What to build:** The analysis picks a Fair value per Pair, measures crosses against their Cross rates, measures triangle arbitrage at tradeable prices, and reports a Ceiling per tactic per Pair per Half in ticks and USD. Spec seam 2: one per-tick Ceiling function.

**Blocked by:** 03

**Status:** resolved

- [x] Per-tick Ceiling function: input six books, Bot orders, a Fair value choice; output per Pair the Ceiling per tactic (market making, taking/arbitrage including triangle legs, directional) in ticks and USD.
- [x] Tests on hand-worked books: a Bot buy above Fair value (market making), an ask below Fair value (taking), a triangle with a known USD round-trip profit at bid/ask, a triangle that looks profitable at Mids but not at bid/ask, a JPY Pair for USD conversion.
- [x] Fair value candidates (Mid, Wall mid, Cross rate for crosses) compared per Pair and Half by how well each predicts the Mid move over 1, 5, 10 ticks.
- [x] Each cross's direct price minus Cross rate: mean, sd, extremes, autocorrelation, ADF, per Half.
- [x] Triangle arbitrage per triangle, direction and Half: ticks with a profit, size, volume all legs allow, USD total, Lot-rounding residual.
- [x] Ceiling tables per tactic per Pair per Half, in ticks and USD, plus USD totals per Half. Directional marked scale only.
- [x] `just check` passes.

Done: `tick_ceiling(books, bots, fair, fair_next)` in `round_2/analysis.py` returns rows (name, tactic, ticks, usd, lots, residual_usd): market making and taking against Fair value, directional at the per-Pair limit (Base, and Quote at Fair value), triangle per currency cycle at best bids/asks with the Lot-rounding residual; tested on six hand-worked books (60 USD Bot buy, 130 USD takes, 20 USD on USD_JPY, 6,050 USD triangle with 18,757.5 USD residual, a mid-only triangle at 0, 909,000 / 4,400 USD directional). 480 tests, 95 hold. Cross rate is the best Fair value on EUR_GBP and EUR_JPY (RMSE lowest at h=1/5/10, slope about 1.0 in both Halves: the Mid moves all the way to the Cross rate within one tick); Wall mid equals the Mid on the USD Pairs and GBP_JPY; GBP_JPY's Cross rate predicts nothing (slope about 0). Each cross minus its Cross rate is white noise around 0 (lag-1 ACF about 0, ADF coef about -1; sd 3.5 ticks EUR_GBP, 650 EUR_JPY, 43 GBP_JPY). Triangles profit on 23-71 ticks per cycle and Half, about 2 Lots and 440-465 USD each, 10-32k USD per cycle per Half, on the displaced thin cross levels; never through GBP_JPY with USD; Lot rounding leaves 18-34k USD open per trade, so whole-Lot execution matters. Ceilings (USD, in-sample / held-out): market making 768k / 802k (GBP_JPY 300k / 305k largest), taking 65k / 70k (EUR_GBP and EUR_JPY only), triangles 109k / 118k, directional 690M / 719M scale only. The JPY limit caps USD_JPY at 66 Lots. Triangles are reported per currency cycle in USD, not split across their three Pairs and with no tick figure. Best levels only for triangles. No limit on market making, taking or triangles: a tick uses at most 30 Lots of a Pair against at least 52 the limit allows.
