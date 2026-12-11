# Round 4 ideas from two LLM council runs (8 Dec 2026)

Information and ideas only. Every fact and number below is **unverified** until checked: they come from chat and council sub-agents working on a copy of the public simulator repo, not from the competition's own scoring. Bad and rejected ideas are included, with the reason they looked bad.

Sources:
- Public repo `FoxHenderson/DUFS-trading-simulator-2026`, latest commit "r4", 8 Dec 2026.
- Data: `Data/Round_4.csv` and `Data/Round_4_bots.csv`.
- Engine: `ordermatching.py`, `bots_functions.py`, `datamodel.py`, `dataimport.py`, `main.py`.
- Council run 1 had 7 advisors and 5 reviewers, with no simulator.
- Council run 2 had 8 advisors testing on a replica simulator, 3 reviewers, and stress tests by chat.

"Half 1" means ticks 0-2500 (options 1-5) and "Half 2" means ticks 2500-5000 (options 6-10). All PnL figures are at position limit 80 unless stated.

---

## 1. Facts about Round 4 (unverified)

### 1.1 Products
- **BTC_SPOT.** Mid is about 60,000 (range 59,454-60,695). The spread is always 4, on a 3-level book: L1 volume about 16, L2 about 26, L3 about 140.
  - The raw sd of the per-tick mid change is about 20, with lag-1 autocorrelation about 0.016.
  - The robust (IQR-based) sd is about 12.5-12.6. The raw sd is inflated by a few jumps of 400-600.
- **option_001 to option_010.** These are binary (digital) calls paying 100 if spot is above the strike at expiry, else 0.
  - They are sequential and each lives about 500 ticks. option_k is live from about tick (k-1)×500 and expires at k×500. In CSV timestamps that is (k-1)×50,000+100 to k×50,000-100, since timestamp = tick×100. Only one option is live at a time.
  - option_010 expires at timestamp 499,900, the last simulated tick.
  - Strikes: 60000, 60105, 60413, 60038, 59968, 59642, 60096, 60084, 60612, 60542. A council agent found that strike = spot mid on the option's first live tick, and that the option expires 499 ticks later.
  - Settlement: option_001 100, option_002 100, option_003 0, option_004 0, option_005 0, option_006 100, option_007 0, option_008 100, option_009 0, option_010 0.
  - Before listing, the book is all zeros (price 0, volume 0).
  - On the expiry tick and afterwards, the book shows 100/100 or 0/0. One agent saw volume 160 on that tick, all levels collapsing to one, and no bot trades.
  - Live book: L1 spread usually 13, narrowing to about 4 near certainty (e.g. 93/97, 3/7). L1 volume about 21, L2 about 30-40, L3 about 360.

### 1.2 Bots
- In Round 4 the bot price is the opposite side's **level-3 price 100% of the time**, for spot and options: bot buy price = ask_price_3, bot sell price = bid_price_3. In Round 3 this held about 0% of the time, and the bot price equalled the opposite L1 about 4% of the time.
- At most one bot price level per side, per product, per tick.
- Bot quantity is not visible to the Trader.
  - Options: about 68-78 lots per side per tick on every live tick. It is about the same at all moneyness levels.
  - Spot: mean about 9 per side, normally 22 or fewer, with bursts of 105-202.
- Spot bot bursts:
  - Hidden spot bot **buy** bursts of 105-175 lots per tick last about 7 ticks. They occurred at ticks about 994, 1989, 2984 and 3990, two in each half.
  - Each was followed 2-3 ticks later by a spot jump of +414, +526, +610 and +543. That is 4 of 4, landing just before the expiries of options 2, 4, 6 and 8.
  - There was one sell burst at about tick 3492 (160-200 lots), followed by drift of about -50 and no jump.
  - About 30 ticks before each spot burst, the total option bot buy quantity ramps from about 70 to 200-320 lots per tick. The ramp ends when the spot burst starts.
  - Option bot ramps also happened with no spot burst: option sells at ticks 462-481, and option buys at 4466-4488 and 4970-4986.
  - Large one-sided option bot flow about 35 ticks before expiry was right about settlement in only 3 of 6 cases.
  - After the jump near option_004's expiry, spot reverted by about -365 at tick about 1998, and option_004 settled at 0. Option_007 went from 81/94 to settle at 0.

