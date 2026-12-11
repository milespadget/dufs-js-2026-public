# 05: Quote Fills and Markouts

**What to build:** The analysis shows what Quoting at each Offset earns per Pair, after Markout, in ticks and USD per Lot.

**Blocked by:** 03

**Status:** resolved

- [x] Offsets 1-5 in a per-Pair unit: 1 tick for non-JPY Pairs, 1 pip (100 ticks) for JPY Pairs.
- [x] Fills through the simulator's own matching via the shared quote-fill helper, no limit.
- [x] Fill probability, size, Edge per Pair, side, Offset and Half.
- [x] Markouts at t+1, t+5, t+10 and Edge - Markout(10), with findings verdicts.
- [x] Edge and Markout also in USD per Lot (Quote currency converted at the tick's USD-Pair Mids).
- [x] `just check` passes.

Done: `all_fills`, `quote_table`, `markout_section` copied from Round 1 into `round_2/analysis.py`, edited for six Pairs; each Pair runs alone through `quote_fills` at Offset × its price unit; `usd_per_tick_lot` (tested by hand: 10 USD, 12.5 USD, 1/15 USD per tick per Lot) converts at each Fill's tick; `figures/markouts.png`. Markouts against the Mid only (the ANCHOR Half-mean reference is gone). 447 tests, 80 hold. Offset 1 fills about 8-28% of ticks per side (GBP_JPY highest), about 8-10 Lots; Edge 1.5 ticks (15 USD/Lot) on EUR_USD and GBP_USD, 1.48 (18.7 USD) on EUR_GBP, 100.5 ticks (6.7 USD) on JPY Pairs. USD Pairs never fill at Offset 5. Keep holds positive only on USD_JPY Offsets 1-2 (about 6.4-7.4 USD and 12.8-14.7 USD per Lot). GBP_JPY Offsets 1-2 are adversely selected on both sides at h=1 and h=5 (plus sell Offset 3 at h=5), matching its predictive Bot flow; EUR_JPY sell Offset 1 too at h=1 (103 / 153 ticks). EUR_GBP Offsets 2-5 (both sides) and EUR_JPY sell Offsets 4-5 lose about 210-290 USD per Lot after 10 ticks: those Fills land on the displaced thin best levels where the Mid is a poor reference, so read them against Fair value in ticket 06. The Markouts table's Fills column counts every Fill; each horizon drops Fills whose t+h is past the Half.
