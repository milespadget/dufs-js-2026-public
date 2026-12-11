## Summary (round-2-analysis stop point)

Hand-written from the generated block below (`just analyse 2`); every pair of numbers is in-sample / held-out.
557 tests, 103 hold in both Halves. No strategy yet.

### Per Pair

| Pair | behaviour | Fair value | tactics the evidence supports |
|---|---|---|---|
| EUR_USD | Random walk: lag-1 ACF +0.018 / -0.029, VR(10) 1.01 / 0.85 (no z beyond 2.4), no drift (t -0.8 / 0.5). Spread always 5 ticks, Mid = Wall mid on every tick | Mid | **Market making.** Bot Lots inside the spread 99.7%, Edge +0.63 / +0.67 ticks (t 27 / 29). Quoting 1 tick off the Mid fills 0.11 / 0.12 of ticks at 15 USD/Lot. Keep after 10 ticks +7.8 / +18.5 USD (buy) and +22.3 / +14.7 (sell), positive but not holding (t < 2 in one Half). No taking (Ceiling 0) |
| GBP_USD | Same as EUR_USD: lag-1 -0.013 / -0.034, no drift (t -1.1 / 0.4), spread 5, Mid = Wall mid | Mid | **Market making.** Edge +0.68 / +0.64 ticks (t 27 / 26). Offset-1 keep +8.3 / +14.6 (buy) and +15.2 / +15.6 (sell) USD/Lot, not holding. No taking |
| USD_JPY | Moves in 1-pip steps only. Slight reversal: lag-1 -0.102 / -0.096. Spread 453 ticks, Mid = Wall mid | Mid | **Market making, the only Pair where quoting holds after Markouts.** Keep at Offset 1 pip is +7.4 / +6.5 USD/Lot (buy) and +6.6 / +6.4 (sell). At Offset 2 pips it is +14.7 / +12.8 and +14.2 / +12.8. Edge of reachable Bot Lots +88 / +94 ticks (t 28 / 31). No taking |
| EUR_GBP | Cross rate plus white noise: Mid minus Cross rate has sd 3.5 / 3.7 ticks, lag-1 ACF 0.00, ADF coef -1.06 / -1.00. Thin 2-Lot best levels sit about 26 ticks off on 1-2% of ticks; the Mid jumps to them and snaps back (lag-1 ACF -0.443 / -0.445, jump reversal +0.47 / +0.49) | Cross rate (RMSE h=1 3.84 / 4.09 vs Mid 5.17 / 5.51; slope 0.98 / 1.00) | **Taking** the displaced thin levels against the Cross rate: 33.5k / 36.5k USD. **Market making** at Offset 1: 18.8 USD/Lot Edge, keep +2 to +8 USD not holding. Same-tick Edge only +0.18 / +0.20 ticks (t 2.1 / 2.2). Offsets 2-5 fill only on displaced levels and lose 210-290 USD/Lot |
| EUR_JPY | Same shape as EUR_GBP: deviation from the Cross rate sd 634 / 657 ticks (about 1x its 650-tick spread), ADF coef -1.00 / -0.97. Thin levels about 46 pips off, lag-1 -0.470 / -0.473, jump reversal +0.50 / +0.51 | Cross rate (RMSE h=1 681 / 704 vs Mid 923 / 968; slope 0.99 / 1.01) | **Taking** displaced levels: 31.0k / 33.5k USD. **Market making** Edge +52 / +60 ticks (t 3.8 / 4.8), +3.5 / +4.0 USD/Lot. Offset-1 sell is adversely selected at h=1 (103 / 153 ticks); sell Offsets 4-5 lose about 230 USD/Lot |
| GBP_JPY | Follows GBP_USD x USD_JPY at lag 0 (corr with the Cross rate change 0.965 / 0.967, deviation sd 43 ticks, a tenth of its 456-458 spread, never pulled toward the Cross rate: slope -0.01 / 0.02). Random walk (lag-1 +0.024 / -0.013). Bot flow predicts the next Mid change (+5.2 / +5.5 ticks per Lot, t 8.7 / 8.8) and clusters (runs z -4.3 / -4.0) | Mid | **Market making, with the largest Ceiling but adversely selected.** Bots cross the Mid by about 2 pips. Reachable Edge +150 / +145 ticks (t 67 / 61), 10.0 / 9.6 USD/Lot. But Offset 1-2 fills mark out against us (M5 +187 / +143 ticks buy, +169 / +205 sell) and keep is about 0 or negative. **Directional** from Bot flow is possible in principle (R^2 0.03 / 0.03). No taking |

### Opportunity checklist

| item | verdict |
|---|---|
| Stable / drifting assets | absent: no drift t above 1.1 in either Half on any Pair |
| Wide fills | absent: 0 empty book sides. Thin levels only on EUR_GBP / EUR_JPY, and Bots facing them trade no further from Fair value |
| Predictable Bots | absent: 18 periodicity tests, 18 across-Half and 45 across-Pair tests, none hold |
| Mean reversion to a fixed level | absent: no ADF holds. Held-out mean Mid shifts 1-4 in-sample sds. Crosses revert to their Cross rate instead |
| Options | absent: only the 6 Pairs |
| Named counterparties | absent: the Bot file has no buyer or seller IDs |
| Product groups | found: GBP_JPY = GBP_USD x USD_JPY (product ratio 0.063 / 0.083). EUR_GBP / EUR_JPY jumps snap back about halfway within 5 ticks |
| Triangle arbitrage | found, small: 23-71 ticks per cycle per Half, about 2 Lots at about 450 USD each. Only cycles that use EUR_GBP or EUR_JPY pay (the displaced levels); the GBP_JPY cycles never do. Lot rounding leaves about 19-34k USD of open Balance per trade |
| Market making | found on all 6 Pairs (same-tick Edge holds). After Markouts, keep holds only on USD_JPY |

### Ceilings (USD per Half, against the chosen Fair value)

| Pair | MM | taking | directional (scale only) |
|---|---|---|---|
| EUR_USD | 97,935 / 104,900 | 0 / 0 | 191M / 200M |
| GBP_USD | 108,950 / 111,775 | 0 / 0 | 171M / 180M |
| USD_JPY | 81,622 / 85,912 | 0 / 0 | 0.37M / 0.35M |
| EUR_GBP | 91,728 / 99,810 | 33,498 / 36,464 | 326M / 337M |
| EUR_JPY | 87,894 / 94,273 | 31,047 / 33,496 | 1.42M / 1.49M |
| GBP_JPY | 299,839 / 305,369 | 0 / 0 | 1.21M / 1.26M |
| **total** | **767,968 / 802,039** | **64,545 / 69,960** | **690M / 719M** |

- Triangles: 109,035 / 117,849.
- Round total, MM + taking + triangle: **941,548 / 989,848 USD**. This is loose: triangles reuse the book levels the takes count, and MM ignores limits and Markouts.
- Directional is perfect foresight at the 1,000M-unit limit. It is tiny on the JPY Pairs because 1,000M JPY is only about 6.7M USD.
- Baseline, the simulator's example FX algo: -5,108 / +233,259 USD (-0.7% / 29.1% of the MM Ceiling), 0 breaches. It drives the JPY Balance to the limit (999.7M / 999.9M), so inventory control on JPY is the first gap to close.

### Parameter budget (Round 2): cap 2

- **Structural (free):** a choice fixed by a rule in the data or mechanics, such as "only one tick inside ever fills" or "Offset 2 if the JPY limit binds". Zero-parameter rules that cannot lose keep the simple test: held-out PnL does not fall (Round 1 lesson 1).
- **Fitted (uses budget):** any choice made by comparing results, discrete ones included (USD_JPY 1 vs 2 pips on PnL alone), plus any Fair value window or decay. Kept only if the in-sample gain is clearly bigger than the noise between Halves *and* held-out PnL does not fall.
- Skew, Shade and Hedge each start off. Each is built only if gap attribution shows Limit-blocked Edge larger than that tool's measured cost.

| # | parameter | gap it closes | in-sample effect | held-out effect |
|---|---|---|---|---|
| 1 | Shade 1 tick per 100 Lots of Balance, EUR_USD and GBP_USD, side that grows \|Balance\| only (ticket 10) | EUR and GBP Inventory PnL variance | Edge -7,815 (2.6%); Inventory PnL sd 279k → 74k; 5th pct -434,493 → +107,624 | Edge -5,535 (1.7%); Inventory PnL sd 102k → 63k; 5th pct +136,176 → +205,242; realised total -11,105 |

Structural choices made (no budget used):

- USD_JPY Offset 1 pip (ticket 06): Offset 2 was proposed by the rule and rejected by the held-out gate. See
  "USD_JPY Offset 1 vs 2 under the real limit (ticket 06)".

### Bench runs

`just bench --round 2 --fx --algo <file>`, USD PnL in-sample / held-out, max |Balance| per currency, breaches per currency.

| run | Trader | in-sample USD | held-out USD | max \|Balance\| in-sample | max \|Balance\| held-out | breaches |
|---|---|---|---|---|---|---|
| v0 tracer (ticket 03) | EUR_USD, GBP_USD one tick inside; USD_JPY Offset 1 pip; size 2 × limit (clipped); no GBP_JPY or crosses; no Skew, Shade or Hedge | -30,415 | +340,540 | USD 64.8M, EUR 33.4M, GBP 23.9M, JPY 991.2M | USD 31.2M, EUR 21.9M, GBP 28.5M, JPY 995.3M | 0 in every currency, both Halves |
| v1 crosses (ticket 04) | v0 plus EUR_GBP and EUR_JPY: Fair value the Cross rate from the same tick's USD-Pair Mids; every level strictly better Taken at full size; Quotes one tick inside, never at or through the Cross rate; Takes first (no JPY room used first, then Edge per unit of JPY room), Quotes last | +79,392 | +430,710 | USD 66.9M, EUR 42.3M, GBP 21.5M, JPY 998.5M | USD 22.9M, EUR 26.4M, GBP 32.7M, JPY 999.9M | 0 in every currency, both Halves |
| v1, USD_JPY Offset 2 (ticket 06, rejected) | v1 with `OFFSET_PIPS = 2` | +79,869 | +428,794 | JPY 999.9M | JPY 999.1M | 0 in every currency, both Halves |
| v2 Shade 1/100 (round-2-shade 03) | v1 plus Shade 1 tick per 100 Lots of Base Balance on EUR_USD and GBP_USD (`SHADE_LOTS = 100`), only the side that grows \|Balance\| moves, Lots sized at the unshaded price | +236,027 | +419,605 | USD 32.0M, EUR 15.1M, GBP 12.6M, JPY 998.5M | USD 20.2M, EUR 12.0M, GBP 13.0M, JPY 999.9M | 0 in every currency, both Halves |

- Capture of the MM Ceiling on the three quoted Pairs (288,507 / 302,587): -10.5% / 112.5%. Of the total MM Ceiling (767,968 / 802,039): -4.0% / 42.5%.
- Held-out PnL above its own Pairs' Ceiling, and a 371k swing between Halves, mean most of this PnL is not Edge: EUR and GBP Balances reach 20-33M units. The gap is not attributed yet. The FX attribution (ticket 01) splits it into Edge, Inventory PnL per currency and Limit-blocked Edge before anything is tuned.
- JPY reaches 99% of its limit in both Halves without GBP_JPY or the crosses, so the limit probably binds on USD_JPY alone (ticket 02 measures this, and ticket 06 uses it).
- v2 Shade 1/100: held-out falls 11,105 USD against v1 (+419,605 against +430,710), as ticket 10 predicted: 5,535 of Edge given up and 5,570 of Inventory PnL noise. The keep rule for risk controls accepts it (Edge given up within the cap, Inventory PnL sd and 5th percentile improve on held-out), so realised held-out PnL is not the test. `--attribution`, USD in-sample / held-out: Edge 288,100 / 316,078 (v1 295,916 / 321,613), mark term 0 / 0; EUR_USD Quote capture 61.8% / 65.1% (v1 66.7% / 67.4%), GBP_USD Quote 62.4% / 63.2% (v1 65.2% / 66.0%); every other Pair and tactic equals v1 to the dollar. Part of the Edge given up shows as book priority on the shaded Pairs, 4,375 / 3,400 USD (v1 0): a shaded Quote can sit at or behind the book's best. The full split is in "EUR_USD and GBP_USD Quote gap, and the achievable Ceiling" below. Inventory PnL EUR +1,340 / -5,060, GBP -54,636 / +104,178, JPY +1,223 / +4,410. `variance_report` reproduces ticket 10's table unchanged, and its "trader.py (shipped)" row equals "shade 1/100".