### 1.3 Option pricing
- Option mid at tick t closely matches a Bachelier digital, 100·N((S−K)/(σ√τ)), priced on spot at **t−1**. The correlation of mid change with fair-value change is 0.93 at lag 1 and 0.006 at lag 0. Residual RMSE is about 3.4.
- The book's σ is about 12.5 per √tick, which equals the robust spot vol, not the raw sd of 20.
- A cruder version (σ = 20, lag 0) gave a mean mid − fair between −10 and +2 by option, with sd 5-9. Option_002 sat about 9.6 below that fair value and settled at 100.
- Continuity: the payoff needs spot strictly above the strike, and mids are integers. That suggests using K + 0.5 in the formula, which matters only in the last few ticks.
- Delta per lot is about 100·φ/(σ√τ): about 0.09 at listing and about 2 at τ = 1.

---

## 2. Engine mechanics read from the repo code (unverified against the real scorer)

- Each tick the market book is **reloaded from the CSV**, so our takes do not persist.
- Per tick, in this order:
  1. Our orders are matched against the visible book, in the order we list them. Takes remove volume from this tick's book.
  2. Unfilled remainders rest for this tick only.
  3. Bot orders arrive, per product: **bot BUY first, then bot SELL**.
  4. Everything is cancelled.
- **A bot BUY at price b sweeps sell prices ≤ b in ascending order.** At each price the **market's volume fills before ours**. We are filled at **our** price, not the bot's. A level we drained with a take keeps its key at 0 volume, so it gives the market no priority there.
- **The position limit is checked fill by fill** (`fill_capacity = limit − side × position`). Orders are never rejected for size; fills are just clipped at the limit.
- `POSITION_LIMIT = 80` in `main.py`. The launch deck said 40 (Round 3 assumed 40). It is unknown which the scorer uses. The Trader can read `state.pos_limit`.
- `mark_to_market`: PnL = cash + position × (CSV L1 bid + CSV L1 ask)/2, using the first dict key. Our takes cannot move the mark. Settled options mark at 100 or 0.
- `validate_order` is a no-op outside FX, and `Order.is_valid` is never called. So non-integer, zero and negative prices are all accepted by this engine.
- There is no self-trade check, and none is needed because the mark comes from the CSV.
- Crash and edge points:
  - `main.py` has no try/except around `Trader.run`.
  - An order for a product not in the book raises a KeyError.
  - On a settled-0 book a naive `ask − 1` gives a price of −1.
  - The expiry-tick book collapses to one level, which can break code that indexes level 2 or 3.
- Self-cross hazard: the unfilled part of our buy rests before our sell is processed. With a spread of 2, a sell at a−1 equals a buy at b+1.
- If the spread is 1, an "inside" sell crosses and fills as a take.

### 2.1 Limit arithmetic
- At limit 40, starting flat, the bot BUY lets us sell 40 (to −40). Buy room is then 80, so the bot SELL can fill 70 (to +30).
- Selling the full room can therefore capture about 70 per side. A buy sized only to L − q at submission gets 40.
- With bot BUY before SELL, any start-of-tick position in about [−10, +80] keeps full 70-lot capture on both sides at limit 80. Starting long is cheaper than starting short.

---

## 3. Replica simulator

Run 2 used `sim.py`, a copy of `main.py`'s loop without plotting, using the repo's own matching and bot functions. It runs in about 2 s. The council's Trader files are in `round4_council_traders.zip`.

---

## 4. Ideas and results

Status key: **TESTED** (a council agent ran it on the replica), **CHAT-TESTED** (chat ran it), **UNTESTED**, **REJECTED** (with the reason), **RULE RISK** (relies on an engine loophole).

### 4.1 Option spread capture (the core)
1. **Penny inside L1** (bid at L1+1, ask at L1−1, sized to room, skip spreads ≤ 2). **TESTED: 3,233,410 (1,576,576 / 1,655,862); 1,974,683 at limit 40.**
   - It doesn't depend on the bot price, only on bots reaching L1. Under every bot-price perturbation it stayed at 3.23M; with bot quantity halved it made 1.62M.
