# Round 3 council notes: information and ideas

Source: two council sessions run in chat on 6 Dec 2026 (session 1: framing and first data pass; session 2: maximum-PnL focus). Chat did only light pandas checks on one extracted file. Every number, weight, window and PnL figure below is an unverified claim. Items are tagged by how they were obtained:

- [CHAIR] checked once in code by the chat session
- [ADVISOR] measured by a sub-agent in a short script, not re-run by the chat session
- [HYPOTHESIS] reasoning or estimate, no measurement
- [UNKNOWN] not in the data

---

## 1. Situation

- Competition: DUFS x Jane Street algorithmic trading competition.
- Goal for Round 3: a very large PnL (top 3 needs roughly +1.9M in one round). Round 3 brief: two ETFs and their underlyings; look for PnL in the relationships between them.
- Round 2 lesson recorded in the handoff: inventory PnL noise (sd about 100k to 280k) was comparable to the edge; ceiling measurement before tuning; risk controls adopted only under the repo's keep rule.

## 2. The Round 3 file as observed

File: Round_3.csv (saved from a GitHub page; the CSV text was extracted from the page's embedded payload). 25,000 rows, columns: timestamp, bid_price_1..3, bid_volume_1..3, ask_price_1..3, ask_volume_1..3, product.

- [CHAIR] 5 products, 5,000 ticks each, timestamps 100 to 500,000 in steps of 100, 3-level books, no NaN. Probably a single day.
- [CHAIR] Products: ANT, GOOG, NVDA (underlyings); ETF_AI_TRIO, ETF_NVDA_PLUS (ETFs).
- [CHAIR] Constant best-bid/ask spread per product: ANT 4, GOOG 4, NVDA 4, ETF_AI_TRIO 10, ETF_NVDA_PLUS 4. (An early brief wrongly said both ETFs were 10 wide.)
- [CHAIR] First row mids: ANT 2000, GOOG 1000, NVDA 1500, ETF_AI_TRIO 4500, ETF_NVDA_PLUS 6000.
- [CHAIR] Price ranges (mid): ANT about 1951 to 2260, GOOG about 881 to 1121, NVDA about 1450 to 1626, TRIO about 4320 to 4908, PLUS about 5797 to 6520.
- [ADVISOR] Book levels sit at exact steps of 1 from the best level on all products and both sides; levels 2 and 3 appear to be the best level shifted by fixed offsets (no extra information on fair). The ETF noise appears in the whole ladder moving together.
- [CHAIR] Top-of-book volumes roughly 10 to 60 (mean about 17); 3-level depth per side roughly 100 (advisor estimate about 19 at level 1 and about 96 over three levels).
- [UNKNOWN] Position limits, fill rules (how orders interact with the book, whether passive orders fill, whether displayed volume is honoured), per-tick time limit, allowed imports, whether the scored data matches this file.
- Earlier rounds (from the handoff) had about 20% of bot quote sides removed. This file has no empty sides.

## 3. Structure claims

### 3.1 Underlyings
- [CHAIR] ANT, GOOG, NVDA behave like random walks outside the windows below: tick-change sd about 1.8 to 2.1, lag-1 autocorrelation about 0, 10-tick variance ratio about 1.0, return correlations 0.1 to 0.17.
- [CHAIR] Zero-volume ("ghost") windows, all three levels both sides zero, price frozen:
  - GOOG ticks 750 to 1999 (1,250 ticks), frozen at 930, then the quote jumps +63 to about 993/994 and moves normally.
  - ANT ticks 2500 to 3749 (1,250 ticks), frozen at 2209, no jump after (largest ANT tick move in the file is 9).
  - NVDA ticks 1500 to 1574 (75 ticks).
  - Roughly half the file's ticks have at least one underlying dead (an advisor masked 2,500 of 5,000 ticks).
- [CHAIR] During the GOOG window, the ETF-implied GOOG (TRIO - ANT - NVDA, smoothed 25 ticks) moved while the GOOG quote sat at 930: about 931 (tick 740), 943 (900), 921 (1100), 897 (1240), 934 (1500), 989 (1900), 995 (1990); quoted GOOG then jumped to about 994 at tick 2010. So the ETFs appear to price a true GOOG that the dead book did not show.
- [ADVISOR] In the ANT window the TRIO and PLUS residual block means are nearly identical (about -7.3/-7.0, -19.2/-19.0, -0.4/-0.1, -22.2/-22.1), which suggests a shared mis-specified leg (frozen ANT while true ANT wandered about 20 lower).
- Superseded early claims (kept so they are not rediscovered as facts): "GOOG +63 is a scheduled shock" (contradicted by the ghost-book finding), "ANT flat run is a genuine constant" (contradicted by zero volume), "stale GOOG can be traded at the frozen quote" (nothing to hit at size 0; an advisor's causal test found zero fillable trades).

### 3.2 ETF fair value
- [CHAIR] At tick 1: NAV_TRIO = ANT + GOOG + NVDA = 4500 and NAV_PLUS = ANT + GOOG + 2*NVDA = 6000 exactly. Integer weights, no fitting needed at that point.
- [CHAIR] Level regressions of ETF on underlyings gave unstable weights across halves (TRIO: H1 1.45/0.51/1.23, H2 1.11/0.98/1.09; full 1.21/0.61/0.87). The instability is consistent with the dead-feed windows contaminating the fit.
- [CHAIR] 10-tick difference regressions gave TRIO about 1.06/0.74/1.21 and PLUS about 1.14/0.72/2.12 (se roughly 0.08 to 0.14), consistent with integer weights but not sharp, also affected by the dead windows.
- [CHAIR] ETF_NVDA_PLUS - ETF_AI_TRIO is about 0.999*NVDA + 2.0 (regression), residual sd about 13 (the two ETFs' own noise). An advisor reports PLUS - TRIO - NVDA about 0.2 flat in every 1000-tick block.
- [CHAIR] Residual versus pinned NAV (unmasked): mean about +1.8 (TRIO) and +2.0 (PLUS); 1000-tick block means 1.7, 22.5, -6.7, -8.4, 0.1 with sds 14, 42, 17, 18, 13 (the 22.5 / sd 42 block is the GOOG dead window).
- [ADVISOR] With dead windows masked the residual mean is about -4.8 (TRIO) and -4.7 (PLUS). The offset is unsettled (+1.8 unmasked vs -4.8 masked).
- [ADVISOR] Residuals are integer-valued (all 3,076 masked rows), suggesting rounded integer noise added to a clean integer NAV.

### 3.3 ETF noise
- [CHAIR] ETF mid tick-change sd about 24 (TRIO) versus about 2 for underlyings; lag-1 autocorrelation of tick changes -0.87 (TRIO), -0.78 (PLUS); 10-tick variance ratio 0.08 and 0.18. Deviation from a 21-tick centred rolling median has sd about 14 (TRIO) and about 11 (PLUS). No parity (odd/even tick) mean effect.
- [CHAIR] The ETF does not lead the underlyings: corr(residual, next NVDA change) about -0.02; top-of-book volume imbalance has about 0 correlation with the next ETF mid change (-0.004 to -0.007).
- [ADVISOR] The noise is not iid and not a fixed band. Pinned-residual ACF on clean ticks, reported by different advisors with different masks:
  - one advisor: -0.82, +0.68, -0.55, +0.44, -0.36 (ticks 0 to 750, TRIO)
  - another: lags 1 to 4 about -0.13 / +0.77 / +0.04 / +0.62 (TRIO) and +0.29 / +0.86 / +0.39 / +0.77 (PLUS)
  - another: AR(2) with lag-1 coefficient about 0 and lag-2 about 0.77 (TRIO) / 0.85 (PLUS), even-lag ACF 0.77, 0.64, 0.55, 0.48 (TRIO) and 0.87, 0.78, 0.72, 0.68 (PLUS); innovation sd about 10.5 (TRIO) and 6.5 (PLUS) against marginal sd about 16 and 13.
  - These disagree on lag-1 and on the sign pattern; the form of the noise process is an open question.
- [ADVISOR] An AR(4) fit on ticks before 2500, evaluated on 2500 onward, gave R2 about 0.47 (TRIO) and 0.57 (PLUS). Another advisor suggests roughly 60% (TRIO) and 70% (PLUS) of noise variance is predictable from information at t.
- [ADVISOR] TRIO and PLUS noise correlation about 0.6 to 0.64 in levels and about 0.26 in tick changes (one advisor read independence from the 0.26; others read a shared component). Noise correlation with underlying moves about 0.
- [ADVISOR] An advisor reports a sign flip of the ACF pattern in about ticks 2000 to 3500.

## 4. Measured trade results (all unverified)

- [CHAIR, crude, in-sample, look-ahead weights from a full-sample regression, 1 unit, mids to bid/ask] Buy TRIO at ask when residual < -k, exit at bid one tick later (full 10 spread paid): k=10 n=3204 avg +5.16/unit; k=20 n=1861 avg +7.9; k=30 n=915 avg +10.6; k=40 n=401 avg +13.8. Total at 1 unit about 10k to 17k. This test used a full-sample regression, so it carries look-ahead.
- [ADVISOR, Contrarian] Using only the ETF's own mid minus its trailing 20-tick mean (shifted), buying at ask and exiting next-tick bid: TRIO dev > 25 about +23/unit (n about 345 buys and 367 sells), dev > 35 about +31 to +34; PLUS about +8 at 25 and +11 at 35. Corr(deviation, next change) -0.70 (TRIO), -0.40 (PLUS).
- [ADVISOR, Contrarian] Pinned-residual one-tick flip, baseline = EWMA half-life 5 of the past residual, buy ask when dev < -15 and sell next bid (mirror for sells): TRIO about +24.8/unit/trade, n=1364 (about 34k per unit of limit); PLUS about +21.7, n=466 (about 10k). At k=25 about +38 with 362 trades. With a slow baseline (half-life 200) the same test gave about +10 (TRIO) and +5 (PLUS). Capacity per tick about level-1 volume 15 (about 100 over 3 levels).
- [ADVISOR, Executor; script backtest.py] Pinned weights (1,1,1) and (1,1,2); fair = NAV + causal EWMA offset (half-life 200, updated after the decision); take ask < fair - k and hit bid > fair + k; exit at the opposite touch when the residual returns; fills at displayed prices and volumes; ghost ticks masked; each half starts flat and is flattened at its end. Results at k=10 (H1 / H2):
  - TRIO level 1 only: cap 20 = 124k / 152k; cap 50 = 131k / 158k; cap 100 = 131k / 158k (about 29 to 30 per unit). Top-of-book volume binds the cap.
  - TRIO 3 levels: cap 20 = 148k / 175k; cap 50 = 345k / 400k; cap 100 = 580k / 663k (about 29 to 30 per unit).
  - PLUS level 1: cap 20 = 62k / 56k; cap 100 = 69k / 58k (about 21 to 25 per unit).
  - PLUS 3 levels: cap 20 = 71k / 65k; cap 50 = 155k / 136k; cap 100 = 246k / 211k (about 22 to 24 per unit).
  - Stack TRIO + PLUS, 3 levels, cap 100, k=10: about 826k (H1) and 874k (H2), summing separate runs and assuming independent per-ETF limits.
  - k=20: per unit about 40 to 43 (TRIO) and about 32 (PLUS) but totals cut about 2.5x; k=30 too thin (PLUS 0 trades in H2).
  - Unmasked (stale NAV used) TRIO cap 100 3-level: 971k / 1.02M, described by the advisor as partly stale-NAV contamination.
  - Stale-GOOG trade run causally: unfillable at displayed volume (0 trades); ignoring volume, 5 triggers and about +4.3k at cap 100.
- [ADVISOR, Expansionist] Hindsight take ceiling (3 levels, exit at fair, masked): TRIO about 2.58M, PLUS about 2.25M, about 4.8M total, using about 11 (TRIO) and 9 (PLUS) per unit over about 235k to 250k available units; level 1 alone about 6.4 (TRIO) and 5.7 (PLUS) per unit per tick, about 57k per unit of limit over the file. Causal AR(4) sign-flip on 2500 ticks mid to mid with 5 per unit half-spread cost: TRIO +24k net per unit of limit, PLUS +7.8k (gross 42k / 24k); doubled for the full file about 60k to 65k per unit of limit. Reviewers judged this 4x to 6x above the volume-aware causal number because it uses mid-to-mid fills, ignores displayed volume and ghost ticks, and used a 5 half-spread cost on TRIO (10 wide).
- [HYPOTHESIS, Expansionist] Total PnL ranges: limit 20 about 0.8M to 1.5M; limit 50 about 2M to 3.5M; limit 100 about 3M to 5M; limit 300 about 4M to 8M (depth-capped). Contrarian's range with a 50% haircut: limit 20 about 0.4M to 0.9M; limit 50 about 0.9M to 2.0M; limit 100+ about 1.5M to 3M. The Executor's causal base case at cap 100 is about 0.85M per half-file stacked. Which of these is nearest the truth is open.
- [HYPOTHESIS, First Principles] A "flip every tick" hindsight bound of about 10 per unit per tick over 5000 ticks and two ETFs, order 100k per unit of limit; not computed.

## 5. Ideas

Each idea is stated as a mechanism with what supports or threatens it. None has been validated.

1. **Depth-aware taking of both ETFs around exact NAV.** Fair = pinned integer NAV (plus a small offset); lift asks / hit bids through the 3 levels when the ETF quote is far enough from fair; exit at the opposite touch when the residual returns. Per-unit edge roughly +30 (TRIO) and +22 (PLUS) in the Executor's backtest; the top-of-book cap binds so depth is the scaling mechanism. Threats: fill rule might ignore displayed size; k selected in-sample; limit may be below 100; unsettled offset.
2. **Noise-timing overlay.** If the ETF noise has period-2 / AR structure (R2 about 0.5 out of sample, advisor-measured), trading on a forecast of the next residual rather than the current deviation could raise per-unit edge and trade count. The AR timing has not been combined with the depth-aware fill engine. Rough hypothesis: 1.5x to 2.5x of idea 1. Threats: AR coefficients differ between halves (the ACF is reported to flip sign around ticks 2000 to 3500), the noise may be seeded and not repeat, advisors disagree on lag-1 and the sign pattern.
3. **Passive makers on both ETFs.** Rest a bid and an ask inside the ETF book (PLUS is only 4 wide, TRIO 10 wide), at NAV minus/plus 1 to 2 (or around the AR forecast), to earn the noise swings and spread. An advisor guessed +30% to +50% on top of taking. Threats: resting orders may never fill; no passive fill model exists; wide fills at bot tolerance cannot be examined here because no book sides are empty.
4. **Fast versus slow baseline and exit rule.** Contrarian's fast baseline (EWMA half-life 5) gives about +25 per unit while the slow baseline (200) gave +10 / +5 in the Contrarian's test; the Executor's half-life 200 with exit at the opposite touch gives about +30. The difference may come from the exit rule (opposite touch vs fixed one tick later), the offset treatment, or masking. Not reconciled.
5. **Generic ghost-book flag.** Volume = 0 on all levels marks a dead underlying; NAV built from it is wrong by up to roughly 60 (GOOG window) or about 20 (ANT window, advisor estimate). Possible handling: treat NAV as unknown, rebuild the missing leg from the other ETF and live legs (PLUS - TRIO gives NVDA exactly if the identity holds), or stand down on the ETFs; never trade the ghost book itself. The scored data may contain different or no ghost windows, so a generic rule rather than fixed tick ranges is the idea.
6. **Stacking TRIO and PLUS as one portfolio.** The noise has a shared component (levels about 0.6, changes about 0.26), so positions may partly net; underlyings could hedge level exposure at a cost of 4 per leg. Whether limits are per product or shared decides the stack size (the 826k / 874k stack assumes independent limits).
7. **Hedged inventory.** Hedging ETF inventory with ANT/GOOG/NVDA costs the underlying spread (4) per leg and removes level risk; the ETF noise reverts within ticks, so unhedged ETF positions may carry little drift risk. Open question whether hedging reduces PnL variance by more than it costs (the Round 2 lesson on inventory variance is the motive).
8. **PLUS versus TRIO + NVDA relative value.** The identity looks exact, the two ETFs' noises differ, so one ETF's noise could be a signal for the other. Advisors split on whether this adds anything beyond each ETF versus its own NAV (the residual sd of 13 is the two noises).
9. **Ghost-window information as a signal.** While GOOG was dead the ETFs priced a moving GOOG. If the test data has a feed that is dead but whose price can be inferred from the ETFs, the information is real but fillable only on instruments that still quote. One advisor suggested using ETF-implied values to trade live underlyings that are off their implied value (another advisor measured implied sd about 6.5 against a 4-wide book and called it noise).
10. **Round-number / generator structure.** First-row mids are round numbers and the NAV identity is exact; quote offsets are fixed (underlyings +/-2, TRIO +/-5, PLUS +/-2) and integer; noise is integer. If the generator uses seeded noise or a fixed schedule, there may be deterministic structure beyond the AR fits. No test of exact repetition or a fixed shared noise path has been reported.
11. **Ideas judged weak or dead by the councils:** lead-lag between ETF and underlyings (corr about 0), order-book imbalance (corr about 0), a scheduled GOOG shock to pre-position on (the +63 is a dead-feed snap), unhedged directional bets on the random-walk underlyings, level-regression NAV with fitted weights.

## 6. Disputes and unsettled points

- Size of the prize: Executor's causal base about 0.85M per half-file at cap 100; Expansionist 3M to 5M at limit 100; Contrarian 1.5M to 3M. Reviewers sided with the Executor's method.
- Whether the noise is AR(2)-like, period-2 with lag-1 near 0 or negative, or something else; advisors report different ACF values.
- Fast versus slow baseline and exit rule (idea 4).
- Whether the TRIO and PLUS noises are independent (diff corr 0.26) or share a path (level corr about 0.6).
- NAV offset: about +1.8 unmasked vs about -4.8 masked.
- Whether the ETF mid's noise is in the quotes only or whether the ETF has its own latent fair; no evidence of anything beyond NAV was found in the book levels.

## 7. Risks to every number above

- One in-sample file; thresholds and AR coefficients selected on it.
- Position limits, fill rules and per-tick time limit unknown. Level-1 volume (10 to 60) capped the Executor's results from cap 20 to 100 in the level-1-only runs.
- Scored data might be regenerated: ghost windows, noise seed, offsets and weights could all differ.
- Backtests used mids or displayed prices, and some hindsight/mid-to-mid calculations are not causal.
- Cost of recycling inventory every tick (limit reuse, repeated crossing) not examined.
- Advisor-reported figures came from short scripts with different masks and baselines, so they are not like-for-like.

## 8. Context from the repo handoff (as pasted by Miles)

- Repo: milespadget/dufs-js-2026 at ~/Projects/dufs-js-2026; simulator submodule vendor/dufs-sim (not to be edited); CLAUDE.md holds mechanics, per-round layout, submission rules, keep rules (including the risk-control keep rule), parameter budget and an all-tactics round workflow (ceiling, capture %, gap attribution before tuning).
- Round 2 trader: quote one tick inside on EUR_USD / GBP_USD, USD_JPY at Offset 1, Shade 1 tick per 100 lots on EUR_USD and GBP_USD (parameter budget slot 1 of a cap of 2).
- Vocabulary used in the repo: Skew (sizes), Shade (prices vs balance), Hedge (take on another pair); each measured separately and built only if it pays.
- Working split: chat for ideas, admin and second opinions; Claude Code writes all code and runs all data analysis; Miles makes the decisions. Concern about overfitting of AI-found signals.
- Open items in the handoff that may still matter: organiser unknowns (per-tick time limit, allowed imports).
- Opportunity checklist: stable/drifting asset fair value with take plus quote one tick inside plus position skew; wide fills when bot quotes are removed (about 20% of bot quotes randomly removed, takers hit within a fixed tolerance of fair); predictable bot trades at fixed timestamps; mean-reverting product on a fixed threshold; options (deep OTM bid 0, deepest ITM tracks underlying mid minus strike); named counterparties; product groups (grid jumps that snap back, baskets summing to a constant, mirrored pairs around 10,000, beta of about 0.6 relationships).