Ticket 04 (v1), split by `just bench --round 2 --fx --attribution` (ticket 02's bench, still uncommitted when this ran), USD in-sample / held-out:

- vs v0: +109,807 / +90,170. Both Halves rise and breaches stay 0, so the change counts.
- Edge 295,916 / 321,613; Inventory PnL EUR -123,100 / -136,520, GBP -94,646 / +241,208, JPY +1,223 / +4,410. These sum to the totals, and the Inventory PnL is variance.
- Cross Takes: EUR_GBP 33,498 / 36,464 (100% / 100% of the taking Ceiling), EUR_JPY 29,467 / 32,449 (94.9% / 96.9%). Against the triangle Ceiling, cross Takes capture 57.7% / 58.5%.
- Cross Quotes: EUR_GBP 52,686 / 60,295 (57.4% / 60.4% of the MM Ceiling), EUR_JPY 9,719 / 12,527 (11.1% / 13.3%).
- USD-Pair Quotes: EUR_USD 66.7% / 67.4%, GBP_USD 65.2% / 66.0%, USD_JPY 41.9% / 41.1%.
- Limit-blocked Edge on Quotes: 2,796 / 3,576 in total, on USD_JPY and EUR_JPY.
- The EUR_JPY Take gap of 5.1% / 3.1% (1,580 / 1,047 USD) is attributed in ticket 05 below: Takes clipped by the JPY limit.

### v1 attribution and the GBP_JPY decision (ticket 05)

`just bench --round 2 --fx --attribution --algo trading/rounds/round_2/trader.py` on v1, USD in-sample / held-out:
**+79,392 / +430,710**, 0 breaches in every currency in both Halves. No parameter added.

The Quote gap split comes from a scratch pass over the Bot file with v1's Quote prices at unlimited size, outside
bench. It reconciles exactly with bench: Edge + Limit-blocked + priority equals that pass's "Edge at our price" on
every Pair and Half. So for each quoted Pair, Ceiling = Edge + missed + overshoot + Limit-blocked + priority, with
nothing left over:

- **missed** (Quote price): positive-Edge Bot Lots priced short of our Quote, so they never reach it.
- **overshoot** (Quote price): Bot Lots that reach our Quote and would have paid more. We fill at our price.
- **Limit-blocked**: Bot Lots the JPY limit clipped.
- **priority**: Bot Lots the book ahead of us took.

| Half | Pair / tactic | Edge | Ceiling | capture | gap | missed (Lots) | overshoot | Limit-blocked (Lots) | priority |
|---|---|---|---|---|---|---|---|---|---|
| in-sample | EUR_USD Quote | 65,325 | 97,935 | 66.7% | 32,610 | 21,930 (4,386) | 10,680 | 0 | 0 |
| in-sample | GBP_USD Quote | 71,040 | 108,950 | 65.2% | 37,910 | 19,250 (3,850) | 18,660 | 0 | 0 |
| in-sample | USD_JPY Quote | 34,179 | 81,622 | 41.9% | 47,443 | 9,337 (2,818) | 36,144 | 1,962 (293) | 0 |
| in-sample | EUR_GBP Quote | 52,686 | 91,728 | 57.4% | 39,042 | 33,859 (4,600) | 5,182 | 0 | 0 |
| in-sample | EUR_JPY Quote | 9,719 | 87,894 | 11.1% | 78,175 | 74,944 (7,860) | 2,396 | 834 (40) | 0.03 (2) |
| in-sample | GBP_JPY Quote | 0 | 299,839 | 0% | 299,839 | not quoted by design (spec story 21: keep at Offsets 1-2 about 0 to -8 USD/Lot) | | | |
| held-out | EUR_USD Quote | 70,710 | 104,900 | 67.4% | 34,190 | 21,670 (4,334) | 12,520 | 0 | 0 |
| held-out | GBP_USD Quote | 73,815 | 111,775 | 66.0% | 37,960 | 18,980 (3,796) | 18,980 | 0 | 0 |
| held-out | USD_JPY Quote | 35,353 | 85,912 | 41.1% | 50,559 | 10,862 (3,058) | 37,275 | 2,421 (362) | 0 |
| held-out | EUR_GBP Quote | 60,295 | 99,810 | 60.4% | 39,515 | 33,601 (4,673) | 5,915 | 0 | 0 |
| held-out | EUR_JPY Quote | 12,527 | 94,273 | 13.3% | 81,746 | 76,728 (7,582) | 3,864 | 1,154 (60) | 0.11 (2) |
| held-out | GBP_JPY Quote | 0 | 305,369 | 0% | 305,369 | not quoted by design | | | |

Takes, each tactic on its own:

| Half | Pair / tactic | Edge | Ceiling | capture | gap and cause |
|---|---|---|---|---|---|
| in-sample | EUR_GBP Take | 33,498 | 33,498 | 100% | none |
| in-sample | EUR_JPY Take | 29,467 | 31,047 | 94.9% | 1,580: Limit-blocked, 6 Lots the JPY limit clipped (buy 2 / 531 USD, sell 4 / 1,048) |
| in-sample | cross Takes vs triangle | 62,965 | 109,035 | 57.7% | 46,070: Ceiling double count. Each displaced cross level sits in two cycles (an EUR_GBP bid in EUR>GBP>JPY and USD>EUR>GBP), and the triangle Ceiling sums them. The taking Ceiling counts each level once, and against it cross Takes capture 97.6% |
| held-out | EUR_GBP Take | 36,464 | 36,464 | 100% | none |
| held-out | EUR_JPY Take | 32,449 | 33,496 | 96.9% | 1,047: Limit-blocked, 4 Lots (buy 2 / 529, sell 2 / 517) |
| held-out | cross Takes vs triangle | 68,913 | 117,849 | 58.5% | 48,936: same double count; 98.5% of the taking Ceiling |

The Take clipping comes from a scratch wrap of the simulator's limit check during Takes, and it sums to the EUR_JPY
Take gap to the dollar.

**PnL split.** Edge 295,916 / 321,613, Mark term 0 / 0, and Inventory PnL EUR -123,100 / -136,520, GBP -94,646 /
+241,208, JPY +1,223 / +4,410. These sum to the totals. The **EUR and GBP Inventory PnL is variance, not signal.**
It flips GBP from -95k to +241k between Halves on the same Trader, and it makes up 325.6k of the 351.3k gap between the two
Halves' totals. Edge makes up the other 25.7k. The Ceilings are same-tick Edge, so **Markout** never appears as a Ceiling gap.
It lands in Inventory PnL, and nothing here separates it from the random walk of the Balances.

**Causes of the gaps, largest first.**

1. **GBP_JPY, not quoted by design** (300k / 305k). It stays off; see the verdict below.
2. **Quote price, missed.** One tick inside the book, our Quote stands 1.5 ticks from the Mid on EUR_USD and
   GBP_USD. Bots at +-0.5 ticks never reach it. On EUR_JPY the 650-tick spread leaves our Quote about 3 pips out,
   while most Bots sit 0-3 pips from the Mid (75k / 77k missed).
3. **Quote price, overshoot.** Largest on USD_JPY (36k / 37k): Bots cross the Mid by up to 5 pips and we fill at
   Offset 1.
4. **Limit-blocked** (2.8k / 3.6k on Quotes, 1.6k / 1.0k on Takes).
5. **Book priority** (about 0).

Moving the Quote price is a fitted change. It is out of scope here: no parameter was added in this ticket.

**Do JPY-using Takes push out Quote Fills later in the same tick?** No, in practice. On ticks with a JPY-Pair Take,
the Quote Limit-blocked Edge is 0 / 0.2 USD (0 / 7 Lots). These are EUR_JPY Quotes clamped one tick from the
Cross rate, and one EUR_JPY tick is about 0.07 USD per Lot. Even where it happens, a JPY Take earns 263 / 262 USD
per Lot. A blocked Quote Lot earns 8.4 / 8.5 USD, and JPY room per Lot differs by at most 1.27x, so the Take is
worth about 30x more per unit of room.

**GBP_JPY verdict: off; tickets 07 and 08 not needed.**

- JPY sits at 99.8-99.99% of its limit, and the limit clips 333 / 422 Quote Lots on USD_JPY and EUR_JPY. For ticket
  06's rule (Offset 2 if the limit binds), this ticket leaves the call to 06. Lots are clipped, but the Edge they
  carry is only **2,796 / 3,576 USD**:
  - USD_JPY 1,962 / 2,421;
  - EUR_JPY 834 / 1,154;
  - 0.9% / 1.1% of Edge.
- **07's best case is near zero.** One GBP_JPY Lot frees 19.05M JPY, at most 1.27 Lots of USD_JPY room (15.0M).
  Freeing room for every blocked Lot takes at least 262 / 332 GBP_JPY Lots, at up to 7 USD each: 1,834 / 2,324
  USD. The net is at most the blocked Edge itself, **2,796 / 3,576 USD**, and only if every unwind is free and
  lands exactly when room is needed. At the full 7 USD per Lot it is +962 / +1,252. Either way it is below the
  25.7k Edge difference between Halves. Spec story 21's adverse selection makes the real number lower.
  GBP_JPY stays off.
- **08 can't pay.**
  - A Hedge frees one Lot of room for one USD_JPY half-spread, about 226 ticks or 15 USD per Lot. A blocked Lot earns
    8.4 / 8.5 USD, so the Hedge loses.
  - Skew or Shade can only move room between JPY Pairs. Their ceiling is EUR_JPY's blocked 834 / 1,154 USD, less
    the USD_JPY Edge they give up.
  - Reopen 08 only if ticket 06's chosen Offset raises the blocked Edge per Lot above about 15 USD.

### USD_JPY Offset 1 vs 2 under the real limit (ticket 06)

Both run with the full v1 Trader under the real JPY limit; Offset 2 is a scratch copy with `OFFSET_PIPS = 2`, nothing
else changed. `just bench --round 2 --fx --attribution`, plus a scratch pass over its Fill log for USD_JPY keep
(Edge - Markout(10) against the USD_JPY Mid, Fills in a Half's last 10 ticks dropped) and the JPY Balance per tick.
USD in-sample / held-out:

| | Offset 1 (v1) | Offset 2 | Offset 2 - Offset 1 |
|---|---|---|---|
| USD PnL | +79,392 / +430,710 | +79,869 / +428,794 | **+477 / -1,916** |
| breaches | 0 in every currency, both Halves | 0 in every currency, both Halves | |
| Edge (all tactics) | 295,916 / 321,613 | 289,396 / 315,822 | -6,520 / -5,791 |
| Inventory PnL EUR, JPY (GBP identical) | -123,100, +1,223 / -136,520, +4,410 | -117,710, +2,829 / -133,210, +4,973 | +6,996 / +3,873 |
| USD_JPY Quote Lots | 5,105 / 5,284 | 2,014 / 2,157 | -61% / -59% |
| USD_JPY Quote Edge (capture of 81,622 / 85,912) | 34,179 / 35,353 (41.9% / 41.1%) | 26,903 / 28,791 (33.0% / 33.5%) | -7,276 / -6,562 |
| USD_JPY Edge per Lot | 6.70 / 6.69 | 13.36 / 13.35 | |
| USD_JPY keep, total (per Lot) | 35,531 (7.03) / 33,269 (6.34) | 28,343 (14.07) / 27,547 (12.82) | -7,188 / -5,722 |
| USD_JPY keep per tick | 14.2 / 13.3 | 11.3 / 11.0 | |
| EUR_JPY Take Edge | 29,467 / 32,449 | 29,995 / 33,496 | +528 / +1,047 |
| Limit-blocked Edge, all Quotes (USD_JPY) | 2,796 (1,962) / 3,576 (2,421) | 3,756 (3,152) / 4,018 (2,589) | |
| JPY room: mean \|Balance\| / limit, ticks at >= 99%, max | 0.525, 7.1%, 998.5M / 0.506, 6.5%, 999.9M | 0.517, 4.9%, 999.9M / 0.510, 8.6%, 999.1M | |

These replace the no-limit 8.0 / 7.4 USD per tick from the spec. Under the real limit, USD_JPY keeps 14.2 / 13.3 USD per tick at
Offset 1 and 11.3 / 11.0 at Offset 2. These are not like-for-like: the spec doesn't record how 8.0 / 7.4 was
measured (horizon, denominator), and a limit can only remove Fills, so the higher real-limit figure means a different
metric, not a gain.

**The rule, as written:** "Offset 2 if the JPY limit binds; if the difference changes sign between Halves, choose
on room usage, which favours Offset 2."

- **First clause: the limit does not bind.** Ticket 05 tested binding by Limit-blocked Edge and found it near zero (2,796 /
  3,576, 0.9% / 1.1% of Edge). This clause alone leaves Offset 1.
- **Second clause, read literally, picks Offset 2.** The total difference changes sign (+477 / -1,916), and the
  rule says to choose on room usage, which it assumes favours Offset 2. Measured room is mixed, though: mean
  |JPY| / limit is 0.517 vs 0.525 in-sample but 0.510 vs 0.506 held-out, and ticks at >= 99% are 4.9% vs 7.1% but 8.6%
  vs 6.5%.
- **The held-out gate rejects that change.** CLAUDE.md: a change counts only if held-out PnL does not fall. Offset 2
  lowers it by 1,916, so the switch does not count, whatever rule proposed it.
- **Context, not the reason for the choice:** Offset 2 loses Edge in both Halves (-6.5k / -5.8k) and USD_JPY keep
  (-7.2k / -5.7k). Doubling Edge per Lot does not make up for 60% fewer Fills. The total's sign change comes from EUR
  and JPY Inventory PnL (+7.0k / +3.9k), which ticket 05 labelled variance. Most of the room Offset 2 frees goes unused:
  GBP_JPY is off (ticket 05), and EUR_JPY Takes gain only +528 / +1,047.

**Choice: Offset 1, the v1 default, kept.** No parameter was fitted: the rule proposed Offset 2, and the
held-out gate rejected it. That costs nothing from the parameter budget. `Trader.OFFSET_PIPS` stays 1. Bench
unchanged: **+79,392 / +430,710 USD**, 0 breaches in every currency in both Halves. Ticket 08's reopen trigger is
blocked Edge per Lot above about 15 USD at the chosen Offset. It is not met: 8.4 / 8.5 USD per Lot across Quotes
(2,796 / 333, 3,576 / 422), 6.7 / 6.7 on USD_JPY.

### Inventory PnL: drift or noise (v1, Offset 1)

`uv run python -m trading.rounds.round_2.inventory`. Each currency's Inventory PnL (it matches bench to the dollar) is
split into two parts that sum to it:
- **drift:** mean Balance x the Half's total rate change.
- **timing:** how the Balance's changes lined up with rate moves.

The table also shows the **noise sd**: the sd of Inventory PnL if the rate moves were zero-mean noise and the Balance path stayed as it was. **z** is Inventory PnL / noise sd. **rate t** is the t-stat of the rate's own mean change. The script that reproduces
ticket 06's keep and JPY room figures is `trading/rounds/round_2/offset_report.py`.

| Half | currency | Inventory PnL | drift | timing | noise sd | z | rate t | mean Balance | max \|Balance\| |
|---|---|---|---|---|---|---|---|---|---|
| in-sample | EUR | -123,100 | -175,834 | +52,734 | 242,665 | -0.51 | -0.75 | +29.8M | 42.3M |
| in-sample | GBP | -94,646 | -70,351 | -24,295 | 76,654 | -1.23 | -1.13 | +8.1M | 21.5M |
| in-sample | JPY | +1,223 | +631 | +591 | 5,696 | 0.21 | -0.83 | -81M | 998M |
| held-out | EUR | -136,520 | -48,646 | -87,874 | 106,896 | -1.28 | 0.52 | -11.3M | 26.4M |
| held-out | GBP | +241,208 | +26,266 | +214,943 | 110,746 | 2.18 | 0.40 | +8.2M | 32.7M |
| held-out | JPY | +4,410 | -551 | +4,960 | 5,353 | 0.82 | -0.46 | +133M | 1,000M |

Edge (all Fills) is 295,915 / 321,613; the totals are +79,392 / +430,710.

- **EUR and GBP drive it; JPY doesn't.** JPY sits near its limit, but 1,000M JPY is only about 6.7M USD, so its noise sd is
  about 5.5k. EUR (noise sd 243k / 107k) and GBP (77k / 111k) are 20-40x larger.
- **Noise, not drift.** No rate drifts: |rate t| is at most 1.13 in either Half. Each line's z is within about +-2;
  GBP held-out at 2.18 is the largest of 6. Timing changes sign between Halves on EUR (+53k / -88k) and GBP
  (-24k / +215k), so there is no sign that the Balance builds against the market. EUR is negative in both Halves, but
  for different reasons: in-sample the Trader was long EUR (+29.8M) while EUR fell, and held-out it was short (-11.3M) while EUR rose. Expected Inventory PnL is about 0, so inventory control adds no expected PnL. It would only cut variance.
- **Size against Edge:** on EUR alone, the noise sd (243k / 107k) is 0.8x / 0.3x of the Half's total Edge, and about 35x the
  Offset 1 vs 2 decision (about 7k). One EUR_USD or GBP_USD Lot (100k units) costs 25 USD to Hedge across the half-spread (2.5
  ticks x 10 USD). That compares with a Quote earning about 15 USD per Lot, so Hedging every Fill loses money. Flattening
  a 300-Lot (30M) Balance once costs about 7.5k.

### Variance price of a Balance cap and a Shade on EUR and GBP (ticket 10)

`uv run python -m trading.rounds.round_2.variance_report`. Report only: `trader.py` is unchanged. Each variant is a
scratch subclass that passes the current Trader's Quotes through the control. "Off" is v1 (Offset 1), the Trader
that would carry the change. The ticket says v0, but v0 has no crosses, so it is not what `trader.py` runs.
- **Balance cap:** a Quote's Lots are cut so a full Fill leaves |EUR| and |GBP| at or under the cap, on every Pair
  that trades them. A Quote with no room is dropped. Caps are 25 / 50 / 100% of off's in-sample max: EUR 42.3M,
  GBP 21.5M.
- **Shade:** on EUR_USD and GBP_USD, the side that would grow |Balance| moves floor(|Balance| / Lots per tick) ticks
  away from Fair value. The side that shrinks it stays put.
- Takes pass unchanged.

**Noise model.** Each variant's Balance path is held fixed. Per-tick USD value changes are redrawn by block bootstrap
from the same Half: block length 10, 1,000 draws (seed 10), and the same draws for every variant. Each block takes
the same tick indices for EUR, GBP and JPY, so their co-movement is kept. Total PnL per draw = Edge + mark term +
resampled Inventory PnL. **Assumption:** changing a few Fills does not change prices. This holds because the book
reloads from the data every tick.

USD, in-sample / held-out. Breaches: 0 in every currency, both Halves, for every variant.

| variant | Edge given up (% of off's Edge) | Inventory PnL sd (off: 279,240 / 101,572) | 5th pct total | 95th pct total | realised total | realised Inventory PnL | max \|EUR\|, \|GBP\| |
|---|---|---|---|---|---|---|---|
| off | 0 / 0 | 279,240 / 101,572 | -434,493 / +136,176 | +494,644 / +459,167 | +79,392 / +430,710 | -216,523 / +109,098 | 42.3M, 21.5M / 26.4M, 32.7M |
| cap 25% | 15,748 (5.3%) / 11,281 (3.5%) | 56,043 / 56,375 | +150,183 / +208,786 | +333,283 / +392,758 | +242,242 / +378,666 | -37,924 / +68,335 | 11.1M, 6.2M / 10.9M, 6.1M |
| cap 50% | 7,589 (2.6%) / 3,646 (1.1%) | 139,963 / 73,543 | -68,939 / +164,474 | +391,447 / +406,698 | +186,584 / +369,635 | -101,742 / +51,668 | 21.7M, 11.5M / 21.3M, 11.0M |
| cap 100% | -7 (0.0%) / 1,829 (0.6%) | 279,034 / 93,118 | -433,725 / +145,201 | +494,154 / +447,481 | +79,748 / +402,069 | -216,173 / +82,285 | 42.2M, 21.5M / 24.9M, 21.8M |
| shade 1 tick / 25 Lots | 23,925 (8.1%) / 23,475 (7.3%) | 25,614 / 22,839 | +225,071 / +258,498 | +309,691 / +332,881 | +272,607 / +329,365 | +617 / +31,228 | 9.8M, 5.9M / 7.8M, 6.6M |
| shade 1 tick / 50 Lots | 14,325 (4.8%) / 13,575 (4.2%) | 38,848 / 35,478 | +199,955 / +248,948 | +327,745 / +364,998 | +256,827 / +351,475 | -24,763 / +43,438 | 11.8M, 8.3M / 10.3M, 8.5M |
| shade 1 tick / 100 Lots | 7,815 (2.6%) / 5,535 (1.7%) | 73,598 / 62,593 | +107,624 / +205,242 | +349,502 / +409,295 | +236,027 / +419,605 | -52,073 / +103,528 | 15.1M, 12.6M / 12.0M, 13.0M |

Sanity check: off's realised totals and Inventory PnL match bench to the dollar, and the mark term is 0 (GBP_JPY is
off). Thirteen of the 14 realised totals lie inside their own 5th-95th band. The exception is Shade 1/100 held-out:
+419,605 against a 95th percentile of +409,295, because its realised Inventory PnL (+103,528) is 1.65 sd above zero.

**The rule, as written before the run:**
1. **In-sample choice: Shade 1 tick per 100 Lots.** Only off, cap 50%, cap 100% and Shade 1/100 give up under 4% of
   Edge. Of those, Shade 1/100 has the highest 5th percentile (+107,624, against off's -434,493).
2. **Held-out confirmation: passes.** It gives up 1.7% of Edge, under 4%. Its 5th percentile, +205,242, is not below
   off's +136,176.
3. **Budget:** none of the 2 slots is used yet, so there is room.

**Decision: adopt Shade 1 tick per 100 Lots on EUR_USD and GBP_USD**, parameter budget slot 1. It passes the keep
rule for risk controls (CLAUDE.md), which judges these controls on the 5th-percentile rule, not on realised held-out PnL.
- **In-sample choice:** highest 5th percentile of the settings under 4% Edge given up: +107,624 against off's
  -434,493, for 7,815 of Edge (2.6%).
- **Held-out confirmation:** all three improve or stay within bounds.
  - Edge given up: 5,535, 1.7% of Edge, within the 4% cap.
  - Inventory PnL sd: 102k → 63k (101,572 → 62,593).
  - 5th percentile: +136k → +205k (+136,176 → +205,242).
- **Realised held-out PnL is not the test here.** It is +419,605 against off's +430,710, so -11,105: 5,535 of Edge
  given up and 5,570 of Inventory PnL noise. When this was first written up, the realised-PnL gate (as in ticket 06)
  made the decision "off". The keep rule for risk controls now replaces that gate for Skew, Shade, cap and Hedge.
- Building it into `trader.py` is a separate change, not part of this ticket.

What the numbers say, for whoever revisits this:
- The Shade buys a lot of variance reduction for little Edge. Inventory PnL sd falls 279k to 74k in-sample and 102k
  to 63k held-out, for 2.6% / 1.7% of Edge. Held-out PnL falls only because a control that gives up Edge can pass
  the gate only if Inventory PnL noise happens to favour it.
- Shade beats cap at equal Edge given up. At about 2.6% in-sample, Shade 1/100 has a 5th percentile of +107,624
  against cap 50%'s -68,939. The Shade trims Fills only while a Balance is large; the cap removes them all at a
  hard edge.
- Cap 100% is not free held-out (-1,829 Edge): held-out GBP reaches 32.7M, past the in-sample 21.5M.
- **The cap is soft.** Each Quote is capped alone, so Fills on several Pairs in one tick can pass it. In-sample, cap 25%
  reached EUR 11.1M against a 10.6M cap and GBP 6.2M against 5.4M. Cap 50% reached 21.7M against 21.2M and 11.5M
  against 10.8M. So the cap rows price a slightly looser cap than named. This does not change the decision: cap 25%
  fails the 4% test, and Shade 1/100 beats cap 50% by 177k on the 5th percentile.
- Bootstrap blocks don't wrap round the end of the Half, so a Half's last few ticks are drawn a little less often.

<!-- analysis:start -->
### EUR_USD and GBP_USD Quote gap, and the achievable Ceiling

Scratch passes outside bench (no `trader.py` change). Each one wraps the Trader in bench `run_section` with FX
attribution. USD, in-sample / held-out.

**Gap buckets.** Each Bot order with positive Edge against the Mid (its Lots x Edge make up the MM Ceiling) is split
over its Lots:
- **worse price:** Lots we filled x (Bot price - our price);
- **missed:** a Bot that never reached our Quote x its Edge;
- **limit-blocked:** Lots bench's limit check clipped;
- **book ahead:** reached, unfilled Lots x the Bot's Edge (bench values these at our price, so its priority Edge is
  lower);
- **other:** reached Lots beyond our Quote's size, plus any residual.

Edge plus the buckets equals the Ceiling to the dollar on every row. Ceiling and Edge equal bench's, the book-ahead
Lots equal bench's priority Lots, and v1 reproduces ticket 05's missed and overshoot.

| Pair | Trader | Ceiling | Edge | gap | worse price | missed | limit-blocked | book ahead (Lots) | other |
|---|---|---|---|---|---|---|---|---|---|
| EUR_USD | v1 | 97,935 / 104,900 | 65,325 / 70,710 | 32,610 / 34,190 | 10,680 / 12,520 | 21,930 / 21,670 | 0 / 0 | 0 / 0 | 0 / 0 |
| EUR_USD | v2 Shade 1/100 | 97,935 / 104,900 | 60,570 / 68,340 | 37,365 / 36,560 | 9,620 / 11,960 | 25,095 / 23,440 | 0 / 0 | 2,650 (106) / 1,160 (40) | 0 / 0 |
| GBP_USD | v1 | 108,950 / 111,775 | 71,040 / 73,815 | 37,910 / 37,960 | 18,660 / 18,980 | 19,250 / 18,980 | 0 / 0 | 0 / 0 | 0 / 0 |
| GBP_USD | v2 Shade 1/100 | 108,950 / 111,775 | 67,980 / 70,650 | 40,970 / 41,125 | 17,790 / 17,750 | 21,275 / 20,705 | 0 / 0 | 1,905 (69) / 2,670 (96) | 0 / 0 |

On the two Pairs the Shade costs, v2 - v1: missed +5,190 / +3,495, book ahead +4,555 / +3,830, worse price -1,930 /
-1,790. That sums to ticket 10's Edge given up, 7,815 / 5,535. A shaded Quote sits further from the Mid, so more Bots
fall short of it. At one tick or more of Shade it sits at or behind the book's best, so the book takes the Bot first.
When it fills, more of the Bot's price is kept. Our Quote's size always covers the Bot order, so other is 0.

**Quote levels and the achievable Ceiling.** The spread is 5 ticks on every tick of both Pairs, so only two levels
inside it can fill: one tick inside (Fair +-1.5) and two ticks inside (Fair +-0.5). v1 logic (Shade 0, same sizing,
everything else unchanged) with the EUR_USD and GBP_USD Quotes moved to each level:

| Pair | level | Edge | % of Quote Ceiling | Lots filled |
|---|---|---|---|---|
| EUR_USD | 1 tick inside, Fair +-1.5 (v1) | 65,325 / 70,710 | 66.7% / 67.4% | 4,355 / 4,714 |
| EUR_USD | 2 ticks inside, Fair +-0.5 | 43,705 / 45,240 | 44.6% / 43.1% | 8,741 / 9,048 |
| GBP_USD | 1 tick inside, Fair +-1.5 (v1) | 71,040 / 73,815 | 65.2% / 66.0% | 4,736 / 4,921 |
| GBP_USD | 2 ticks inside, Fair +-0.5 | 42,930 / 43,585 | 39.4% / 39.0% | 8,586 / 8,717 |

At two ticks inside, fills double but each earns 0.5 ticks instead of 1.5, so Edge falls by about a third. Both levels
have 0 breaches in every currency and both Halves. **The achievable Ceiling is the best level, one tick inside:
EUR_USD 65,325 / 70,710 and GBP_USD 71,040 / 73,815.** From here on, EUR_USD and GBP_USD Quote capture is reported
against it, beside the Quote Ceiling:

| Pair | Trader | Edge | % of Quote Ceiling | % of achievable Ceiling |
|---|---|---|---|---|
| EUR_USD | v1 | 65,325 / 70,710 | 66.7% / 67.4% | 100% / 100% |
| EUR_USD | v2 Shade 1/100 | 60,570 / 68,340 | 61.8% / 65.1% | 92.7% / 96.6% |
| GBP_USD | v1 | 71,040 / 73,815 | 65.2% / 66.0% | 100% / 100% |
| GBP_USD | v2 Shade 1/100 | 67,980 / 70,650 | 62.4% / 63.2% | 95.7% / 95.7% |

The achievable Ceiling is for one fixed level on every tick. A level chosen per tick, or a price per Bot order, could
earn more; neither is measured here. The rest of the MM Ceiling (33.3% / 32.6% and 34.8% / 34.0%) cannot be reached by
any fixed level.

### Final Trader and organiser-runner check (ticket 09)

The final `trader.py` is v2 Shade 1/100 (USD_JPY `OFFSET_PIPS = 1`, `SHADE_LOTS = 100`). Not zipped; nothing written
to `submissions/`. Zipping and emailing are left to the user.

`just bench --round 2 --fx --attribution --algo trading/rounds/round_2/trader.py`, USD in-sample / held-out:

- **Total PnL +236,027 / +419,605.** Breaches 0 in USD, EUR, GBP and JPY in both Halves.
- Max |Balance| in-sample: USD 32.0M, EUR 15.1M, GBP 12.6M, JPY 998.5M. Held-out: USD 20.2M, EUR 12.0M, GBP 13.0M,
  JPY 999.9M.
- Edge 288,100 / 316,078 plus Inventory PnL (EUR +1,340 / -5,060, GBP -54,636 / +104,178, JPY +1,223 / +4,410)
  equals the total, to the dollar's rounding.
- Parameter budget: 1 of 2 used (Shade, slot 1); see "Parameter budget (Round 2): cap 2" above.

| Pair | tactic | Edge | Ceiling (MM for Quotes, taking for Takes, triangle for crosses) | capture |
|---|---|---|---|---|
| EUR_USD | Quote | 60,570 / 68,340 | 97,935 / 104,900 (achievable 65,325 / 70,710) | 61.8% / 65.1% (achievable 92.7% / 96.6%) |
| GBP_USD | Quote | 67,980 / 70,650 | 108,950 / 111,775 (achievable 71,040 / 73,815) | 62.4% / 63.2% (achievable 95.7% / 95.7%) |
| USD_JPY | Quote | 34,179 / 35,353 | 81,622 / 85,912 | 41.9% / 41.1% |
| EUR_GBP | Quote | 52,686 / 60,295 | 91,728 / 99,810 | 57.4% / 60.4% |
| EUR_GBP | Take | 33,498 / 36,464 | 33,498 / 36,464 | 100% / 100% |
| EUR_JPY | Quote | 9,719 / 12,527 | 87,894 / 94,273 | 11.1% / 13.3% |
| EUR_JPY | Take | 29,467 / 32,449 | 31,047 / 33,496 | 94.9% / 96.9% |
| crosses | Take vs triangle | 62,965 / 68,913 | 109,035 / 117,849 | 57.7% / 58.5% |
| GBP_JPY | not traded (ticket 05) | 0 / 0 | 299,839 / 305,369 | 0% / 0% |

The crosses row is the two cross Take rows against the triangle Ceiling, so it does not add to the others.

**Organiser-runner check.** The simulator's own `main.py` at submodule 4ab3037, Python 3.11.18 in a fresh venv with
its `requirements.txt` (matplotlib 3.10.8, pandas 2.3.3, plotly 6.8.0; `uv venv --python 3.11 <venv>`, then
`VIRTUAL_ENV=<venv> uv pip install -r vendor/dufs-sim/requirements.txt`), run from `vendor/dufs-sim`. Charts are
switched off from outside the simulator folder by stubbing `Visualiser.display_visualisation` before running
`main.py` as `__main__`; no vendor file is edited:

```
cd vendor/dufs-sim && <venv>/bin/python -c "
import runpy, sys, analytics_vis
analytics_vis.Visualiser.display_visualisation = lambda self: None
sys.argv = ['main.py', '--round', 'Data/Round_2.csv', '--algo', '<repo>/trading/rounds/round_2/trader.py', '--fx']
runpy.run_path('main.py', run_name='__main__')"
```

It runs timestamps 100-150,000 (the first 1,500) and prints `PnL (USD): $145,302.22`. Bench `run_section` with
`fx=True` on the same 1,500 timestamps gives +145,302.2234 USD, 0 breaches in every currency. They match to the cent:

```
uv run python -c "
import pandas as pd; from pathlib import Path
from trading.bench import SIM, run_section, build_book_index
df = pd.read_csv(SIM / 'Data/Round_2.csv')
bots = build_book_index(pd.read_csv(SIM / 'Data/Round_2_bots.csv'), levels=1)
ts = sorted(df['timestamp'].unique())[:1500]
print(run_section(Path('trading/rounds/round_2/trader.py'), build_book_index(df), bots,
                  df['product'].unique().tolist(), ts, fx=True))"
```

**Submission zip check.** `submissions/Miles_round_2.zip` was unzipped into a fresh folder, and its `trader.py` was
run through the same runner. A wrapper outside the simulator folder imports `main`, stubs the charts, sets
`main.MAX_TICKS` and wraps `main.process_tick` to record each currency's max |Balance| after every tick, since
`main.py` reports no breaches. Python ran with `-B`, so nothing was written into `vendor/`. FX limit 1,000M per currency.

| run | PnL USD | max \|Balance\| USD / EUR / GBP / JPY | breaches |
|---|---|---|---|
| runner, first 1,500 timestamps (default) | 145,302.22 | 32.0M / 15.1M / 10.6M / 998.5M | 0 in every currency |
| runner, all 5,000 timestamps (`MAX_TICKS = 5000`) | 654,526.49 | 32.0M / 15.1M / 13.5M / 998.5M | 0 in every currency |
| bench `run_section`, all 5,000 timestamps | 654,526.49 | same as the runner | 0 in every currency |
| bench `run_section`, in-sample / held-out | 236,026.98 / 419,605.34 | as in the bullets above | 0 in every currency |

The runner matches bench to the cent on both lengths. `main.py` always starts at the first timestamp, so it cannot
run the held-out Half alone; bench covers it.

## Analysis (generated)

| Pair | Half | ticks | mean spread | spread range | share no Mid change | Mid change sd | Mid change range |
|---|---|---|---|---|---|---|---|
| EUR_GBP | in_sample | 2500 | 4.926 | 2-5 | 0.400 | 5.17 | -26.5 to +26.5 |
| EUR_GBP | held_out | 2500 | 4.918 | 2-5 | 0.377 | 5.51 | -26.5 to +27.5 |
| EUR_JPY | in_sample | 2500 | 653.188 | 329-663 | 0.002 | 922.82 | -4824.5 to +5025.5 |
| EUR_JPY | held_out | 2500 | 649.617 | 327-663 | 0.002 | 968.12 | -5085 to +8265 |
| EUR_USD | in_sample | 2500 | 5.000 | 5-5 | 0.456 | 1.57 | -9 to +9 |
| EUR_USD | held_out | 2500 | 5.000 | 5-5 | 0.453 | 1.64 | -9 to +9 |
| GBP_JPY | in_sample | 2500 | 458.454 | 457-461 | 0.004 | 227.69 | -1212 to +1289 |
| GBP_JPY | held_out | 2500 | 456.026 | 453-459 | 0.002 | 238.08 | -1193 to +1344 |
| GBP_USD | in_sample | 2500 | 5.000 | 5-5 | 0.437 | 1.54 | -8 to +8 |
| GBP_USD | held_out | 2500 | 5.000 | 5-5 | 0.419 | 1.60 | -8 to +9 |
| USD_JPY | in_sample | 2500 | 452.941 | 451-453 | 0.010 | 42.14 | -164 to +133 |
| USD_JPY | held_out | 2500 | 453.000 | 453-453 | 0.009 | 40.46 | -142 to +147 |

Figures: `figures/<Pair>.png`, `figures/dynamics.png`, `figures/markouts.png`, `figures/baseline.png`.

### Book levels

Gap k = |price at level k - price at level k+1| in ticks, per side. Departure = gap 1 differs from gap 2
on the same tick (JPY gaps move with the price, so no fixed usual gap).

| Pair | Half | side | gap 1 mean | gap 2 mean | departure share | gap 1 when departed (mean) | vol L1 when departed | vol L1 | vol L2 | vol L3 |
|---|---|---|---|---|---|---|---|---|---|---|
| EUR_GBP | in_sample | bid | 2.37 | 2.00 | 0.016 | 25.7 | 2.0 | 18.8 | 26.9 | 40.9 |
| EUR_GBP | in_sample | ask | 2.22 | 2.00 | 0.009 | 25.7 | 2.0 | 18.9 | 27.0 | 40.8 |
| EUR_GBP | held_out | bid | 2.30 | 2.00 | 0.012 | 25.8 | 2.0 | 18.7 | 26.8 | 41.0 |
| EUR_GBP | held_out | ask | 2.35 | 2.00 | 0.015 | 25.8 | 2.0 | 18.8 | 27.2 | 40.9 |
| EUR_JPY | in_sample | bid | 381.48 | 330.00 | 0.012 | 4620.3 | 2.0 | 18.9 | 27.0 | 41.1 |
| EUR_JPY | in_sample | ask | 379.65 | 330.00 | 0.012 | 4610.6 | 2.0 | 18.8 | 26.8 | 40.9 |
| EUR_JPY | held_out | bid | 386.60 | 328.53 | 0.014 | 4598.7 | 2.0 | 18.7 | 27.0 | 40.9 |
| EUR_JPY | held_out | ask | 379.71 | 328.53 | 0.012 | 4593.9 | 2.0 | 18.7 | 27.1 | 41.0 |
| EUR_USD | in_sample | bid | 2.00 | 2.00 | 0.000 | - | - | 19.1 | 27.0 | 41.3 |
| EUR_USD | in_sample | ask | 2.00 | 2.00 | 0.000 | - | - | 18.9 | 27.1 | 41.0 |
| EUR_USD | held_out | bid | 2.00 | 2.00 | 0.000 | - | - | 19.1 | 27.0 | 40.9 |
| EUR_USD | held_out | ask | 2.00 | 2.00 | 0.000 | - | - | 19.1 | 27.0 | 41.1 |
| GBP_JPY | in_sample | bid | 228.73 | 228.73 | 0.000 | - | - | 19.0 | 27.0 | 40.8 |
| GBP_JPY | in_sample | ask | 228.73 | 228.73 | 0.000 | - | - | 19.0 | 27.2 | 41.0 |
| GBP_JPY | held_out | bid | 227.51 | 227.51 | 0.000 | - | - | 19.0 | 27.0 | 40.7 |
| GBP_JPY | held_out | ask | 227.51 | 227.51 | 0.000 | - | - | 19.0 | 27.0 | 41.1 |
| GBP_USD | in_sample | bid | 2.00 | 2.00 | 0.000 | - | - | 19.0 | 27.0 | 41.0 |
| GBP_USD | in_sample | ask | 2.00 | 2.00 | 0.000 | - | - | 19.0 | 27.3 | 41.1 |
| GBP_USD | held_out | bid | 2.00 | 2.00 | 0.000 | - | - | 19.0 | 27.0 | 41.1 |
| GBP_USD | held_out | ask | 2.00 | 2.00 | 0.000 | - | - | 19.1 | 27.1 | 40.9 |
| USD_JPY | in_sample | bid | 225.97 | 225.97 | 0.000 | - | - | 18.9 | 26.9 | 41.0 |
| USD_JPY | in_sample | ask | 225.97 | 225.97 | 0.000 | - | - | 19.0 | 27.0 | 41.1 |
| USD_JPY | held_out | bid | 226.00 | 226.00 | 0.000 | - | - | 19.1 | 26.9 | 40.9 |
| USD_JPY | held_out | ask | 226.00 | 226.00 | 0.000 | - | - | 19.0 | 27.0 | 41.0 |

### Mid vs Wall mid

Difference = Mid - Wall mid in ticks; size stats over ticks where they differ.

| Pair | Half | share differs | mean |diff| | max |diff| | mean diff |
|---|---|---|---|---|---|
| EUR_GBP | in_sample | 0.025 | 11.86 | 12 | +3.07 |
| EUR_GBP | held_out | 0.027 | 11.89 | 12 | -1.04 |
| EUR_JPY | in_sample | 0.024 | 2142.77 | 2149.5 | +38.77 |
| EUR_JPY | held_out | 0.026 | 2133.83 | 2147 | +134.62 |
| EUR_USD | in_sample | 0.000 | - | - | - |
| EUR_USD | held_out | 0.000 | - | - | - |
| GBP_JPY | in_sample | 0.000 | - | - | - |
| GBP_JPY | held_out | 0.000 | - | - | - |
| GBP_USD | in_sample | 0.000 | - | - | - |
| GBP_USD | held_out | 0.000 | - | - | - |
| USD_JPY | in_sample | 0.000 | - | - | - |
| USD_JPY | held_out | 0.000 | - | - | - |

### Bot orders

Price - Mid in ticks, or in pips (100 ticks, rounded) on JPY Pairs. Zero-volume sides are no Bot order
and are left out of sizes and prices. Top bins: the five most common price - Mid values and their shares.

in_sample:

| Pair | side | Bot orders | zero-volume | mean size | size range | unit | mean price - Mid | range | top bins |
|---|---|---|---|---|---|---|---|---|---|
| EUR_GBP | buy | 691 | 1809 | 7.97 | 2-16 | tick | +0.50 | -23 to +24 | +0.5: 0.447, +1.5: 0.246, -0.5: 0.234, -1.5: 0.029, +2.5: 0.022 |
| EUR_GBP | sell | 652 | 1848 | 7.98 | 1-17 | tick | -0.75 | -24 to +22 | -0.5: 0.448, -1.5: 0.268, +0.5: 0.195, -2.5: 0.041, +1.5: 0.023 |
| EUR_JPY | buy | 659 | 1841 | 7.89 | 2-20 | pip | +0.83 | -41 to +44 | +1: 0.317, +0: 0.199, +2: 0.197, +3: 0.096, -1: 0.090 |
| EUR_JPY | sell | 692 | 1808 | 8.22 | 2-18 | pip | -1.14 | -43 to +41 | -1: 0.270, -2: 0.238, +0: 0.233, -3: 0.100, +1: 0.085 |
| EUR_USD | buy | 703 | 1797 | 8.03 | 1-19 | tick | +0.67 | -2.5 to +3.5 | +0.5: 0.393, +1.5: 0.297, -0.5: 0.196, +2.5: 0.065, -1.5: 0.038 |
| EUR_USD | sell | 708 | 1792 | 8.06 | 1-18 | tick | -0.75 | -3.5 to +2.5 | -0.5: 0.383, -1.5: 0.297, +0.5: 0.196, -2.5: 0.082, +1.5: 0.027 |
| GBP_JPY | buy | 963 | 1537 | 9.67 | 2-22 | pip | +2.06 | -3 to +20 | +2: 0.249, +1: 0.237, +3: 0.165, +0: 0.118, +4: 0.064 |
| GBP_JPY | sell | 979 | 1521 | 9.53 | 1-22 | pip | -2.14 | -20 to +4 | -2: 0.256, -1: 0.222, -3: 0.161, +0: 0.125, -4: 0.079 |
| GBP_USD | buy | 676 | 1824 | 8.10 | 1-19 | tick | +0.84 | -2.5 to +4.5 | +0.5: 0.391, +1.5: 0.281, -0.5: 0.151, +2.5: 0.117, -1.5: 0.036 |
| GBP_USD | sell | 676 | 1824 | 8.13 | 1-16 | tick | -0.77 | -3.5 to +2.5 | -0.5: 0.318, -1.5: 0.290, +0.5: 0.189, -2.5: 0.111, +1.5: 0.058 |
| USD_JPY | buy | 675 | 1825 | 7.96 | 2-18 | pip | +0.95 | -3 to +5 | +1: 0.311, +0: 0.244, +2: 0.212, -1: 0.095, +3: 0.084 |
| USD_JPY | sell | 679 | 1821 | 7.95 | 1-17 | pip | -1.00 | -5 to +3 | -1: 0.290, +0: 0.244, -2: 0.222, -3: 0.091, +1: 0.085 |

held_out:

| Pair | side | Bot orders | zero-volume | mean size | size range | unit | mean price - Mid | range | top bins |
|---|---|---|---|---|---|---|---|---|---|
| EUR_GBP | buy | 684 | 1816 | 8.15 | 1-20 | tick | +0.72 | -23 to +23 | +0.5: 0.437, +1.5: 0.279, -0.5: 0.202, +2.5: 0.038, -1.5: 0.018 |
| EUR_GBP | sell | 677 | 1823 | 7.95 | 1-18 | tick | -0.59 | -23 to +22 | -0.5: 0.430, -1.5: 0.260, +0.5: 0.216, -2.5: 0.041, +1.5: 0.022 |
| EUR_JPY | buy | 684 | 1816 | 7.91 | 1-16 | pip | +1.26 | -42 to +45 | +1: 0.256, +2: 0.238, +0: 0.205, +3: 0.104, -1: 0.088 |
| EUR_JPY | sell | 699 | 1801 | 7.91 | 2-17 | pip | -0.99 | -45 to +42 | -1: 0.275, +0: 0.215, -2: 0.212, -3: 0.112, +1: 0.102 |
| EUR_USD | buy | 719 | 1781 | 8.07 | 1-19 | tick | +0.77 | -2.5 to +3.5 | +0.5: 0.385, +1.5: 0.306, -0.5: 0.168, +2.5: 0.088, -1.5: 0.035 |
| EUR_USD | sell | 706 | 1794 | 8.00 | 1-19 | tick | -0.77 | -3.5 to +2.5 | -0.5: 0.374, -1.5: 0.314, +0.5: 0.171, -2.5: 0.093, +1.5: 0.037 |
| GBP_JPY | buy | 983 | 1517 | 9.42 | 1-24 | pip | +2.13 | -4 to +18 | +2: 0.244, +1: 0.242, +3: 0.138, +0: 0.114, -1: 0.074 |
| GBP_JPY | sell | 977 | 1523 | 9.53 | 1-20 | pip | -2.05 | -14 to +3 | -2: 0.267, -1: 0.217, -3: 0.143, +0: 0.114, -4: 0.071 |
| GBP_USD | buy | 720 | 1780 | 7.99 | 1-18 | tick | +0.77 | -3.5 to +5.5 | +0.5: 0.356, +1.5: 0.278, -0.5: 0.189, +2.5: 0.106, -1.5: 0.042 |
| GBP_USD | sell | 719 | 1781 | 8.02 | 2-19 | tick | -0.80 | -4.5 to +3.5 | -0.5: 0.306, -1.5: 0.305, +0.5: 0.192, -2.5: 0.118, +1.5: 0.050 |
| USD_JPY | buy | 701 | 1799 | 7.80 | 2-19 | pip | +1.02 | -3 to +5 | +1: 0.318, +2: 0.230, +0: 0.205, +3: 0.096, -1: 0.091 |
| USD_JPY | sell | 680 | 1820 | 7.94 | 2-18 | pip | -1.04 | -5 to +3 | -1: 0.338, -2: 0.215, +0: 0.203, -3: 0.091, +1: 0.090 |

### Price dynamics

| Pair | Half | mean Mid | sd Mid | VR(2,5,10,20) | z* | ADF coef | ADF t | ADF p | Hurst | lag-1 ACF |
|---|---|---|---|---|---|---|---|---|---|---|
| EUR_GBP | in_sample | 8664.7 | 8.0 | 0.558, 0.234, 0.124, 0.065 | -7.6, -7.9, -7.4, -6.6 | -0.0205 | -1.74 | 0.412 | 0.033 | -0.443 |
| EUR_GBP | held_out | 8672.3 | 9.3 | 0.554, 0.236, 0.119, 0.062 | -7.9, -8.1, -7.5, -6.5 | -0.0067 | -0.64 | 0.862 | 0.019 | -0.445 |
| EUR_JPY | in_sample | 1647729.3 | 2466.6 | 0.528, 0.250, 0.163, 0.119 | -7.6, -7.4, -6.9, -6.2 | -0.0176 | -2.75 | 0.0653 | 0.181 | -0.470 |
| EUR_JPY | held_out | 1639611.4 | 4095.0 | 0.526, 0.242, 0.150, 0.100 | -7.5, -7.1, -6.6, -5.9 | -0.0011 | -0.28 | 0.929 | 0.150 | -0.473 |
| EUR_USD | in_sample | 10977.3 | 16.4 | 1.019, 1.017, 1.005, 1.007 | 1.1, 0.4, 0.1, 0.1 | -0.0039 | -2.06 | 0.261 | 0.495 | +0.018 |
| EUR_USD | held_out | 10915.1 | 26.9 | 0.970, 0.907, 0.846, 0.790 | -1.5, -2.2, -2.4, -2.2 | -0.0007 | -0.57 | 0.877 | 0.452 | -0.029 |
| GBP_JPY | in_sample | 1901684.2 | 3592.5 | 1.025, 1.027, 1.031, 1.044 | 1.3, 0.6, 0.4, 0.4 | -0.0013 | -1.04 | 0.738 | 0.502 | +0.024 |
| GBP_JPY | held_out | 1890605.6 | 3966.1 | 0.988, 0.931, 0.882, 0.822 | -0.6, -1.6, -1.8, -1.9 | -0.0004 | -0.36 | 0.917 | 0.457 | -0.013 |
| GBP_USD | in_sample | 12669.2 | 24.8 | 0.987, 0.972, 0.958, 0.960 | -0.6, -0.6, -0.6, -0.4 | -0.0012 | -1.00 | 0.754 | 0.491 | -0.013 |
| GBP_USD | held_out | 12586.0 | 25.9 | 0.967, 0.899, 0.838, 0.772 | -1.7, -2.3, -2.5, -2.4 | -0.0005 | -0.43 | 0.905 | 0.448 | -0.034 |
| USD_JPY | in_sample | 1501031.7 | 540.0 | 0.896, 0.856, 0.810, 0.767 | -5.0, -3.2, -2.8, -2.4 | -0.0031 | -2.02 | 0.277 | 0.462 | -0.102 |
| USD_JPY | held_out | 1502148.3 | 414.5 | 0.905, 0.863, 0.928, 1.017 | -4.7, -3.1, -1.1, 0.2 | -0.0049 | -2.48 | 0.121 | 0.535 | -0.096 |

Correlation of Mid changes across Pairs (t = r sqrt(n-2) / sqrt(1-r^2)):

in_sample:

| | EUR_GBP | EUR_JPY | EUR_USD | GBP_JPY | GBP_USD | USD_JPY |
|---|---|---|---|---|---|---|
| EUR_GBP | +1.000 | +0.026 | +0.189 | -0.182 | -0.179 | +0.011 |
| EUR_JPY | +0.026 | +1.000 | +0.256 | +0.045 | +0.026 | +0.047 |
| EUR_USD | +0.189 | +0.256 | +1.000 | +0.008 | -0.006 | +0.013 |
| GBP_JPY | -0.182 | +0.045 | +0.008 | +1.000 | +0.934 | +0.210 |
| GBP_USD | -0.179 | +0.026 | -0.006 | +0.934 | +1.000 | -0.035 |
| USD_JPY | +0.011 | +0.047 | +0.013 | +0.210 | -0.035 | +1.000 |

held_out:

| | EUR_GBP | EUR_JPY | EUR_USD | GBP_JPY | GBP_USD | USD_JPY |
|---|---|---|---|---|---|---|
| EUR_GBP | +1.000 | +0.050 | +0.239 | -0.205 | -0.215 | +0.026 |
| EUR_JPY | +0.050 | +1.000 | +0.254 | -0.031 | -0.038 | +0.025 |
| EUR_USD | +0.239 | +0.254 | +1.000 | +0.001 | -0.011 | +0.021 |
| GBP_JPY | -0.205 | -0.031 | +0.001 | +1.000 | +0.944 | +0.197 |
| GBP_USD | -0.215 | -0.038 | -0.011 | +0.944 | +1.000 | -0.016 |
| USD_JPY | +0.026 | +0.025 | +0.021 | +0.197 | -0.016 | +1.000 |

Lead-lag: corr(cross Pair Mid change at t, Cross rate change at t+k), Cross rate from the USD Pairs' Mids.

| Pair | Half | k=-5 | k=-4 | k=-3 | k=-2 | k=-1 | k=+0 | k=+1 | k=+2 | k=+3 | k=+4 | k=+5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EUR_GBP | in_sample | -0.022 | -0.021 | -0.150 | -0.002 | +0.040 | +0.259 | +0.019 | -0.023 | -0.091 | -0.007 | -0.009 |
| EUR_GBP | held_out | +0.007 | +0.011 | -0.106 | -0.035 | -0.012 | +0.320 | -0.003 | -0.029 | -0.154 | +0.015 | +0.051 |
| EUR_JPY | in_sample | -0.016 | +0.013 | +0.037 | -0.027 | -0.001 | +0.260 | +0.008 | -0.020 | +0.010 | +0.005 | -0.003 |
| EUR_JPY | held_out | +0.042 | +0.003 | -0.032 | -0.009 | -0.000 | +0.254 | +0.007 | -0.019 | -0.001 | +0.004 | +0.021 |
| GBP_JPY | in_sample | +0.023 | -0.027 | -0.006 | +0.008 | +0.016 | +0.965 | +0.033 | -0.014 | +0.010 | -0.031 | +0.017 |
| GBP_JPY | held_out | +0.040 | -0.015 | -0.013 | -0.024 | -0.013 | +0.967 | -0.002 | -0.032 | -0.006 | -0.025 | +0.038 |

Step sizes (up/down counts; JPY Pairs in pips, rounded, so sub-pip moves count as 0):

- EUR_GBP in_sample: 1: 513/477, 2: 80/89, 3: 24/18, 4: 40/48, 5: 26/23, 6: 15/11, 7: 3/5, 8: 1/0, 9: 1/0, 10: 0/1, 14: 2/0, 16: 0/1, 18: 2/0, 20: 5/6, 22: 45/43, 24: 6/10, 26: 2/2
- EUR_GBP held_out: 1: 519/480, 2: 87/95, 3: 31/32, 4: 33/34, 5: 27/28, 6: 17/21, 7: 9/5, 8: 0/1, 9: 2/0, 10: 0/1, 16: 1/1, 20: 4/5, 22: 49/42, 24: 10/15, 26: 1/4, 28: 3/0
- EUR_JPY in_sample: 1: 520/584, 2: 181/191, 3: 32/31, 4: 5/6, 5: 3/2, 6: 3/6, 7: 6/4, 8: 9/12, 9: 17/15, 10: 10/7, 11: 7/4, 12: 6/8, 14: 0/2, 33: 0/1, 35: 1/0, 38: 1/0, 39: 3/1, 40: 10/15, 41: 27/16, 42: 8/16, 43: 5/6, 44: 3/2, 48: 0/1, 50: 1/0
- EUR_JPY held_out: 1: 535/507, 2: 196/181, 3: 36/42, 4: 5/3, 5: 0/2, 6: 7/4, 7: 9/11, 8: 13/10, 9: 8/11, 10: 10/16, 11: 12/7, 12: 9/0, 13: 0/3, 14: 1/0, 32: 1/0, 35: 0/1, 38: 1/0, 39: 4/4, 40: 16/15, 41: 18/16, 42: 16/18, 43: 2/7, 44: 0/1, 51: 0/1, 52: 1/0, 80: 1/0, 83: 1/0
- EUR_USD in_sample: 1: 522/589, 2: 63/61, 3: 2/2, 4: 7/6, 5: 12/16, 6: 24/22, 7: 13/6, 8: 4/8, 9: 1/2
- EUR_USD held_out: 1: 569/528, 2: 51/76, 3: 4/2, 4: 9/12, 5: 18/15, 6: 13/19, 7: 17/15, 8: 11/4, 9: 2/1
- GBP_JPY in_sample: 1: 516/583, 2: 212/228, 3: 51/60, 4: 14/9, 5: 4/4, 6: 9/8, 7: 4/10, 8: 16/14, 9: 10/9, 10: 12/7, 11: 4/5, 12: 2/4, 13: 1/0
- GBP_JPY held_out: 1: 531/500, 2: 215/232, 3: 66/68, 4: 11/11, 5: 6/6, 6: 7/8, 7: 12/10, 8: 12/11, 9: 10/12, 10: 10/8, 11: 9/8, 12: 5/1, 13: 1/0
- GBP_USD in_sample: 1: 515/590, 2: 80/89, 3: 8/7, 4: 7/11, 5: 15/18, 6: 20/14, 7: 13/11, 8: 3/5
- GBP_USD held_out: 1: 554/582, 2: 88/84, 3: 6/10, 4: 9/12, 5: 21/15, 6: 16/20, 7: 13/10, 8: 8/3, 9: 1/0
- USD_JPY in_sample: 1: 312/268, 2: 0/1
- USD_JPY held_out: 1: 268/250

Preliminary claims, re-checked blind:

- EUR_GBP lag-1 autocorrelation about -0.44: -0.443 / -0.445, t vs -0.44: -0.13 / -0.25.
- EUR_JPY lag-1 autocorrelation about -0.47: -0.470 / -0.473, t vs -0.47: -0.01 / -0.13.

Figure: `figures/dynamics.png` (bands are +-1.96/sqrt(n)).
Hurst has no valid t (its lagged differences overlap), so it is shown but not counted as a test.

### Bot flow

Signed volume = Bot buy Lots - Bot sell Lots at t (absent side = 0). OLS target: Mid change t -> t+1 in
ticks, dropped on the Half's last tick. Runs test on the sign of signed volume, ticks with sign 0 left out;
runs effect = runs / expected - 1 (< 0: buying and selling cluster).

| Pair | Half | OLS coef (ticks per Lot) | t | R^2 | runs | expected runs | z |
|---|---|---|---|---|---|---|---|
| EUR_GBP | in_sample | 0.03342 | 1.74 | 0.0012 | 562 | 574.8 | -0.75 |
| EUR_GBP | held_out | 3.203e-05 | 0.00 | 0.0000 | 550 | 575.2 | -1.49 |
| EUR_JPY | in_sample | 5.358 | 1.57 | 0.0010 | 555 | 565.1 | -0.60 |
| EUR_JPY | held_out | -0.5204 | -0.14 | 0.0000 | 583 | 590.5 | -0.44 |
| EUR_USD | in_sample | -0.00301 | -0.52 | 0.0001 | 578 | 599.3 | -1.23 |
| EUR_USD | held_out | -0.003801 | -0.64 | 0.0002 | 567 | 599.8 | -1.90 |
| GBP_JPY | in_sample | 5.203 | 8.72 | 0.0296 | 699 | 784.0 | -4.30 |
| GBP_JPY | held_out | 5.51 | 8.76 | 0.0298 | 704 | 783.0 | -3.99 |
| GBP_USD | in_sample | -0.007125 | -1.26 | 0.0006 | 584 | 580.5 | 0.21 |
| GBP_USD | held_out | 0.001015 | 0.17 | 0.0000 | 553 | 593.7 | -2.36 |
| USD_JPY | in_sample | 0.02138 | 0.14 | 0.0000 | 562 | 575.4 | -0.79 |
| USD_JPY | held_out | 0.04677 | 0.30 | 0.0000 | 565 | 580.3 | -0.90 |

- EUR_GBP: Bot flow predicts the next Mid change: does not hold.
- EUR_GBP: Bot direction clusters or alternates: does not hold.
- EUR_JPY: Bot flow predicts the next Mid change: does not hold.
- EUR_JPY: Bot direction clusters or alternates: does not hold.
- EUR_USD: Bot flow predicts the next Mid change: does not hold.
- EUR_USD: Bot direction clusters or alternates: does not hold.
- GBP_JPY: Bot flow predicts the next Mid change: holds.
- GBP_JPY: Bot direction clusters or alternates: holds.
- GBP_USD: Bot flow predicts the next Mid change: does not hold.
- GBP_USD: Bot direction clusters or alternates: does not hold.
- USD_JPY: Bot flow predicts the next Mid change: does not hold.
- USD_JPY: Bot direction clusters or alternates: does not hold.

### Quote Fills at Offsets 1-5

Offset k is k ticks, or k pips (100 ticks) on JPY Pairs. Bid floor(Mid - Offset), ask ceil(Mid + Offset),
size above any Bot, no limit, each Pair alone through vendor process_tick. Fill prob = share of the Half's
ticks with a Fill on that side; size in Lots; Edge per Lot filled against the Mid, in ticks and in USD
(Quote currency at that tick's USD-Pair Mids).

| Pair | side | Offset | in-sample fill prob | size | Edge | Edge USD | held-out fill prob | size | Edge | Edge USD |
|---|---|---|---|---|---|---|---|---|---|---|
| EUR_GBP | buy | 1 tick | 0.085 | 7.99 | 1.48 | 18.75 | 0.086 | 8.17 | 1.48 | 18.65 |
| EUR_GBP | buy | 2 tick | 0.004 | 6.60 | 2.00 | 25.33 | 0.004 | 6.00 | 2.02 | 25.37 |
| EUR_GBP | buy | 3 tick | 0.004 | 6.60 | 3.00 | 37.99 | 0.004 | 6.40 | 3.00 | 37.77 |
| EUR_GBP | buy | 4 tick | 0.004 | 6.60 | 4.00 | 50.65 | 0.004 | 6.40 | 4.00 | 50.36 |
| EUR_GBP | buy | 5 tick | 0.004 | 6.60 | 5.00 | 63.32 | 0.004 | 6.40 | 5.00 | 62.95 |
| EUR_GBP | sell | 1 tick | 0.077 | 7.73 | 1.48 | 18.81 | 0.091 | 7.90 | 1.48 | 18.64 |
| EUR_GBP | sell | 2 tick | 0.003 | 6.86 | 2.00 | 25.35 | 0.004 | 6.90 | 2.00 | 25.13 |
| EUR_GBP | sell | 3 tick | 0.003 | 6.86 | 3.00 | 38.03 | 0.004 | 6.90 | 3.00 | 37.70 |
| EUR_GBP | sell | 4 tick | 0.003 | 6.86 | 4.00 | 50.70 | 0.004 | 6.90 | 4.00 | 50.26 |
| EUR_GBP | sell | 5 tick | 0.003 | 6.86 | 5.00 | 63.38 | 0.004 | 6.90 | 5.00 | 62.83 |
| EUR_JPY | buy | 1 pip | 0.144 | 8.24 | 100.49 | 6.70 | 0.144 | 7.88 | 100.50 | 6.69 |
| EUR_JPY | buy | 2 pip | 0.070 | 8.13 | 200.49 | 13.36 | 0.071 | 8.07 | 200.50 | 13.35 |
| EUR_JPY | buy | 3 pip | 0.025 | 8.37 | 300.47 | 20.02 | 0.025 | 7.83 | 300.49 | 20.01 |
| EUR_JPY | buy | 4 pip | 0.003 | 7.71 | 400.19 | 26.65 | 0.002 | 6.20 | 400.35 | 26.66 |
| EUR_JPY | buy | 5 pip | 0.003 | 7.71 | 500.19 | 33.31 | 0.002 | 6.20 | 500.35 | 33.31 |
| EUR_JPY | sell | 1 pip | 0.136 | 7.80 | 100.49 | 6.70 | 0.145 | 8.02 | 100.49 | 6.69 |
| EUR_JPY | sell | 2 pip | 0.060 | 7.51 | 200.49 | 13.36 | 0.078 | 7.98 | 200.49 | 13.35 |
| EUR_JPY | sell | 3 pip | 0.023 | 6.91 | 300.46 | 20.02 | 0.027 | 7.74 | 300.48 | 20.00 |
| EUR_JPY | sell | 4 pip | 0.004 | 5.22 | 400.18 | 26.66 | 0.005 | 4.58 | 400.29 | 26.64 |
| EUR_JPY | sell | 5 pip | 0.004 | 5.22 | 500.18 | 33.32 | 0.005 | 4.58 | 500.29 | 33.30 |
| EUR_USD | buy | 1 tick | 0.111 | 8.17 | 1.50 | 15.00 | 0.117 | 7.95 | 1.50 | 15.00 |
| EUR_USD | buy | 2 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| EUR_USD | buy | 3 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| EUR_USD | buy | 4 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| EUR_USD | buy | 5 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| EUR_USD | sell | 1 tick | 0.104 | 8.01 | 1.50 | 15.00 | 0.117 | 8.14 | 1.50 | 15.00 |
| EUR_USD | sell | 2 tick | 0.001 | 4.00 | 2.50 | 25.00 | 0.000 | nan | nan | nan |
| EUR_USD | sell | 3 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| EUR_USD | sell | 4 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| EUR_USD | sell | 5 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| GBP_JPY | buy | 1 pip | 0.278 | 10.14 | 100.50 | 6.70 | 0.278 | 10.11 | 100.50 | 6.69 |
| GBP_JPY | buy | 2 pip | 0.172 | 10.23 | 200.50 | 13.36 | 0.163 | 10.20 | 200.50 | 13.35 |
| GBP_JPY | buy | 3 pip | 0.003 | 2.25 | 300.50 | 20.02 | 0.003 | 3.50 | 300.50 | 20.00 |
| GBP_JPY | buy | 4 pip | 0.002 | 3.00 | 400.50 | 26.68 | 0.001 | 3.00 | 400.50 | 26.66 |
| GBP_JPY | buy | 5 pip | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| GBP_JPY | sell | 1 pip | 0.276 | 10.17 | 100.50 | 6.70 | 0.275 | 10.05 | 100.50 | 6.69 |
| GBP_JPY | sell | 2 pip | 0.164 | 10.21 | 200.50 | 13.36 | 0.164 | 10.13 | 200.50 | 13.35 |
| GBP_JPY | sell | 3 pip | 0.003 | 2.00 | 300.50 | 20.02 | 0.006 | 2.94 | 300.50 | 20.01 |
| GBP_JPY | sell | 4 pip | 0.002 | 1.20 | 400.50 | 26.68 | 0.005 | 3.33 | 400.50 | 26.66 |
| GBP_JPY | sell | 5 pip | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| GBP_USD | buy | 1 tick | 0.116 | 8.26 | 1.50 | 15.00 | 0.128 | 8.04 | 1.50 | 15.00 |
| GBP_USD | buy | 2 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| GBP_USD | buy | 3 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| GBP_USD | buy | 4 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| GBP_USD | buy | 5 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| GBP_USD | sell | 1 tick | 0.113 | 8.28 | 1.50 | 15.00 | 0.117 | 7.98 | 1.50 | 15.00 |
| GBP_USD | sell | 2 tick | 0.001 | 1.33 | 2.50 | 25.00 | 0.000 | nan | nan | nan |
| GBP_USD | sell | 3 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| GBP_USD | sell | 4 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| GBP_USD | sell | 5 tick | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| USD_JPY | buy | 1 pip | 0.136 | 8.01 | 100.50 | 6.70 | 0.139 | 7.95 | 100.50 | 6.69 |
| USD_JPY | buy | 2 pip | 0.063 | 7.96 | 200.50 | 13.36 | 0.058 | 8.09 | 200.50 | 13.35 |
| USD_JPY | buy | 3 pip | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| USD_JPY | buy | 4 pip | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| USD_JPY | buy | 5 pip | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| USD_JPY | sell | 1 pip | 0.134 | 8.01 | 100.50 | 6.70 | 0.148 | 7.81 | 100.50 | 6.69 |
| USD_JPY | sell | 2 pip | 0.051 | 7.81 | 200.50 | 13.36 | 0.061 | 7.75 | 200.50 | 13.35 |
| USD_JPY | sell | 3 pip | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| USD_JPY | sell | 4 pip | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |
| USD_JPY | sell | 5 pip | 0.000 | nan | nan | nan | 0.000 | nan | nan | nan |

### Markouts

Markout_h = side * (Mid at Fill - Mid at t+h), h in (1, 5, 10), in ticks per Lot: positive = the Mid moved
against us. Size-weighted. Keep = Edge - Markout(10) = side * (Mid at t+10 - price). Markouts whose
t+h is past the Half's last tick are dropped. t is divided by sqrt(h) for overlapping windows. USD columns:
per Lot, each Fill converted at its own tick's USD-Pair Mids.

| Pair | side | Offset | Half | Fills | Edge | M1 (t) | M5 (t) | M10 (t) | keep (t) | Edge USD | M10 USD | keep USD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EUR_GBP | buy | 1 tick | held_out | 215 | 1.48 | 1.05 (2.5) | -0.04 (-0.0) | 0.83 (0.5) | 0.65 (0.4) | 18.65 | 10.45 | 8.21 |
| EUR_GBP | buy | 1 tick | in_sample | 212 | 1.48 | 0.89 (1.9) | 0.92 (1.1) | 0.88 (0.8) | 0.60 (0.5) | 18.75 | 11.20 | 7.56 |
| EUR_GBP | buy | 2 tick | held_out | 11 | 2.02 | 21.60 (35.8) | 19.19 (8.1) | 22.13 (4.8) | -20.11 (-4.3) | 25.37 | 278.57 | -253.19 |
| EUR_GBP | buy | 2 tick | in_sample | 10 | 2.00 | 22.73 (96.1) | 17.08 (2.4) | 21.44 (7.4) | -19.44 (-6.7) | 25.33 | 271.49 | -246.16 |
| EUR_GBP | buy | 3 tick | held_out | 10 | 3.00 | 22.13 (71.6) | 19.77 (9.6) | 22.88 (5.4) | -19.88 (-4.7) | 37.77 | 288.01 | -250.25 |
| EUR_GBP | buy | 3 tick | in_sample | 10 | 3.00 | 22.73 (96.1) | 17.08 (2.4) | 21.44 (7.4) | -18.44 (-6.4) | 37.99 | 271.49 | -233.50 |
| EUR_GBP | buy | 4 tick | held_out | 10 | 4.00 | 22.13 (71.6) | 19.77 (9.6) | 22.88 (5.4) | -18.88 (-4.5) | 50.36 | 288.01 | -237.66 |
| EUR_GBP | buy | 4 tick | in_sample | 10 | 4.00 | 22.73 (96.1) | 17.08 (2.4) | 21.44 (7.4) | -17.44 (-6.0) | 50.65 | 271.49 | -220.84 |
| EUR_GBP | buy | 5 tick | held_out | 10 | 5.00 | 22.13 (71.6) | 19.77 (9.6) | 22.88 (5.4) | -17.88 (-4.2) | 62.95 | 288.01 | -225.08 |
| EUR_GBP | buy | 5 tick | in_sample | 10 | 5.00 | 22.73 (96.1) | 17.08 (2.4) | 21.44 (7.4) | -16.44 (-5.7) | 63.32 | 271.49 | -208.17 |
| EUR_GBP | sell | 1 tick | held_out | 228 | 1.48 | 0.39 (0.8) | 0.17 (0.2) | 1.27 (0.9) | 0.21 (0.1) | 18.64 | 16.00 | 2.63 |
| EUR_GBP | sell | 1 tick | in_sample | 193 | 1.48 | 1.62 (3.7) | 0.70 (0.7) | 1.33 (0.9) | 0.16 (0.1) | 18.81 | 16.81 | 1.99 |
| EUR_GBP | sell | 2 tick | held_out | 10 | 2.00 | 22.89 (42.2) | 19.47 (1.6) | 22.34 (30.1) | -20.34 (-27.4) | 25.13 | 280.73 | -255.60 |
| EUR_GBP | sell | 2 tick | in_sample | 7 | 2.00 | 22.38 (78.3) | 22.69 (13.8) | 24.93 (4.7) | -22.93 (-4.4) | 25.35 | 315.91 | -290.56 |
| EUR_GBP | sell | 3 tick | held_out | 10 | 3.00 | 22.89 (42.2) | 19.47 (1.6) | 22.34 (30.1) | -19.34 (-26.0) | 37.70 | 280.73 | -243.04 |
| EUR_GBP | sell | 3 tick | in_sample | 7 | 3.00 | 22.38 (78.3) | 22.69 (13.8) | 24.93 (4.7) | -21.93 (-4.2) | 38.03 | 315.91 | -277.88 |
| EUR_GBP | sell | 4 tick | held_out | 10 | 4.00 | 22.89 (42.2) | 19.47 (1.6) | 22.34 (30.1) | -18.34 (-24.7) | 50.26 | 280.73 | -230.47 |
| EUR_GBP | sell | 4 tick | in_sample | 7 | 4.00 | 22.38 (78.3) | 22.69 (13.8) | 24.93 (4.7) | -20.93 (-4.0) | 50.70 | 315.91 | -265.20 |
| EUR_GBP | sell | 5 tick | held_out | 10 | 5.00 | 22.89 (42.2) | 19.47 (1.6) | 22.34 (30.1) | -17.34 (-23.3) | 62.83 | 280.73 | -217.90 |
| EUR_GBP | sell | 5 tick | in_sample | 7 | 5.00 | 22.38 (78.3) | 22.69 (13.8) | 24.93 (4.7) | -19.93 (-3.8) | 63.38 | 315.91 | -252.53 |
| EUR_JPY | buy | 1 pip | held_out | 361 | 100.50 | 67.89 (1.3) | 34.33 (0.3) | -27.71 (-0.2) | 128.21 (0.8) | 6.69 | -1.84 | 8.53 |
| EUR_JPY | buy | 1 pip | in_sample | 359 | 100.49 | 120.69 (2.1) | 167.91 (1.2) | 82.44 (0.4) | 18.06 (0.1) | 6.70 | 5.49 | 1.20 |
| EUR_JPY | buy | 2 pip | held_out | 177 | 200.50 | 66.66 (0.9) | 52.11 (0.3) | -56.11 (-0.2) | 256.61 (1.0) | 13.35 | -3.73 | 17.08 |
| EUR_JPY | buy | 2 pip | in_sample | 174 | 200.49 | 209.08 (2.4) | 234.10 (1.1) | 182.06 (0.6) | 18.43 (0.1) | 13.36 | 12.12 | 1.23 |
| EUR_JPY | buy | 3 pip | held_out | 63 | 300.49 | 225.59 (1.3) | 179.74 (0.5) | 34.05 (0.1) | 266.44 (0.6) | 20.01 | 2.27 | 17.74 |
| EUR_JPY | buy | 3 pip | in_sample | 63 | 300.47 | 451.94 (2.5) | 520.22 (1.2) | 372.26 (0.6) | -71.80 (-0.1) | 20.02 | 24.79 | -4.78 |
| EUR_JPY | buy | 4 pip | held_out | 5 | 400.35 | 4093.18 (95.3) | 4017.40 (14.6) | 3172.34 (1.7) | -2771.98 (-1.5) | 26.66 | 211.21 | -184.56 |
| EUR_JPY | buy | 4 pip | in_sample | 7 | 400.19 | 4122.76 (112.2) | 4180.37 (20.1) | 4360.04 (4.9) | -3959.85 (-4.5) | 26.65 | 290.37 | -263.72 |
| EUR_JPY | buy | 5 pip | held_out | 5 | 500.35 | 4093.18 (95.3) | 4017.40 (14.6) | 3172.34 (1.7) | -2671.98 (-1.4) | 33.31 | 211.21 | -177.90 |
| EUR_JPY | buy | 5 pip | in_sample | 7 | 500.19 | 4122.76 (112.2) | 4180.37 (20.1) | 4360.04 (4.9) | -3859.85 (-4.4) | 33.31 | 290.37 | -257.06 |
| EUR_JPY | sell | 1 pip | held_out | 363 | 100.49 | 153.10 (3.0) | 101.28 (0.8) | 154.71 (0.9) | -54.22 (-0.3) | 6.69 | 10.30 | -3.61 |
| EUR_JPY | sell | 1 pip | in_sample | 339 | 100.49 | 102.88 (2.1) | 118.28 (0.9) | 64.68 (0.3) | 35.81 (0.2) | 6.70 | 4.31 | 2.39 |
| EUR_JPY | sell | 2 pip | held_out | 194 | 200.49 | 230.13 (3.4) | 187.00 (1.0) | 225.41 (1.0) | -24.92 (-0.1) | 13.35 | 15.01 | -1.66 |
| EUR_JPY | sell | 2 pip | in_sample | 151 | 200.49 | 120.46 (1.4) | 88.65 (0.4) | 123.97 (0.4) | 76.52 (0.2) | 13.36 | 8.26 | 5.10 |
| EUR_JPY | sell | 3 pip | held_out | 68 | 300.48 | 413.57 (3.0) | 433.08 (1.1) | 475.10 (0.9) | -174.62 (-0.3) | 20.00 | 31.63 | -11.63 |
| EUR_JPY | sell | 3 pip | in_sample | 57 | 300.46 | 307.58 (1.5) | 372.64 (0.8) | 526.87 (0.8) | -226.41 (-0.4) | 20.02 | 35.10 | -15.08 |
| EUR_JPY | sell | 4 pip | held_out | 12 | 400.29 | 4081.54 (179.4) | 3975.46 (11.4) | 3969.41 (7.7) | -3569.16 (-7.0) | 26.64 | 264.22 | -237.57 |
| EUR_JPY | sell | 4 pip | in_sample | 9 | 400.18 | 4029.21 (57.5) | 3902.85 (10.7) | 3755.23 (6.7) | -3355.05 (-6.0) | 26.66 | 250.20 | -223.53 |
| EUR_JPY | sell | 5 pip | held_out | 12 | 500.29 | 4081.54 (179.4) | 3975.46 (11.4) | 3969.41 (7.7) | -3469.16 (-6.8) | 33.30 | 264.22 | -230.92 |
| EUR_JPY | sell | 5 pip | in_sample | 9 | 500.18 | 4029.21 (57.5) | 3902.85 (10.7) | 3755.23 (6.7) | -3255.05 (-5.8) | 33.32 | 250.20 | -216.87 |
| EUR_USD | buy | 1 tick | held_out | 293 | 1.50 | 0.08 (0.8) | -0.00 (-0.0) | -0.35 (-0.4) | 1.85 (2.0) | 15.00 | -3.46 | 18.46 |
| EUR_USD | buy | 1 tick | in_sample | 278 | 1.50 | 0.16 (2.0) | 0.47 (1.0) | 0.72 (0.8) | 0.78 (0.9) | 15.00 | 7.22 | 7.78 |
| EUR_USD | sell | 1 tick | held_out | 293 | 1.50 | 0.11 (1.0) | 0.38 (0.8) | 0.03 (0.0) | 1.47 (1.6) | 15.00 | 0.29 | 14.71 |
| EUR_USD | sell | 1 tick | in_sample | 260 | 1.50 | 0.04 (0.4) | -0.38 (-0.7) | -0.73 (-0.8) | 2.23 (2.4) | 15.00 | -7.31 | 22.31 |
| EUR_USD | sell | 2 tick | in_sample | 2 | 2.50 | -0.25 (-0.9) | -4.00 (-1.7) | -3.50 (-0.4) | 6.00 (0.7) | 25.00 | -35.00 | 60.00 |
| GBP_JPY | buy | 1 pip | held_out | 695 | 100.50 | 62.14 (6.1) | 143.18 (3.1) | 97.74 (1.1) | 2.76 (0.0) | 6.69 | 6.51 | 0.18 |
| GBP_JPY | buy | 1 pip | in_sample | 694 | 100.50 | 52.11 (6.3) | 186.87 (4.3) | 210.58 (2.4) | -110.08 (-1.2) | 6.70 | 14.03 | -7.33 |
| GBP_JPY | buy | 2 pip | held_out | 407 | 200.50 | 98.28 (6.6) | 239.07 (3.7) | 197.18 (1.7) | 3.32 (0.0) | 13.35 | 13.13 | 0.22 |
| GBP_JPY | buy | 2 pip | in_sample | 431 | 200.50 | 66.40 (5.6) | 235.32 (3.9) | 240.89 (2.1) | -40.39 (-0.4) | 13.36 | 16.05 | -2.69 |
| GBP_JPY | buy | 3 pip | held_out | 8 | 300.50 | 71.39 (2.3) | 736.54 (1.8) | -59.79 (-0.0) | 360.29 (0.3) | 20.00 | -3.98 | 23.99 |
| GBP_JPY | buy | 3 pip | in_sample | 8 | 300.50 | 94.11 (1.3) | 345.67 (1.0) | 248.11 (0.3) | 52.39 (0.1) | 20.02 | 16.53 | 3.49 |
| GBP_JPY | buy | 4 pip | held_out | 3 | 400.50 | 54.78 (1.0) | 1133.56 (2.0) | 833.44 (1.8) | -432.94 (-0.9) | 26.66 | 55.48 | -28.82 |
| GBP_JPY | buy | 4 pip | in_sample | 5 | 400.50 | 128.60 (1.6) | 387.73 (0.9) | 333.47 (0.4) | 67.03 (0.1) | 26.68 | 22.22 | 4.46 |
| GBP_JPY | sell | 1 pip | held_out | 688 | 100.50 | 71.64 (7.2) | 205.31 (4.3) | 209.40 (2.3) | -108.90 (-1.2) | 6.69 | 13.94 | -7.25 |
| GBP_JPY | sell | 1 pip | in_sample | 690 | 100.50 | 56.65 (6.3) | 168.58 (3.6) | 149.48 (1.5) | -48.98 (-0.5) | 6.70 | 9.96 | -3.26 |
| GBP_JPY | sell | 2 pip | held_out | 409 | 200.50 | 110.26 (7.4) | 335.60 (5.2) | 319.12 (2.5) | -118.62 (-0.9) | 13.35 | 21.25 | -7.90 |
| GBP_JPY | sell | 2 pip | in_sample | 409 | 200.50 | 83.60 (6.2) | 269.85 (4.2) | 242.19 (1.8) | -41.69 (-0.3) | 13.36 | 16.14 | -2.78 |
| GBP_JPY | sell | 3 pip | held_out | 16 | 300.50 | 131.06 (1.7) | 725.81 (3.0) | 858.96 (1.5) | -558.46 (-1.0) | 20.01 | 57.19 | -37.19 |
| GBP_JPY | sell | 3 pip | in_sample | 8 | 300.50 | 251.00 (3.8) | 590.81 (2.5) | 701.50 (1.0) | -401.00 (-0.6) | 20.02 | 46.73 | -26.71 |
| GBP_JPY | sell | 4 pip | held_out | 12 | 400.50 | 139.40 (1.6) | 775.70 (2.9) | 891.55 (1.5) | -491.05 (-0.8) | 26.66 | 59.36 | -32.70 |
| GBP_JPY | sell | 4 pip | in_sample | 5 | 400.50 | 237.33 (1.7) | 860.33 (1.8) | 1345.67 (1.5) | -945.17 (-1.1) | 26.68 | 89.65 | -62.97 |
| GBP_USD | buy | 1 tick | held_out | 321 | 1.50 | 0.09 (1.0) | 0.30 (0.7) | 0.05 (0.1) | 1.45 (1.7) | 15.00 | 0.45 | 14.55 |
| GBP_USD | buy | 1 tick | in_sample | 290 | 1.50 | 0.17 (2.0) | 0.27 (0.6) | 0.67 (0.7) | 0.83 (0.9) | 15.00 | 6.75 | 8.25 |
| GBP_USD | sell | 1 tick | held_out | 293 | 1.50 | 0.21 (2.0) | 0.20 (0.4) | -0.06 (-0.1) | 1.56 (1.8) | 15.00 | -0.59 | 15.59 |
| GBP_USD | sell | 1 tick | in_sample | 283 | 1.50 | 0.03 (0.3) | -0.13 (-0.3) | -0.02 (-0.0) | 1.52 (1.6) | 15.00 | -0.17 | 15.17 |
| GBP_USD | sell | 2 tick | in_sample | 3 | 2.50 | -2.50 (-1.6) | -3.75 (-2.1) | 0.00 (0.0) | 2.50 (0.4) | 25.00 | 0.00 | 25.00 |
| USD_JPY | buy | 1 pip | held_out | 348 | 100.50 | 0.64 (0.3) | -2.09 (-0.2) | 2.67 (0.1) | 97.83 (4.3) | 6.69 | 0.18 | 6.51 |
| USD_JPY | buy | 1 pip | in_sample | 339 | 100.50 | -0.19 (-0.1) | -1.44 (-0.1) | -10.60 (-0.5) | 111.10 (4.9) | 6.70 | -0.71 | 7.40 |
| USD_JPY | buy | 2 pip | held_out | 144 | 200.50 | -1.27 (-0.4) | 3.35 (0.2) | 7.64 (0.2) | 192.86 (5.2) | 13.35 | 0.51 | 12.84 |
| USD_JPY | buy | 2 pip | in_sample | 157 | 200.50 | -1.91 (-0.6) | -5.68 (-0.4) | -19.50 (-0.6) | 220.00 (6.3) | 13.36 | -1.30 | 14.66 |
| USD_JPY | sell | 1 pip | held_out | 369 | 100.50 | 0.90 (0.4) | 4.34 (0.4) | 4.89 (0.2) | 95.61 (4.5) | 6.69 | 0.33 | 6.36 |
| USD_JPY | sell | 1 pip | in_sample | 335 | 100.50 | -0.59 (-0.3) | -0.73 (-0.1) | 1.73 (0.1) | 98.77 (4.3) | 6.70 | 0.12 | 6.58 |
| USD_JPY | sell | 2 pip | held_out | 153 | 200.50 | 3.15 (0.9) | 7.88 (0.6) | 7.66 (0.2) | 192.84 (6.2) | 13.35 | 0.51 | 12.84 |
| USD_JPY | sell | 2 pip | in_sample | 128 | 200.50 | -2.34 (-0.7) | -15.48 (-1.0) | -12.64 (-0.4) | 213.14 (6.1) | 13.36 | -0.84 | 14.20 |

- Adverse selection (positive Markout holding in both Halves): EUR_GBP buy Offset 2 h=1 (22.73 / 21.60); EUR_GBP buy Offset 2 h=5 (17.08 / 19.19); EUR_GBP buy Offset 2 h=10 (21.44 / 22.13); EUR_GBP buy Offset 3 h=1 (22.73 / 22.13); EUR_GBP buy Offset 3 h=5 (17.08 / 19.77); EUR_GBP buy Offset 3 h=10 (21.44 / 22.88); EUR_GBP buy Offset 4 h=1 (22.73 / 22.13); EUR_GBP buy Offset 4 h=5 (17.08 / 19.77); EUR_GBP buy Offset 4 h=10 (21.44 / 22.88); EUR_GBP buy Offset 5 h=1 (22.73 / 22.13); EUR_GBP buy Offset 5 h=5 (17.08 / 19.77); EUR_GBP buy Offset 5 h=10 (21.44 / 22.88); EUR_GBP sell Offset 2 h=1 (22.38 / 22.89); EUR_GBP sell Offset 2 h=10 (24.93 / 22.34); EUR_GBP sell Offset 3 h=1 (22.38 / 22.89); EUR_GBP sell Offset 3 h=10 (24.93 / 22.34); EUR_GBP sell Offset 4 h=1 (22.38 / 22.89); EUR_GBP sell Offset 4 h=10 (24.93 / 22.34); EUR_GBP sell Offset 5 h=1 (22.38 / 22.89); EUR_GBP sell Offset 5 h=10 (24.93 / 22.34); EUR_JPY buy Offset 4 h=1 (4122.76 / 4093.18); EUR_JPY buy Offset 4 h=5 (4180.37 / 4017.40); EUR_JPY buy Offset 5 h=1 (4122.76 / 4093.18); EUR_JPY buy Offset 5 h=5 (4180.37 / 4017.40); EUR_JPY sell Offset 1 h=1 (102.88 / 153.10); EUR_JPY sell Offset 4 h=1 (4029.21 / 4081.54); EUR_JPY sell Offset 4 h=5 (3902.85 / 3975.46); EUR_JPY sell Offset 4 h=10 (3755.23 / 3969.41); EUR_JPY sell Offset 5 h=1 (4029.21 / 4081.54); EUR_JPY sell Offset 5 h=5 (3902.85 / 3975.46); EUR_JPY sell Offset 5 h=10 (3755.23 / 3969.41); GBP_JPY buy Offset 1 h=1 (52.11 / 62.14); GBP_JPY buy Offset 1 h=5 (186.87 / 143.18); GBP_JPY buy Offset 2 h=1 (66.40 / 98.28); GBP_JPY buy Offset 2 h=5 (235.32 / 239.07); GBP_JPY sell Offset 1 h=1 (56.65 / 71.64); GBP_JPY sell Offset 1 h=5 (168.58 / 205.31); GBP_JPY sell Offset 2 h=1 (83.60 / 110.26); GBP_JPY sell Offset 2 h=5 (269.85 / 335.60); GBP_JPY sell Offset 3 h=5 (590.81 / 725.81).
- Markouts in our favour that hold: none.
- Positive keep that holds in both Halves: USD_JPY buy Offset 1 (111.10 / 97.83 ticks, 7.40 / 6.51 USD); USD_JPY buy Offset 2 (220.00 / 192.86 ticks, 14.66 / 12.84 USD); USD_JPY sell Offset 1 (98.77 / 95.61 ticks, 6.58 / 6.36 USD); USD_JPY sell Offset 2 (213.14 / 192.84 ticks, 14.20 / 12.84 USD).
- Negative keep that holds in both Halves: EUR_GBP buy Offset 2 (-19.44 / -20.11 ticks, -246.16 / -253.19 USD); EUR_GBP buy Offset 3 (-18.44 / -19.88 ticks, -233.50 / -250.25 USD); EUR_GBP buy Offset 4 (-17.44 / -18.88 ticks, -220.84 / -237.66 USD); EUR_GBP buy Offset 5 (-16.44 / -17.88 ticks, -208.17 / -225.08 USD); EUR_GBP sell Offset 2 (-22.93 / -20.34 ticks, -290.56 / -255.60 USD); EUR_GBP sell Offset 3 (-21.93 / -19.34 ticks, -277.88 / -243.04 USD); EUR_GBP sell Offset 4 (-20.93 / -18.34 ticks, -265.20 / -230.47 USD); EUR_GBP sell Offset 5 (-19.93 / -17.34 ticks, -252.53 / -217.90 USD); EUR_JPY sell Offset 4 (-3355.05 / -3569.16 ticks, -223.53 / -237.57 USD); EUR_JPY sell Offset 5 (-3255.05 / -3469.16 ticks, -216.87 / -230.92 USD).

Figure: `figures/markouts.png` (against the Mid; solid in-sample, dashed held-out).

### Fair value candidates

RMSE = root mean square of Mid(t+h) - candidate(t) in ticks (lower predicts the Mid better; the Mid itself
is the no-change baseline). Slope: OLS of Mid(t+h) - Mid(t) on candidate(t) - Mid(t); 1 means the Mid moves
all the way to the candidate. t is divided by sqrt(h) for overlapping windows. Cross rate from the USD Pairs.

| Pair | candidate | Half | RMSE h=1 | slope h=1 (t) | RMSE h=5 | slope h=5 (t) | RMSE h=10 | slope h=10 (t) |
|---|---|---|---|---|---|---|---|---|
| EUR_GBP | Mid | in_sample | 5.17 | - | 5.58 | - | 5.75 | - |
| EUR_GBP | Mid | held_out | 5.51 | - | 5.97 | - | 5.99 | - |
| EUR_GBP | Wall mid | in_sample | 4.15 | 1.858 (45.3) | 4.73 | 1.756 (16.2) | 4.85 | 1.866 (12.1) |
| EUR_GBP | Wall mid | held_out | 4.44 | 1.896 (45.2) | 5.02 | 1.887 (17.4) | 5.05 | 1.894 (12.2) |
| EUR_GBP | Cross rate | in_sample | 3.84 | 0.978 (45.1) | 4.53 | 0.926 (16.2) | 4.57 | 0.986 (12.1) |
| EUR_GBP | Cross rate | held_out | 4.09 | 1.003 (45.1) | 4.71 | 1.000 (17.5) | 4.74 | 1.001 (12.2) |
| EUR_JPY | Mid | in_sample | 922.64 | - | 1031.17 | - | 1175.07 | - |
| EUR_JPY | Mid | held_out | 967.93 | - | 1062.97 | - | 1183.75 | - |
| EUR_JPY | Wall mid | in_sample | 741.41 | 1.915 (46.0) | 883.46 | 1.825 (15.8) | 1045.95 | 1.841 (9.4) |
| EUR_JPY | Wall mid | held_out | 773.97 | 1.949 (47.3) | 894.82 | 1.933 (17.5) | 1029.25 | 2.010 (11.0) |
| EUR_JPY | Cross rate | in_sample | 680.83 | 0.991 (45.7) | 844.54 | 0.943 (15.7) | 1010.69 | 0.954 (9.4) |
| EUR_JPY | Cross rate | held_out | 703.71 | 1.012 (47.2) | 837.55 | 1.004 (17.5) | 973.08 | 1.043 (11.0) |
| EUR_USD | Mid | in_sample | 1.57 | - | 3.54 | - | 4.97 | - |
| EUR_USD | Mid | held_out | 1.64 | - | 3.50 | - | 4.77 | - |
| EUR_USD | Wall mid | in_sample | 1.57 | - | 3.54 | - | 4.97 | - |
| EUR_USD | Wall mid | held_out | 1.64 | - | 3.50 | - | 4.77 | - |
| GBP_JPY | Mid | in_sample | 227.69 | - | 515.84 | - | 731.14 | - |
| GBP_JPY | Mid | held_out | 238.05 | - | 513.42 | - | 706.04 | - |
| GBP_JPY | Wall mid | in_sample | 227.69 | - | 515.84 | - | 731.14 | - |
| GBP_JPY | Wall mid | held_out | 238.05 | - | 513.42 | - | 706.04 | - |
| GBP_JPY | Cross rate | in_sample | 231.86 | -0.014 (-0.1) | 516.96 | 0.187 (0.3) | 732.28 | 0.045 (0.0) |
| GBP_JPY | Cross rate | held_out | 241.86 | 0.016 (0.1) | 515.17 | 0.032 (0.1) | 707.72 | -0.110 (-0.1) |
| GBP_USD | Mid | in_sample | 1.54 | - | 3.40 | - | 4.77 | - |
| GBP_USD | Mid | held_out | 1.60 | - | 3.39 | - | 4.63 | - |
| GBP_USD | Wall mid | in_sample | 1.54 | - | 3.40 | - | 4.77 | - |
| GBP_USD | Wall mid | held_out | 1.60 | - | 3.39 | - | 4.63 | - |
| USD_JPY | Mid | in_sample | 42.14 | - | 87.16 | - | 119.92 | - |
| USD_JPY | Mid | held_out | 40.45 | - | 83.97 | - | 123.05 | - |
| USD_JPY | Wall mid | in_sample | 42.14 | - | 87.16 | - | 119.92 | - |
| USD_JPY | Wall mid | held_out | 40.45 | - | 83.97 | - | 123.05 | - |

Chosen Fair value (lowest in-sample RMSE at h=10): EUR_GBP: Cross rate, EUR_JPY: Cross rate, EUR_USD: Mid, GBP_JPY: Mid, GBP_USD: Mid, USD_JPY: Mid.

### Crosses vs Cross rates

Deviation = cross Mid - Cross rate (from the USD Pairs' Mids), ticks. ACF = lag-1 autocorrelation of the
deviation level; ADF with a constant on the deviation (coef < 0: pulled back to a level).

| Pair | Half | mean | sd | min | max | lag-1 ACF | ADF coef | ADF t | ADF p |
|---|---|---|---|---|---|---|---|---|---|
| EUR_GBP | in_sample | +0.14 | 3.54 | -23.0 | +22.9 | +0.002 | -1.0606 | -13.11 | 1.67e-24 |
| EUR_JPY | in_sample | +0.92 | 633.70 | -4186.2 | +4195.2 | +0.003 | -0.9970 | -49.39 | 0 |
| GBP_JPY | in_sample | +0.33 | 43.21 | -75.5 | +75.5 | -0.032 | -1.0317 | -51.60 | 0 |
| EUR_GBP | held_out | -0.07 | 3.70 | -23.2 | +23.0 | +0.001 | -0.9995 | -49.57 | 0 |
| EUR_JPY | held_out | +6.00 | 656.83 | -4168.7 | +4176.9 | -0.016 | -0.9686 | -27.49 | 0 |
| GBP_JPY | held_out | +1.25 | 43.42 | -75.9 | +75.0 | -0.023 | -1.0229 | -51.12 | 0 |

### Triangle arbitrage

Round trip along each currency cycle at best bids and asks (no Fair value), size = the Lots all three legs'
best levels allow, profit in the start currency at USD-Pair Mids. Lots on the first leg. Residual = USD value
of the fractional Lots left open if every leg is rounded to whole Lots, per tick with profit:
an open Balance, not PnL (exact rounded execution not run).

| cycle | Half | ticks with profit | mean Lots | mean USD when profitable | USD total | mean residual USD |
|---|---|---|---|---|---|---|
| EUR>GBP>JPY>EUR | in_sample | 67 | 2.00 | 464.8 | 31141 | 34229 |
| EUR>GBP>JPY>EUR | held_out | 61 | 2.00 | 450.6 | 27487 | 33817 |
| EUR>JPY>GBP>EUR | in_sample | 52 | 2.00 | 462.3 | 24041 | 34269 |
| EUR>JPY>GBP>EUR | held_out | 71 | 2.00 | 451.5 | 32058 | 33909 |
| USD>EUR>GBP>USD | in_sample | 39 | 2.00 | 447.0 | 17432 | 33323 |
| USD>EUR>GBP>USD | held_out | 31 | 2.00 | 442.6 | 13720 | 32850 |
| USD>GBP>EUR>USD | in_sample | 23 | 1.73 | 446.9 | 10278 | 34365 |
| USD>GBP>EUR>USD | held_out | 37 | 1.73 | 443.1 | 16396 | 33927 |
| USD>EUR>JPY>USD | in_sample | 30 | 2.00 | 445.1 | 13353 | 20035 |
| USD>EUR>JPY>USD | held_out | 34 | 2.00 | 440.4 | 14974 | 18827 |
| USD>JPY>EUR>USD | in_sample | 29 | 2.19 | 441.0 | 12789 | 19052 |
| USD>JPY>EUR>USD | held_out | 30 | 2.18 | 440.5 | 13214 | 18050 |
| USD>GBP>JPY>USD | in_sample | 0 | - | - | 0 | - |
| USD>GBP>JPY>USD | held_out | 0 | - | - | 0 | - |
| USD>JPY>GBP>USD | in_sample | 0 | - | - | 0 | - |
| USD>JPY>GBP>USD | held_out | 0 | - | - | 0 | - |

### Ceilings

Per Pair: Lot-ticks and USD summed over the Half, against the chosen Fair value. Market making: every Bot
order at its own price; taking: every book level better than Fair value; no limit on either. Directional:
|Fair value change| x the most Lots the limit allows on the Pair alone, scale only. Triangles are summed
over cycles; they reuse book levels the takes also count, so the tactics overlap and the totals are loose.

| Pair | Half | MM Lot-ticks | MM USD | taking Lot-ticks | taking USD | directional Lot-ticks (scale only) | directional USD (scale only) |
|---|---|---|---|---|---|---|---|
| EUR_GBP | in_sample | 7240 | 91728 | 2644 | 33498 | 25731997 | 325991542 |
| EUR_GBP | held_out | 7929 | 99810 | 2898 | 36464 | 26736077 | 336520031 |
| EUR_JPY | in_sample | 1319293 | 87894 | 466026 | 31047 | 21377386 | 1424178 |
| EUR_JPY | held_out | 1416089 | 94273 | 503182 | 33496 | 22351095 | 1487955 |
| EUR_USD | in_sample | 9794 | 97935 | 0 | 0 | 19083835 | 190838350 |
| EUR_USD | held_out | 10490 | 104900 | 0 | 0 | 19978582 | 199785820 |
| GBP_JPY | in_sample | 4500650 | 299839 | 0 | 0 | 18093920 | 1205431 |
| GBP_JPY | held_out | 4587001 | 305369 | 0 | 0 | 18890781 | 1257598 |
| GBP_USD | in_sample | 10895 | 108950 | 0 | 0 | 17056279 | 170562790 |
| GBP_USD | held_out | 11178 | 111775 | 0 | 0 | 18002326 | 180023260 |
| USD_JPY | in_sample | 1225189 | 81622 | 0 | 0 | 5525124 | 368089 |
| USD_JPY | held_out | 1290523 | 85912 | 0 | 0 | 5321184 | 354236 |

USD totals per Half:

| Half | market making | taking | triangle | directional (scale only) |
|---|---|---|---|---|
| in_sample | 767968 | 64545 | 109035 | 690390380 |
| held_out | 802039 | 69960 | 117849 | 719428900 |

### Opportunity checklist

Every item on the opportunity checklist (docs/COMPETITION_BRIEF.md), found or absent. Found
needs the effect to hold in both Halves (findings rule) unless the evidence says otherwise.

| item | verdict | evidence (in-sample / held-out) |
|---|---|---|
| Stable / drifting assets | absent: no Pair's drift holds in both Halves | drift in ticks per tick: EUR_GBP +0.0048 (t 0.0) / +0.0138 (t 0.1); EUR_JPY -1.14 (t -0.1) / +2.96 (t 0.2); EUR_USD -0.0236 (t -0.8) / +0.0172 (t 0.5); GBP_JPY -4.3 (t -0.9) / +2.36 (t 0.5); GBP_USD -0.0348 (t -1.1) / +0.0128 (t 0.4); USD_JPY +0.702 (t 0.8) / +0.373 (t 0.5). Fair value: EUR_GBP Cross rate, EUR_JPY Cross rate, EUR_USD Mid, GBP_JPY Mid, GBP_USD Mid, USD_JPY Mid |
| Wide fills | absent: Bots trade no further from Fair value facing thin levels | 0 empty book sides over both Halves; thin best levels only on EUR_GBP, EUR_JPY; see Wide fills |
| Predictable Bots | absent: no period, no repeat across Halves, no link across Pairs | 18 periodicity tests, 18 across-Half correlations, 45 across-Pair tests; see Predictable Bots |
| Mean reversion to a fixed level | absent: no Pair's ADF holds in both Halves | ADF coef: EUR_GBP -0.0205 (t -0.2) / -0.00671 (t 0.0); EUR_JPY -0.0176 (t -1.5) / -0.0011 (t 0.0); EUR_USD -0.00394 (t -0.6) / -0.000701 (t 0.0); GBP_JPY -0.00132 (t 0.0) / -0.000433 (t 0.0); GBP_USD -0.00124 (t 0.0) / -0.000536 (t 0.0); USD_JPY -0.00315 (t -0.6) / -0.00489 (t -1.2). Crosses revert to their Cross rate instead: see Crosses vs Cross rates |
| Options | absent | the only products are the 6 Pairs (EUR_GBP, EUR_JPY, EUR_USD, GBP_JPY, GBP_USD, USD_JPY); no strike, expiry or option product |
| Named counterparties | absent | Bot file columns: bid_price_1, bid_volume_1, ask_price_1, ask_volume_1, product, timestamp; no buyer or seller IDs |
| Product groups | found: constant product GBP_JPY - GBP_USD - USD_JPY (0.0632 / 0.0832) (3-Pair products are triangle identities: Crosses vs Cross rates); Mid jumps snap back: EUR_GBP +0.47 (t 9.8) / +0.49 (t 10.3); EUR_JPY +0.5 (t 11.2) / +0.506 (t 10.5) (compare the lag-1 ACF under Price dynamics) | lowest sum ratio 0.7147, lowest product ratio 0.0632 in-sample; Mid-change correlations holding: EUR_GBP/EUR_USD, EUR_GBP/GBP_JPY, EUR_GBP/GBP_USD, EUR_JPY/EUR_USD, GBP_JPY/GBP_USD, GBP_JPY/USD_JPY; top return R^2 GBP_JPY on GBP_USD 0.872 / 0.891; see Product groups |
| Market making | found, same-tick Edge before Markout (see Markouts for keep): EUR_GBP +0.182 (t 2.1) / +0.198 (t 2.2); EUR_JPY +52.2 (t 3.8) / +59.5 (t 4.8); EUR_USD +0.625 (t 26.7) / +0.67 (t 28.7); GBP_JPY +150 (t 67.4) / +145 (t 61.1); GBP_USD +0.677 (t 27.4) / +0.645 (t 26.1); USD_JPY +87.9 (t 28.3) / +93.5 (t 30.9) | Edge in ticks per Lot: EUR_GBP +0.182 (t 2.1) / +0.198 (t 2.2); EUR_JPY +52.2 (t 3.8) / +59.5 (t 4.8); EUR_USD +0.625 (t 26.7) / +0.67 (t 28.7); GBP_JPY +150 (t 67.4) / +145 (t 61.1); GBP_USD +0.677 (t 27.4) / +0.645 (t 26.1); USD_JPY +87.9 (t 28.3) / +93.5 (t 30.9); see Market making inside the spread |

#### Wide fills

Thin = best level below 3 Lots (no book side is ever empty). Edge = Bot price against the chosen Fair
value in ticks, positive when the Bot pays us. Facing thin = the Bot trades into a thin best level.

| Pair | Half | thin bid share | thin ask share | Bot orders facing thin | Edge facing thin: mean | max | Edge otherwise: mean | max | difference (t) |
|---|---|---|---|---|---|---|---|---|---|
| EUR_GBP | in_sample | 0.016 | 0.009 | 17 | +0.5 | +2.4 | +0.5 | +2.7 | -0.0 (-0.2) |
| EUR_GBP | held_out | 0.012 | 0.015 | 20 | +0.3 | +1.2 | +0.6 | +3.0 | -0.3 (-2.6) |
| EUR_JPY | in_sample | 0.012 | 0.012 | 16 | +44.1 | +268.7 | +104.3 | +622.9 | -60.2 (-2.1) |
| EUR_JPY | held_out | 0.014 | 0.012 | 18 | +144.1 | +378.4 | +107.5 | +612.1 | +36.5 (1.4) |
| EUR_USD | in_sample | 0.000 | 0.000 | 0 | - | - | +0.7 | +3.5 | - |
| EUR_USD | held_out | 0.000 | 0.000 | 0 | - | - | +0.8 | +3.5 | - |
| GBP_JPY | in_sample | 0.000 | 0.000 | 0 | - | - | +210.5 | +2005.5 | - |
| GBP_JPY | held_out | 0.000 | 0.000 | 0 | - | - | +210.1 | +1775.5 | - |
| GBP_USD | in_sample | 0.000 | 0.000 | 0 | - | - | +0.8 | +4.5 | - |
| GBP_USD | held_out | 0.000 | 0.000 | 0 | - | - | +0.8 | +5.5 | - |
| USD_JPY | in_sample | 0.000 | 0.000 | 0 | - | - | +97.8 | +515.5 | - |
| USD_JPY | held_out | 0.000 | 0.000 | 0 | - | - | +102.6 | +494.5 | - |

#### Predictable Bots

Per tick and Pair: activity = live Bot sides (0-2), size = Bot Lots on both sides, direction = buy - sell
Lots. Period = the largest periodogram peak, tested by Fisher's g (findings t = normal quantile of p, p >= .5
-> 0; effect = the period, so holding needs a significant peak in both Halves at periods within 2x). Across
Halves: correlation of the i-th tick in-sample with the i-th tick held-out, t = r sqrt(n-2)/sqrt(1-r^2)
(one number, so not a findings test; |t| >= 2 counts as a repeat).

| Pair | series | in-sample period | g | p | held-out period | g | p | across-Halves r (t) |
|---|---|---|---|---|---|---|---|---|
| EUR_GBP | activity | 5.7 | 0.0081 | 0.0493 | 9.8 | 0.0059 | 0.766 | -0.000 (-0.0) |
| EUR_GBP | size | 5.7 | 0.0063 | 0.452 | 2.8 | 0.0052 | 1 | -0.005 (-0.2) |
| EUR_GBP | direction | 2.8 | 0.0072 | 0.142 | 3.3 | 0.0075 | 0.102 | +0.011 (0.5) |
| EUR_JPY | activity | 8.9 | 0.0083 | 0.0402 | 3.0 | 0.0067 | 0.296 | +0.013 (0.6) |
| EUR_JPY | size | 8.9 | 0.0076 | 0.0935 | 3.9 | 0.0063 | 0.464 | +0.015 (0.7) |
| EUR_JPY | direction | 34.7 | 0.0053 | 1 | 3.4 | 0.0063 | 0.483 | +0.000 (0.0) |
| EUR_USD | activity | 3.4 | 0.0062 | 0.566 | 4.5 | 0.0045 | 1 | +0.029 (1.5) |
| EUR_USD | size | 5.3 | 0.0053 | 1 | 89.3 | 0.0053 | 1 | +0.019 (0.9) |
| EUR_USD | direction | 55.6 | 0.0066 | 0.333 | 11.8 | 0.0067 | 0.274 | +0.014 (0.7) |
| GBP_JPY | activity | 6.3 | 0.0058 | 0.86 | 7.9 | 0.0051 | 1 | +0.003 (0.2) |
| GBP_JPY | size | 2.1 | 0.0052 | 1 | 2.9 | 0.0067 | 0.285 | +0.008 (0.4) |
| GBP_JPY | direction | 2.2 | 0.0066 | 0.328 | 7.0 | 0.0059 | 0.759 | -0.003 (-0.1) |
| GBP_USD | activity | 5.9 | 0.0052 | 1 | 3.6 | 0.0063 | 0.455 | -0.018 (-0.9) |
| GBP_USD | size | 3.4 | 0.0052 | 1 | 2.0 | 0.0058 | 0.864 | -0.024 (-1.2) |
| GBP_USD | direction | 2.5 | 0.0057 | 1 | 5.1 | 0.0070 | 0.184 | +0.007 (0.3) |
| USD_JPY | activity | 28.4 | 0.0051 | 1 | 2.2 | 0.0075 | 0.103 | -0.008 (-0.4) |
| USD_JPY | size | 2.7 | 0.0051 | 1 | 2.2 | 0.0078 | 0.0749 | -0.004 (-0.2) |
| USD_JPY | direction | 8.4 | 0.0056 | 1 | 2.2 | 0.0060 | 0.713 | -0.015 (-0.7) |

Across Pairs: correlation of the same tick's Bot activity, size and direction between two Pairs.

| Pairs | series | in-sample r (t) | held-out r (t) | verdict |
|---|---|---|---|---|
| EUR_GBP/EUR_JPY | activity | +0.002 (0.1) | +0.000 (0.0) | does not hold |
| EUR_GBP/EUR_JPY | size | -0.001 (-0.1) | -0.004 (-0.2) | does not hold |
| EUR_GBP/EUR_JPY | direction | -0.011 (-0.5) | +0.026 (1.3) | does not hold |
| EUR_GBP/EUR_USD | activity | +0.034 (1.7) | +0.002 (0.1) | does not hold |
| EUR_GBP/EUR_USD | size | +0.039 (2.0) | -0.011 (-0.6) | does not hold |
| EUR_GBP/EUR_USD | direction | -0.021 (-1.0) | -0.011 (-0.6) | does not hold |
| EUR_GBP/GBP_JPY | activity | -0.007 (-0.3) | +0.017 (0.8) | does not hold |
| EUR_GBP/GBP_JPY | size | -0.029 (-1.5) | +0.017 (0.9) | does not hold |
| EUR_GBP/GBP_JPY | direction | -0.002 (-0.1) | +0.018 (0.9) | does not hold |
| EUR_GBP/GBP_USD | activity | -0.010 (-0.5) | +0.010 (0.5) | does not hold |
| EUR_GBP/GBP_USD | size | -0.016 (-0.8) | +0.021 (1.0) | does not hold |
| EUR_GBP/GBP_USD | direction | -0.001 (-0.1) | -0.037 (-1.9) | does not hold |
| EUR_GBP/USD_JPY | activity | -0.017 (-0.8) | +0.012 (0.6) | does not hold |
| EUR_GBP/USD_JPY | size | -0.010 (-0.5) | +0.009 (0.4) | does not hold |
| EUR_GBP/USD_JPY | direction | +0.054 (2.7) | -0.012 (-0.6) | does not hold |
| EUR_JPY/EUR_USD | activity | +0.023 (1.2) | -0.000 (-0.0) | does not hold |
| EUR_JPY/EUR_USD | size | +0.036 (1.8) | -0.002 (-0.1) | does not hold |
| EUR_JPY/EUR_USD | direction | +0.014 (0.7) | +0.028 (1.4) | does not hold |
| EUR_JPY/GBP_JPY | activity | -0.014 (-0.7) | +0.016 (0.8) | does not hold |
| EUR_JPY/GBP_JPY | size | -0.013 (-0.6) | +0.010 (0.5) | does not hold |
| EUR_JPY/GBP_JPY | direction | +0.028 (1.4) | +0.016 (0.8) | does not hold |
| EUR_JPY/GBP_USD | activity | -0.024 (-1.2) | -0.009 (-0.4) | does not hold |
| EUR_JPY/GBP_USD | size | -0.021 (-1.1) | +0.002 (0.1) | does not hold |
| EUR_JPY/GBP_USD | direction | -0.005 (-0.2) | -0.016 (-0.8) | does not hold |
| EUR_JPY/USD_JPY | activity | -0.023 (-1.1) | -0.036 (-1.8) | does not hold |
| EUR_JPY/USD_JPY | size | -0.013 (-0.6) | -0.029 (-1.5) | does not hold |
| EUR_JPY/USD_JPY | direction | -0.002 (-0.1) | +0.003 (0.2) | does not hold |
| EUR_USD/GBP_JPY | activity | -0.010 (-0.5) | +0.014 (0.7) | does not hold |
| EUR_USD/GBP_JPY | size | -0.028 (-1.4) | +0.013 (0.6) | does not hold |
| EUR_USD/GBP_JPY | direction | +0.008 (0.4) | -0.002 (-0.1) | does not hold |
| EUR_USD/GBP_USD | activity | +0.015 (0.8) | +0.019 (1.0) | does not hold |
| EUR_USD/GBP_USD | size | +0.014 (0.7) | +0.017 (0.8) | does not hold |
| EUR_USD/GBP_USD | direction | +0.013 (0.7) | -0.007 (-0.4) | does not hold |
| EUR_USD/USD_JPY | activity | +0.011 (0.5) | -0.011 (-0.5) | does not hold |
| EUR_USD/USD_JPY | size | +0.006 (0.3) | +0.001 (0.0) | does not hold |
| EUR_USD/USD_JPY | direction | +0.008 (0.4) | +0.024 (1.2) | does not hold |
| GBP_JPY/GBP_USD | activity | -0.001 (-0.1) | +0.026 (1.3) | does not hold |
| GBP_JPY/GBP_USD | size | -0.011 (-0.6) | +0.036 (1.8) | does not hold |
| GBP_JPY/GBP_USD | direction | -0.031 (-1.5) | -0.022 (-1.1) | does not hold |
| GBP_JPY/USD_JPY | activity | +0.005 (0.2) | -0.009 (-0.4) | does not hold |
| GBP_JPY/USD_JPY | size | -0.006 (-0.3) | -0.007 (-0.4) | does not hold |
| GBP_JPY/USD_JPY | direction | +0.007 (0.3) | +0.016 (0.8) | does not hold |
| GBP_USD/USD_JPY | activity | -0.010 (-0.5) | +0.004 (0.2) | does not hold |
| GBP_USD/USD_JPY | size | -0.021 (-1.1) | +0.002 (0.1) | does not hold |
| GBP_USD/USD_JPY | direction | +0.016 (0.8) | +0.039 (2.0) | does not hold |

#### Mean reversion to a fixed level

ADF with a constant on each Half's Mid level (test recorded under Price dynamics); half-life = ln 2 / -coef
ticks. Shift = held-out mean Mid - in-sample mean Mid, in in-sample sds: a fixed level keeps it near 0.

| Pair | mean Mid in / out | sd in / out | shift (in-sample sds) | ADF coef (t) in / out | half-life in / out | verdict |
|---|---|---|---|---|---|---|
| EUR_GBP | 8664.7 / 8672.3 | 8.0 / 9.3 | +0.95 | -0.0205 (t -0.2) / -0.00671 (t 0.0) | 34 / 103 | does not hold |
| EUR_JPY | 1647729.3 / 1639611.4 | 2466.6 / 4095.0 | -3.29 | -0.0176 (t -1.5) / -0.0011 (t 0.0) | 39 / 630 | does not hold |
| EUR_USD | 10977.3 / 10915.1 | 16.4 / 26.9 | -3.80 | -0.00394 (t -0.6) / -0.000701 (t 0.0) | 176 / 989 | does not hold |
| GBP_JPY | 1901684.2 / 1890605.6 | 3592.5 / 3966.1 | -3.08 | -0.00132 (t 0.0) / -0.000433 (t 0.0) | 525 / 1600 | does not hold |
| GBP_USD | 12669.2 / 12586.0 | 24.8 / 25.9 | -3.35 | -0.00124 (t 0.0) / -0.000536 (t 0.0) | 558 / 1293 | does not hold |
| USD_JPY | 1501031.7 / 1502148.3 | 540.0 / 414.5 | +2.07 | -0.00315 (t -0.6) / -0.00489 (t -1.2) | 220 / 142 | does not hold |

#### Product groups

Every combination of 2 or 3 Pairs with +-1 coefficients, on Mid levels (sum) and log Mid levels (product).
Ratio = sd of the combination / smallest sd among its Pairs: near 0 means a constant sum or product. The five
lowest in-sample ratios per kind, with held-out beside them. Mirrored Pairs would show as a 2-Pair sum.
Found when below 0.1 in both Halves. A 3-Pair product is a triangle identity: a cross against its Cross rate.

| kind | combination | in-sample ratio | held-out ratio |
|---|---|---|---|
| sum | EUR_USD - GBP_USD | 0.7147 | 0.4091 |
| sum | EUR_JPY - GBP_JPY | 0.7477 | 0.4360 |
| sum | EUR_GBP - EUR_USD + GBP_USD | 0.7566 | 0.5606 |
| sum | EUR_GBP + EUR_USD | 1.9590 | 3.5213 |
| sum | EUR_JPY + GBP_JPY | 2.3840 | 1.9855 |
| product | GBP_JPY - GBP_USD - USD_JPY | 0.0632 | 0.0832 |
| product | GBP_JPY - GBP_USD | 0.1909 | 0.1345 |
| product | EUR_JPY - EUR_USD | 0.3585 | 0.1936 |
| product | EUR_GBP - EUR_USD + GBP_USD | 0.4432 | 0.3976 |
| product | EUR_USD - GBP_USD | 0.5578 | 0.4789 |

Beta-linked returns: OLS of one Pair's log Mid change on another's per Half (the Mid-change correlation
tests under Price dynamics already test the link); the five largest in-sample R^2.

| y | x | in-sample beta (t) | R^2 | held-out beta (t) | R^2 |
|---|---|---|---|---|---|
| GBP_JPY | GBP_USD | +0.919 (130.6) | 0.872 | +0.934 (142.6) | 0.891 |
| EUR_JPY | EUR_USD | +1.004 (13.2) | 0.066 | +0.996 (13.1) | 0.065 |
| GBP_JPY | USD_JPY | +0.895 (10.7) | 0.044 | +0.923 (10.1) | 0.039 |
| EUR_GBP | EUR_USD | +0.789 (9.6) | 0.036 | +1.009 (12.3) | 0.057 |
| EUR_GBP | GBP_JPY | -0.907 (-9.3) | 0.033 | -1.035 (-10.5) | 0.042 |

Jumps: Mid changes of 3 sd of the Half's changes or more; reversal = -(Mid 5 ticks after the
jump - Mid at the jump) / jump (1 = fully snapped back). Jumps whose window passes the Half's end dropped.

| Pair | Half | threshold (ticks) | jumps | mean reversal (t) | share reversed >= half |
|---|---|---|---|---|---|
| EUR_GBP | in_sample | 15.5 | 122 | +0.470 (9.8) | 0.484 |
| EUR_GBP | held_out | 16.5 | 132 | +0.490 (10.3) | 0.485 |
| EUR_JPY | in_sample | 2768.5 | 116 | +0.500 (11.2) | 0.500 |
| EUR_JPY | held_out | 2904.3 | 121 | +0.506 (10.5) | 0.504 |
| EUR_USD | in_sample | 4.7 | 108 | +0.023 (0.5) | 0.148 |
| EUR_USD | held_out | 4.9 | 114 | +0.017 (0.4) | 0.123 |
| GBP_JPY | in_sample | 683.1 | 94 | -0.011 (-0.2) | 0.149 |
| GBP_JPY | held_out | 714.2 | 96 | +0.006 (0.1) | 0.115 |
| GBP_USD | in_sample | 4.6 | 99 | +0.064 (1.3) | 0.172 |
| GBP_USD | held_out | 4.8 | 106 | +0.011 (0.2) | 0.094 |
| USD_JPY | in_sample | 126.4 | 10 | -0.108 (-0.4) | 0.300 |
| USD_JPY | held_out | 121.4 | 9 | +0.112 (0.5) | 0.333 |

#### Market making inside the spread

Each live Bot order meets our best quote strictly inside the book that it still crosses (ask at
min(Bot price, best ask - 1), bid at max(Bot price, best bid + 1)); reachable if that quote stays inside.
Edge = that quote against the chosen Fair value, per Lot, size-weighted; USD at the tick's USD-Pair Mids.

| Pair | Half | reachable Lots per tick | share of Bot Lots | Edge ticks (t) | Edge USD per Lot | USD total, positive Edge only |
|---|---|---|---|---|---|---|
| EUR_GBP | in_sample | 4.25 | 0.991 | +0.18 (2.1) | +2.30 | 85165 |
| EUR_GBP | held_out | 4.33 | 0.988 | +0.20 (2.2) | +2.50 | 92121 |
| EUR_JPY | in_sample | 4.29 | 0.985 | +52.22 (3.8) | +3.48 | 84412 |
| EUR_JPY | held_out | 4.32 | 0.987 | +59.52 (4.8) | +3.96 | 89302 |
| EUR_USD | in_sample | 4.53 | 0.997 | +0.63 (26.7) | +6.25 | 87255 |
| EUR_USD | held_out | 4.56 | 0.997 | +0.67 (28.7) | +6.70 | 92380 |
| GBP_JPY | in_sample | 7.38 | 0.989 | +150.33 (67.4) | +10.02 | 193698 |
| GBP_JPY | held_out | 7.37 | 0.993 | +144.57 (61.1) | +9.62 | 189181 |
| GBP_USD | in_sample | 4.36 | 0.994 | +0.68 (27.4) | +6.77 | 90290 |
| GBP_USD | held_out | 4.58 | 0.994 | +0.64 (26.1) | +6.45 | 92795 |
| USD_JPY | in_sample | 4.28 | 0.994 | +87.85 (28.3) | +5.85 | 73387 |
| USD_JPY | held_out | 4.31 | 0.992 | +93.54 (30.9) | +6.23 | 77401 |

### Baseline: simulator example FX algo per Half

`vendor/dufs-sim/examplefxalgo.py` (quotes 5 Lots one tick inside any spread over 2 ticks), bench run_section
with fx=True on each Half alone. Max |Balance| in currency units; limit 1,000,000,000 per currency.
It market makes, so capture is against the market making Ceiling (no limit) from the Ceilings section.
Pairs run in bench's (file) order: near a limit the order Pairs fill in decides which Fills are clipped, and
sorted order moves PnL by a few hundred USD.

| Half | USD PnL | capture of MM Ceiling | max abs Balance: USD | EUR | GBP | JPY | breaches USD / EUR / GBP / JPY |
|---|---|---|---|---|---|---|---|
| in_sample | -5,108 | -0.7% | 39,005,810 | 20,900,000 | 20,861,570 | 999,740,790 | 0 / 0 / 0 / 0 |
| held_out | 233,259 | 29.1% | 22,524,490 | 16,200,000 | 26,406,160 | 999,901,050 | 0 / 0 / 0 / 0 |

USD attribution (bench attribution=True): Edge against Fair value (Cross rate on EUR_GBP / EUR_JPY, Mid
elsewhere) per Pair and tactic, the mark term (mark rate - Fair value, only GBP_JPY), and
Inventory PnL per currency. Edge + mark + Inventory = USD PnL.

| Half | Pair | tactic | Lots | Edge USD | mark USD |
|---|---|---|---|---|---|
| in_sample | EUR_GBP | Quote | 1,886 | 32,110 | 0 |
| in_sample | EUR_JPY | Quote | 386 | -14,030 | 0 |
| in_sample | EUR_USD | Quote | 2,629 | 39,435 | 0 |
| in_sample | GBP_JPY | Quote | 3,322 | 50,512 | 121 |
| in_sample | GBP_USD | Quote | 2,800 | 42,000 | 0 |
| in_sample | USD_JPY | Quote | 1,002 | 15,051 | 0 |
| held_out | EUR_GBP | Quote | 2,065 | 35,957 | 0 |
| held_out | EUR_JPY | Quote | 432 | -12,778 | 0 |
| held_out | EUR_USD | Quote | 2,874 | 43,110 | 0 |
| held_out | GBP_JPY | Quote | 3,202 | 48,385 | 228 |
| held_out | GBP_USD | Quote | 3,001 | 45,015 | 0 |
| held_out | USD_JPY | Quote | 1,102 | 16,543 | 0 |

| Half | Edge total | mark total | Inventory PnL: USD | EUR | GBP | JPY | sum |
|---|---|---|---|---|---|---|---|
| in_sample | 165,078 | 121 | 0 | -48,840 | -120,039 | -1,428 | -5,108 |
| held_out | 176,233 | 228 | 0 | -100,770 | 157,143 | 425 | 233,259 |

Figure: `figures/baseline.png` (own scale per currency).

Tests run: 557, holding: 103

| test | in-sample effect | in-sample t | held-out effect | held-out t | verdict |
|---|---|---|---|---|---|
| EUR_GBP drift (mean Mid change per tick) | 0.004802 | 0.05 | 0.01381 | 0.13 | does not hold |
| EUR_JPY drift (mean Mid change per tick) | -1.135 | -0.06 | 2.964 | 0.15 | does not hold |
| EUR_USD drift (mean Mid change per tick) | -0.02361 | -0.75 | 0.01721 | 0.52 | does not hold |
| GBP_JPY drift (mean Mid change per tick) | -4.299 | -0.94 | 2.36 | 0.50 | does not hold |
| GBP_USD drift (mean Mid change per tick) | -0.03481 | -1.13 | 0.01281 | 0.40 | does not hold |
| USD_JPY drift (mean Mid change per tick) | 0.7019 | 0.83 | 0.3729 | 0.46 | does not hold |
| EUR_GBP autocorrelation lag 1 | -0.4426 | -22.13 | -0.445 | -22.25 | holds |
| EUR_GBP autocorrelation lag 2 | -0.02843 | -1.42 | -0.02756 | -1.38 | does not hold |
| EUR_GBP autocorrelation lag 3 | -0.01069 | -0.53 | -0.02757 | -1.38 | does not hold |
| EUR_GBP autocorrelation lag 4 | -0.03532 | -1.77 | 0.009724 | 0.49 | does not hold |
| EUR_GBP autocorrelation lag 5 | 0.03931 | 1.97 | 0.003331 | 0.17 | does not hold |
| EUR_GBP autocorrelation lag 6 | -0.02277 | -1.14 | -0.00307 | -0.15 | does not hold |
| EUR_GBP autocorrelation lag 7 | 0.01582 | 0.79 | -0.02137 | -1.07 | does not hold |
| EUR_GBP autocorrelation lag 8 | -0.03198 | -1.60 | 0.02835 | 1.42 | does not hold |
| EUR_GBP autocorrelation lag 9 | 0.03048 | 1.52 | -0.02743 | -1.37 | does not hold |
| EUR_GBP autocorrelation lag 10 | -0.01781 | -0.89 | 0.008379 | 0.42 | does not hold |
| EUR_GBP autocorrelation lag 11 | 0.02584 | 1.29 | 0.02296 | 1.15 | does not hold |
| EUR_GBP autocorrelation lag 12 | -0.02449 | -1.22 | -0.02077 | -1.04 | does not hold |
| EUR_GBP autocorrelation lag 13 | 0.01058 | 0.53 | -0.003407 | -0.17 | does not hold |
| EUR_GBP autocorrelation lag 14 | 0.01171 | 0.59 | 0.01457 | 0.73 | does not hold |
| EUR_GBP autocorrelation lag 15 | -0.04568 | -2.28 | -0.002719 | -0.14 | does not hold |
| EUR_GBP autocorrelation lag 16 | 0.06938 | 3.47 | -0.03038 | -1.52 | does not hold |
| EUR_GBP autocorrelation lag 17 | -0.08069 | -4.03 | 0.04009 | 2.00 | does not hold |
| EUR_GBP autocorrelation lag 18 | 0.03917 | 1.96 | -0.03119 | -1.56 | does not hold |
| EUR_GBP autocorrelation lag 19 | 0.001108 | 0.06 | 0.02559 | 1.28 | does not hold |
| EUR_GBP autocorrelation lag 20 | 0.0005441 | 0.03 | 0.005154 | 0.26 | does not hold |
| EUR_GBP VR(2) - 1 | -0.4422 | -7.57 | -0.4465 | -7.95 | holds |
| EUR_GBP VR(5) - 1 | -0.7661 | -7.91 | -0.7642 | -8.06 | holds |
| EUR_GBP VR(10) - 1 | -0.8758 | -7.37 | -0.8811 | -7.48 | holds |
| EUR_GBP VR(20) - 1 | -0.9347 | -6.58 | -0.9377 | -6.51 | holds |
| EUR_GBP ADF level coefficient (t = normal quantile of ADF p) | -0.02047 | -0.22 | -0.006707 | 0.00 | does not hold |
| EUR_GBP all steps up/down symmetry | 0.02068 | 0.80 | 0.01863 | 0.73 | does not hold |
| EUR_GBP step 1 tick up/down symmetry | 0.03636 | 1.14 | 0.03904 | 1.23 | does not hold |
| EUR_GBP step 2 tick up/down symmetry | -0.05325 | -0.69 | -0.04396 | -0.59 | does not hold |
| EUR_GBP step 3 tick up/down symmetry | 0.1429 | 0.93 | -0.01587 | -0.13 | does not hold |
| EUR_GBP step 4 tick up/down symmetry | -0.09091 | -0.85 | -0.01493 | -0.12 | does not hold |
| EUR_GBP step 5 tick up/down symmetry | 0.06122 | 0.43 | -0.01818 | -0.13 | does not hold |
| EUR_GBP step 6 tick up/down symmetry | 0.1538 | 0.78 | -0.1053 | -0.65 | does not hold |
| EUR_GBP step 7 tick up/down symmetry | -0.25 | -0.71 | 0.2857 | 1.07 | does not hold |
| EUR_GBP step 8 tick up/down symmetry | 1 | 1.00 | -1 | -1.00 | does not hold |
| EUR_GBP step 9 tick up/down symmetry | 1 | 1.00 | 1 | 1.41 | does not hold |
| EUR_GBP step 10 tick up/down symmetry | -1 | -1.00 | -1 | -1.00 | does not hold |
| EUR_GBP step 14 tick up/down symmetry | 1 | 1.41 | nan | nan | does not hold |
| EUR_GBP step 16 tick up/down symmetry | -1 | -1.00 | 0 | 0.00 | does not hold |
| EUR_GBP step 18 tick up/down symmetry | 1 | 1.41 | nan | nan | does not hold |
| EUR_GBP step 20 tick up/down symmetry | -0.09091 | -0.30 | -0.1111 | -0.33 | does not hold |
| EUR_GBP step 22 tick up/down symmetry | 0.02273 | 0.21 | 0.07692 | 0.73 | does not hold |
| EUR_GBP step 24 tick up/down symmetry | -0.25 | -1.00 | -0.2 | -1.00 | does not hold |
| EUR_GBP step 26 tick up/down symmetry | 0 | 0.00 | -0.6 | -1.34 | does not hold |
| EUR_GBP step 28 tick up/down symmetry | nan | nan | 1 | 1.73 | does not hold |
| EUR_JPY autocorrelation lag 1 | -0.4702 | -23.51 | -0.4726 | -23.63 | holds |
| EUR_JPY autocorrelation lag 2 | 0.01183 | 0.59 | -0.01986 | -0.99 | does not hold |
| EUR_JPY autocorrelation lag 3 | -0.02202 | -1.10 | 0.02745 | 1.37 | does not hold |
| EUR_JPY autocorrelation lag 4 | 0.02206 | 1.10 | -0.002292 | -0.11 | does not hold |
| EUR_JPY autocorrelation lag 5 | -0.001843 | -0.09 | -0.001552 | -0.08 | does not hold |
| EUR_JPY autocorrelation lag 6 | -0.008851 | -0.44 | -0.02209 | -1.10 | does not hold |
| EUR_JPY autocorrelation lag 7 | 0.02677 | 1.34 | 0.02725 | 1.36 | does not hold |
| EUR_JPY autocorrelation lag 8 | -0.03267 | -1.63 | -0.002199 | -0.11 | does not hold |
| EUR_JPY autocorrelation lag 9 | 0.02162 | 1.08 | -0.004942 | -0.25 | does not hold |
| EUR_JPY autocorrelation lag 10 | -0.02159 | -1.08 | -0.02395 | -1.20 | does not hold |
| EUR_JPY autocorrelation lag 11 | 0.02428 | 1.21 | 0.02774 | 1.39 | does not hold |
| EUR_JPY autocorrelation lag 12 | -0.02495 | -1.25 | 0.007409 | 0.37 | does not hold |
| EUR_JPY autocorrelation lag 13 | 0.01483 | 0.74 | -0.0449 | -2.24 | does not hold |
| EUR_JPY autocorrelation lag 14 | 0.0008702 | 0.04 | 0.01579 | 0.79 | does not hold |
| EUR_JPY autocorrelation lag 15 | -0.007134 | -0.36 | 0.05529 | 2.76 | does not hold |
| EUR_JPY autocorrelation lag 16 | 0.01704 | 0.85 | -0.05889 | -2.94 | does not hold |
| EUR_JPY autocorrelation lag 17 | -0.02268 | -1.13 | 0.01812 | 0.91 | does not hold |
| EUR_JPY autocorrelation lag 18 | 0.03221 | 1.61 | 0.004215 | 0.21 | does not hold |
| EUR_JPY autocorrelation lag 19 | -0.01232 | -0.62 | -0.01532 | -0.77 | does not hold |
| EUR_JPY autocorrelation lag 20 | -0.008348 | -0.42 | -0.004526 | -0.23 | does not hold |
| EUR_JPY VR(2) - 1 | -0.4715 | -7.64 | -0.474 | -7.52 | holds |
| EUR_JPY VR(5) - 1 | -0.7498 | -7.37 | -0.7584 | -7.09 | holds |
| EUR_JPY VR(10) - 1 | -0.8373 | -6.91 | -0.85 | -6.60 | holds |
| EUR_JPY VR(20) - 1 | -0.8813 | -6.24 | -0.9002 | -5.91 | holds |
| EUR_JPY ADF level coefficient (t = normal quantile of ADF p) | -0.01763 | -1.51 | -0.001101 | 0.00 | does not hold |
| EUR_JPY all steps up/down symmetry | -0.01964 | -0.98 | 0.01764 | 0.88 | does not hold |
| EUR_JPY step 1 pip up/down symmetry | -0.05797 | -1.93 | 0.02687 | 0.87 | does not hold |
| EUR_JPY step 2 pip up/down symmetry | -0.02688 | -0.52 | 0.03979 | 0.77 | does not hold |
| EUR_JPY step 3 pip up/down symmetry | 0.01587 | 0.13 | -0.07692 | -0.68 | does not hold |
| EUR_JPY step 4 pip up/down symmetry | -0.09091 | -0.30 | 0.25 | 0.71 | does not hold |
| EUR_JPY step 5 pip up/down symmetry | 0.2 | 0.45 | -1 | -1.41 | does not hold |
| EUR_JPY step 6 pip up/down symmetry | -0.3333 | -1.00 | 0.2727 | 0.90 | does not hold |
| EUR_JPY step 7 pip up/down symmetry | 0.2 | 0.63 | -0.1 | -0.45 | does not hold |
| EUR_JPY step 8 pip up/down symmetry | -0.1429 | -0.65 | 0.1304 | 0.63 | does not hold |
| EUR_JPY step 9 pip up/down symmetry | 0.0625 | 0.35 | -0.1579 | -0.69 | does not hold |
| EUR_JPY step 10 pip up/down symmetry | 0.1765 | 0.73 | -0.2308 | -1.18 | does not hold |
| EUR_JPY step 11 pip up/down symmetry | 0.2727 | 0.90 | 0.2632 | 1.15 | does not hold |
| EUR_JPY step 12 pip up/down symmetry | -0.1429 | -0.53 | 1 | 3.00 | does not hold |
| EUR_JPY step 13 pip up/down symmetry | nan | nan | -1 | -1.73 | does not hold |
| EUR_JPY step 14 pip up/down symmetry | -1 | -1.41 | 1 | 1.00 | does not hold |
| EUR_JPY step 32 pip up/down symmetry | nan | nan | 1 | 1.00 | does not hold |
| EUR_JPY step 33 pip up/down symmetry | -1 | -1.00 | nan | nan | does not hold |
| EUR_JPY step 35 pip up/down symmetry | 1 | 1.00 | -1 | -1.00 | does not hold |
| EUR_JPY step 38 pip up/down symmetry | 1 | 1.00 | 1 | 1.00 | does not hold |
| EUR_JPY step 39 pip up/down symmetry | 0.5 | 1.00 | 0 | 0.00 | does not hold |
| EUR_JPY step 40 pip up/down symmetry | -0.2 | -1.00 | 0.03226 | 0.18 | does not hold |
| EUR_JPY step 41 pip up/down symmetry | 0.2558 | 1.68 | 0.05882 | 0.34 | does not hold |
| EUR_JPY step 42 pip up/down symmetry | -0.3333 | -1.63 | -0.05882 | -0.34 | does not hold |
| EUR_JPY step 43 pip up/down symmetry | -0.09091 | -0.30 | -0.5556 | -1.67 | does not hold |
| EUR_JPY step 44 pip up/down symmetry | 0.2 | 0.45 | -1 | -1.00 | does not hold |
| EUR_JPY step 48 pip up/down symmetry | -1 | -1.00 | nan | nan | does not hold |
| EUR_JPY step 50 pip up/down symmetry | 1 | 1.00 | nan | nan | does not hold |
| EUR_JPY step 51 pip up/down symmetry | nan | nan | -1 | -1.00 | does not hold |
| EUR_JPY step 52 pip up/down symmetry | nan | nan | 1 | 1.00 | does not hold |
| EUR_JPY step 80 pip up/down symmetry | nan | nan | 1 | 1.00 | does not hold |
| EUR_JPY step 83 pip up/down symmetry | nan | nan | 1 | 1.00 | does not hold |
| EUR_USD autocorrelation lag 1 | 0.01816 | 0.91 | -0.02896 | -1.45 | does not hold |
| EUR_USD autocorrelation lag 2 | -0.002997 | -0.15 | -0.02801 | -1.40 | does not hold |
| EUR_USD autocorrelation lag 3 | 0.004648 | 0.23 | -0.005501 | -0.27 | does not hold |
| EUR_USD autocorrelation lag 4 | -0.03688 | -1.84 | -0.01475 | -0.74 | does not hold |
| EUR_USD autocorrelation lag 5 | 0.006754 | 0.34 | 0.02223 | 1.11 | does not hold |
| EUR_USD autocorrelation lag 6 | -0.007743 | -0.39 | -0.03294 | -1.65 | does not hold |
| EUR_USD autocorrelation lag 7 | 0.0017 | 0.08 | -0.01913 | -0.96 | does not hold |
| EUR_USD autocorrelation lag 8 | 0.01701 | 0.85 | -0.0148 | -0.74 | does not hold |
| EUR_USD autocorrelation lag 9 | 0.009841 | 0.49 | -0.02526 | -1.26 | does not hold |
| EUR_USD autocorrelation lag 10 | 0.01847 | 0.92 | 0.03646 | 1.82 | does not hold |
| EUR_USD autocorrelation lag 11 | -0.02504 | -1.25 | -0.01331 | -0.67 | does not hold |
| EUR_USD autocorrelation lag 12 | -0.03499 | -1.75 | 0.001784 | 0.09 | does not hold |
| EUR_USD autocorrelation lag 13 | 0.03321 | 1.66 | 0.009411 | 0.47 | does not hold |
| EUR_USD autocorrelation lag 14 | -0.02112 | -1.06 | -0.008375 | -0.42 | does not hold |
| EUR_USD autocorrelation lag 15 | 0.01461 | 0.73 | -0.005233 | -0.26 | does not hold |
| EUR_USD autocorrelation lag 16 | 0.01347 | 0.67 | -0.02242 | -1.12 | does not hold |
| EUR_USD autocorrelation lag 17 | -0.04986 | -2.49 | -0.0005958 | -0.03 | does not hold |
| EUR_USD autocorrelation lag 18 | 0.01477 | 0.74 | 0.0008877 | 0.04 | does not hold |
| EUR_USD autocorrelation lag 19 | 0.04562 | 2.28 | 0.0004418 | 0.02 | does not hold |
| EUR_USD autocorrelation lag 20 | 0.02228 | 1.11 | -0.02554 | -1.28 | does not hold |
| EUR_USD VR(2) - 1 | 0.0189 | 1.05 | -0.03007 | -1.54 | does not hold |
| EUR_USD VR(5) - 1 | 0.0169 | 0.39 | -0.09337 | -2.16 | does not hold |
| EUR_USD VR(10) - 1 | 0.004937 | 0.07 | -0.1537 | -2.38 | does not hold |
| EUR_USD VR(20) - 1 | 0.007297 | 0.07 | -0.2096 | -2.22 | does not hold |
| EUR_USD ADF level coefficient (t = normal quantile of ADF p) | -0.003945 | -0.64 | -0.0007011 | 0.00 | does not hold |
| EUR_USD all steps up/down symmetry | -0.04706 | -1.74 | 0.01611 | 0.60 | does not hold |
| EUR_USD step 1 tick up/down symmetry | -0.06031 | -2.01 | 0.03737 | 1.24 | does not hold |
| EUR_USD step 2 tick up/down symmetry | 0.01613 | 0.18 | -0.1969 | -2.22 | does not hold |
| EUR_USD step 3 tick up/down symmetry | 0 | 0.00 | 0.3333 | 0.82 | does not hold |
| EUR_USD step 4 tick up/down symmetry | 0.07692 | 0.28 | -0.1429 | -0.65 | does not hold |
| EUR_USD step 5 tick up/down symmetry | -0.1429 | -0.76 | 0.09091 | 0.52 | does not hold |
| EUR_USD step 6 tick up/down symmetry | 0.04348 | 0.29 | -0.1875 | -1.06 | does not hold |
| EUR_USD step 7 tick up/down symmetry | 0.3684 | 1.61 | 0.0625 | 0.35 | does not hold |
| EUR_USD step 8 tick up/down symmetry | -0.3333 | -1.15 | 0.4667 | 1.81 | does not hold |
| EUR_USD step 9 tick up/down symmetry | -0.3333 | -0.58 | 0.3333 | 0.58 | does not hold |
| GBP_JPY autocorrelation lag 1 | 0.02419 | 1.21 | -0.01302 | -0.65 | does not hold |
| GBP_JPY autocorrelation lag 2 | -0.003545 | -0.18 | -0.02883 | -1.44 | does not hold |
| GBP_JPY autocorrelation lag 3 | 0.002532 | 0.13 | -0.003099 | -0.15 | does not hold |
| GBP_JPY autocorrelation lag 4 | -0.03181 | -1.59 | -0.02722 | -1.36 | does not hold |
| GBP_JPY autocorrelation lag 5 | 0.02634 | 1.32 | 0.04587 | 2.29 | does not hold |
| GBP_JPY autocorrelation lag 6 | -0.01268 | -0.63 | -0.02029 | -1.01 | does not hold |
| GBP_JPY autocorrelation lag 7 | -0.002534 | -0.13 | -0.03105 | -1.55 | does not hold |
| GBP_JPY autocorrelation lag 8 | 0.02029 | 1.01 | -0.02648 | -1.32 | does not hold |
| GBP_JPY autocorrelation lag 9 | -0.00468 | -0.23 | -0.0418 | -2.09 | does not hold |
| GBP_JPY autocorrelation lag 10 | 0.01874 | 0.94 | 0.05125 | 2.56 | does not hold |
| GBP_JPY autocorrelation lag 11 | -0.004688 | -0.23 | -0.0206 | -1.03 | does not hold |
| GBP_JPY autocorrelation lag 12 | -0.04066 | -2.03 | 0.01307 | 0.65 | does not hold |
| GBP_JPY autocorrelation lag 13 | 0.03877 | 1.94 | -0.0007627 | -0.04 | does not hold |
| GBP_JPY autocorrelation lag 14 | -0.03186 | -1.59 | -0.015 | -0.75 | does not hold |
| GBP_JPY autocorrelation lag 15 | 0.02635 | 1.32 | 0.01762 | 0.88 | does not hold |
| GBP_JPY autocorrelation lag 16 | 0.005546 | 0.28 | -0.02854 | -1.43 | does not hold |
| GBP_JPY autocorrelation lag 17 | -0.0406 | -2.03 | -0.0115 | -0.58 | does not hold |
| GBP_JPY autocorrelation lag 18 | 0.02408 | 1.20 | 8.211e-05 | 0.00 | does not hold |
| GBP_JPY autocorrelation lag 19 | 0.02234 | 1.12 | -0.006213 | -0.31 | does not hold |
| GBP_JPY autocorrelation lag 20 | 0.03725 | 1.86 | -0.013 | -0.65 | does not hold |
| GBP_JPY VR(2) - 1 | 0.02501 | 1.26 | -0.01239 | -0.65 | does not hold |
| GBP_JPY VR(5) - 1 | 0.02677 | 0.58 | -0.06865 | -1.59 | does not hold |
| GBP_JPY VR(10) - 1 | 0.03144 | 0.44 | -0.1185 | -1.83 | does not hold |
| GBP_JPY VR(20) - 1 | 0.04436 | 0.42 | -0.1776 | -1.86 | does not hold |
| GBP_JPY ADF level coefficient (t = normal quantile of ADF p) | -0.00132 | 0.00 | -0.0004333 | 0.00 | does not hold |
| GBP_JPY all steps up/down symmetry | -0.05665 | -2.83 | -0.02285 | -1.14 | does not hold |
| GBP_JPY step 1 pip up/down symmetry | -0.06096 | -2.02 | 0.03007 | 0.97 | does not hold |
| GBP_JPY step 2 pip up/down symmetry | -0.03636 | -0.76 | -0.03803 | -0.80 | does not hold |
| GBP_JPY step 3 pip up/down symmetry | -0.08108 | -0.85 | -0.01493 | -0.17 | does not hold |
| GBP_JPY step 4 pip up/down symmetry | 0.2174 | 1.04 | 0 | 0.00 | does not hold |
| GBP_JPY step 5 pip up/down symmetry | 0 | 0.00 | 0 | 0.00 | does not hold |
| GBP_JPY step 6 pip up/down symmetry | 0.05882 | 0.24 | -0.06667 | -0.26 | does not hold |
| GBP_JPY step 7 pip up/down symmetry | -0.4286 | -1.60 | 0.09091 | 0.43 | does not hold |
| GBP_JPY step 8 pip up/down symmetry | 0.06667 | 0.37 | 0.04348 | 0.21 | does not hold |
| GBP_JPY step 9 pip up/down symmetry | 0.05263 | 0.23 | -0.09091 | -0.43 | does not hold |
| GBP_JPY step 10 pip up/down symmetry | 0.2632 | 1.15 | 0.1111 | 0.47 | does not hold |
| GBP_JPY step 11 pip up/down symmetry | -0.1111 | -0.33 | 0.05882 | 0.24 | does not hold |
| GBP_JPY step 12 pip up/down symmetry | -0.3333 | -0.82 | 0.6667 | 1.63 | does not hold |
| GBP_JPY step 13 pip up/down symmetry | 1 | 1.00 | 1 | 1.00 | does not hold |
| GBP_USD autocorrelation lag 1 | -0.01314 | -0.66 | -0.03391 | -1.70 | does not hold |
| GBP_USD autocorrelation lag 2 | -0.0005164 | -0.03 | -0.02379 | -1.19 | does not hold |
| GBP_USD autocorrelation lag 3 | 0.003189 | 0.16 | -0.0188 | -0.94 | does not hold |
| GBP_USD autocorrelation lag 4 | -0.02932 | -1.47 | -0.008246 | -0.41 | does not hold |
| GBP_USD autocorrelation lag 5 | 0.0138 | 0.69 | 0.01732 | 0.87 | does not hold |
| GBP_USD autocorrelation lag 6 | -0.01384 | -0.69 | -0.006365 | -0.32 | does not hold |
| GBP_USD autocorrelation lag 7 | -0.005755 | -0.29 | -0.02504 | -1.25 | does not hold |
| GBP_USD autocorrelation lag 8 | 0.01801 | 0.90 | -0.02959 | -1.48 | does not hold |
| GBP_USD autocorrelation lag 9 | 0.003504 | 0.18 | -0.04732 | -2.37 | does not hold |
| GBP_USD autocorrelation lag 10 | 0.006376 | 0.32 | 0.05986 | 2.99 | does not hold |
| GBP_USD autocorrelation lag 11 | 0.0004689 | 0.02 | -0.02896 | -1.45 | does not hold |
| GBP_USD autocorrelation lag 12 | -0.04424 | -2.21 | 0.01451 | 0.73 | does not hold |
| GBP_USD autocorrelation lag 13 | 0.03353 | 1.68 | -0.006835 | -0.34 | does not hold |
| GBP_USD autocorrelation lag 14 | -0.01539 | -0.77 | -0.01359 | -0.68 | does not hold |
| GBP_USD autocorrelation lag 15 | 0.0314 | 1.57 | 0.01372 | 0.69 | does not hold |
| GBP_USD autocorrelation lag 16 | -0.006773 | -0.34 | -0.02208 | -1.10 | does not hold |
| GBP_USD autocorrelation lag 17 | -0.02502 | -1.25 | -0.0147 | -0.73 | does not hold |
| GBP_USD autocorrelation lag 18 | 0.006835 | 0.34 | 0.01546 | 0.77 | does not hold |
| GBP_USD autocorrelation lag 19 | 0.03437 | 1.72 | -0.02884 | -1.44 | does not hold |
| GBP_USD autocorrelation lag 20 | 0.02059 | 1.03 | -0.007632 | -0.38 | does not hold |
| GBP_USD VR(2) - 1 | -0.01252 | -0.65 | -0.03322 | -1.70 | does not hold |
| GBP_USD VR(5) - 1 | -0.0284 | -0.63 | -0.1008 | -2.31 | does not hold |
| GBP_USD VR(10) - 1 | -0.04239 | -0.61 | -0.1622 | -2.50 | does not hold |
| GBP_USD VR(20) - 1 | -0.03982 | -0.38 | -0.228 | -2.39 | does not hold |
| GBP_USD ADF level coefficient (t = normal quantile of ADF p) | -0.001243 | 0.00 | -0.0005363 | 0.00 | does not hold |
| GBP_USD all steps up/down symmetry | -0.05974 | -2.24 | -0.01377 | -0.52 | does not hold |
| GBP_USD step 1 tick up/down symmetry | -0.06787 | -2.26 | -0.02465 | -0.83 | does not hold |
| GBP_USD step 2 tick up/down symmetry | -0.05325 | -0.69 | 0.02326 | 0.30 | does not hold |
| GBP_USD step 3 tick up/down symmetry | 0.06667 | 0.26 | -0.25 | -1.00 | does not hold |
| GBP_USD step 4 tick up/down symmetry | -0.2222 | -0.94 | -0.1429 | -0.65 | does not hold |
| GBP_USD step 5 tick up/down symmetry | -0.09091 | -0.52 | 0.1667 | 1.00 | does not hold |
| GBP_USD step 6 tick up/down symmetry | 0.1765 | 1.03 | -0.1111 | -0.67 | does not hold |
| GBP_USD step 7 tick up/down symmetry | 0.08333 | 0.41 | 0.1304 | 0.63 | does not hold |
| GBP_USD step 8 tick up/down symmetry | -0.25 | -0.71 | 0.4545 | 1.51 | does not hold |
| GBP_USD step 9 tick up/down symmetry | nan | nan | 1 | 1.00 | does not hold |
| USD_JPY autocorrelation lag 1 | -0.1019 | -5.09 | -0.09555 | -4.78 | holds |
| USD_JPY autocorrelation lag 2 | 0.01389 | 0.69 | 0.0004711 | 0.02 | does not hold |
| USD_JPY autocorrelation lag 3 | 0.00881 | 0.44 | 0.001679 | 0.08 | does not hold |
| USD_JPY autocorrelation lag 4 | -0.01396 | -0.70 | 0.0283 | 1.41 | does not hold |
| USD_JPY autocorrelation lag 5 | -0.01751 | -0.88 | 0.01992 | 1.00 | does not hold |
| USD_JPY autocorrelation lag 6 | 0.00566 | 0.28 | 0.00798 | 0.40 | does not hold |
| USD_JPY autocorrelation lag 7 | -0.01817 | -0.91 | 0.02595 | 1.30 | does not hold |
| USD_JPY autocorrelation lag 8 | -0.003614 | -0.18 | 0.03587 | 1.79 | does not hold |
| USD_JPY autocorrelation lag 9 | -0.01894 | -0.95 | 0.005803 | 0.29 | does not hold |
| USD_JPY autocorrelation lag 10 | -0.006047 | -0.30 | -0.04041 | -2.02 | does not hold |
| USD_JPY autocorrelation lag 11 | 0.01349 | 0.67 | 0.05013 | 2.51 | does not hold |
| USD_JPY autocorrelation lag 12 | -0.00129 | -0.06 | -0.03897 | -1.95 | does not hold |
| USD_JPY autocorrelation lag 13 | -0.009521 | -0.48 | 0.05399 | 2.70 | does not hold |
| USD_JPY autocorrelation lag 14 | -0.00401 | -0.20 | 0.004323 | 0.22 | does not hold |
| USD_JPY autocorrelation lag 15 | -0.01067 | -0.53 | 0.002215 | 0.11 | does not hold |
| USD_JPY autocorrelation lag 16 | 0.02947 | 1.47 | 0.003313 | 0.17 | does not hold |
| USD_JPY autocorrelation lag 17 | -0.02847 | -1.42 | 0.005641 | 0.28 | does not hold |
| USD_JPY autocorrelation lag 18 | 0.02385 | 1.19 | 0.01791 | 0.90 | does not hold |
| USD_JPY autocorrelation lag 19 | -0.002889 | -0.14 | -0.004028 | -0.20 | does not hold |
| USD_JPY autocorrelation lag 20 | -0.04071 | -2.04 | -0.01138 | -0.57 | does not hold |
| USD_JPY VR(2) - 1 | -0.104 | -5.05 | -0.09486 | -4.66 | holds |
| USD_JPY VR(5) - 1 | -0.1441 | -3.23 | -0.1373 | -3.13 | holds |
| USD_JPY VR(10) - 1 | -0.1899 | -2.80 | -0.07225 | -1.07 | does not hold |
| USD_JPY VR(20) - 1 | -0.2334 | -2.36 | 0.01709 | 0.17 | does not hold |
| USD_JPY ADF level coefficient (t = normal quantile of ADF p) | -0.003145 | -0.59 | -0.004891 | -1.17 | does not hold |
| USD_JPY all steps up/down symmetry | -0.007276 | -0.36 | -0.001211 | -0.06 | does not hold |
| USD_JPY step 1 pip up/down symmetry | 0.07586 | 1.83 | 0.03475 | 0.79 | does not hold |
| USD_JPY step 2 pip up/down symmetry | -1 | -1.00 | nan | nan | does not hold |
| EUR_GBP/EUR_JPY Mid change correlation | 0.02622 | 1.31 | 0.0496 | 2.48 | does not hold |
| EUR_GBP/EUR_USD Mid change correlation | 0.1893 | 9.63 | 0.2393 | 12.32 | holds |
| EUR_GBP/GBP_JPY Mid change correlation | -0.1821 | -9.25 | -0.2055 | -10.49 | holds |
| EUR_GBP/GBP_USD Mid change correlation | -0.1786 | -9.07 | -0.2147 | -10.98 | holds |
| EUR_GBP/USD_JPY Mid change correlation | 0.01116 | 0.56 | 0.02628 | 1.31 | does not hold |
| EUR_JPY/EUR_USD Mid change correlation | 0.2561 | 13.24 | 0.2539 | 13.12 | holds |
| EUR_JPY/GBP_JPY Mid change correlation | 0.0453 | 2.27 | -0.03133 | -1.57 | does not hold |
| EUR_JPY/GBP_USD Mid change correlation | 0.02624 | 1.31 | -0.03823 | -1.91 | does not hold |
| EUR_JPY/USD_JPY Mid change correlation | 0.04701 | 2.35 | 0.0254 | 1.27 | does not hold |
| EUR_USD/GBP_JPY Mid change correlation | 0.007892 | 0.39 | 0.001427 | 0.07 | does not hold |
| EUR_USD/GBP_USD Mid change correlation | -0.005636 | -0.28 | -0.01103 | -0.55 | does not hold |
| EUR_USD/USD_JPY Mid change correlation | 0.0132 | 0.66 | 0.021 | 1.05 | does not hold |
| GBP_JPY/GBP_USD Mid change correlation | 0.934 | 130.58 | 0.9438 | 142.62 | holds |
| GBP_JPY/USD_JPY Mid change correlation | 0.2098 | 10.72 | 0.1974 | 10.06 | holds |
| GBP_USD/USD_JPY Mid change correlation | -0.03524 | -1.76 | -0.01635 | -0.82 | does not hold |
| EUR_GBP/Cross rate cross-correlation lag -5 | -0.02219 | -1.11 | 0.007487 | 0.37 | does not hold |
| EUR_GBP/Cross rate cross-correlation lag -4 | -0.02066 | -1.03 | 0.01069 | 0.53 | does not hold |
| EUR_GBP/Cross rate cross-correlation lag -3 | -0.1501 | -7.50 | -0.1061 | -5.31 | holds |
| EUR_GBP/Cross rate cross-correlation lag -2 | -0.002207 | -0.11 | -0.03523 | -1.76 | does not hold |
| EUR_GBP/Cross rate cross-correlation lag -1 | 0.03978 | 1.99 | -0.01201 | -0.60 | does not hold |
| EUR_GBP/Cross rate cross-correlation lag +0 | 0.2592 | 12.96 | 0.3196 | 15.98 | holds |
| EUR_GBP/Cross rate cross-correlation lag +1 | 0.01897 | 0.95 | -0.003102 | -0.16 | does not hold |
| EUR_GBP/Cross rate cross-correlation lag +2 | -0.02296 | -1.15 | -0.02921 | -1.46 | does not hold |
| EUR_GBP/Cross rate cross-correlation lag +3 | -0.09058 | -4.53 | -0.154 | -7.70 | holds |
| EUR_GBP/Cross rate cross-correlation lag +4 | -0.007378 | -0.37 | 0.01466 | 0.73 | does not hold |
| EUR_GBP/Cross rate cross-correlation lag +5 | -0.008808 | -0.44 | 0.05071 | 2.53 | does not hold |
| EUR_JPY/Cross rate cross-correlation lag -5 | -0.01578 | -0.79 | 0.04164 | 2.08 | does not hold |
| EUR_JPY/Cross rate cross-correlation lag -4 | 0.01336 | 0.67 | 0.002509 | 0.13 | does not hold |
| EUR_JPY/Cross rate cross-correlation lag -3 | 0.03672 | 1.84 | -0.0324 | -1.62 | does not hold |
| EUR_JPY/Cross rate cross-correlation lag -2 | -0.02748 | -1.37 | -0.008637 | -0.43 | does not hold |
| EUR_JPY/Cross rate cross-correlation lag -1 | -0.00138 | -0.07 | -0.0001291 | -0.01 | does not hold |
| EUR_JPY/Cross rate cross-correlation lag +0 | 0.2597 | 12.98 | 0.2535 | 12.67 | holds |
| EUR_JPY/Cross rate cross-correlation lag +1 | 0.007795 | 0.39 | 0.006564 | 0.33 | does not hold |
| EUR_JPY/Cross rate cross-correlation lag +2 | -0.01978 | -0.99 | -0.01905 | -0.95 | does not hold |
| EUR_JPY/Cross rate cross-correlation lag +3 | 0.009851 | 0.49 | -0.0005136 | -0.03 | does not hold |
| EUR_JPY/Cross rate cross-correlation lag +4 | 0.004748 | 0.24 | 0.004408 | 0.22 | does not hold |
| EUR_JPY/Cross rate cross-correlation lag +5 | -0.002605 | -0.13 | 0.02146 | 1.07 | does not hold |
| GBP_JPY/Cross rate cross-correlation lag -5 | 0.02302 | 1.15 | 0.0401 | 2.00 | does not hold |
| GBP_JPY/Cross rate cross-correlation lag -4 | -0.02712 | -1.36 | -0.01491 | -0.75 | does not hold |
| GBP_JPY/Cross rate cross-correlation lag -3 | -0.005755 | -0.29 | -0.01261 | -0.63 | does not hold |
| GBP_JPY/Cross rate cross-correlation lag -2 | 0.007948 | 0.40 | -0.02379 | -1.19 | does not hold |
| GBP_JPY/Cross rate cross-correlation lag -1 | 0.01592 | 0.80 | -0.0135 | -0.67 | does not hold |
| GBP_JPY/Cross rate cross-correlation lag +0 | 0.9647 | 48.23 | 0.9674 | 48.36 | holds |
| GBP_JPY/Cross rate cross-correlation lag +1 | 0.03257 | 1.63 | -0.002466 | -0.12 | does not hold |
| GBP_JPY/Cross rate cross-correlation lag +2 | -0.01388 | -0.69 | -0.03211 | -1.60 | does not hold |
| GBP_JPY/Cross rate cross-correlation lag +3 | 0.009967 | 0.50 | -0.005577 | -0.28 | does not hold |
| GBP_JPY/Cross rate cross-correlation lag +4 | -0.03109 | -1.55 | -0.0251 | -1.25 | does not hold |
| GBP_JPY/Cross rate cross-correlation lag +5 | 0.0174 | 0.87 | 0.03837 | 1.92 | does not hold |
| EUR_GBP Bot signed volume -> next Mid change (OLS coef) | 0.03342 | 1.74 | 3.203e-05 | 0.00 | does not hold |
| EUR_GBP Bot signed-volume sign runs (runs/expected - 1) | -0.02222 | -0.75 | -0.04387 | -1.49 | does not hold |
| EUR_JPY Bot signed volume -> next Mid change (OLS coef) | 5.358 | 1.57 | -0.5204 | -0.14 | does not hold |
| EUR_JPY Bot signed-volume sign runs (runs/expected - 1) | -0.01781 | -0.60 | -0.01268 | -0.44 | does not hold |
| EUR_USD Bot signed volume -> next Mid change (OLS coef) | -0.00301 | -0.52 | -0.003801 | -0.64 | does not hold |
| EUR_USD Bot signed-volume sign runs (runs/expected - 1) | -0.03557 | -1.23 | -0.05474 | -1.90 | does not hold |
| GBP_JPY Bot signed volume -> next Mid change (OLS coef) | 5.203 | 8.72 | 5.51 | 8.76 | holds |
| GBP_JPY Bot signed-volume sign runs (runs/expected - 1) | -0.1084 | -4.30 | -0.1008 | -3.99 | holds |
| GBP_USD Bot signed volume -> next Mid change (OLS coef) | -0.007125 | -1.26 | 0.001015 | 0.17 | does not hold |
| GBP_USD Bot signed-volume sign runs (runs/expected - 1) | 0.00609 | 0.21 | -0.06851 | -2.36 | does not hold |
| USD_JPY Bot signed volume -> next Mid change (OLS coef) | 0.02138 | 0.14 | 0.04677 | 0.30 | does not hold |
| USD_JPY Bot signed-volume sign runs (runs/expected - 1) | -0.02324 | -0.79 | -0.02644 | -0.90 | does not hold |
| EUR_GBP buy Offset 1 Markout(1) vs Mid | 0.8878 | 1.94 | 1.052 | 2.53 | does not hold |
| EUR_GBP buy Offset 1 Markout(5) vs Mid | 0.9238 | 1.14 | -0.04329 | -0.04 | does not hold |
| EUR_GBP buy Offset 1 Markout(10) vs Mid | 0.8841 | 0.76 | 0.8295 | 0.53 | does not hold |
| EUR_GBP buy Offset 1 Edge - Markout(10) | 0.5963 | 0.50 | 0.6534 | 0.41 | does not hold |
| EUR_GBP buy Offset 2 Markout(1) vs Mid | 22.73 | 96.09 | 21.6 | 35.79 | holds |
| EUR_GBP buy Offset 2 Markout(5) vs Mid | 17.08 | 2.39 | 19.19 | 8.14 | holds |
| EUR_GBP buy Offset 2 Markout(10) vs Mid | 21.44 | 7.39 | 22.13 | 4.77 | holds |
| EUR_GBP buy Offset 2 Edge - Markout(10) | -19.44 | -6.70 | -20.11 | -4.31 | holds |
| EUR_GBP buy Offset 3 Markout(1) vs Mid | 22.73 | 96.09 | 22.13 | 71.59 | holds |
| EUR_GBP buy Offset 3 Markout(5) vs Mid | 17.08 | 2.39 | 19.77 | 9.55 | holds |
| EUR_GBP buy Offset 3 Markout(10) vs Mid | 21.44 | 7.39 | 22.88 | 5.43 | holds |
| EUR_GBP buy Offset 3 Edge - Markout(10) | -18.44 | -6.36 | -19.88 | -4.71 | holds |
| EUR_GBP buy Offset 4 Markout(1) vs Mid | 22.73 | 96.09 | 22.13 | 71.59 | holds |
| EUR_GBP buy Offset 4 Markout(5) vs Mid | 17.08 | 2.39 | 19.77 | 9.55 | holds |
| EUR_GBP buy Offset 4 Markout(10) vs Mid | 21.44 | 7.39 | 22.88 | 5.43 | holds |
| EUR_GBP buy Offset 4 Edge - Markout(10) | -17.44 | -6.01 | -18.88 | -4.48 | holds |
| EUR_GBP buy Offset 5 Markout(1) vs Mid | 22.73 | 96.09 | 22.13 | 71.59 | holds |
| EUR_GBP buy Offset 5 Markout(5) vs Mid | 17.08 | 2.39 | 19.77 | 9.55 | holds |
| EUR_GBP buy Offset 5 Markout(10) vs Mid | 21.44 | 7.39 | 22.88 | 5.43 | holds |
| EUR_GBP buy Offset 5 Edge - Markout(10) | -16.44 | -5.67 | -17.88 | -4.24 | holds |
| EUR_GBP sell Offset 1 Markout(1) vs Mid | 1.623 | 3.67 | 0.3893 | 0.84 | does not hold |
| EUR_GBP sell Offset 1 Markout(5) vs Mid | 0.6972 | 0.72 | 0.1693 | 0.15 | does not hold |
| EUR_GBP sell Offset 1 Markout(10) vs Mid | 1.328 | 0.85 | 1.273 | 0.87 | does not hold |
| EUR_GBP sell Offset 1 Edge - Markout(10) | 0.1554 | 0.10 | 0.2075 | 0.14 | does not hold |
| EUR_GBP sell Offset 2 Markout(1) vs Mid | 22.38 | 78.29 | 22.89 | 42.20 | holds |
| EUR_GBP sell Offset 2 Markout(5) vs Mid | 22.69 | 13.83 | 19.47 | 1.58 | does not hold |
| EUR_GBP sell Offset 2 Markout(10) vs Mid | 24.93 | 4.74 | 22.34 | 30.06 | holds |
| EUR_GBP sell Offset 2 Edge - Markout(10) | -22.93 | -4.36 | -20.34 | -27.37 | holds |
| EUR_GBP sell Offset 3 Markout(1) vs Mid | 22.38 | 78.29 | 22.89 | 42.20 | holds |
| EUR_GBP sell Offset 3 Markout(5) vs Mid | 22.69 | 13.83 | 19.47 | 1.58 | does not hold |
| EUR_GBP sell Offset 3 Markout(10) vs Mid | 24.93 | 4.74 | 22.34 | 30.06 | holds |
| EUR_GBP sell Offset 3 Edge - Markout(10) | -21.93 | -4.17 | -19.34 | -26.02 | holds |
| EUR_GBP sell Offset 4 Markout(1) vs Mid | 22.38 | 78.29 | 22.89 | 42.20 | holds |
| EUR_GBP sell Offset 4 Markout(5) vs Mid | 22.69 | 13.83 | 19.47 | 1.58 | does not hold |
| EUR_GBP sell Offset 4 Markout(10) vs Mid | 24.93 | 4.74 | 22.34 | 30.06 | holds |
| EUR_GBP sell Offset 4 Edge - Markout(10) | -20.93 | -3.98 | -18.34 | -24.68 | holds |
| EUR_GBP sell Offset 5 Markout(1) vs Mid | 22.38 | 78.29 | 22.89 | 42.20 | holds |
| EUR_GBP sell Offset 5 Markout(5) vs Mid | 22.69 | 13.83 | 19.47 | 1.58 | does not hold |
| EUR_GBP sell Offset 5 Markout(10) vs Mid | 24.93 | 4.74 | 22.34 | 30.06 | holds |
| EUR_GBP sell Offset 5 Edge - Markout(10) | -19.93 | -3.79 | -17.34 | -23.33 | holds |
| EUR_JPY buy Offset 1 Markout(1) vs Mid | 120.7 | 2.06 | 67.89 | 1.27 | does not hold |
| EUR_JPY buy Offset 1 Markout(5) vs Mid | 167.9 | 1.20 | 34.33 | 0.28 | does not hold |
| EUR_JPY buy Offset 1 Markout(10) vs Mid | 82.44 | 0.40 | -27.71 | -0.16 | does not hold |
| EUR_JPY buy Offset 1 Edge - Markout(10) | 18.06 | 0.09 | 128.2 | 0.76 | does not hold |
| EUR_JPY buy Offset 2 Markout(1) vs Mid | 209.1 | 2.38 | 66.66 | 0.87 | does not hold |
| EUR_JPY buy Offset 2 Markout(5) vs Mid | 234.1 | 1.13 | 52.11 | 0.31 | does not hold |
| EUR_JPY buy Offset 2 Markout(10) vs Mid | 182.1 | 0.59 | -56.11 | -0.22 | does not hold |
| EUR_JPY buy Offset 2 Edge - Markout(10) | 18.43 | 0.06 | 256.6 | 0.98 | does not hold |
| EUR_JPY buy Offset 3 Markout(1) vs Mid | 451.9 | 2.54 | 225.6 | 1.28 | does not hold |
| EUR_JPY buy Offset 3 Markout(5) vs Mid | 520.2 | 1.17 | 179.7 | 0.53 | does not hold |
| EUR_JPY buy Offset 3 Markout(10) vs Mid | 372.3 | 0.57 | 34.05 | 0.07 | does not hold |
| EUR_JPY buy Offset 3 Edge - Markout(10) | -71.8 | -0.11 | 266.4 | 0.55 | does not hold |
| EUR_JPY buy Offset 4 Markout(1) vs Mid | 4123 | 112.21 | 4093 | 95.28 | holds |
| EUR_JPY buy Offset 4 Markout(5) vs Mid | 4180 | 20.12 | 4017 | 14.58 | holds |
| EUR_JPY buy Offset 4 Markout(10) vs Mid | 4360 | 4.95 | 3172 | 1.70 | does not hold |
| EUR_JPY buy Offset 4 Edge - Markout(10) | -3960 | -4.49 | -2772 | -1.49 | does not hold |
| EUR_JPY buy Offset 5 Markout(1) vs Mid | 4123 | 112.21 | 4093 | 95.28 | holds |
| EUR_JPY buy Offset 5 Markout(5) vs Mid | 4180 | 20.12 | 4017 | 14.58 | holds |
| EUR_JPY buy Offset 5 Markout(10) vs Mid | 4360 | 4.95 | 3172 | 1.70 | does not hold |
| EUR_JPY buy Offset 5 Edge - Markout(10) | -3860 | -4.38 | -2672 | -1.43 | does not hold |
| EUR_JPY sell Offset 1 Markout(1) vs Mid | 102.9 | 2.05 | 153.1 | 2.95 | holds |
| EUR_JPY sell Offset 1 Markout(5) vs Mid | 118.3 | 0.90 | 101.3 | 0.80 | does not hold |
| EUR_JPY sell Offset 1 Markout(10) vs Mid | 64.68 | 0.31 | 154.7 | 0.88 | does not hold |
| EUR_JPY sell Offset 1 Edge - Markout(10) | 35.81 | 0.17 | -54.22 | -0.31 | does not hold |
| EUR_JPY sell Offset 2 Markout(1) vs Mid | 120.5 | 1.41 | 230.1 | 3.38 | does not hold |
| EUR_JPY sell Offset 2 Markout(5) vs Mid | 88.65 | 0.42 | 187 | 0.99 | does not hold |
| EUR_JPY sell Offset 2 Markout(10) vs Mid | 124 | 0.38 | 225.4 | 0.97 | does not hold |
| EUR_JPY sell Offset 2 Edge - Markout(10) | 76.52 | 0.24 | -24.92 | -0.11 | does not hold |
| EUR_JPY sell Offset 3 Markout(1) vs Mid | 307.6 | 1.46 | 413.6 | 3.03 | does not hold |
| EUR_JPY sell Offset 3 Markout(5) vs Mid | 372.6 | 0.79 | 433.1 | 1.13 | does not hold |
| EUR_JPY sell Offset 3 Markout(10) vs Mid | 526.9 | 0.81 | 475.1 | 0.92 | does not hold |
| EUR_JPY sell Offset 3 Edge - Markout(10) | -226.4 | -0.35 | -174.6 | -0.34 | does not hold |
| EUR_JPY sell Offset 4 Markout(1) vs Mid | 4029 | 57.53 | 4082 | 179.43 | holds |
| EUR_JPY sell Offset 4 Markout(5) vs Mid | 3903 | 10.74 | 3975 | 11.43 | holds |
| EUR_JPY sell Offset 4 Markout(10) vs Mid | 3755 | 6.75 | 3969 | 7.74 | holds |
| EUR_JPY sell Offset 4 Edge - Markout(10) | -3355 | -6.03 | -3569 | -6.96 | holds |
| EUR_JPY sell Offset 5 Markout(1) vs Mid | 4029 | 57.53 | 4082 | 179.43 | holds |
| EUR_JPY sell Offset 5 Markout(5) vs Mid | 3903 | 10.74 | 3975 | 11.43 | holds |
| EUR_JPY sell Offset 5 Markout(10) vs Mid | 3755 | 6.75 | 3969 | 7.74 | holds |
| EUR_JPY sell Offset 5 Edge - Markout(10) | -3255 | -5.85 | -3469 | -6.76 | holds |
| EUR_USD buy Offset 1 Markout(1) vs Mid | 0.1629 | 2.02 | 0.07897 | 0.83 | does not hold |
| EUR_USD buy Offset 1 Markout(5) vs Mid | 0.4698 | 1.03 | -0.003863 | -0.01 | does not hold |
| EUR_USD buy Offset 1 Markout(10) vs Mid | 0.7224 | 0.82 | -0.3464 | -0.37 | does not hold |
| EUR_USD buy Offset 1 Edge - Markout(10) | 0.7776 | 0.88 | 1.846 | 1.98 | does not hold |
| EUR_USD sell Offset 1 Markout(1) vs Mid | 0.04465 | 0.36 | 0.1053 | 1.00 | does not hold |
| EUR_USD sell Offset 1 Markout(5) vs Mid | -0.3835 | -0.73 | 0.3792 | 0.77 | does not hold |
| EUR_USD sell Offset 1 Markout(10) vs Mid | -0.7308 | -0.77 | 0.02936 | 0.03 | does not hold |
| EUR_USD sell Offset 1 Edge - Markout(10) | 2.231 | 2.35 | 1.471 | 1.59 | does not hold |
| GBP_JPY buy Offset 1 Markout(1) vs Mid | 52.11 | 6.33 | 62.14 | 6.10 | holds |
| GBP_JPY buy Offset 1 Markout(5) vs Mid | 186.9 | 4.27 | 143.2 | 3.14 | holds |
| GBP_JPY buy Offset 1 Markout(10) vs Mid | 210.6 | 2.36 | 97.74 | 1.09 | does not hold |
| GBP_JPY buy Offset 1 Edge - Markout(10) | -110.1 | -1.23 | 2.756 | 0.03 | does not hold |
| GBP_JPY buy Offset 2 Markout(1) vs Mid | 66.4 | 5.63 | 98.28 | 6.56 | holds |
| GBP_JPY buy Offset 2 Markout(5) vs Mid | 235.3 | 3.94 | 239.1 | 3.70 | holds |
| GBP_JPY buy Offset 2 Markout(10) vs Mid | 240.9 | 2.09 | 197.2 | 1.67 | does not hold |
| GBP_JPY buy Offset 2 Edge - Markout(10) | -40.39 | -0.35 | 3.324 | 0.03 | does not hold |
| GBP_JPY buy Offset 3 Markout(1) vs Mid | 94.11 | 1.34 | 71.39 | 2.35 | does not hold |
| GBP_JPY buy Offset 3 Markout(5) vs Mid | 345.7 | 1.02 | 736.5 | 1.85 | does not hold |
| GBP_JPY buy Offset 3 Markout(10) vs Mid | 248.1 | 0.33 | -59.79 | -0.05 | does not hold |
| GBP_JPY buy Offset 3 Edge - Markout(10) | 52.39 | 0.07 | 360.3 | 0.27 | does not hold |
| GBP_JPY buy Offset 4 Markout(1) vs Mid | 128.6 | 1.55 | 54.78 | 0.99 | does not hold |
| GBP_JPY buy Offset 4 Markout(5) vs Mid | 387.7 | 0.95 | 1134 | 2.00 | does not hold |
| GBP_JPY buy Offset 4 Markout(10) vs Mid | 333.5 | 0.37 | 833.4 | 1.76 | does not hold |
| GBP_JPY buy Offset 4 Edge - Markout(10) | 67.03 | 0.08 | -432.9 | -0.92 | does not hold |
| GBP_JPY sell Offset 1 Markout(1) vs Mid | 56.65 | 6.34 | 71.64 | 7.25 | holds |
| GBP_JPY sell Offset 1 Markout(5) vs Mid | 168.6 | 3.59 | 205.3 | 4.30 | holds |
| GBP_JPY sell Offset 1 Markout(10) vs Mid | 149.5 | 1.53 | 209.4 | 2.26 | does not hold |
| GBP_JPY sell Offset 1 Edge - Markout(10) | -48.98 | -0.50 | -108.9 | -1.17 | does not hold |
| GBP_JPY sell Offset 2 Markout(1) vs Mid | 83.6 | 6.21 | 110.3 | 7.40 | holds |
| GBP_JPY sell Offset 2 Markout(5) vs Mid | 269.9 | 4.17 | 335.6 | 5.25 | holds |
| GBP_JPY sell Offset 2 Markout(10) vs Mid | 242.2 | 1.82 | 319.1 | 2.52 | does not hold |
| GBP_JPY sell Offset 2 Edge - Markout(10) | -41.69 | -0.31 | -118.6 | -0.94 | does not hold |
| GBP_JPY sell Offset 3 Markout(1) vs Mid | 251 | 3.76 | 131.1 | 1.73 | does not hold |
| GBP_JPY sell Offset 3 Markout(5) vs Mid | 590.8 | 2.47 | 725.8 | 2.97 | holds |
| GBP_JPY sell Offset 3 Markout(10) vs Mid | 701.5 | 0.97 | 859 | 1.52 | does not hold |
| GBP_JPY sell Offset 3 Edge - Markout(10) | -401 | -0.56 | -558.5 | -0.99 | does not hold |
| GBP_JPY sell Offset 4 Markout(1) vs Mid | 237.3 | 1.69 | 139.4 | 1.56 | does not hold |
| GBP_JPY sell Offset 4 Markout(5) vs Mid | 860.3 | 1.79 | 775.7 | 2.90 | does not hold |
| GBP_JPY sell Offset 4 Markout(10) vs Mid | 1346 | 1.52 | 891.5 | 1.49 | does not hold |
| GBP_JPY sell Offset 4 Edge - Markout(10) | -945.2 | -1.07 | -491.1 | -0.82 | does not hold |
| GBP_USD buy Offset 1 Markout(1) vs Mid | 0.1679 | 2.03 | 0.08598 | 0.98 | does not hold |
| GBP_USD buy Offset 1 Markout(5) vs Mid | 0.269 | 0.64 | 0.2982 | 0.73 | does not hold |
| GBP_USD buy Offset 1 Markout(10) vs Mid | 0.6746 | 0.71 | 0.04549 | 0.05 | does not hold |
| GBP_USD buy Offset 1 Edge - Markout(10) | 0.8254 | 0.86 | 1.455 | 1.69 | does not hold |
| GBP_USD sell Offset 1 Markout(1) vs Mid | 0.03416 | 0.30 | 0.2052 | 2.01 | does not hold |
| GBP_USD sell Offset 1 Markout(5) vs Mid | -0.1315 | -0.27 | 0.1964 | 0.43 | does not hold |
| GBP_USD sell Offset 1 Markout(10) vs Mid | -0.01665 | -0.02 | -0.05905 | -0.07 | does not hold |
| GBP_USD sell Offset 1 Edge - Markout(10) | 1.517 | 1.59 | 1.559 | 1.78 | does not hold |
| USD_JPY buy Offset 1 Markout(1) vs Mid | -0.1879 | -0.08 | 0.6394 | 0.28 | does not hold |
| USD_JPY buy Offset 1 Markout(5) vs Mid | -1.443 | -0.14 | -2.09 | -0.19 | does not hold |
| USD_JPY buy Offset 1 Markout(10) vs Mid | -10.6 | -0.47 | 2.671 | 0.12 | does not hold |
| USD_JPY buy Offset 1 Edge - Markout(10) | 111.1 | 4.91 | 97.83 | 4.26 | holds |
| USD_JPY buy Offset 2 Markout(1) vs Mid | -1.911 | -0.59 | -1.269 | -0.35 | does not hold |
| USD_JPY buy Offset 2 Markout(5) vs Mid | -5.681 | -0.35 | 3.354 | 0.18 | does not hold |
| USD_JPY buy Offset 2 Markout(10) vs Mid | -19.5 | -0.55 | 7.644 | 0.21 | does not hold |
| USD_JPY buy Offset 2 Edge - Markout(10) | 220 | 6.25 | 192.9 | 5.20 | holds |
| USD_JPY sell Offset 1 Markout(1) vs Mid | -0.5931 | -0.25 | 0.9011 | 0.43 | does not hold |
| USD_JPY sell Offset 1 Markout(5) vs Mid | -0.7338 | -0.06 | 4.344 | 0.42 | does not hold |
| USD_JPY sell Offset 1 Markout(10) vs Mid | 1.732 | 0.08 | 4.892 | 0.23 | does not hold |
| USD_JPY sell Offset 1 Edge - Markout(10) | 98.77 | 4.32 | 95.61 | 4.51 | holds |
| USD_JPY sell Offset 2 Markout(1) vs Mid | -2.341 | -0.65 | 3.152 | 0.91 | does not hold |
| USD_JPY sell Offset 2 Markout(5) vs Mid | -15.48 | -1.02 | 7.884 | 0.55 | does not hold |
| USD_JPY sell Offset 2 Markout(10) vs Mid | -12.64 | -0.36 | 7.664 | 0.25 | does not hold |
| USD_JPY sell Offset 2 Edge - Markout(10) | 213.1 | 6.09 | 192.8 | 6.18 | holds |
| EUR_GBP Mid move on Wall mid - Mid, h=1 (OLS slope) | 1.858 | 45.27 | 1.896 | 45.16 | holds |
| EUR_GBP Mid move on Wall mid - Mid, h=5 (OLS slope) | 1.756 | 16.23 | 1.887 | 17.43 | holds |
| EUR_GBP Mid move on Wall mid - Mid, h=10 (OLS slope) | 1.866 | 12.06 | 1.894 | 12.20 | holds |
| EUR_GBP Mid move on Cross rate - Mid, h=1 (OLS slope) | 0.9779 | 45.06 | 1.003 | 45.09 | holds |
| EUR_GBP Mid move on Cross rate - Mid, h=5 (OLS slope) | 0.9261 | 16.21 | 1 | 17.47 | holds |
| EUR_GBP Mid move on Cross rate - Mid, h=10 (OLS slope) | 0.9863 | 12.09 | 1.001 | 12.17 | holds |
| EUR_JPY Mid move on Wall mid - Mid, h=1 (OLS slope) | 1.915 | 46.03 | 1.949 | 47.31 | holds |
| EUR_JPY Mid move on Wall mid - Mid, h=5 (OLS slope) | 1.825 | 15.82 | 1.933 | 17.48 | holds |
| EUR_JPY Mid move on Wall mid - Mid, h=10 (OLS slope) | 1.841 | 9.41 | 2.01 | 11.00 | holds |
| EUR_JPY Mid move on Cross rate - Mid, h=1 (OLS slope) | 0.9912 | 45.71 | 1.012 | 47.21 | holds |
| EUR_JPY Mid move on Cross rate - Mid, h=5 (OLS slope) | 0.9428 | 15.69 | 1.004 | 17.46 | holds |
| EUR_JPY Mid move on Cross rate - Mid, h=10 (OLS slope) | 0.9536 | 9.37 | 1.043 | 10.96 | holds |
| EUR_USD Mid move on Wall mid - Mid, h=1 (OLS slope) | nan | nan | nan | nan | does not hold |
| EUR_USD Mid move on Wall mid - Mid, h=5 (OLS slope) | nan | nan | nan | nan | does not hold |
| EUR_USD Mid move on Wall mid - Mid, h=10 (OLS slope) | nan | nan | nan | nan | does not hold |
| GBP_JPY Mid move on Wall mid - Mid, h=1 (OLS slope) | nan | nan | nan | nan | does not hold |
| GBP_JPY Mid move on Wall mid - Mid, h=5 (OLS slope) | nan | nan | nan | nan | does not hold |
| GBP_JPY Mid move on Wall mid - Mid, h=10 (OLS slope) | nan | nan | nan | nan | does not hold |
| GBP_JPY Mid move on Cross rate - Mid, h=1 (OLS slope) | -0.01369 | -0.13 | 0.01618 | 0.15 | does not hold |
| GBP_JPY Mid move on Cross rate - Mid, h=5 (OLS slope) | 0.1866 | 0.35 | 0.0316 | 0.06 | does not hold |
| GBP_JPY Mid move on Cross rate - Mid, h=10 (OLS slope) | 0.04453 | 0.04 | -0.1095 | -0.11 | does not hold |
| GBP_USD Mid move on Wall mid - Mid, h=1 (OLS slope) | nan | nan | nan | nan | does not hold |
| GBP_USD Mid move on Wall mid - Mid, h=5 (OLS slope) | nan | nan | nan | nan | does not hold |
| GBP_USD Mid move on Wall mid - Mid, h=10 (OLS slope) | nan | nan | nan | nan | does not hold |
| USD_JPY Mid move on Wall mid - Mid, h=1 (OLS slope) | nan | nan | nan | nan | does not hold |
| USD_JPY Mid move on Wall mid - Mid, h=5 (OLS slope) | nan | nan | nan | nan | does not hold |
| USD_JPY Mid move on Wall mid - Mid, h=10 (OLS slope) | nan | nan | nan | nan | does not hold |
| EUR_GBP - Cross rate lag-1 autocorrelation | 0.002071 | 0.10 | 0.0005264 | 0.03 | does not hold |
| EUR_GBP - Cross rate ADF coefficient (t = normal quantile of ADF p) | -1.061 | -10.15 | -0.9995 | -inf | holds |
| EUR_JPY - Cross rate lag-1 autocorrelation | 0.003011 | 0.15 | -0.01607 | -0.80 | does not hold |
| EUR_JPY - Cross rate ADF coefficient (t = normal quantile of ADF p) | -0.997 | -inf | -0.9686 | -inf | holds |
| GBP_JPY - Cross rate lag-1 autocorrelation | -0.03168 | -1.58 | -0.02292 | -1.15 | does not hold |
| GBP_JPY - Cross rate ADF coefficient (t = normal quantile of ADF p) | -1.032 | -inf | -1.023 | -inf | holds |
| EUR_GBP Bot Edge vs Fair value facing thin levels minus otherwise | -0.04931 | -0.22 | -0.3358 | -2.62 | does not hold |
| EUR_JPY Bot Edge vs Fair value facing thin levels minus otherwise | -60.16 | -2.10 | 36.55 | 1.36 | does not hold |
| EUR_GBP Bot activity periodicity (Fisher g; effect = peak period in ticks) | 5.669 | 1.65 | 9.804 | 0.00 | does not hold |
| EUR_GBP Bot size periodicity (Fisher g; effect = peak period in ticks) | 5.669 | 0.12 | 2.834 | 0.00 | does not hold |
| EUR_GBP Bot direction periodicity (Fisher g; effect = peak period in ticks) | 2.803 | 1.07 | 3.338 | 1.27 | does not hold |
| EUR_JPY Bot activity periodicity (Fisher g; effect = peak period in ticks) | 8.897 | 1.75 | 3.034 | 0.53 | does not hold |
| EUR_JPY Bot size periodicity (Fisher g; effect = peak period in ticks) | 8.897 | 1.32 | 3.9 | 0.09 | does not hold |
| EUR_JPY Bot direction periodicity (Fisher g; effect = peak period in ticks) | 34.72 | 0.00 | 3.448 | 0.04 | does not hold |
| EUR_USD Bot activity periodicity (Fisher g; effect = peak period in ticks) | 3.374 | 0.00 | 4.48 | 0.00 | does not hold |
| EUR_USD Bot size periodicity (Fisher g; effect = peak period in ticks) | 5.252 | 0.00 | 89.29 | 0.00 | does not hold |
| EUR_USD Bot direction periodicity (Fisher g; effect = peak period in ticks) | 55.56 | 0.43 | 11.85 | 0.60 | does not hold |
| GBP_JPY Bot activity periodicity (Fisher g; effect = peak period in ticks) | 6.281 | 0.00 | 7.937 | 0.00 | does not hold |
| GBP_JPY Bot size periodicity (Fisher g; effect = peak period in ticks) | 2.096 | 0.00 | 2.934 | 0.57 | does not hold |
| GBP_JPY Bot direction periodicity (Fisher g; effect = peak period in ticks) | 2.159 | 0.45 | 7.003 | 0.00 | does not hold |
| GBP_USD Bot activity periodicity (Fisher g; effect = peak period in ticks) | 5.924 | 0.00 | 3.644 | 0.11 | does not hold |
| GBP_USD Bot size periodicity (Fisher g; effect = peak period in ticks) | 3.383 | 0.00 | 2.041 | 0.00 | does not hold |
| GBP_USD Bot direction periodicity (Fisher g; effect = peak period in ticks) | 2.49 | 0.00 | 5.112 | 0.90 | does not hold |
| USD_JPY Bot activity periodicity (Fisher g; effect = peak period in ticks) | 28.41 | 0.00 | 2.201 | 1.26 | does not hold |
| USD_JPY Bot size periodicity (Fisher g; effect = peak period in ticks) | 2.732 | 0.00 | 2.201 | 1.44 | does not hold |
| USD_JPY Bot direction periodicity (Fisher g; effect = peak period in ticks) | 8.361 | 0.00 | 2.222 | 0.00 | does not hold |
| EUR_GBP/EUR_JPY Bot activity correlation | 0.00227 | 0.11 | 9.528e-05 | 0.00 | does not hold |
| EUR_GBP/EUR_JPY Bot size correlation | -0.001385 | -0.07 | -0.004377 | -0.22 | does not hold |
| EUR_GBP/EUR_JPY Bot direction correlation | -0.01054 | -0.53 | 0.02639 | 1.32 | does not hold |
| EUR_GBP/EUR_USD Bot activity correlation | 0.03432 | 1.72 | 0.002201 | 0.11 | does not hold |
| EUR_GBP/EUR_USD Bot size correlation | 0.03939 | 1.97 | -0.01127 | -0.56 | does not hold |
| EUR_GBP/EUR_USD Bot direction correlation | -0.02081 | -1.04 | -0.01115 | -0.56 | does not hold |
| EUR_GBP/GBP_JPY Bot activity correlation | -0.006886 | -0.34 | 0.01672 | 0.84 | does not hold |
| EUR_GBP/GBP_JPY Bot size correlation | -0.02916 | -1.46 | 0.01714 | 0.86 | does not hold |
| EUR_GBP/GBP_JPY Bot direction correlation | -0.001632 | -0.08 | 0.01778 | 0.89 | does not hold |
| EUR_GBP/GBP_USD Bot activity correlation | -0.009511 | -0.48 | 0.01032 | 0.52 | does not hold |
| EUR_GBP/GBP_USD Bot size correlation | -0.01552 | -0.78 | 0.02091 | 1.05 | does not hold |
| EUR_GBP/GBP_USD Bot direction correlation | -0.001297 | -0.06 | -0.03739 | -1.87 | does not hold |
| EUR_GBP/USD_JPY Bot activity correlation | -0.01668 | -0.83 | 0.01203 | 0.60 | does not hold |
| EUR_GBP/USD_JPY Bot size correlation | -0.01004 | -0.50 | 0.008883 | 0.44 | does not hold |
| EUR_GBP/USD_JPY Bot direction correlation | 0.05435 | 2.72 | -0.01155 | -0.58 | does not hold |
| EUR_JPY/EUR_USD Bot activity correlation | 0.02345 | 1.17 | -0.0003087 | -0.02 | does not hold |
| EUR_JPY/EUR_USD Bot size correlation | 0.03576 | 1.79 | -0.00169 | -0.08 | does not hold |
| EUR_JPY/EUR_USD Bot direction correlation | 0.01381 | 0.69 | 0.02806 | 1.40 | does not hold |
| EUR_JPY/GBP_JPY Bot activity correlation | -0.0136 | -0.68 | 0.0157 | 0.78 | does not hold |
| EUR_JPY/GBP_JPY Bot size correlation | -0.01256 | -0.63 | 0.009838 | 0.49 | does not hold |
| EUR_JPY/GBP_JPY Bot direction correlation | 0.02821 | 1.41 | 0.01647 | 0.82 | does not hold |
| EUR_JPY/GBP_USD Bot activity correlation | -0.02391 | -1.20 | -0.008888 | -0.44 | does not hold |
| EUR_JPY/GBP_USD Bot size correlation | -0.02121 | -1.06 | 0.002089 | 0.10 | does not hold |
| EUR_JPY/GBP_USD Bot direction correlation | -0.004638 | -0.23 | -0.01631 | -0.82 | does not hold |
| EUR_JPY/USD_JPY Bot activity correlation | -0.02289 | -1.14 | -0.03583 | -1.79 | does not hold |
| EUR_JPY/USD_JPY Bot size correlation | -0.01264 | -0.63 | -0.02945 | -1.47 | does not hold |
| EUR_JPY/USD_JPY Bot direction correlation | -0.002389 | -0.12 | 0.003234 | 0.16 | does not hold |
| EUR_USD/GBP_JPY Bot activity correlation | -0.01038 | -0.52 | 0.01364 | 0.68 | does not hold |
| EUR_USD/GBP_JPY Bot size correlation | -0.02827 | -1.41 | 0.0127 | 0.63 | does not hold |
| EUR_USD/GBP_JPY Bot direction correlation | 0.007953 | 0.40 | -0.001634 | -0.08 | does not hold |
| EUR_USD/GBP_USD Bot activity correlation | 0.01507 | 0.75 | 0.01905 | 0.95 | does not hold |
| EUR_USD/GBP_USD Bot size correlation | 0.01369 | 0.68 | 0.01697 | 0.85 | does not hold |
| EUR_USD/GBP_USD Bot direction correlation | 0.01321 | 0.66 | -0.007021 | -0.35 | does not hold |
| EUR_USD/USD_JPY Bot activity correlation | 0.01086 | 0.54 | -0.01092 | -0.55 | does not hold |
| EUR_USD/USD_JPY Bot size correlation | 0.005891 | 0.29 | 0.0006781 | 0.03 | does not hold |
| EUR_USD/USD_JPY Bot direction correlation | 0.008383 | 0.42 | 0.02437 | 1.22 | does not hold |
| GBP_JPY/GBP_USD Bot activity correlation | -0.001173 | -0.06 | 0.02618 | 1.31 | does not hold |
| GBP_JPY/GBP_USD Bot size correlation | -0.01111 | -0.56 | 0.03614 | 1.81 | does not hold |
| GBP_JPY/GBP_USD Bot direction correlation | -0.03094 | -1.55 | -0.02172 | -1.09 | does not hold |
| GBP_JPY/USD_JPY Bot activity correlation | 0.004939 | 0.25 | -0.008945 | -0.45 | does not hold |
| GBP_JPY/USD_JPY Bot size correlation | -0.006487 | -0.32 | -0.007048 | -0.35 | does not hold |
| GBP_JPY/USD_JPY Bot direction correlation | 0.006821 | 0.34 | 0.01569 | 0.78 | does not hold |
| GBP_USD/USD_JPY Bot activity correlation | -0.01044 | -0.52 | 0.003949 | 0.20 | does not hold |
| GBP_USD/USD_JPY Bot size correlation | -0.02112 | -1.06 | 0.002134 | 0.11 | does not hold |
| GBP_USD/USD_JPY Bot direction correlation | 0.0156 | 0.78 | 0.0392 | 1.96 | does not hold |
| EUR_GBP jump reversal after 5 ticks | 0.4703 | 9.77 | 0.4904 | 10.32 | holds |
| EUR_JPY jump reversal after 5 ticks | 0.5005 | 11.24 | 0.5061 | 10.51 | holds |
| EUR_USD jump reversal after 5 ticks | 0.02278 | 0.48 | 0.01747 | 0.38 | does not hold |
| GBP_JPY jump reversal after 5 ticks | -0.01111 | -0.21 | 0.00623 | 0.12 | does not hold |
| GBP_USD jump reversal after 5 ticks | 0.0638 | 1.35 | 0.01117 | 0.23 | does not hold |
| USD_JPY jump reversal after 5 ticks | -0.1079 | -0.38 | 0.1118 | 0.55 | does not hold |
| EUR_GBP Bot volume reachable inside the spread: Edge vs Fair value | 0.1815 | 2.13 | 0.1981 | 2.22 | holds |
| EUR_JPY Bot volume reachable inside the spread: Edge vs Fair value | 52.22 | 3.78 | 59.52 | 4.80 | holds |
| EUR_USD Bot volume reachable inside the spread: Edge vs Fair value | 0.6252 | 26.70 | 0.6704 | 28.75 | holds |
| GBP_JPY Bot volume reachable inside the spread: Edge vs Fair value | 150.3 | 67.42 | 144.6 | 61.09 | holds |
| GBP_USD Bot volume reachable inside the spread: Edge vs Fair value | 0.6766 | 27.42 | 0.6449 | 26.08 | holds |
| USD_JPY Bot volume reachable inside the spread: Edge vs Fair value | 87.85 | 28.35 | 93.54 | 30.87 | holds |
<!-- analysis:end -->