2. **Rough upper bound for pennying, from run 1** (per-tick arithmetic, no inventory): about 3.3M, about 660 per live tick.
3. **Fixed "skip L1"**: rest at a2−1 without taking, so the market's L1 absorbs the bot first. **TESTED as a fixed rule: 2,394,520.** As a per-tick mode inside idea 7 it was worth about +0.3M per half.
4. **Fixed "clear L1"**: take L1, rest at a2−1.
   - **TESTED:** 2,741,926 in one implementation. The contrarian's version made 4.03M on base data but 2.14M with random bot prices and −0.27M with bots at L1.
   - The run-1 rule of thumb: clear L1 when Q·(a2−a1) > V1·(a1−mid).
5. **Fixed "clear L1+L2"**: take L1 and L2, rest at a3−1. **TESTED: about 2.4-2.8M on base data, down to −8M under perturbations. REJECTED as a fixed rule.**
6. **Run-1 per-tick upper-bound arithmetic for clearing to L3:** about 3.15M, worse than pennying on average.
7. **Per-tick level choice.** Each tick and side, choose penny, skip-k or clear-k by expected value over a bot-quantity prior.
   - **TESTED (Expansionist): 4,360,049 (2.096M / 2.262M).** With a wrong prior of 30 lots it still gained about +0.4M per half.
   - Clear-L1 was the biggest component (about +0.9M), skip-L1 about +0.6M and clear-L1+L2 about +20k.
   - Using the bot-size distribution instead of a point estimate added about +25k.
8. **Joint two-side plan with exact engine replay** (Executor). Score a 3×3 grid of (take 0, 1 or 2 levels; rest or not) for each side, replaying takes, then bot BUY, then bot SELL, with per-fill capacity, over a 9-point bot-size quantile grid. The score is EV against a reference minus a small inventory² penalty.
   - Bot size is learned online with a censored-data estimator per level. Probes run about every 100 ticks (every 8 for the first 300). Deeper levels are used only after 4 confirmations.
   - **TESTED: 4,496,571 (2,153,478 / 2,265,380); 3,893,073 at limit 40.**
   - Ablation, limit 80 / limit 40:
     - penny + 2L buy: 3.28M / 3.21M
     - + clear L1: 4.19M / 3.84M
     - + clear L2: 4.45M / 3.88M
     - + 0.3 fair-value tilt: 4.50M / 3.89M
   - A fixed Q of 69 gives 4.53M / 4.04M, so learning costs about 30-150k.
   - Stress, limit 80:
     - bot at opposite L2: 4.26M
     - bot at L1: 3.28M (penny 3.23M)
     - bot quantity halved: 1.91M (penny 1.62M)
     - without learning, bot at L1 collapsed to 0.33M
9. **Joint plan with value-iteration inventory value V(pos)** (Price-level optimiser). V is refreshed every 200 ticks on the running median book shape. It peaks near +30 because bot BUY runs before bot SELL.
   - **TESTED: 4,488,322 (2,159,860 / 2,327,600); 4,015,589 at limit 40.**
   - Its "safe" sizing (every order within L − pos) made 4,332,265 / 3,112,633.
   - **Not gated:** with bots only reaching L2 it made 3,073,142, below penny with the 2L buy (3,280,096).
   - Its quadratic-penalty version (k = 0.1, target +0.25L) made 4,373,604. The per-side EV version with Q prior 50 and no inventory model made 4,199,535.
   - An oracle diagnostic that reads future Q made about 4.45M, so knowing Q exactly is worth only about 0.3M.
10. **Capacity-aware level choice** (Inventory specialist). Each side picks a1−1, a2−1 or a3−1 to maximise expected min(Q − volume ahead, room) × edge, with Q ~ N(70, 9).
    - **TESTED** inside `inv_best.py`: 3,880,761 without spot bursts.
    - It is insensitive to Q means of 60-80.
    - Its gate switches deep quoting off after 3 ticks with no position change, ignoring ticks at the limit. On the bots-at-L1 copy it made 3.51M at 80 and 3.26M at 40.
11. **Gated probing design** (Contrarian `gated4.py`).
    - Penny by default. Every 8th option tick (every 40th after the first 240), it sends a one-sided probe at depth 0, 1 or 2, taking the levels below and resting at the next level minus 1, with nothing on the other side.
    - Hit counts by distance use a pessimistic prior. Go deeper only if EV beats penny by 40.
    - **TESTED: 3.70M on base; worst case about −0.2M vs penny; 5.23M with bot quantity doubled.**
    - **UNTESTED** refinement: rest deep on one side and penny on the other. A position change of about 0 then means the deep quote hit; about +Q means it missed. That would halve the probe cost.
12. **Ladders** (several prices per side, e.g. 10/25/40 lots at the inner price, or a small remainder at L3∓1). **TESTED:** never chosen by the EV step, with no gain. Run-1 ideas for ladders as a hedge across bot prices were superseded.
13. **Infer bot size from our own fills.** The Expansionist said the net position change mixes buy and sell fills, so this is impossible directly. The Executor solved it with one-sided probes and a censored-data estimator (see idea 8).
14. **Online S(d) curve**: the chance a bot reaches distance d, learned from past fills and trades, then quote at argmax S(d)·d. **UNTESTED** as such; it is a cousin of ideas 8 and 11.
15. **Live gate on the bot-equals-L3 rule.** Check each tick whether the bot reached the deep level, switch deep logic on after N hits, and off after the first miss. **Partly TESTED** inside ideas 8, 10 and 11.

### 4.2 Position limit and sizing
16. **Buy sized up to 2L** (or L − q plus the expected sell fill). This works because bot BUY fills our ask first, which frees buy room, and the limit is checked per fill.
    - **TESTED:** +47-50k at 80; at limit 40, 1.97M → 3.21M (`penny_bigbuy.py` / `big.py`: 3,280,096 at 80, 3,205,615 at 40).
    - **RULE RISK (mild):** the order is bigger than the room at submission. An engine that rejects oversized orders (as IMC does) would remove most of the limit-40 gain.
17. **Sell sized to L + q.** **TESTED** as part of 16.
18. **Start each tick long, at +limit or +L − E[Q_buy]**, so the limit is used twice per tick.
    - Run-1 estimate: +1.0-1.4M at limit 40. Reviewers said that was overstated, because the position drifts to about +30 by itself.
    - **TESTED** variant (take towards +0.5L at a1 at the start of the tick): +15k per half at 40 and about 0 at 80. It also tripped a gate.
19. **Takes at the start of the tick to reset inventory before bots arrive.** **TESTED:** taking generally cost more than the edge it freed.
20. **List takes before resting sells in the order list.** Takes raise sell capacity. Small; included in the best files.
21. **Reverse the order of takes when near the limit.** **UNTESTED.**
22. **Inventory skew of the reservation price** (m − 0.02q). **TESTED:** +7-20k, noisy.
23. **Inventory target or penalty size.** **TESTED:** moved PnL by less than 30k.
24. **Post oversized quotes (e.g. ±1000) and let the engine clip them.** Same mechanism and rule risk as 16.
25. **Run-1 claim that "the limit scales capture"** (80 vs 40). **REJECTED in part:** with full-room sizing, capture at 40 is close to capture at 80 (3.21M vs 3.28M with the 2L buy).
26. **Per-fill limit loophole (at +80, sell room is 160).** Not binding, because the bot trades about 70.

### 4.3 Digital fair value
27. **Fair value as the edge reference instead of mid.** **TESTED: negative**, −0.1M to −0.7M (weight 1: 1.69M / 1.90M by half).
28. **Fair-value guard** (never quote through fair value; ask = max(a1−1, ceil(F−6)), bid = min(b1+1, floor(F+6)), with online robust σ).
    - **TESTED:** +14-18k per half.
    - Margin 0 lost −143k / −76k, because one-sided fills waste capacity.
    - With σ fixed at 20 it lost −104k / −73k, so σ has to be the robust online estimate.
29. **0.3 fair-value tilt of the reference price.** **TESTED** inside idea 8: about +47k.
30. **Taking mispriced L1/L2 when |F − mid| is above a threshold.** **TESTED:** 0 or negative at all thresholds (mt = 4: −3k / −13k; mt = 10: +8k / −1k, which didn't generalise). |F − mid| has sd about 4 and rarely beats the half-spread of 6.5.
31. **Leaning end-of-tick inventory toward fair value and carrying it into expiry.** **TESTED:** negative at every setting (kl = 10: −71k / −78k). Run-1 estimate: about 0.5-1k per option, or 5-10k total.
32. **Stale-quote pick-off** (option mid lags spot by one tick). The lag is real (correlation 0.93 at lag 1), but per idea 30 taking against it didn't pay at the half-spread. **UNTESTED:** using the lag to choose the quote level instead of taking.
33. **Correcting each option's slow mid-vs-fair offset (about ±1.5) online.** **UNTESTED.**
34. **Using fair value to choose the level** (penny vs a2−1 vs a3−1 when F is far from the book). **UNTESTED.**
35. **Implied σ backed out of option mids.** Fact found: the book σ matches robust spot σ (about 12.5). That may explain the run-1 bias better than staleness.
36. **Delta-hedging option inventory with spot.** **REJECTED:** near expiry the needed hedge exceeds the spot limit, and each unit crosses half the spot spread. Intraday inventory nets to about 0 anyway.
37. **Pin-risk cap** (cap residual at about 20 lots in the last about 20 ticks when F is 20-80). **REJECTED by reviewers:** EV-neutral if F is right, and it removes variance.
38. **Bot quantity or prices conditional on moneyness.** **TESTED:** nothing; bot quantity is about 70 at all moneyness.

### 4.4 Expiry, listing and settlement
39. **Flatten in the last N ticks** (quote only the side that reduces inventory). **TESTED** in variants: about ±10k of variance. Switching to fair value near expiry made it worse (−50k).
40. **Last live tick as a one-step digital bet** with spot already known. **TESTED:** +0.1k / −0.0k; most books already sit at 93/97 or 3/7. Option_007 was the one real case (fair 37 against a bid of 81).
41. **Near-expiry sniping** (buy below 100 or sell above 0 when the outcome is near certain). Run-1 estimate under 20k; overlaps idea 40.
42. **Settlement jump lean** (the mid shows 95/5 just before expiry and settles at 100/0). Estimate about 4k total.
43. **Hold the limit on the side fair value favours at pin ticks.** Gambling, EV about 0. Not pursued.
44. **Trading on the expiry tick or post-expiry book.** It earns nothing: the book is 100/100 or 0/0 with no bots.
45. **Unlisted or settled options.** No bot orders and zero books, so nothing to gain. Guard against negative prices there.
46. **Quoting on the first live tick of each option** (opening books may be widest). Already captured by the best files.
47. **Detect the live option from a non-empty book** rather than from tick numbers or strikes. This is robustness, not PnL.
48. **Inferring strike and expiry causally** (strike = spot at first live tick, life 499 ticks, by counting run() calls). Used by the fair-value tilt; seed-specific.

### 4.5 BTC_SPOT
49. **Spot penny at mid ± 1.** Run-1 estimate about 83k. **TESTED in run 2: about 4k** (24.6k / −21k). Bursts leave the penny quoter short 80 just before each jump. Other runs showed ±40k noise.
50. **Penny with an inventory cap, no detector.** **TESTED:** 54-90k, which looked like noise (it moved ±40k with the parameters).
51. **Spot burst detector, probe version** (`spot_burst.py`).
    - A 30-lot probe sell rests at ask+3, behind about 42 lots of market L1+L2 volume, so it only fills during a burst.
    - On a fill it buys at the ask up to +80, then sells the whole position at ask+3 into the continuing burst after the jump. The sell burst is handled as a mirror image.
    - **TESTED (spot only): 293,641 (146,437 / 146,409); 168,133 at limit 40 with CAP = 20.**
    - Per event: +36k, +74k, +73k, +65k, and +10k for the sell burst. No false entries on this CSV.
    - Probes of 5 lots failed (penny bid fills hide the signal); probes of 10 or more worked.
    - A false trigger costs about 1-2k. It doesn't depend on the bot price equalling L3, only on bots sweeping past L2.
52. **Spot burst detector, net-fill version** (inventory specialist).
    - It triggers when the net spot fill passes 25, takes to ±L, and uses a 1-lot probe at the L3 price to tell whether the burst is still going.
    - In normal mode spot is kept within ±(L−35), so a burst can still be detected.
    - **TESTED:** +246k at 80 and +92k at 40. A detector based on position change alone (no probe) made 128-155k and missed events when already short.
53. **Enter spot earlier off the option bot ramp** (about 30 ticks of warning). **UNTESTED**, estimated about +50k. The ramp also happens without spot bursts, so false positives are a risk.
54. **Buy the expiring option when a spot burst is detected** (it is still at 3/7 or 41/54 and settles at 100). Estimated about 7k per event, about 28k total.
    - Trap: option_004 reverted and settled at 0, which argues for selling at 93 or more right after the jump.
    - **TESTED** variant (lean the option with the burst): −13k to −30k.
55. **Sell the spot position into the continuing burst at a3−1 after the jump.** About 3k. **UNTESTED.**
56. **Pull spot quotes for one tick on a detected jump.** **UNTESTED.**
57. **Spot inventory penalty** (mean |pos| was about 40; overall inventory PnL about −66k in one build). **UNTESTED.**
58. **Spot market making at L3** (rest at a3−1 / b3+1), a reviewer's claim of +250-400k. **REJECTED:** spot bots trade about 9 lots against about 42 lots of market volume ahead of L3, so they never reach us outside bursts. A spot ladder was **TESTED** at 0.
59. **Spot level choice and clearing for spot.** **REJECTED:** bot about 9 is less than L1 about 16, so clearing fails the EV rule. Run 1 estimated clearing to L3 on spot at −0.95M.
60. **Spot predictability from book imbalance, depth or bot quantity outside bursts.** **TESTED:** |corr| < 0.02 with the next mid change. No signal.
61. **Options as a signal for spot or vice versa.** The option ramp is a weak lead (idea 53). The option mid lags spot, not the reverse.

### 4.6 Combinations (chat-tested)
62. **Executor options Trader + spot burst detector (`combo_trader.py`).** **CHAT-TESTED: 4,785,916 (2,275,300 / 2,432,995); 3,963,056 at limit 40.** Integer prices; buy sized up to 2L (mild rule risk, idea 16).
63. **Stress test of idea 62 vs penny on perturbed bot files (limit 80).** These are perturbed copies made by the contrarian agent, with the same books unless noted.

| Perturbed data | Penny | Combo |
|---|---|---|
| Base | 3.23M | 4.79M |
| Bot price random in L1..L3 | 3.23M | **3.04M** (only case below penny) |
| Bot quantity ×0.5 | 1.62M | 2.15M |
| Bot quantity ×2 | 3.95M | 10.14M |
| Bot price = opposite L1 | 3.23M | 3.34M |
| Weak bots (60% at L1, else near mid) | 1.94M | 2.03M |
| Market L1/L2 depth ×3 (book file changed) | 3.23M | 3.77M |

64. **Inventory specialist's `inv_best.py`** (full-room sizing + capacity-aware level choice + spot detector). **TESTED: 4,127,265 (1,973,156 / 2,154,109); 3,845,843 at limit 40.**
65. **Overlap notes from reviewers.**
    - V(pos) (idea 9) and capacity sizing (ideas 10 and 16) overlap with the Executor plan and are not additive.
    - The fair-value guard (28) partly overlaps the 0.3 tilt (29).
    - Spot and option components are additive, since they are separate products with separate limits.
66. **Run-1 "stretch total" of 4.5-5M** (per-tick price + limit recycling + spot). Superseded by the tested numbers.

### 4.7 Rule-risk ideas (engine loopholes)
67. **Non-integer prices** (e.g. a2 − 0.01 instead of a2 − 1). The engine accepts them because `validate_order` is a no-op. **TESTED: 5,116,732 (2.484M / 2.631M); 3.52M at limit 40 (+0.76M over the same Trader with integer prices).** All reviewers flagged a disqualification risk. Whether the scorer enforces integer prices is unknown.
68. **Zero or negative prices.** Accepted by the engine. No PnL use found; a risk on settled-0 books.
69. **Fractional quantities.** About 0.
70. **Oversized orders** (ideas 16 and 24). Mild rule risk.
71. **No self-trade check.** No gain.

### 4.8 Robustness and seed risk
72. Seed-specific facts:
    - bot price = opposite L3
    - bot quantity about 70 (options) and about 9 (spot)
    - spot bursts before jumps (4 events)
    - lag-1 option pricing, σ about 12.5
    - strike = spot at listing, 499-tick life
73. Structural facts (from the engine code):
    - priority inside L1
    - fill at our price
    - BUY-before-SELL processing
    - per-fill limit
    - book reloads each tick
    - mark from the CSV
74. The bot-price rule changed between rounds: about 0% at L3 in Round 3, 100% in Round 4. That raises the question of whether the scored Round 4 is this CSV replayed or a fresh draw.
75. Both held-out halves come from the same CSV, so a fresh draw is untested apart from the perturbations in idea 63. A synthetic fresh draw (resampled random walk, new strikes, no burst events) has not been tried.
76. Crash guards suggested:
    - try/except per product and globally
    - use only `state.products`
    - skip empty, zero or settled books
    - skip spreads ≤ 2
    - option prices clamped to [1, 99]
    - integer prices only
    - read the limit at runtime
    - handle the expiry-tick book collapse
    - avoid self-crossing at spread 2
77. Data-drift check on the first about 50 ticks (bot price vs L3, bot sizes, spread, L1 volume) with automatic downsizing. **UNTESTED.**

### 4.9 Competition-level points (Miles-side, not Trader code)
78. Open questions for the organisers:
    - Is the R4 position limit 40 or 80?
    - Is scoring on this CSV or a fresh draw, with the same bot behaviour?
    - Are non-integer prices allowed?
    - May an order exceed the remaining room?
    - Does the last or the best submission count?
    - Does each team have its own copy of the market, or a shared book?
    - Is the hosted engine the repo's `main.py` and `ordermatching.py`?
79. The repo is public, so other teams can find pennying (about 3.2M). The separating components are deeper quoting with gating, per-fill sizing, and spot bursts.
80. (Removed: leaderboard arithmetic.)
81. A shared book would change everything. If all teams penny the same L1 in one engine, queue order between teams decides fills, and quoting 2 ticks inside could matter.
82. Validate the engine against the scorer by comparing repo backtests of the R2/R3 submissions with their posted scores.
83. Submit a simple penny Trader early as insurance, then replace it.
84. Risk stance: maximum variance on allowed edge, zero rule risk (a disqualification or crash scores zero).
85. Ask other competitors or past winners whether bot behaviour has changed between rounds before.

### 4.10 Relevance to Round 3 (side note)
86. `POSITION_LIMIT = 80` in the repo. The Round 3 Trader assumed 40 from the launch deck. If the scorer used 80, Round 3 capacity was understated.
87. Round 3 had a different bot rule (bot at opposite L1 about 4%, L3 about 0%), so the Round 4 depth logic doesn't carry over.
88. The per-fill limit and BUY-before-SELL processing probably applied in Round 3 too, so sizing buys to the room after the bot BUY may have been an unused edge there. **UNTESTED.**

---

## 5. Files from the council runs

These were in chat's working folders, which may expire. The key Trader files are in `round4_council_traders.zip`:
- `penny_baseline.py`
- `executor_options_trader.py` (idea 8)
- `price_level_vpos_trader.py` (idea 9)
- `spot_burst.py` (idea 51)
- `combo_trader.py` (idea 62)
- `replica_sim.py`

Council reports: `council-r4-report.html`, `council-r4b-report.html` and the matching transcripts.
