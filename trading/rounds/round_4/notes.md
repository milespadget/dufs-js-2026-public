# Round 4 notes

## Summary (read first)

Hand-written from the ticket sections below and the generated block (`just analyse 4`). Numbers are Edge, in-sample / held-out, Options against Fair value at t, Spot against Mid, oversized orders allowed (mild rule risk) unless stated. The verdict on every council idea (1-88), the competition questions and the opportunity checklist are at the end of this file, after the generated block. The Trader's build and bench results are under Strategy, before the generated block.

**Headline Feasible Ceiling (FC), per Half:**

| | limit 80 | limit 40 |
|---|---|---|
| Options FC | **2,327,094 / 2,571,950** | **2,126,834 / 2,315,302** |
| Options FC without oversized orders | 2,134,359 / 2,315,979 | 1,525,138 / 1,649,619 |
| Options greedy causal floor | 2,068,239 / 2,300,798 (89% / 90%) | 1,863,133 / 2,039,532 (88% / 88%) |
| Options Penny | 1,568,942 / 1,690,838 (67% / 66%) | 1,519,618 / 1,640,015 (71% / 71%) |
| Spot FC (market making) | 43,485 / 45,155 | 42,637 / 43,950 |
| Spot Burst directional Ceiling (perfect-foresight PnL, not Edge) | 118,400 / 117,280 | 59,200 / 58,640 |

- The round is Option market making. Each tick and side the Trader picks a Level (Penny, Skip-k, Clear-k) against Bots that, on this seed, always trade at the opposite L3 for about 68 Lots. Clear-1 carries half the FC, Clear-2 a quarter and Penny a fifth.
- The limit barely matters with oversized orders (FC at 40 is 90-91% of 80) and a lot without them (71%). Whether the scorer accepts oversized orders matters more than whether the limit is 40 or 80.
- The seed risk is the Bot's reach. Penny earns the same at every Bot price; every Level past it bets on the reach, and Clear-1 loses 1.7-1.8M a Half against Penny if the Bot reaches only L1. Start at Penny and move to Level choice once Fills past L1 show the reach (idea 77).
- Spot is small: Penny's 40k / 40k Edge loses -44k / -90k of Inventory PnL in Burst windows, leaving PnL 24k / -21k. A probe at ask + 3 sees all 5 Bursts on their first tick with no false trigger; the Trader uses the net-Fill detector instead (idea 52, ticket 05), which needs room on the hit side and missed 2984 without Spot Shade.
- **Submitted Trader (ticket 09):** the Level-choice Trader with the Reach gate, Spot Burst and Spot Shade: 2,219,080 / 2,469,769 at 80, 1,993,709 / 2,154,784 at 40, breaches 0. Held-out PnL informed the keep calls of tickets 04-09, so the held-out figures are not out-of-sample (ticket 09).

**Top viable ideas** (verdict table at the end):

1. Per-tick Level choice (ideas 7-11): FC above, causal floor at 89-90% of it. Learning Bot quantity beyond a running mean adds nothing; knowing it exactly is worth 0.26M / 0.27M.
2. Fill-based reach gate with Penny as the default (77, 15, 11): the analysis estimated under 1k a Half; ticket 04 measured 65k / 29k at 80 and 33k / 42k at 40 (Probes, plus Misses at 40). Saves up to 1.7-1.8M a Half on a draw where the Bot reaches only L1.
3. Oversized sizing (16, 17, 24, 70), **mild rule risk**: +193k / +256k FC at 80, +0.60M / +0.67M at 40.
4. Spot Burst detection (51, 52) with Quotes pulled on detection (56): directional Ceiling 118k / 117k at 80. The Trader uses the net-Fill detector (52), not the ask + 3 probe (ticket 05).
5. Take the Live Option on Burst detection (54): +6.5k / +17.3k at 80 in the analysis. **Dropped in ticket 06**: it lost to market making in both Halves at 80 and 40.
6. Crash guards (76): skip non-Live books, one-price expiry book, Expiry from the book, Mid before σ, `state.pos_limit`, `state.products` only.

Not viable: start-of-tick Position games (18, 19), Takes against Fair value (30, 32, 41), holding into Expiry (31, 43), every risk control priced in the analysis (37, 39, 36; of ticket 08's controls only `SPOT_SHADE` is in the submitted file), Spot beyond Penny (58, 59, 60), the ramp signal (53, 61). Rule risk kept out of every Ceiling: non-integer prices (67), zero or negative prices (68), fractional quantities (69).

## Engine facts (ticket 02)

Every claim in council §2 (`Round4_council_ideas.md`) run on a hand-built book through the vendor engine via bench's `run_section`. Tests: `trading/tests/test_round_4_engine.py` (`--limit` 40 vs 80 on one clipped Fill is in `test_bench.py`, ticket 01; attribution Edge is ticket 07), one per claim, cash, Position and PnL worked by hand in comments. Simulator at `5edd7e8` (`r4`). This is the repo's engine; the real scorer is unseen.

| claim (council §2) | result | evidence |
|---|---|---|
| The book is reloaded from the CSV each tick; our Takes do not persist | Confirmed | buy 5 at L1 on two ticks fills 5 both times |
| Bot BUY is processed before Bot SELL | Confirmed | limit 10, rest sell 20 / buy 20, Bots 20 each side: ends +10 (SELL first would end -10) |
| At each price the book's volume fills before ours | Confirmed | Bot BUY 8 at our 52 with the book's 5 there: we fill 3 |
| A level we drained with a Take keeps its key at 0 and gives the book no priority | Confirmed | after taking 5 at 52, our resting sell at 52 gets the whole Bot BUY 3 |
| We are filled at our price, not the Bot's | Confirmed | rest sell at 51, Bot BUY at 54: filled at 51 |
| The limit is checked Fill by Fill; orders are clipped, never rejected for size | Confirmed | limit 7, buy 1,000,000: 5 at 52 then 2 at 53 |
| The mark is the CSV L1 Mid; our Takes cannot move it | Confirmed | draining the L1 ask leaves the mark at 50, not 50.5 |
| The expiry-tick book collapses to one level | Confirmed | three equal levels become one dict key a side; a held Position marks at the Settlement (100 here; 0 in the negative-price test). All ten real expiry rows have this shape: every level 100 or 0, volume 160 |
| An order for a product not in the book raises | Confirmed | `KeyError` |
| §2.1: limit 40 from flat, sell 40 then buy 70 (to +30); a buy sized L - q = 40 gets 40 | Confirmed | PnL 110 and 80 at Mid 50, quotes 51 / 49 |
| §2.1: at limit 80, a start-of-tick Position in [-10, +80] keeps full 70-Lot capture both sides | Confirmed, exactly | -11 sells only 69; -10, 0 and +80 sell and buy 70. The upper end is the limit itself |
| §2.1: starting long is cheaper than starting short | Confirmed, from the same arithmetic | the window is [-10, +80]: a short start has 10 of slack, a long one 80 |
| Self-cross at spread 2: our unfilled buy rests before our sell is matched, so a sell at a - 1 crosses a buy at b + 1 | **Contradicted** | our orders match the CSV book only, never our own resting orders: both rest. The real hazard is milder: Bots on both sides fill both, a round trip at zero Edge |
| At spread 1 a sell at a - 1 fills as a Take | Confirmed | sell at 49 on a 49 / 50 book Takes the bid |

Rule-risk inputs (`validate_order` is a no-op outside FX and `Order.is_valid` is never called):

| input | engine |
|---|---|
| Non-integer price | Accepted: a buy at 50.5 rests and fills at 50.5 |
| Zero price | Accepted: a buy at 0 on a settled-0 book fills against a Bot SELL at 0 |
| Negative price | Accepted, and costly: a naive `ask - 1` sell at -1 on a settled-0 book fills, paying 1 a Lot to sell |
| Fractional quantity | Accepted: a buy of 2.5 fills 2.5 (PnL -5, where 2 would give -4) |
| Oversized order | Accepted, clipped at the limit (not rejected) |
| Self-trade | No check, and none happens: our own buy and sell at one price both rest and never meet |

For the Trader: guard prices on Settled books (a naive `ask - 1` goes to -1 and fills), don't rely on a non-integer price or fractional size surviving a real scorer, and size Quotes to the room after the other side's Fill, not to L - q at submission.

## Option Fair value (ticket 04)

Fair value = 100·N((S - K) / (σ√τ)) on Spot's Mid, Strike and Expiry inferred from the book, σ the causal robust sd of Spot changes so far in the Half (`fair_value_frame`; tests in `trading/tests/test_round_4_analysis.py`). Numbers in the generated section below. Readings of the spec: the third candidate ("the Mid") is the previous Mid, the naive baseline; Fair value at t - 1 uses Spot, σ and τ as of t - 1 (τ + 1); σ needs 20 Spot changes first, so option_001 and option_006 lose their first ~20 ticks. option_010 keeps the inferred Expiry although the rule fails for it (spec: infer only once the rule holds on all ten); a Trader needs the round's tick count to fix it.

- The book prices off Spot at t - 1: pooled corr of Mid change with Fair value change is 0.962 / 0.945 at lag 1 and 0.001 / -0.004 at lag 0 (in-sample / held-out). RMSE 3.56 / 3.22 at t - 1 against 5.18 / 4.74 at t and 3.72 / 3.45 for the previous Mid. Fair value at t is still the one we use (spec decision): the gap from the book is the staleness to earn.
- σ: implied 12.5 / 12.6 at t - 1, robust Spot sd 12.60 / 11.86, raw 19.48 / 20.57. The book uses the robust σ.
- Council §1: lag 1, σ about 12.5 and RMSE about 3.4 all **Confirmed**.
- K + 0.5 makes no measurable difference (RMSE changes at most 0.05, only near Expiry); not worth a parameter.
- Slow offset (idea 33): residual lag-1 ACF 0.88-0.97, 50-tick rolling mean sd 1.1-3.5, ranges up to -8 / +9. The council's "about ±1.5" is **Partly**: typical size, but swings are larger.
- option_010 expires a tick early (tick 4999), so its inferred τ is one too high on every tick; its corr lag 1 (0.772) and option_005's (0.677) are the lowest, both last-in-Half Options.
- Delta per Lot stays under 0.75 above 20 ticks to Expiry; it exceeds 1 (a full-limit Option Position can't be hedged inside the Spot limit) only in the last ~20 ticks, on 1-25% of those ticks. Hedging from entry, re-hedging every tick and unwinding at Expiry costs 3-23 per Lot over a life at half-spread 2. Idea 36's rejection reason is **Partly** borne out: the limit bites only near Expiry.
- Calibration against Settlement is noise at 5 Options a Half (e.g. in-sample FV 40-60 settles 0.375, 60-80 settles 0.333); for scale only.

## Bots (ticket 05)

`bots_section` in `analysis.py`; helpers `level_shares` and `causal_estimates` tested in `trading/tests/test_round_4_analysis.py`. Bots trade only on Live ticks. Numbers are in-sample / held-out.

- Bot price = opposite L3 on every order, Spot and Options, both Halves: **Confirmed** (share 1.000 on every row). Round 3 beside it: L3 0.001-0.002, L1 0.040-0.043 pooled; both council claims **Confirmed**. One level per side per tick: Confirmed by the file's format. Bot quantity not visible to the Trader: Confirmed by the state's contents.
- Option quantity: pooled means 71.4 / 73.6 (buy), 69.0 / 67.8 (sell), but only 0.40-0.42 of orders fall in 68-78; outside ramps orders range 40-98, p5-p95 about 55-85. "68-78 on every Live tick" is **Partly**: right as a mean, not per order. Ramps (orders above 100 Lots) are 60 / 109 buy orders and 21 / 0 sell orders.
- Same at all moneyness: **Partly**. Without ramp orders the bucket means are 67.1-68.9; with them 67.1-93.8, because ramps land in whichever bucket the Option happens to be in.
- Spot quantity: means 8.8 / 8.8 (buy), 8.0 / 8.4 (sell), at least 0.994 of orders 22 or fewer, all 37 orders above 30 Lots are 105-202: all three claims **Confirmed**.
- Predictability: outside Bursts and ramps, Bot quantity is white noise. Calm lag-1 ACF is -0.03 to +0.01 on the Spot and pooled-Option rows (-0.06 to +0.05 per Option), and the running mean's RMSE equals the Half-mean floor (Options 8.5 / 8.4, Spot 2.8). With all orders, lag-1 ACF reaches 0.80 / 0.82 (Spot buy) and 0.34 / 0.70 (Option buy). That persistence is the Bursts and ramps, and the previous quantity then beats the running mean (RMSE 13.4 against 22.1 for Option buys in-sample). For ideas 8, 13 and 14, learning a level is worth nothing beyond the running mean. What remains is detecting ramps and Bursts early (tickets 08 and 09). Caveat: the calm rows drop orders by their own size, which a Trader can't do in advance.
- Edge against Fair value: Bots trade at Edge to us at every level. Pooled Option Edge at the opposite L1 / L2 / L3 averages +6.1 / +9.3 / +13.4 (buy) and +5.3 / +8.0 / +11.3 (sell) in-sample, with held-out the same within 1.5. Out-of-the-money Bot sells are the weak spot: L1 Edge +3.1 with only 0.53 / 0.59 of orders positive (Fair value near 0 and a floor at price 0). Penny Edge is the L1 Edge less 1. Spot's levels sit at Mid ± 2 / 4 / 6, so its Edge is fixed. Option L3 Edge holds as a finding in both Halves (its t overstates: ramp orders are autocorrelated).
- Pre-Expiry flow (the last 35 Live ticks by position, so option_010's one-tick-early Expiry doesn't shorten its window): ramps in 3 / 4 windows, with the flow calling Settlement right in 1 / 2 of them (3 of 7 overall). The council's "3 of 6" is **Partly**: the hit rate matches, the count differs by one. Every ramp but option_001's is a buy ramp. Fair value at the window's start is right in 4 / 2 of 5. Near Expiry the flow carries no information about Settlement, and 5 Options a Half is too few to test.

## Option Level-choice Ceilings (ticket 06)

`level_section` in `analysis.py`; the per-tick model (`_side`, `_step`, `_rewards`), `fixed_rule`, `feasible_ceiling` (backward induction over the Position, sizes free) and `greedy_floor` are tested in `trading/tests/test_round_4_analysis.py` on hand-worked books. Edge against Fair value at t unless stated, limit 80 headline, oversized orders counted (mild rule risk); in-sample / held-out, pooled over the Half's five Options, each from flat at listing. Ticks without a Fair value (each Half's first ~20) are left out. `just analyse 4` now takes about 4 minutes (the DP is 25 pairs x 161 x 161 per tick at limit 80).

- Ceiling (story 32: every Bot Lot at its own price, no limit or priority; book Takes are ticket 10) 4.35M / 4.71M. Feasible Ceiling 2.33M / 2.57M at 80 and 2.13M / 2.32M at 40: 53% / 55% of the Ceiling. The gap is book priority (a Quote fills only one tick inside a level the Bot sweeps past, not at the Bot's L3 price) and the limit. Per Option the FC is 0.40-0.57M at 80.
- Greedy causal floor (running-mean Bot quantity, myopic in the Position) 2.07M / 2.30M: 88.9% / 89.5% of the FC at 80, 87.6% / 88.1% at 40. Knowing Bot quantity is worth 0.26M / 0.27M a Half: the council's ~0.3M (idea 9 oracle) **Confirmed** in size, per Half.
- Fixed rules at 80 (share of FC): Clear-1 1.97M / 2.12M (84% / 82%), Skip-1 1.78M / 1.90M (76% / 74%), Penny 1.57M / 1.69M (67% / 66%), Clear-2 1.38M / 1.50M (59% / 58%). Penny over the round (3.26M) matches the council's Penny PnL (3.23M; 1.58M / 1.66M), and Clear-1 (4.08M) the contrarian's 4.03M. Skip-1 is 3.68M here against their 2.39M: our Edge is not their PnL, and their Skip-1 build is not ours. Rank by Edge: Clear-1 > Skip-1 > Penny > Clear-2 in both Halves and at both limits.
- Where the FC's Edge comes from (both sides): Clear-1 51% / 49%, Clear-2 26% / 28%, Penny 20% / 20%, Skip-1 3% / 2%, Skip-2 under 1%. At 40, Skip-1 rises to 13% and Clear-2 falls to 14-15%: with less room, the cheaper Skip often wins.
- Oversized orders (ideas 16, 17, 24): the FC without them is 2.13M / 2.32M at 80 (-8% / -10%) and 1.53M / 1.65M at 40 (-28%). Penny without them loses 29k / 28k at 80 but 0.59M / 0.64M at 40 (1.52M -> 0.93M). The council's "+47-50k at 80, 1.97M -> 3.21M at 40" is **Confirmed** in shape. Without oversized orders, Clear-2 goes negative at 80 (-0.66M / -0.46M) and Clear-1 collapses at 40 (0.14M / 0.15M): the Takes eat the room that the Quote then can't use.
- The limit (idea 25): the FC at 40 is 91% / 90% of the FC at 80 with oversized orders, 71% without. "With full-room sizing, capture at 40 is close to 80" **Confirmed**.
- Start-of-tick Position (ideas 18, 19): the FC path starts ticks long already (mean +28.6 / +28.1, median +30 / +28 at 80). The best constant start Position (with a free reset to it every tick, not the FC itself) is +25 / +26 at 80, +36 / +37 at 40. A free reset to the best Position every tick would add at most 0.23M / 0.23M at 80 (0.26M / 0.25M at 40), but paying for it with L1 Takes at the start of each tick adds at most 14k / 17k at 80 (12k / 16k at 40; an upper bound, as those Takes' L1 volume is not removed from the book). Idea 18's +1.0-1.4M is **Contradicted**; idea 19's "Takes cost more than the room they free" is **Partly**: they pay a little, within the FC's shortcut.
- Take order (idea 21): choosing per tick which side's Takes go first adds 31 / 0 over always selling first at 80 (160 / 423 at 40). Always buying first costs 8k / 14k at 80 and 29k / 38k at 40, because the path sits long. A fixed "sells first" order is enough.
- Fair value vs Mid (idea 27): Edge against Mid is lower, not higher. Ceiling 4.29M / 4.67M against Mid, FC 2.24M / 2.46M (86k / 108k below Fair value), Penny within 2k. The council's negative result was a Trader quoting around Fair value. Measuring Edge against Fair value is not negative, and it shifts the FC's choice from Penny (20% vs Fair value, 13% vs Mid) towards Clear.
- Shortcuts: Clear-k must take its levels whole (a Clear whose Takes don't fit the limit is not offered, so partially clipped Takes are missing from the FC). Reset Takes don't remove the L1 volume they take (an upper bound). Fixed rules fall back from Clear-k to Skip-k on both sides together. The oversized sell is clipped at L + the Position after Takes, as the engine does. Ceilings are Edge, not PnL: inventory is not marked (held Positions into Expiry are ticket 10's pin-risk question).

## Spot: Ceilings, Bursts and detection (ticket 08)

`spot_level_section` in `analysis.py` reuses the Option Level-choice model (`ceiling`, `feasible_ceiling`, `fixed_rule`) on Spot, with Edge against Mid. `find_bursts`, `probe_fills`, `detect` (Seam 4) and `burst_ceiling` are tested in `trading/tests/test_round_4_analysis.py`. Each Half is one life from flat. Numbers are in-sample / held-out at limit 80 unless stated. "calm" means the same ticks with the Burst orders removed.

- Market making (story 45): the Ceiling (every Bot Lot at its own L3 price, Edge 6) is 251k / 258k. The Feasible Ceiling is only 43k / 45k (calm 41k / 41k); at 40 it is 43k / 44k. Penny alone is 40k / 40k: 92% / 88% of the FC, 97-98% calm (97% at 40). Bot Lots (about 9) almost never get past L1 (about 16), so all the Edge is Penny's 1 a Lot. The FC's extra on calm ticks is Clear-1 on the few ticks where L1 is thinner than the Bot (8%, perfect knowledge only). Ideas 58 and 59 are **Confirmed rejected**: calm Skip-2 (L3 - 1) earns 0 / 0. Fixed Clear-1 and Clear-2 lose 41k and 0.47M.
- Penny's Inventory PnL (ideas 49, 50, 56): Penny Edge 40k / 40k, but Inventory PnL is -16k / -61k, so PnL is 24k / -21k. The council's 24.6k / -21k is **Confirmed**, almost exactly. Burst windows alone carry Inventory PnL of -44k / -90k: the Burst Bot BUY fills Penny's sell, so it sits at -67 to -74 just before each jump. Capping the Position (idea 50) at 40, 20 or 10 gives 11-27k / 11-37k, with no order across caps. It is noise around a ~40k Edge minus Burst losses, as the council said. Pulling the sell Quote during a detected Burst (idea 56) gives up only 338 / 585 of Edge, against Inventory PnL on jump ticks of -43k / -83k. How much of that it avoids depends on the Position before the Burst, which is not measured here. Pulling for one tick after the jump does nothing: the Position is already held.
- Bursts (story 46): 4 Bot BUY Bursts (994, 1989, 2984, 3990; 7-8 ticks, 105-175 Lots) and 1 Bot SELL Burst (3492, 7 ticks, 155-202): 2 in-sample, 3 held-out. "4 buy, 1 sell" and the start ticks are **Confirmed**. The largest Mid change follows 2 or 3 ticks after the start: +414, +508, +615, +527 (council +414, +526, +610, +543, so the sizes are **Partly**: 2 of 4 differ by 5-18). The sell Burst's largest change is -31; Mid falls 85 over its window. "Drift about -50, no jump" is **Confirmed** in kind. The in-sample 1989 Burst's +508 is undone by -365 six ticks later (Spot dynamics jumps 1992 and 1998; net Mid move +153).
- Detection (story 48, Seam 4): a Quote at ask + 3 / bid - 3 (behind L1 + L2: 21-66 Lots, median 42) fills on the first tick of all 5 Bursts and never outside them: 0 false triggers in both Halves. The Trader sees the fill on the next tick, 1-2 ticks before the jump. Ideas 51 and 52's "a Burst is visible" is **Confirmed** on this seed. Calm Bot orders reach 22 / 21 at most, against a minimum of 22 / 21 ahead, so a false trigger is possible but never happened.
- Directional Ceiling (story 47; perfect foresight within the limit at L1 prices, flat to flat, from the Burst start to 10 ticks after its end): 118k / 117k at 80, 59k / 59k at 40. Entering on the tick after detection loses under 1%. The bound depends on the window. At 30 ticks (column `Ceiling 80, window 30`) it is 49k, 93k, 73k, 20k, 64k per Burst, which matches the council's per-event +36k, +74k, +73k, +10k, +65k. Their detector holds about 20-30 ticks, and its 146k a Half is near this bound. Selling a long of the limit into the continuing Burst at a3 - 1 after the jump (idea 55) earns 5 a Lot against Mid, so 400 a Burst at 80: 800 / 1,200 at 80 and 400 / 600 at 40 (council ~3k: **Partly**, smaller still). The Burst leaves 312-629 Lots there after the jump, far more than the limit can use. a3 - 1 = ask + 3 holds because Spot's levels are 2 apart on every tick.
- Calm predictability (story 49, idea 60): outside Burst windows, L1 and 3-level imbalance, depth and Bot net quantity all have |corr| <= 0.026 with the next Mid change (|t| <= 1.3). None holds as a finding, so idea 60's "no signal" is **Confirmed**. The only |t| > 2 is depth against the size of the next change, held-out only (+0.055, t 2.7; in-sample -0.006).
- Shortcuts: the FC and fixed rules count Edge, not Inventory PnL. Idea 56's net effect (Penny with its sell pulled while a Burst is detected) is not simulated; that is for the strategy phase's bench. The directional Ceiling ignores depth (taking 80 at L1 needs L2-L3 too) and depends on the window. Burst-tick Penny Edge is computed from flat per Burst.

## Option ramps, Spot Bursts and the Live Option (ticket 09)

`ramp_section` in `analysis.py`; `find_ramps` (orders above 100 Lots joined across dips of up to 2 ticks) and `take` (walking the levels) are tested in `trading/tests/test_round_4_analysis.py`. Descriptive only: 7 ramps and 5 Bursts over the round. Numbers are in-sample / held-out at limit 80 unless stated.

- Ramps against Bursts (story 50): every Bot BUY Burst (4 of 4) follows an Option Bot buy ramp. The ramp lasts 27-35 ticks above 100 Lots (it starts climbing from ~70 about 5 ticks earlier), peaks at 246-323, and its last tick is always the tick before the Burst. The council's "about 30 ticks, 70 to 200-320, ends when the Burst starts" is **Confirmed**. The Bot SELL Burst (3492) has no ramp. Ramps with no Burst: option_001 sells 461-481, option_009 buys 4459-4488, option_010 buys 4966-4986 (council 462-481, 4466-4488, 4970-4986: **Confirmed**, with starts differing by the threshold). So 4 of 7 ramps lead to a Burst.
- Not in the council file: every ramp and every Burst falls near an Expiry. Ramps end 7-19 ticks before the Live Option's Expiry; Bursts start 6-16 ticks before it (994, 1989, 2984, 3492, 3990 against Expiries 1000, 2000, 3000, 3500, 4000). 7 of 10 Options have a ramp. A Trader knows the Expiry (ticket 04's rule), so the window where a Burst can come is known in advance. That is for ticket 12's opportunity checklist; with 5 Bursts on one seed it is not a rule.
- Visible to a Trader: only through its own Fills. The book is reloaded from the CSV each tick, and the ramp leaves no trace in it: Option Mid - Fair value is -1.6 to +5.0 during ramps, against -1.4 to +4.7 in the 30 ticks before. A Penny Quote fills min(Bot Lots, size, room). Ramp orders beat the largest calm order (100) from the ramp's first tick, but seeing one takes room above it. At limit 80, a sell Quote against a buy ramp needs a Position of +23 to +33 (a buy Quote against option_001's sell ramp, -22 or below). At limit 40, room is at most 80, so a ramp can't be told from calm flow by quantity.
- Idea 53 (enter Spot off the ramp, limit at L1 on the tick after the ramp is visible): -640 / +4,560 at 80. Against entering after the probe's detection (ticket 08), the ramps a Burst follows give +6.5k, -6.1k, +1.6k, +4.2k: Spot's drift over a ramp is -73 to +102, noise. The three ramps with no Burst cost -1.0k, -1.8k and +0.6k as round trips. The council's ~+50k is **Contradicted**. The probe already sees each Burst on its first tick, 2-3 ticks before the jump, so the ramp's 30-tick warning only buys drift. **Not viable.**
- Burst effect on the Live Option (story 51): on the tick after detection the Live Option is still 3 / 7 (option_002, _004, _006) or 40 / 53 (option_008), and it stays there on the jump tick itself, with Fair value already 100. The book reprices to 93 / 97 one tick after Spot's jump, every time. The council's "still at 3/7 or 41/54" is **Confirmed**. The Option lags Spot by one tick; it does not lead it.
- Idea 54 (take the Live Option on detection through its levels, held to Settlement): +6.5k / +17.3k at 80 (+3.4k / +9.0k at 40). Per Burst: +7.2k, -0.8k (option_004), +7.2k, +6.6k (the sell Burst: option_007 sold at 91, settled 0), +3.5k. The council's "~7k an event, ~28k total" is **Confirmed** in size (23.8k over 5 at 80). **Viable**, but there are only 2-3 events a Half.
- option_004's reversion: Spot +508 at 1992, then -365 at 1998. option_004 went to 93 / 97 after the jump, was back at 3 / 7 on its last Live tick, and settled 0. **Confirmed.** Option_007 at 81 / 94 on its last Live tick (Fair value 38), settling 0: **Confirmed**. The council's "sell at 93 or more after the jump" earns +1.8k on option_004 against -0.8k for holding. But only about 20 Lots sit at 93: on the tick after the jump, the levels behind L1 have not repriced (option_002's bid L2 is still 2). Exiting 80 Lots there gives +11 to +1.9k on the buy Bursts, against +3.5k to +7.2k for holding where Spot doesn't revert. On this seed, holding wins 3 of 4.
- Idea 61 (Options as a signal for Spot, or the reverse): the ramp leads 4 of 4 buy Bursts but also comes 3 times with no Burst, and the probe makes its warning worthless (idea 53). The Option book carries no ramp trace, and the Option reprices one tick after Spot. The council's "weak lead; Option Mid lags Spot" is **Confirmed**; as a Spot signal it is **Not viable**.
- Shortcuts: idea 53 uses L1 prices with no depth (as the directional Ceiling) and assumes the ramp is visible from its first tick, whatever room the Trader has. Idea 54 is from flat, ignoring the Position a market maker already holds. Its exit leaves Lots the levels can't close to settle (none needed here: L3 holds ~350).

## Fair value and expiry ideas (ticket 10)

`expiry_section` in `analysis.py`. These are tested in `trading/tests/test_round_4_analysis.py` on hand-worked books: `take_ceiling` (with a limit, backward induction over the Position), the guard (a `guard` column read by `_side`), the risk controls (`cap` / `flat` columns read by `feasible_ceiling`, which now also returns `end` Positions), `inventory_pnl` and `greedy_floor(decide=...)`. Edge is against Fair value at t. Numbers are in-sample / held-out at limit 80 unless stated. `just analyse 4` now takes about 11 minutes.

- Take Ceiling (story 41, idea 30): every Lot priced through Fair value is worth 252k / 178k with no limit, but 240k / 134k of that is in the tails (Fair value below 5 or above 95). There the book floors at 3 / 7 or 93 / 97 while the model says 0 or 100. Valued at Settlement, those tail Lots *lose* 326k / 756k. Bursts sit 6-16 ticks before Expiries (ticket 09) and flip Options the model had at ~0 (option_006 at 0.4 twenty ticks out settled 100; option_007 at 98.6 settled 0). The robust σ leaves jumps out, so Fair value's tails are too thin. The book's 3 / 7 floor is pricing Burst risk, not offering Edge. In the body (5-95) the Take Ceiling is 12k / 43k with no limit and 3k / 15k at 80: 0.1% / 0.6% of the FC. The council's "0 or negative at all thresholds, |F - Mid| rarely beats the half-spread" is **Confirmed**. **Not viable.**
- Idea 32 (stale book): body ticks where Spot moved more than 2 sds carry 1.0k / 28.7k with no limit, 1.0k / 8.7k at 80. The lag is real (ticket 04), but taking against it is worth under 0.4% of the FC: **Confirmed** as the council said. Using the lag to choose the Quote level is what the FC against Fair value already does (ticket 06's 86k / 108k over Mid). It is idea 34 below.
- Last Live tick (story 42, ideas 40, 42): Fair value with τ = 1 is 0.0 or 100.0 on 9 of 10 Options, against books at 3 / 7 or 93 / 97, so a Take earns 3 a Lot on about 20 Lots: 142-186 per Option. Option_007 is the exception: S - K = -4, Fair value 37.5 against a bid of 81 (17 Lots). Selling 80 through the levels earns 1,815 against Fair value and 4,819 at Settlement 0. In total that is 804 / 2,480 at 80, realised the same apart from option_007. Idea 40's +0.1k / -0.0k is **Partly**: small, but a Ceiling of 0.8k / 2.5k rather than 0, with option_007 the one real case (**Confirmed**). Idea 42's lean (80 Lots on Fair value's side through the levels) earns exactly the Take here, because levels beyond L1 sit at Fair value or worse. The council's ~4k total is **Partly** (3.3k over the round). Both are **Viable but tiny**. They share the last-tick guard a Trader needs anyway.
- Idea 41 (near-expiry sniping): the Take Ceiling over the last 20 Live ticks is 43k / 28k at 80 (22k / 16k at 40), and the Lots that plan picks (chosen against Fair value) realised 19k / 13k at Settlement. With no limit, the same window realised -274k / -249k. Nearly all of it is the tail Lots above, so it bets that no Burst comes in the window where every Burst came; which 80 Lots a Burst hits decides the sign. The council's "under 20k" is **Partly** (13-19k realised a Half at 80, on 5 Options). **Not viable** without a Burst-aware Fair value near Expiry: the realised figure is one seed's luck on which Options a Burst flipped.
- Ideas 31, 43 (hold the limit on Fair value's side from 20 ticks out to Settlement): -290 / -725 against Fair value (the cost of crossing), realised -7.2k / -17.4k, sd 2.8k / 5.7k. Bursts flipped option_002, _006 and _007. Idea 31's "negative at every setting" and idea 43's "EV about 0, gambling" are both **Confirmed**. **Not viable.**
- Fair value guard (story 43, idea 28): on Penny, margin 6 adds 11.3k / 12.9k at 80 (+86 / -3.3k at 40), and margin 0 loses 247k / 213k. The council's +14-18k a Half and "margin 0 loses" (-143k / -76k) are **Confirmed** in sign and size. Within the FC, margin 6 costs 275 / 275 and margin 0 costs 117k / 73k. The FC rarely Quotes more than 6 through Fair value, but it does use slightly negative Quotes to move its Position. So the guard repairs Penny. A Level-choice Trader that measures Edge against Fair value doesn't need it. **Viable** as a Penny patch (+12k a Half), **redundant** with Level choice.
- Idea 34 (choose the Level by Fair value): the myopic greedy floor choosing by Mid, scored against Fair value, earns *more* than choosing by Fair value: 2.16M / 2.35M against 2.07M / 2.30M (+94k / +52k; +82k / +52k at 40). Choosing by Fair value makes the greedy rule skip the side with negative Edge, so it fills one-sided and uses up room (the council's "one-sided fills waste capacity", idea 28). The FC, which plans the Position, gains from Fair value. A myopic rule loses. **Strategy-phase**: Fair value helps only inside a Position-aware Level choice. Not as a side filter.
- Risk controls (story 44, ideas 37, 39), priced on the FC path, which ends every Option at the limit (|end| 80.0): an Edge-only plan fills the last tick regardless of Settlement risk. Its Inventory PnL is -38k / -42k. Position-value sd is 14.3k / 10.7k, almost all of it from the last 20 ticks (13.9k / 9.6k).
  - Pin-risk cap (±20 while Fair value is 20-80 in the last 20 ticks): no in-sample Option was in that band then, so it never binds in-sample. Held-out it gives up 2.7k of Edge, removes 0.2k of sd, and leaves the worst Option unchanged. Cost exceeds the risk removed. The council's reviewers' rejection is **Confirmed**: **Not viable**.
  - Flatten (last 20 ticks, end Position only toward 0): gives up 31k / 24k of Edge. It removes 2.4k / 1.1k of Position-value sd and raises Inventory PnL by 24k / 5.5k. Per-Option Inventory PnL sd goes 7.8k -> 1.3k in-sample, but 4.66k -> 4.78k held-out (worse), and the worst Option -14.3k -> -14.2k. On the keep rule it fails held-out at 80 (the sd rises). At 40 it passes (2.6k -> 2.3k, worst -10.1k -> -7.2k), but the Edge given up (18k) still exceeds the sd removed (0.5k). The council's "about ±10k of variance" is **Confirmed** in kind. **Not viable as a risk control.** Its Inventory PnL gain matters more than its variance cut: the FC's held inventory loses about 1.6% of the FC Edge, which is ticket 12's question.
- Idea 36 (delta hedge with Spot): ticket 04 gives delta above 1 only in the last ~20 ticks, at 3-23 a Lot over a life. Here the risk sits at the Settlement step and in Bursts, which a per-tick Spot hedge at the Bachelier delta can't follow. **Partly** (ticket 04), **Not viable**.
- Ideas 29, 33: **Strategy-phase** (a tilt or an offset correction of the reference used to choose the Level). Measured inputs: ticket 04's slow offset (50-tick rolling sd 1.1-3.5), and idea 34 above. Tilting away from Mid helps only with a Position-aware choice.
- Ideas 44, 45: no Bot order on any Option tick that is not Live (0 / 0), and the post-Expiry book is 100 / 100 or 0 / 0 with no volume (book-shapes table below). There is nothing to earn there: **Confirmed**. A Trader needs the price guard (ticket 02: `ask - 1` = -1 fills).
- Idea 46: the first Live tick's spread is 13, every Option's median, and its Bot orders total 714 / 693 Lots across 10 orders (about 70 each, like any tick). Nothing special to earn there; any quoting Trader already quotes it (**Confirmed**). One gap: option_001 and option_006 have no Fair value for their first ~20 ticks (σ needs 20 Spot changes), so those ticks are outside every FC here. A Trader should quote them against Mid.
- Shortcuts: the Take Ceiling at a limit holds Positions free (Edge against Fair value) and ignores the room it takes from market making. The guard blocks a Quote rather than moving it to ceil(F - 6). `flat` lets both sides Quote while the net Position moves toward 0. Risk controls are priced on the FC path only (a Penny path's Position is not tracked under them). Settlement realised values rest on 5 Options a Half.

## Robustness (ticket 11)

`robustness_section` in `analysis.py`. `perturb` changes only the Bot file, never the book (spec): `reach_buy` / `reach_sell` (the opposite level the Bot's price sits at) and the quantity factor, rounded to whole Lots. `_side` gives no Fill to a Quote priced beyond the Bot, and `ceiling` uses the Bot's own price. Tested on a hand-worked book in `trading/tests/test_round_4_analysis.py` (Bot at L1 and at L2). The Base rows reproduce ticket 06 to the unit (FC 2,327,094 / 2,571,950, Penny 1,568,942 / 1,690,838). Edge is against Fair value, from flat at each listing. Numbers are in-sample / held-out at limit 80 unless stated. `just analyse 4` now takes about 17 minutes.

- Perturbations (story 53, idea 63): the FC keeps 68-70% of Base with the Bot at the opposite L1, 90-92% at L2 and 87% at random L1-L3; at 40 it keeps 73-74% at L1, 95-96% at L2 and 89% at random L1-L3. Quantity x0.5 gives 43% (46% at 40). Quantity x2 gives 231-233% at 80, but only 186% at 40, where the limit binds.
  - Penny's Edge does not depend on the Bot's price (1.57M / 1.69M in every price row): its Quote one tick inside L1 fills whatever level the Bot reaches. With the Bot at L1, Penny is 96% of the FC. Penny is the robust floor.
  - Every Level choice past Penny bets on the Bot's reach. Clear-1, the best fixed rule on Base (1.97M / 2.12M), earns -145k / -146k with the Bot at L1 and 1.14M / 1.23M at random. With the Bot at L1, picking Clear-1 over Penny costs 1.71M / 1.84M. Clear-2 needs the Bot at L3: -1.4M at L2, -2.2M / -2.4M at L1. It wins only at quantity x2 (4.72M / 5.15M at 80).
  - Against the council's idea 63 (realised PnL, both Halves): their Penny is flat across the price rows, which we **Confirm** (exactly in Edge). Their combo below Penny only at random L1-L3 is **Confirmed** for fixed Clear-1 (1.14M vs 1.57M). Their combo above Penny at L1 (3.34M vs 3.23M) is **Partly**: the FC, an upper bound, is only 4% / 4% over Penny there, and every fixed rule past Penny loses, so a real Trader beating Penny at L1 is not shown. The council's x2 (10.14M, realised PnL of their combo) is 3.1x their Base; our FC is 2.3x at 80. Their figure is realised PnL, not Edge, so the two don't compare directly. Their "weak bots" row (60% at L1, else near Mid) was not run: "near Mid" is no book level, and the L1 row brackets it from below. Their depth x3 row changes the book, which the spec rules out. Idea 63 overall: **Partly**.
- Seed facts per Half (story 52, idea 72): Bot price = opposite L3 on 1.000 of orders (Options and Spot); median Bot quantity 68 (Options) and 8 (Spot); book priced off Spot at t - 1 (RMSE 3.56 / 3.22 against 5.18 / 4.74 at t); robust Spot σ 12.60 / 11.86; Strike rule 5 / 5 both Halves. These hold in both Halves. Two facts hold only in part: the Bursts are 2 buy + 0 sell in-sample but 2 buy + 1 sell held-out (the council's "4 events" are the 4 buy Bursts, each 2-3 ticks before a jump, ticket 08; the sell Burst has no jump), and the Expiry rule holds 5 / 5 against 4 / 5 (option_010). Each fact holds on both Halves of **one seed**. Neither Half is a fresh draw, since both come from the same generator run. Idea 72 is **Confirmed** per Half; whether it carries to the scored file is **Needs organiser answer** (idea 74).
- Idea 73 (structural facts): ticket 02 ran each on the engine and **Confirmed** all six. These come from the engine code, not the seed, so they hold on any draw the same simulator scores.
- Idea 74 (Bot-price rule changed between rounds, L3 share about 0 in Round 3 and 1.000 here): **Confirmed** (ticket 05). The table above is what is at stake: Penny is unchanged, while a Level choice tuned to L3 can lose 1.7-1.8M a Half. **Needs organiser answer**: is the score on this CSV or a fresh draw?
- Idea 75 (no fresh-draw test): **Confirmed**. The spec rules out a synthesised book, so this ticket varies the Bot file only. A new Spot path, new Strikes or no Bursts are untested.
- Idea 77 (data-drift check with downsizing): the Trader can't see the Bot's price, but its own Fills show the reach. A Skip-1 Quote sits behind L1 (about 21 Lots; book-levels table, ticket 03), so a Fill means the Bot got past L1. On this seed that happens on nearly every tick (median Bot quantity 68). **Strategy-phase**, and the table prices it: start at Penny, which is invariant, and move to Level choice once Fills past L1 show the reach. On a Base draw that costs a few ticks of Clear-1's extra Edge over Penny (about 160 / 170 a tick, under 1k a Half over five ticks). On an L1 draw it saves up to 1.7-1.8M a Half. **Viable**, and cheap insurance.
- Crash guards (story 54, idea 76), each tied to the book-shapes table in the generated section, the "Option books outside the Live window" table (pre rows all 0, settled rows all 0 or 100) and ticket 02. Idea 76 overall: **Confirmed**, with three guards added (Expiry from the book, Mid before σ exists, `state.pos_limit`). Two of the council's are never triggered here (spread <= 2, self-cross).

| guard | book shape behind it | status |
|---|---|---|
| Skip a pre-listing or settled book (no volume) | 5,000 / 5,000 pre and 5,000 / 4,996 post Option rows a Half; prices 0 (pre and settled 0) or 100 | **Needed**. Ticket 02: a naive `ask - 1` there is -1 and fills |
| Treat a one-price book with volume as the expiry tick: no Quotes | 5 a Half, every price 100 or 0, volume 160 | **Needed**: every price is the Settlement, so no Quote has Edge, and a held Position marks there anyway |
| Detect Expiry from the book, not from listing + 499 | option_010 expires at tick 4999, a tick before its inferred Expiry | **Needed**: the inferred rule still has τ = 1 on that tick; the one-price guard above catches it |
| Quote against Mid until σ has 20 Spot changes | each Half's first Option has no Fair value for its first ~20 ticks | **Needed** for a Fair-value Trader (σ undefined) |
| Use only `state.products` | 11 products on every tick in both Halves | **Needed** anyway: an order for a product not in the book raises `KeyError` (ticket 02) |
| Read the limit from `state.pos_limit` | the vendor engine passes it to `run()` | **Needed**: settles 40 against 80 at runtime (idea 78) |
| Skip spreads <= 2; avoid self-crossing at spread 2 | Live Option spread 4-13, Spot always 4: never seen | Cheap, never triggers here. The self-cross is **Contradicted** (ticket 02: our orders never meet) |
| Clamp Option prices to [1, 99] | Live L1 3-93 / 7-97, L3 1-86 / 14-99; Penny stays within 4-96 | Redundant once non-Live books are skipped; cheap |
| Integer prices only | engine accepts 50.5 (ticket 02) | Rule risk (idea 67), not a crash |
| try/except per product and around `run()` | none seen | Cheap; a crash would lose the tick's orders |

- Shortcuts: one random seed (0) for random L1-L3, drawn per tick and side. x0.5 rounds halves to even. Quantity is scaled uniformly, ramps and Bursts with it. The FC and rules count Edge, not Inventory PnL. Spot is not perturbed: its Edge is Penny's 1 a Lot already (ticket 08).

## Strategy: Penny baseline (strategy ticket 01)

`trading/rounds/round_4/trader.py`, tests `trading/tests/test_round_4_trader.py` (hand-built books through `run_section`, plus static checks). Switches `PENNY` and `KILL_SWITCH` are on.

- Penny both sides of every Live product (the Live Option and Spot): bid L1 + 1, ask L1 - 1, no Quote on a spread of 2 or less. Buy 2L, sell L + q (oversized, clipped by the engine), L from `state.pos_limit`.
- Crash guards: only `state.products`; each product inside its own try/except; Live = volume on the book and more than one price, so pre-listing, expiry-tick and settled books get no orders; Option prices clamped to whole numbers in [1, 99]; integer quantities. The Trader counts its own ticks and each product's Live ticks (no timestamp in the state).
- Kill switch: per product, a Live tick that sent an oversized buy from inside the limit (|q| < L) and saw no Position change counts; 5 in a row trip that product, which falls back to sizes within the room (buy L - q) for the rest of the run. Once two different products have tripped (in practice Spot and the Live Option, which both fill almost every tick), every product falls back, including Options listed later. Miles's call: a rejecting scorer rejects on every product at once, so one product alone is more likely a false fire. Ticks at the limit don't count, since a Fill on both sides can leave q unchanged there. The repo engine clips oversized orders rather than rejecting them, so on the real files it never fires; the tests show it stays off while oversized Quotes fill and that its fallback sizes are within the room (no Bots for 5 Live ticks). Priced: it costs 0 here (Option Edge equals the analysis's oversized Penny), against 29k / 28k at 80 and 0.59M / 0.64M at 40 that a false fire would give up. It guards only against a scorer that rejects a whole tick's or product's orders: one that rejects only the oversized buy still fills the sells and, at -L, the buy (2L is the room there), so the Trader keeps trading at a lower fill rate and the switch does not fire.

Bench (`just bench --round 4 --limit L --attribution`), in-sample / held-out, breaches 0 / 0 at both limits:

| limit | total PnL | Option Edge | Penny Edge (analysis) | Option capture of FC (pooled; ask; bid) | Spot Edge | Spot inventory | Spot PnL | Spot inventory in Burst windows |
|---|---|---|---|---|---|---|---|---|
| 80 | 1,599,637 / 1,679,169 | 1,569,134 / 1,690,877 | 1,568,942 / 1,690,838 | 67.4% / 65.7%; 68.0% / 64.6%; 66.8% / 67.1% | 39,878 / 39,824 | -16,090 / -61,169 | 23,788 / -21,345 | -44,292 / -89,972 |
| 40 | 1,541,629 / 1,663,935 | 1,519,784 / 1,640,133 | 1,519,618 / 1,640,015 | 71.5% / 70.8%; 70.8% / 69.2%; 72.2% / 72.8% | 39,582 / 39,610 | -28,327 / -28,347 | 11,255 / 11,263 | -21,172 / -38,572 |

- Per Option capture at 80: option_001-005 68.1 / 66.1 / 71.2 / 60.2 / 73.0%; option_006-010 63.8 / 67.7 / 64.8 / 65.1 / 67.9%. At 40: 73.1 / 70.7 / 73.9 / 65.2 / 75.2%; 68.7 / 72.4 / 70.4 / 71.3 / 71.5%.
- Option Edge matches the analysis's Penny within 0.02% (+192 / +39 at 80, +166 / +118 at 40). Fills before a Fair value exists (each Half's first ~20 ticks) earn a further 14.9k / 15.1k at 80, outside capture. Option Inventory PnL is small: -7.3k / -3.4k at 80.
- Spot matches the analysis's Penny (24k / -21k at 80, ticket 08). Burst windows (Burst + 10 ticks) carry -44k / -90k of Inventory PnL at 80, more than all of Spot's Edge: the gap to the Spot directional Ceiling (118k / 117k) is ticket 05's.
- The gap to the FC (33% / 34% at 80) is Level choice past Penny (tickets 03-04), as the analysis attributes it.
- Spot inventory in the windows comes from the run's trace (Position x next Mid change) over `find_bursts` windows (Burst + `POST`): a one-off script, not kept. At 80 it equals the analysis's Penny figure (ticket 08, `penny[80]['win']`), which `just analyse 4` reproduces.

## Strategy: Level choice (strategy ticket 03)

Switch `LEVEL_CHOICE` (on), `BOT_Q = 68`. Each tick, on the Live Option only, the Trader scores all 25 pairs (sell side, buy side) of Penny, Skip-1, Skip-2, Clear-1, Clear-2 against Mid, in the engine's order: our Takes (the side that reduces the Position first; at 0, buys first), then a Bot BUY of 68 at the ask L3 on our sell Quote, then a Bot SELL of 68 at the bid L3 on our buy Quote. Each Quote gets the Bot Lots left after the book's untaken volume at its price or better, capped by the room left after the steps before it. A Clear-k is a candidate only if its Takes fit the limit whole in that order. Ties go to the earlier pair (Penny first). Takes are listed before the Quotes; Quotes stay oversized (buy 2L, sell L + Position after the Takes). Spot stays Penny. Reach gate fully open (ticket 04). The kill switch now compares the Position with the one expected after our Takes; a capped Option gets no Clear (capped sizes leave no room for Takes).

Tests (`test_round_4_trader.py`, hand-worked books through `run_section`): Clear-1 wins (283 against Skip-1 268), Penny wins (108 against Skip-1 72), engine order changes the answer (each side alone picks Skip-1 on the sell side; in order Penny/Penny 216 beats 206), the reducing-side Take first (at +40, Clear-1 both sides fits only with the sells first), Takes listed before Quotes, no Clear whose Takes would be clipped, 0 breaches at 40 and 80.

Bench (`just bench --round 4 --limit L --attribution`), in-sample / held-out, breaches 0 / 0 at both limits:

| limit | total PnL | change vs Penny (ticket 01) | Option Edge | greedy floor (analysis) | Option capture of FC (pooled; ask; bid) | Option Inventory PnL |
|---|---|---|---|---|---|---|
| 80 | 2,207,054 / 2,348,962 | +607,417 / +669,793 | 2,164,835 / 2,349,924 | 2,068,239 / 2,300,798 | 93.0% / 91.4%; 92.3% / 89.2%; 93.9% / 93.8% | 7,650 / 6,098 |
| 40 | 1,972,702 / 2,126,447 | +431,073 / +462,512 | 1,945,819 / 2,098,648 | 1,863,133 / 2,039,532 | 91.5% / 90.6%; 87.9% / 84.9%; 95.8% / 97.3% | -3,041 / -3,383 |

- Per Option capture at 80: option_001-005 93.5 / 91.9 / 94.8 / 90.5 / 95.1%; option_006-010 90.0 / 91.8 / 90.7 / 91.0 / 94.0%. At 40: 92.8 / 90.3 / 93.6 / 87.8 / 93.5%; 88.9 / 91.6 / 91.5 / 89.4 / 92.1%.
- Above the greedy floor at both limits (+97k / +49k at 80, +83k / +59k at 40). Option Edge matches the analysis's greedy choosing on Mid (2.16M / 2.35M at 80, about 1.945M / 2.092M at 40; ticket 10, idea 34) within 0.3%. The Trader is that rule with a constant 68 in place of the running mean.
- Clear's Takes cost -1.28M / -1.40M of Edge at 80; the Quotes they open earn it back and more. Fills before a Fair value exists earn 38.4k / 37.3k at 80 (Penny 14.9k / 15.1k), outside capture.
- The gap to the FC (162k / 222k at 80, 181k / 217k at 40) has two named causes: the FC knows each tick's Bot quantity and plans the Position over the Option's life, while the Trader assumes 68 and chooses myopically. The analysis puts the first at up to 0.26M / 0.27M (FC minus greedy). The bench shows the second as limit-blocked Lots (34k / 12k of Edge at 80, 60k / 56k at 40) and Lots lost to book priority (30k / 27k at 80, 178k / 196k at 40). The priority Lots are not all a loss against the FC, which also sits behind book volume on Skip-k. They are not additive with the limit-blocked Lots. The ask side's lower capture at 40 (85-88%) points at the Position: the Trader ends ticks long and its sells run into the limit. Ticket 08's Level-choice inventory penalty is the measured test of the planning part; any planner past that waits on it (spec, out of scope).
- Keep: an Edge change, so the existing rule applies. Held-out PnL rises at both limits, with 0 breaches. Kept. Seed risk unchanged: with the gate fully open, a Bot that reaches only L1 costs 1.7-1.8M a Half against Penny until ticket 04 lands.

## Strategy: Reach gate (strategy ticket 04)

Switch `REACH_GATE` (on); `PROBES`, `REPROBE = 100`, `MISS_WINDOW = 10`, `MISS_COUNT = 2`. Per Option and side (ask: against Bot BUYs, bid: against Bot SELLs), a gate level 0-2 caps the Level choices on that side (Skip-k and Clear-k with k up to the gate; Penny always). Probes: ask Skip-1, bid Skip-1, ask Skip-2, bid Skip-2 at listing, then one every 100 Live ticks, alternating ask / bid, at the open level + 1 (2 at most). A Probe is the only order on its Option that tick, sized to the room. A hit (the Position moves its way next tick) opens its level; level 2 only above an open level 1. On normal ticks, a zero Position change net of our Takes is a Miss for each side that rested Skip/Clear; 2 Misses in a side's last 10 Skip/Clear ticks step it down one level.

Three refinements to the spec, each fixing a cause the benches measured:
- **Probe price past the level below.** A Skip-k Probe goes out only if its price is strictly past level k - 1 (a2 - 1 > a1 on the ask). When a2 = a1 + 1, Skip-1 sits at a1 and a Bot that reaches only L1 fills it: with the spec's rule the gate opened at L1 and the Trader made 1.145M against Penny's 1.600M (in-sample, 80, perturbed below).
- **Probes wait instead of being dropped.** A Probe with no room, or with no price past the level below, waits for a later Live tick (the first in line that can go out goes), so it is never counted without room and never lost. A level-2 Probe also waits for its side's level 1, since its hit can't open anything before then: on a Bot that reaches only L1 the Skip-2 Probes never go out.
- **A Miss only where the Position could show one.** No net Position change counts as a Miss only if the score expected different sell and buy Lots. At +L the buy refills what the sell gave up, so both sides filling also leaves the Position unchanged: with the spec's rule, 84 Misses in-sample at 80, mostly at +80, stepped gates down and cost 255k against the open gate. With the refinement: 3.

Tests (`test_round_4_trader.py`; earlier tests now run a copy with `REACH_GATE = False`): Bot at the opposite L3 through `run_section`, worked fill by fill (both levels open after the 4 Probes; tick 5 Clear-2 ask / Skip-2 bid, Edge 726); Bot at L2 (level 1 only: Clear-1 ask / Skip-1 bid, 383 a tick); Bot at L1 (Skip-2 Probes wait; Penny from tick 3); ask reaching L3 while bid reaches L1 (the gates differ); a run of Misses steps both sides down one level and a later re-probe hit reopens the ask; no Miss when the expected Fills cancel; a Probe with no room waits; no Probe one tick past the level below.

Bench (`just bench --round 4 --limit L --attribution`), in-sample / held-out, breaches 0 / 0 at both limits:

| limit | total PnL | change vs ticket 03 (gate open) | Option Edge | Option capture of FC (pooled; ask; bid) |
|---|---|---|---|---|
| 80 | 2,141,941 / 2,320,144 | -65,113 / -28,818 | 2,107,830 / 2,321,303 | 90.6% / 90.2%; 90.3% / 88.0%; 90.9% / 92.8% |
| 40 | 1,939,262 / 2,084,049 | -33,440 / -42,398 | 1,914,875 / 2,058,929 | 90.0% / 88.9%; 87.0% / 84.3%; 93.8% / 94.3% |

- Probe cost (the gate with Misses switched off, `MISS_COUNT = 99`, against the open gate): 65k / 29k at 80, 33k / 26k at 40, against the ~60-70k estimate. Misses add nothing at 80 (no step-down fires) and 0 / 16k at 40.
- Held-out PnL falls (by 1.2% at 80 / 2.0% at 40), so as an Edge change it fails the keep rule; it is the seed-risk control the spec asks for, kept on for Miles to decide with ticket 07's perturbed bench.
- Risk-control verdicts (`variant_report --set REACH_GATE=False`, the open gate as the variant): Miles's rule picks the open gate at 80 and 40 (held-out PnL rises without it); the CLAUDE.md rule picks the open gate at 40 and keeps the gate at 80. Both judge this seed only, where the Bot always reaches L3 and the gate can only cost; its value is on the draws in the table below.

Perturbed Reach, in-sample only, limit 80 (a scratch Bot file: every Option Bot price moved to the opposite L1, L2, or L1-L3 drawn per tick and side; ticket 07 builds the proper bench and adds held-out and 40). Penny 1,599,637 on each:

| Bot Reach | gate open (ticket 03) | this ticket | `MISS_COUNT = 1` | `REPROBE = 300` | both |
|---|---|---|---|---|---|
| base file | 2,207,054 | 2,141,941 | 2,137,514 | 2,131,507 | 2,115,633 |
| L1 | 464,376 | 1,580,139 | 1,580,139 | 1,588,586 | 1,588,586 |
| L2 | 1,409,583 | 2,058,935 | 2,031,911 | 2,072,057 | 1,987,557 |
| random L1-L3 | 1,059,556 | 1,414,055 | 1,498,973 | 1,504,245 | 1,580,312 |

- At L1 the gate never opens; the 20k below Penny is the Probe ticks. At L2 it opens level 1 only and beats Penny by 459k.
- Random L1-L3 stays 186k below Penny at the spec's thresholds, and 19k below at the best tried. The cause is the score, not the thresholds: it assumes the full 68 reaches the opposite L3 every tick, so on a side whose Reach changes tick to tick, Skip-2 and Clear-k fill a third to two thirds as often as scored, and Clear's Takes are paid regardless. Thresholds kept at the spec's 2 of 10 and 100, which do best on the base file; trading base PnL for random-Reach protection is Miles's call (ticket 07). Scaling each side's expected Lots by its measured fill rate would be the structural fix, if wanted.

## Strategy: Spot Burst (strategy ticket 05)

Switch `SPOT_BURST` (on), `BURST_LOTS = 22` (calm maximum, not tuned), `SPOT_JUMP = 100`, `SPOT_HOLD = 30`. Spot keeps Pennying. A Spot Position change net of last tick's Takes beyond ±22 is a Burst: a drop is a Bot BUY Burst, a rise a Bot SELL Burst. On detection the hit side's Quote is pulled (no Quotes at all while held), and Spot is Taken to the limit on the Burst's side through the three levels (one order at a3 / b3). A Mid change of more than 100 in the Burst's direction, from the tick after detection, is the jump. After it an exit rests at a3 - 1 (b3 + 1) for the whole Position into the continuing Burst. `SPOT_HOLD` ticks after detection the rest is Taken flat through the levels, and Penny resumes on the next tick.

Readings of the spec, each stated: Spot gets no Quotes at all while held, not only the hit side's (at the limit the other side has no room; after a full exit Spot sits flat until the cap, the cost the hold-cap tuning measures). The jump is a one-tick Mid change: a jump spread over ticks never triggers and the trade rides to the cap (every jump on this seed is one tick). A Burst is held until Spot is flat, so a partly filled flattening Take is retried instead of reading as a new Burst (3-level depth is 140 or more on this seed, so it has not happened). The expected Position updates only on Live Spot ticks; Spot is Live on every tick here.

Tests (`test_round_4_trader.py`, Spot alone at 40 through `run_section`, a copy with `SPOT_HOLD = 5`): a Bot BUY of 150 is detected on the next tick, no sell Quote while held, bought to +40 through the asks, the exit at a3 - 1 after a +500 jump partly fills (20 of 40), the rest is sold through the bids at the cap and Penny resumes. A calm Bot BUY of 22 a tick never triggers. The sell Burst mirrors it (sold to -40, bought back at the cap). Earlier tests run with `SPOT_BURST = False`: their Spot Bots trade 1,000 a side, which reads as a Burst.

Tuning (in-sample, 80, Spot PnL): the jump threshold is flat from 50 to 300, because the in-sample jumps are +414 and +508 and calm Mid changes stay under ~30. 100 sits between them. The hold cap gives 115.1k-118.9k over 5-60 ticks (5: 116.6k, 15: 118.2k, 20: 118.1k, 30: 118.9k, 40: 118.6k, 60: 115.1k). The exit fills on the tick after the jump, so the cap only sets how long Spot sits flat out of Penny. It decides the exit only for a Burst with no jump, and in-sample has none (the held-out sell Burst is the only one). 30 is the in-sample best and is noise against the rest.

Bench (`just bench --round 4 --limit L --attribution`; `variant_report --set SPOT_BURST=False` for the split), in-sample / held-out, breaches 0 / 0 at both limits:

| limit | total PnL | change vs ticket 04 (the Burst trade's contribution) | Spot Penny alone (Burst off) | Spot PnL with the Burst trade | Spot Inventory PnL in Burst windows, off / on | Spot block sd, off / on | Spot block PnL p5, off / on |
|---|---|---|---|---|---|---|---|
| 80 | 2,237,068 / 2,409,545 | +95,127 / +89,401 | 23,788 / -21,345 | 118,915 / 68,056 | -44,816 / -88,160; 73,686 / 11,437 | 5,783 / 8,830; 8,376 / 9,314 | -5,698 / -9,138; -4,511 / -4,363 |
| 40 | 1,993,445 / 2,122,940 | +54,183 / +38,891 | 11,255 / 11,263 | 65,438 / 50,154 | -21,316 / -37,928; 36,896 / 9,521 | 2,726 / 4,018; 4,199 / 4,396 | -2,005 / -4,662; -1,799 / -3,448 |

Options are unchanged (2,118,153 / 2,341,489 at 80). Burst windows here run from the Burst's first tick to 10 ticks after its last (Bot orders above 30 Lots on one side, 2 ticks or more), from a scratch script over the run's trace. The Penny figures are within 2% of ticket 01's (-44,292 / -89,972); the window edges differ by a tick.

Capture. Reconciling the Ceilings first: 118k / 117k (Burst + 10 ticks), 142k / 157k (30-tick window) and the council's ~146k a Half are one perfect-foresight bound measured over different windows. The bound grows with the window because hindsight also trades whatever the Mid does after the Burst (1989: 80.6k at Burst + 10, 92.6k at 30 ticks). The council's figure is the 30-tick one. This trade exits on the jump, so Burst + 10 is the bound that matches it. Per Burst at 80, the window PnL (value change over the window, from Penny's Position at the start) against the Burst + 10 Ceiling:

| Half | Burst | window PnL 80, Burst off / on | Ceiling 80 (Burst + 10) | capture | cause of the gap |
|---|---|---|---|---|---|
| in_sample | buy 994 | -30,357 / 31,456 | 37,840 | 83.1% | 6,384: the two ticks before the jump -2,064 (Penny's short into the first Burst tick -836, entry Takes through the levels -796, short through the detection tick -432); the exit at a3 - 1 earns +400; the rest (~4.7k) is the Ceiling trading calm swings with hindsight while the Trader sits flat |
| in_sample | buy 1989 | -13,734 / 41,668 | 80,560 | 51.7% | the Ceiling also shorts the -365 reversal at 1998; the trade is out by then |
| held_out | buy 2984 | -40,465 / -40,465 | 56,560 | missed | not detected: see below |
| held_out | sell 3492 | -7,315 / 6,802 | 10,640 | 63.9% | no jump, so it holds to the cap through the drift |
| held_out | buy 3990 | -39,366 / 44,387 | 50,080 | 88.6% | 5,693: entry Takes -802 (the long then gains +2,496 of drift before the jump); the rest (~4.9k) is the Ceiling trading calm swings with hindsight |

- Totals at 80: 73,124 / 10,724, that is 61.8% / 9.1% of 118,400 / 117,280, and 51.5% / 6.8% of the 30-tick 141,920 / 157,120. On the Bursts it caught, held-out is 84.3%. At 40: 36,784 / 9,463, 62.1% / 16.1% of 59,200 / 58,640 (the Ceiling is linear in the limit: L1 prices, no depth).
- **The missed Burst (held-out 2984).** Penny's Spot Position was -57 at 80 just before it, which left 23 Lots of sell room. The Burst filled all 23 and the calm Bot SELL bought 6 back, a net -17, inside the calm ±22. At -74 the next ticks have 6 Lots of room. A net-Fill detector can't tell this from calm flow: it needs room on the hit side, more than 22 plus the calm Fills on the other side. That is idea 52's "position-based detection needs room" (ticket 08). The probe at ask + 3 (idea 51) needs room too, since our Penny sell ahead of it uses the room first. Both need the Spot Position kept away from the limit on the hit side. At 80 a soft cap near |q| <= 35 would leave 45 Lots; at 40 no cap leaves 45 on both sides. Ticket 08's Spot inventory candidate is where to measure it. The cost of a miss is what Penny loses anyway (-40k here); the gain from catching it is near the Ceiling (56.6k).
- Keep: the Burst trade is a tactic (directional), so the Edge rule applies: held-out PnL rises at both limits (+89k at 80, +39k at 40) with 0 breaches. Kept. Read as a risk control it would fail CLAUDE.md's rule: the held-out Spot block sd rises (8,830 to 9,314 at 80, 4,018 to 4,396 at 40), though the block PnL p5 improves in all four cells. Miles's rule keeps it (held-out PnL rises). `variant_report` returns false on both rules for the Burst-off variant, at 80 and 40.
- Five Bursts on one seed, 2 in-sample and 3 held-out: the in-sample tuning has almost no held-out signal, as the ticket expected.

## Strategy: Burst Option Take (strategy ticket 06)

Switch `BURST_OPTION`, **off** in the Trader. When Spot detects a Burst (ticket 05's detector), the Live Option on the same tick is Taken to the limit on the Burst's side through its three levels (one order at a3 / b3). From then on that Option gets no Level choice, Probes or Quotes until Expiry. The Take is one order at the third level: if the top three levels hold less than the room, the rest stays unfilled (the Option is held at once). The sell-Burst mirror (b3, to -L) has no test of its own. Spot runs first each tick (products sorted Spot first), so the Take goes out on the detection tick. Without that it would go a tick late in any product order that lists Options before Spot. The next Option trades normally once it lists.

Test (`test_round_4_trader.py`, a copy with the Take on, the gate open and `SPOT_HOLD = 5`, limit 40): Penny leaves the Option at +10. On a Spot buy Burst it is bought 30 through asks 52 / 53 / 54 to +40. Bots that would fill any order then fill nothing until Settlement. option_002 lists afterwards and Pennies to +40.

Bench (`variant_report --set BURST_OPTION=False` on the Trader with the Take on), in-sample / held-out, breaches 0 / 0 everywhere:

| limit | Take on (hold to Settlement) | Take off (ticket 05) | Take's contribution | Take, no hold (scratch) | per Option, on - off |
|---|---|---|---|---|---|
| 80 | 2,198,603 / 2,384,583 | 2,237,068 / 2,409,545 | -38,465 / -24,962 | 2,235,100 / 2,403,145 (-1,968 / -6,400) | option_002 -20,529, option_004 -17,936 / option_007 -3,180, option_008 -21,782 |
| 40 | 1,959,229 / 2,109,734 | 1,993,445 / 2,122,940 | -34,216 / -13,206 | 1,992,578 / 2,119,258 (-867 / -3,682) | -19,915, -14,301 / -2,066, -11,140 |

- Against the analysis's +6.5k / +17.3k at 80 (+3.4k / +9.0k at 40): the Take loses at both limits. The analysis (idea 54) priced the Take against no Option Position. The Trader's base is the market maker, which differs in two ways. It is already getting long into a buy Burst: at tick 994 Level choice had option_002 at +68 by tick 996 without any Take. After the jump, the Option book sits at 93 / 97 with heavy Bot flow, and market making keeps earning there. Tick 997 alone is +5.5k of cash at 80, and the Option ends 467,704 off against 447,175 held. Holding to Settlement switches off exactly the ticks that pay. The Options' 50-tick block Inventory PnL sd also rises with the hold (on 1,269 / 1,741 against off 1,126 / 1,271 at 80).
- The scratch no-hold version (Take on detection, then market making as usual) still loses held-out (-6.4k at 80, -3.7k at 40), so the Take itself doesn't add anything on top of the market maker either.
- Keep: an Edge change, and held-out PnL falls at both limits, so CLAUDE.md's rule drops it. Miles's rule agrees: held-out PnL falls, and the hold raises variance. The code stays behind its switch for Miles to see, off. The missed held-out Burst at 2984 (ticket 05) has no Take either way.

## Strategy: Perturbed-Bot bench (strategy ticket 07)

`uv run python -m trading.rounds.round_4.perturbed_bench --algo <file>` (about 6 s). It runs the Trader and Penny on Bot files changed by the analysis's `perturb` (`perturbed_bots`: every Option Bot price moved to the book's opposite L1, L2, or L1-L3 drawn per row and side, seed 0; quantities, Spot and the book unchanged), at 80 and 40, both Halves. Penny is the same file with `LEVEL_CHOICE = False`, so Spot (Penny plus the Burst trade) is identical in both columns and the gap is the Options'. Test: `trading/tests/test_round_4_perturbed_bench.py`, a hand-worked book at each Reach.

Trader after ticket 06 (`BURST_OPTION` off), in-sample / held-out, breaches 0 / 0 in every row (Trader and Penny). The gate-open column is the same command on a copy of the Trader with `REACH_GATE = False`:

| Bot Reach | limit | Trader | Penny | Trader - Penny | gate open (`REACH_GATE = False`) |
|---|---|---|---|---|---|
| Base (L3) | 80 | 2,237,068 / 2,409,545 | 1,694,764 / 1,768,570 | +542,304 / +640,975 | |
| Base (L3) | 40 | 1,993,445 / 2,122,940 | 1,595,812 / 1,702,826 | +397,633 / +420,114 | |
| L1 | 80 | 1,675,266 / 1,746,550 | 1,694,764 / 1,768,570 | **-19,498 / -22,020** | 559,503 / 578,645 |
| L1 | 40 | 1,576,260 / 1,681,665 | 1,595,812 / 1,702,826 | **-19,552 / -21,161** | 402,154 / 431,408 |
| L2 | 80 | 2,154,062 / 2,256,668 | 1,694,764 / 1,768,570 | +459,298 / +488,098 | |
| L2 | 40 | 1,960,968 / 2,027,804 | 1,595,812 / 1,702,826 | +365,156 / +324,978 | |
| random L1-L3 | 80 | 1,454,305 / 1,517,775 | 1,694,764 / 1,768,570 | **-240,459 / -250,795** | 1,134,389 / 1,138,608 |
| random L1-L3 | 40 | 1,453,417 / 1,495,097 | 1,595,812 / 1,702,826 | **-142,395 / -207,729** | 980,686 / 994,583 |

- Base reproduces `just bench` to the unit; Penny is ticket 01's Penny plus ticket 05's Burst trade (1,599,637 + 95,127 at 80). Penny is the same in every row, as the analysis found.
- L1 and L2 at 80 in-sample, less the Burst trade's 95,127, are ticket 04's scratch figures to the unit (1,580,139, 2,058,935).
- **Below Penny at L1 (about 20k a Half, both limits): the Probes.** The gate never opens. Each Option sends the 2 Skip-1 Probes at listing (the Skip-2 Probes wait for level 1 and never go) and re-probes every 100 Live ticks, about 6 Probe ticks an Option, 30 a Half. On a Probe tick the Option has only the Probe, which a Bot at L1 doesn't fill, so the tick's Penny Edge (about 630 at 80) is lost: 30 x 630 is about 19k. That is the gate's insurance premium. Against the open gate it saves 1.12M / 1.17M at 80 and 1.17M / 1.25M at 40.
- **Below Penny at random L1-L3 (142-251k a Half): the score.** The gate opens on the ticks that reach L3 and does not step down on ticks that don't. The score expects 68 Lots at the opposite L3 every tick, so Skip-2 and Clear-k fill a third to two thirds as often as scored, while Clear's Takes are paid every time (ticket 04). The gate cuts the open gate's loss (560-708k) to 23-43% of it. Ticket 04's thresholds (`MISS_COUNT = 1`, `REPROBE = 300`) closed it to 19k in-sample at 80, at a cost on Base. The structural fix is to scale each side's expected Lots by its measured fill rate. Taking that loss in exchange for Base's edge is Miles's call, for tickets 08-09.
- This random draw is per Bot row and side, so it is not the same draw as ticket 04's scratch file (1,414,055 at 80 in-sample, less Spot, against 1,359,178 here). One seed only.

## Strategy: Risk controls (strategy ticket 08)

Seven candidates, each a constant at the top of the Trader and **each off** (the file submitted is the uncontrolled Trader). Option-only unless named Spot. Tests (`test_round_4_trader.py`, a copy of the gate-open Trader with one switched on, worked by hand): the soft cap stops adding at c (limit 80, Bot SELLs of 30: 30, 60, 60 against 30, 60, 80 uncapped), the pin cap binds near Expiry only inside the band, Flatten Quotes only the reducing side, Shade moves both prices, Spot Shade moves Spot's and keeps sizes oversized, Skew halves the adding side at half the limit, and the Level-choice penalty flips a pair to the one ending nearer flat (369.5 against 366).

- `SHADE` k: both Option Quote prices moved round(k x Position / limit) ticks against the Position, kept off the opposite L1 (a Quote never Takes).
- `SKEW` k: the Quote that adds to the Position sized to its room (L - |Position|) x max(0, 1 - k x |Position| / limit). The room, not the oversized 2L buy: shrinking 2L left it above the room until the shrink was large, so long Positions were barely touched (found in review; the first run's Skew rows were void).
- `SOFT_CAP` c: no adding Quote once |Position| >= c; sizes stay oversized, so a tick can still end past c. Reading the cap as sizes within the room to c (a hard cap) costs the oversized refill itself: at c = 79 at 80 that is -159k / -216k, more than any cap effect. "Soft" is kept.
- `FLATTEN` N: in an Option's last N Live ticks (`OPTION_LIFE = 499`, the analysis's listing + 499), only the reducing side Quotes, sized to reach 0; no Probes and no Takes (Penny and Skips only).
- `PIN_CAP` c: the soft cap at c in the last 20 Live ticks while |Mid - 50| < 30 (idea 37's window and Fair value band 20-80, Mid standing in for Fair value).
- `LC_PENALTY` λ: the Level-choice score less λ x (expected end Position)^2 / limit.
- `SPOT_SHADE` k: the Spot inventory penalty, Spot's Shade. A Spot cap was tried first (sizes within the room to c) and dropped: a Burst then fills at most c + q Lots, so at c <= 11 the 22-Lot detector can never fire, and at any c the hit side has less room. That is the reverse of what ticket 05 asked for. A Shade keeps the Position near flat while sizes stay at L + q, so a Burst still finds the room.

A Skip/Clear side whose Quote a control drops is not counted for a Miss (it would step the Reach gate down for a Quote never sent).

Method: per control and limit, an in-sample grid. The pick is the ticket's 5th-percentile rule: the highest in-sample block PnL p5 (the control's group) among values whose in-sample cost is within CLAUDE.md's cap (Options: under 1% of Option Edge; Spot: its PnL does not fall) and whose p5 beats the uncontrolled Trader's. Where none passes, the best-p5 value is scored anyway, marked "none passes". Each pick is scored once on both Halves against the uncontrolled Trader (`variant_report`'s figures; `variant_report --set NAME=VALUE` reproduces any row). In-sample / held-out; group columns (max and mean |Position|, block p5, Inventory block sd) are the control's group, Options pooled over the Half's 5; breaches 0 everywhere.

| control | limit | value | total PnL | change | Option PnL sd | worst Option | max abs Position | mean abs Position | Option capture of FC | block PnL p5 | Inventory block sd | breaches | CLAUDE.md rule | Miles's rule |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none (Options) | 80 | - | 2,237,068 / 2,409,545 | - | 40,087 / 55,502 | 005 370,011 / 010 372,129 | 80 / 80 | 25.8 / 15.0 | 90.6% / 90.3% | 17,629 / 35,200 | 1,126 / 1,271 | 0 / 0 | - | - |
| none (Spot) | 80 | - | 2,237,068 / 2,409,545 | - | 40,087 / 55,502 | 005 370,011 / 010 372,129 | 80 / 80 | 33.2 / 29.2 | 90.6% / 90.3% | -4,511 / -4,363 | 8,376 / 9,314 | 0 / 0 | - | - |
| `SHADE` | 80 | 1 (none passes) | 2,086,776 / 2,221,859 | -150,292 / -187,686 | 44,362 / 56,817 | 005 339,097 / 010 332,501 | 80 / 80 | 12.8 / 10.7 | 84.1% / 82.9% | 14,209 / 32,952 | 723 / 667 | 0 / 0 | drop | drop |
| `SKEW` | 80 | 0.5 (none passes) | 2,038,237 / 2,150,293 | -198,831 / -259,252 | 40,713 / 50,352 | 005 330,187 / 010 328,924 | 80 / 64 | 6.5 / 7.4 | 81.8% / 80.4% | 16,573 / 32,622 | 381 / 300 | 0 / 0 | drop | drop |
| `SOFT_CAP` | 80 | 60 (none passes) | 2,137,807 / 2,289,626 | -99,261 / -119,919 | 41,666 / 55,637 | 005 348,254 / 010 348,048 | 80 / 80 | 8.8 / 11.3 | 86.1% / 85.9% | 16,642 / 33,275 | 344 / 997 | 0 / 0 | drop | drop |
| `FLATTEN` | 80 | 5 (none passes) | 2,201,335 / 2,385,539 | -35,733 / -24,006 | 34,232 / 53,148 | 005 368,828 / 010 371,044 | 80 / 80 | 8.4 / 7.3 | 89.0% / 89.2% | 17,123 / 33,186 | 827 / 1,269 | 0 / 0 | drop | drop |
| `PIN_CAP` | 80 | 5 (none passes) | 2,237,068 / 2,389,001 | +0 / -20,544 | 40,087 / 52,274 | 005 370,011 / 010 372,129 | 80 / 80 | 25.8 / 15.9 | 90.6% / 89.6% | 17,629 / 35,200 | 1,126 / 1,225 | 0 / 0 | drop | drop |
| `LC_PENALTY` | 80 | 1 | 2,239,647 / 2,417,090 | +2,579 / +7,545 | 38,423 / 54,878 | 005 373,122 / 010 374,315 | 80 / 80 | 19.0 / 14.5 | 90.7% / 90.5% | 17,892 / 35,424 | 743 / 1,289 | 0 / 0 | drop | keep |
| `SPOT_SHADE` | 80 | 8 (none passes) | 2,219,080 / 2,469,769 | -17,988 / +60,224 | 40,087 / 55,502 | 005 370,011 / 010 372,129 | 80 / 80 | 3.6 / 4.7 | 90.6% / 90.3% | 65 / 1 | 7,466 / 9,470 | 0 / 0 | drop | keep |
| none (Options) | 40 | - | 1,993,445 / 2,122,940 | - | 34,300 / 47,574 | 005 340,942 / 010 331,163 | 40 / 40 | 17.7 / 19.0 | 90.0% / 88.9% | 16,250 / 31,766 | 744 / 976 | 0 / 0 | - | - |
| none (Spot) | 40 | - | 1,993,445 / 2,122,940 | - | 34,300 / 47,574 | 005 340,942 / 010 331,163 | 40 / 40 | 17.6 / 18.3 | 90.0% / 88.9% | -1,799 / -3,448 | 4,199 / 4,396 | 0 / 0 | - | - |
| `SHADE` | 40 | 1 (none passes) | 1,541,748 / 1,588,134 | -451,697 / -534,806 | 28,856 / 36,094 | 005 258,026 / 010 250,084 | 40 / 40 | 17.0 / 19.4 | 69.2% / 66.1% | 11,621 / 18,865 | 578 / 903 | 0 / 0 | drop | drop |
| `SKEW` | 40 | 0.25 (none passes) | 1,249,050 / 1,301,845 | -744,395 / -821,095 | 25,756 / 25,880 | 005 207,698 / 010 207,443 | 40 / 40 | 14.4 / 13.3 | 55.4% / 53.8% | 13,300 / 15,691 | 456 / 634 | 0 / 0 | drop | drop |
| `SOFT_CAP` | 40 | 30 (none passes) | 1,554,257 / 1,681,893 | -439,188 / -441,047 | 29,050 / 38,900 | 005 257,467 / 010 259,355 | 40 / 40 | 15.1 / 18.9 | 69.8% / 70.3% | 13,021 / 25,428 | 970 / 940 | 0 / 0 | drop | drop |
| `FLATTEN` | 40 | 5 (none passes) | 1,960,261 / 2,113,969 | -33,184 / -8,971 | 30,239 / 47,163 | 005 339,691 / 010 330,171 | 40 / 40 | 5.9 / 5.8 | 88.5% / 88.4% | 16,250 / 31,151 | 424 / 875 | 0 / 0 | drop | keep |
| `PIN_CAP` | 40 | 5 (none passes) | 1,993,445 / 2,109,934 | +0 / -13,006 | 34,300 / 45,517 | 005 340,942 / 010 331,163 | 40 / 40 | 17.7 / 19.1 | 90.0% / 88.4% | 16,250 / 31,766 | 744 / 1,019 | 0 / 0 | drop | drop |
| `LC_PENALTY` | 40 | 1 | 1,990,268 / 2,130,617 | -3,177 / +7,677 | 33,938 / 49,621 | 005 341,069 / 010 331,516 | 40 / 40 | 16.9 / 18.5 | 89.9% / 89.2% | 16,326 / 31,691 | 729 / 928 | 0 / 0 | drop | keep |
| `SPOT_SHADE` | 40 | 2 | 1,993,709 / 2,154,784 | +264 / +31,844 | 34,300 / 47,574 | 005 340,942 / 010 331,163 | 40 / 40 | 5.2 / 5.8 | 90.0% / 88.9% | -300 / -485 | 3,860 / 4,761 | 0 / 0 | drop | keep |

In-sample scans (value: total PnL, group block PnL p5; "over cap" where the cost exceeds CLAUDE.md's cap):

- `SHADE` at 80: 1: 2,086,776, p5 14,209, over cap; 2: 1,926,204, p5 12,900, over cap; 3: 1,790,699, p5 11,975, over cap; 4: 1,675,395, p5 11,012, over cap; 6: 1,390,124, p5 8,345, over cap
- `SKEW` at 80: 0.25: 2,063,437, p5 16,567, over cap; 0.5: 2,038,237, p5 16,573, over cap; 1: 1,978,573, p5 16,511, over cap; 2: 1,817,121, p5 16,470, over cap
- `SOFT_CAP` at 80: 30: 1,980,090, p5 16,462, over cap; 50: 2,109,823, p5 16,534, over cap; 60: 2,137,807, p5 16,642, over cap
- `FLATTEN` at 80: 5: 2,201,335, p5 17,123, over cap; 10: 2,176,337, p5 17,123, over cap; 20: 2,146,593, p5 17,042, over cap; 40: 2,081,909, p5 4,119, over cap
- `PIN_CAP` at 80: 5: 2,237,068, p5 17,629; 10: 2,237,068, p5 17,629; 20: 2,237,068, p5 17,629; 40: 2,237,068, p5 17,629
- `LC_PENALTY` at 80: 0.05: 2,239,446, p5 17,685; 0.1: 2,238,942, p5 17,685; 0.25: 2,241,075, p5 17,707; 0.5: 2,242,297, p5 17,757; 1: 2,239,647, p5 17,892; 2: 2,235,672, p5 17,362
- `SPOT_SHADE` at 80: 1: 2,223,646, p5 -1,384, over cap; 2: 2,219,755, p5 -990, over cap; 4: 2,220,705, p5 -300, over cap; 8: 2,219,080, p5 65, over cap
- `SHADE` at 40: 1: 1,541,748, p5 11,621, over cap; 2: 1,276,057, p5 9,459, over cap; 3: 1,085,100, p5 7,130, over cap; 4: 923,386, p5 5,616, over cap; 6: 604,795, p5 1,946, over cap
- `SKEW` at 40: 0.25: 1,249,050, p5 13,300, over cap; 0.5: 1,208,263, p5 13,232, over cap; 1: 1,092,758, p5 12,910, over cap; 2: 928,285, p5 12,281, over cap
- `SOFT_CAP` at 40: 30: 1,554,257, p5 13,021, over cap
- `FLATTEN` at 40: 5: 1,960,261, p5 16,250, over cap; 10: 1,943,975, p5 14,604, over cap; 20: 1,921,599, p5 11,594, over cap; 40: 1,877,959, p5 3,293, over cap
- `PIN_CAP` at 40: 5: 1,993,445, p5 16,250; 10: 1,993,445, p5 16,250; 20: 1,993,445, p5 16,250; 40: 1,993,445, p5 16,250
- `LC_PENALTY` at 40: 0.05: 1,993,724, p5 16,250; 0.1: 1,994,310, p5 16,250; 0.25: 1,994,277, p5 16,250; 0.5: 1,992,545, p5 16,234; 1: 1,990,268, p5 16,326; 2: 1,973,609, p5 16,174, over cap
- `SPOT_SHADE` at 40: 1: 1,958,229, p5 -1,543, over cap; 2: 1,993,709, p5 -300; 4: 1,992,084, p5 65, over cap; 8: 1,978,575, p5 -434, over cap

- **No control passes CLAUDE.md's rule at either limit.** Every Option control but the penalty costs over 1% of Option Edge in-sample at every value tried, or doesn't move p5.
- **Miles's rule keeps two at both limits and Flatten at 40 only**:
  - `LC_PENALTY = 1` (+7.5k / +7.7k held-out, mean |Position| 25.8 -> 19.0 in-sample at 80). It changes the Level choice, so as an Edge change the existing rule would keep it too (held-out up, 0 breaches). CLAUDE.md's rule drops it at 80 on the held-out sd (1,271 -> 1,289) and at 40 on the held-out p5 (31,766 -> 31,691).
  - `SPOT_SHADE` (8 at 80, 2 at 40): +60k / +32k held-out. Spot sits near flat (mean |Position| 29 -> 4.7 at 80), so ticket 05's missed held-out Burst at 2984 is detected (Spot -74 then +80 through the jump, against -57 to -75 uncontrolled): that Burst is the gain. In-sample at 80 it costs 18k: Spot Quote Edge 39,800 -> 31,365 (the Shaded prices) and Inventory PnL 80,713 -> 71,160 (not traced further). So no value passes in-sample at 80. One Burst on one seed decides the held-out sign.
  - `FLATTEN = 5`: kept at 40 (-9.0k held-out, inside 1% of Options PnL; block sd 744 -> 424 and 976 -> 875). Dropped at 80: -24.0k held-out is just over 1%, and the held-out sd fall there is 1,271 -> 1,269, which `keep_rules` would count as "clearly lower" though it is not. Its 33-36k in-sample cost is the Edge of the last 5 ticks' adding side.
- Takes still go out under `SOFT_CAP` and `PIN_CAP`, and Level choice scores pairs assuming the room the caps then remove (shortcut: neither cap comes near the keep rule).
- `SHADE`, `SOFT_CAP` and `SKEW` cost 4-39% of total PnL: the Edge the Level choice earns comes from Quoting at the limit both sides, and Skew also gives up the oversized refill when long. `PIN_CAP` never binds in-sample (no Option in the band in the last 20 ticks, as ticket 10 found) and costs 21k / 13k held-out: dropped by both.
- **Gap to the FC with the penalty:** 90.7% / 90.5% at 80, 89.9% / 89.2% at 40 (uncontrolled 90.6% / 90.3%, 90.0% / 88.9%). The penalty barely moves capture, so the 9-11% gap left is not inventory the score ignores. It is the score's horizon: the FC plans each Option's Position over its life knowing each tick's Bot quantity. Over 1%: the next step is the full planner (ticket 03's planning part), not built here.
- Miles decides which to switch on (ticket 09). Miles's choice is in ticket 09 below.

## Strategy: Submission (strategy ticket 09)

**Final file (after review, 2026-12-10):** only `SPOT_SHADE` is on (8 at 80, `SPOT_SHADE_40 = 2` under `LIMIT_SPLIT = 60`). Miles dropped `LC_PENALTY` and `FLATTEN_40` after the review below: in-sample they lose at the opposite-L2 Bot. Reach gate on. In-sample / held-out, breaches 0 / 0:

| limit | total PnL | against uncontrolled | Options capture of FC (pooled; ask; bid) |
|---|---|---|---|
| 80 | 2,219,080 / 2,469,769 | -17,988 / +60,224 | 90.6% / 90.2%; 90.3% / 88.0%; 90.9% / 92.8% |
| 40 | 1,993,709 / 2,154,784 | +264 / +31,844 | 90.0% / 88.9%; 87.0% / 84.3%; 93.8% / 94.3% |

These are ticket 08's single-control `SPOT_SHADE` rows. Per Option capture at 80: 91.3, 90.1, 93.6, 85.0, 93.9 / 89.3, 90.6, 89.7, 89.5, 92.8%. At 40: 92.1, 88.8, 92.4, 85.2, 92.3 / 87.9, 90.4, 88.0, 88.4, 90.3%.

Perturbed bench, Trader - Penny (breaches 0 everywhere):

| Bot Reach | 80 | 40 |
|---|---|---|
| Base (L3) | +542,304 / +640,975 | +397,633 / +420,114 |
| opposite L2 | +459,298 / +488,098 | +365,156 / +324,978 |
| opposite L1 | -19,498 / -22,020 | -19,552 / -21,161 |
| random L1-L3 | -240,459 / -250,795 | -142,395 / -207,729 |

The L2, L1 and random rows match ticket 07's to the Lot. Spot Shade sits in both columns, so it cancels. The two rows below Penny have ticket 07's causes (Probe ticks at L1; at random L1-L3, the score's assumption that the Bot sits at L3).

Vendor `main.py` (limit 80, all 4999 ticks, `MPLBACKEND=Agg`): it runs to completion, PnL 4,688,488.00, 0.11 ms a tick. The bench Halves sum to 4,688,849, and the 361 gap is the Half boundary. `submissions/Miles_round_4.zip` was rebuilt from this file.

The first version (below) also had `LC_PENALTY = 1` and `FLATTEN_40 = 5`.

Cleanup before sending: every switch that is off was deleted from `trader.py` with its code and tests: `BURST_OPTION` and the controls `SHADE`, `SKEW`, `SOFT_CAP`, `FLATTEN`, `PIN_CAP` and `LC_PENALTY`, plus the unread `self.tick`. They stay in git history at ticket 08's commit (`dc30f2a`), and `variant_report` / `perturbed_bench` on the old file still reach them. Products now run in state order, not Spot first; that ordering only fed the Burst Option Take. The bench (2,219,080 / 2,469,769 at 80, 1,993,709 / 2,154,784 at 40, breaches 0) and `main.py` (4,688,488.00) are unchanged to the unit. The file went from 266 lines to 235.

First version, Miles's decisions (2026-12-10): every control his rule keeps goes in, set by the limit the state gives; the Reach gate stays on as seed-risk protection; `BURST_OPTION`, `SHADE`, `SKEW`, `SOFT_CAP`, `PIN_CAP` stay off.

- `LC_PENALTY = 1` at both limits.
- `SPOT_SHADE = 8`, and `SPOT_SHADE_40 = 2` under `LIMIT_SPLIT = 60`.
- `FLATTEN = 0`, and `FLATTEN_40 = 5` under `LIMIT_SPLIT`.
- `LIMIT_SPLIT` sits between the two limits seen (80 simulator, 40 deck); the limit still comes from `state.pos_limit`. A third limit gets the nearer pair's values, untuned. Tests build on `UNCONTROLLED` (these off) and two more check the submitted file picks each limit's values.

Final bench on the submitted file (in-sample / held-out, breaches 0 / 0 at both limits):

| limit | total PnL | against uncontrolled | Options capture of FC | ask / bid capture |
|---|---|---|---|---|
| 80 | 2,221,659 / 2,477,314 | -15,409 / +67,769 | 90.7% / 90.5% | 90.3% / 91.1%, 88.0% / 93.3% |
| 40 | 1,957,063 / 2,143,976 | -36,382 / +21,036 | 88.3% / 88.3% | 86.2% / 91.0%, 83.7% / 93.7% |

Per Option capture at 80: 91.5, 89.6, 93.4, 85.5, 94.7 / 89.6, 91.1, 89.9, 89.3, 93.4%. At 40: 90.9, 85.0, 91.5, 83.2, 92.0 / 87.5, 89.1, 88.2, 87.1, 90.0%. At 80 the change is the sum of ticket 08's single-control deltas (LC +2.6k / +7.5k, Spot Shade -18.0k / +60.2k). At 40 the in-sample change matches the sum (-36.1k); held-out is +21.0k against a summed +30.5k (Flatten, the penalty and the Shade interact; not traced).

Perturbed-Bot bench on the submitted file (Trader - Penny, in-sample / held-out; breaches 0 everywhere):

| Bot Reach | 80 | 40 |
|---|---|---|
| Base (L3) | +544,883 / +648,520 | +364,261 / +411,203 |
| opposite L2 | +411,208 / +504,783 | +288,308 / +360,981 |
| opposite L1 | -19,498 / -22,020 | -19,732 / -21,161 |
| random L1-L3 | -175,485 / -244,354 | -142,846 / -230,098 |

The two rows below Penny have ticket 07's causes. L1: the Probe ticks, which pay for the gate (the open gate loses 1.14M / 1.19M there). Random L1-L3: the Level-choice score assumes 68 Lots at the opposite L3 every tick, so Skip-2 and Clear-k fill a third to two thirds as often as scored. Against ticket 07's uncontrolled Trader, random is 65k / 7k better at 80 and 1k / 22k worse at 40.

Vendor `main.py` (limit 80, all 4999 ticks, `MPLBACKEND=Agg`, run from `vendor/dufs-sim`): it loads the file and runs to completion, PnL 4,698,612.00, 0.11 ms a tick. Bench's two Halves sum to 4,698,973. The 361 gap is the Half boundary: bench starts the held-out Half flat, while `main.py` carries tick 2500's Positions. 40 is covered by bench only.

Submission: `submissions/Miles_round_4.zip`, holding `trader.py` alone as in Rounds 1-3. Emailing it is Miles's job.

Review after submission (2026-12-10):

- **Held-out is no longer held out.** Tickets 04-09 used held-out PnL in keep or drop calls, so the held-out figures above are partly fitted. The submitted file is below the uncontrolled Trader in-sample at both limits (-15k at 80, -36k at 40); all its gain is held-out (+68k / +21k). `SPOT_SHADE = 8` passes at no value in-sample (ticket 08), and its +60k held-out is one Burst (2984). It is the least trustworthy part of the file. The perturbed bench is the only clean test left.
- **Miles's rule** (CLAUDE.md) has two branches: keep if held-out PnL improves, or if variance falls clearly for under 1% of PnL. Ticket 04 used the first branch. Flatten at 40 (held-out -9.0k) is kept on the second: block sd 744 -> 424 / 976 -> 875, cost inside 1% of Options PnL.
- **Opposite L2 fell in-sample.** Trader - Penny went from ticket 07's +459k / +488k to +411k / +505k at 80, and from +365k / +325k to +288k / +361k at 40. In-sample fell, held-out rose. Each control switched off in turn (Penny is the same file with `LEVEL_CHOICE = False`, so it carries the Spot Shade and Flatten too):
  - `LC_PENALTY` causes it: with it off, L2 is +459k / +488k at 80 and +348k / +318k at 40. At L2 the penalty costs 48k / 60k in-sample at 80 / 40 and gains 17k / 43k held-out. On Base it was +2.6k / +7.5k at 80. So in-sample it hurts on the most likely non-base draw.
  - `FLATTEN_40` costs 16k / 4k at L2 (40).
  - `SPOT_SHADE` and `SPOT_SHADE_40` leave Trader - Penny unchanged (Spot is in both columns).
- **Fresh-draw fragilities:**
  - `FLATTEN` counts from listing with `OPTION_LIFE = 499`, not from the book's Expiry (the crash-guard advice). option_010 expires a tick early here, so its window is off by one. A draw with another life shifts it further. Only Flatten (at 40) and `PIN_CAP` (off) read it.
  - `BURST_LOTS = 22` is this seed's calm maximum (22 / 21). Slightly bigger calm orders on a new draw would false-trigger a Take to the limit and a 30-tick hold. The cost of a false trigger was never measured.

<!-- analysis:start -->
## Analysis (generated)

Halves split before any calculation: in_sample ticks 1-2500, held_out ticks 2501-4999. Figures: `figures/BTC_SPOT.png`, `figures/options.png`, `figures/dynamics.png`.

### Option calendar and the Strike / Expiry rule

Live = volume on the book and more than one price. Inferred Strike = Spot Mid on the first Live tick; inferred Expiry = first Live timestamp + 499 ticks. CSV columns are used only for this check. Settlement = the price on the expiry tick; `payoff` checks it equals 100 if Spot Mid on the expiry tick > CSV Strike, else 0. Ticks are timestamp / 100.

| Option | Half | first Live tick | last Live tick | Live ticks | expiry tick | Settlement | CSV Strike | inferred Strike | Strike rule | CSV Expiry | inferred Expiry | Expiry rule | Spot Mid at expiry | payoff |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| option_001 | in_sample | 1 | 499 | 499 | 500 | 100 | 60000 | 60000 | holds | 50000 | 50000 | holds | 60107 | holds |
| option_002 | in_sample | 501 | 999 | 499 | 1000 | 100 | 60105 | 60105 | holds | 100000 | 100000 | holds | 60416 | holds |
| option_003 | in_sample | 1001 | 1499 | 499 | 1500 | 0 | 60413 | 60413 | holds | 150000 | 150000 | holds | 60019 | holds |
| option_004 | in_sample | 1501 | 1999 | 499 | 2000 | 0 | 60038 | 60038 | holds | 200000 | 200000 | holds | 59959 | holds |
| option_005 | in_sample | 2001 | 2499 | 499 | 2500 | 0 | 59968 | 59968 | holds | 250000 | 250000 | holds | 59629 | holds |
| option_006 | held_out | 2501 | 2999 | 499 | 3000 | 100 | 59642 | 59642 | holds | 300000 | 300000 | holds | 60119 | holds |
| option_007 | held_out | 3001 | 3499 | 499 | 3500 | 0 | 60096 | 60096 | holds | 350000 | 350000 | holds | 60087 | holds |
| option_008 | held_out | 3501 | 3999 | 499 | 4000 | 100 | 60084 | 60084 | holds | 400000 | 400000 | holds | 60606 | holds |
| option_009 | held_out | 4001 | 4499 | 499 | 4500 | 0 | 60612 | 60612 | holds | 450000 | 450000 | holds | 60540 | holds |
| option_010 | held_out | 4501 | 4998 | 498 | 4999 | 0 | 60542 | 60542 | holds | 499900 | 500000 | **fails** | 60334 | holds |

Strike rule holds on 10 of 10 Options; Expiry rule on 9 of 10 (fails: option_010); Settlement equals the payoff on 10 of 10.
An Option whose Expiry rule fails expires early on the round's last tick (CSV Expiry = expiry tick); the round's last tick is not in the state, so a Trader needs the tick count as a constant or a guard.

Council §1.1: Live windows Confirmed; option_010 expiring at 499,900 Confirmed; Strikes Confirmed; Settlements Confirmed.

### Spread, Mid change and book levels (Live ticks)

Mid change only between two consecutive Live ticks of the same Half. Moneyness buckets by the Option's own Mid on that tick. Gap k = |price at level k - price at level k + 1|, per side; vol = mean volume.

| product | Half | ticks | mean spread | spread range | no Mid change share | Mid change sd | Mid change range | bid gap 1 / 2 (modal) | ask gap 1 / 2 (modal) | bid vol L1 / L2 / L3 | ask vol L1 / L2 / L3 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC_SPOT | in_sample | 2500 | 4.00 | 4-4 | 0.034 | 19.48 | -365 to +508 | 2 (2-2) / 2 (2-2) | 2 (2-2) / 2 (2-2) | 16.1 / 26.0 / 141.0 | 15.9 / 26.0 / 140.4 |
| BTC_SPOT | held_out | 2499 | 4.00 | 4-4 | 0.036 | 20.57 | -41 to +615 | 2 (2-2) / 2 (2-2) | 2 (2-2) / 2 (2-2) | 16.1 / 26.0 / 141.4 | 15.9 / 25.9 / 140.8 |
| option_001 | in_sample | 499 | 12.25 | 4-13 | 0.195 | 2.43 | -8 to +9 | 1 (1-12) / 1 (1-17) | 1 (1-11) / 1 (1-13) | 20.8 / 41.3 / 360.0 | 20.9 / 41.3 / 360.9 |
| option_002 | in_sample | 499 | 12.21 | 4-13 | 0.231 | 4.53 | -7 to +90 | 1 (1-91) / 1 (1-89) | 3 (1-10) / 4 (1-14) | 20.6 / 40.9 / 361.6 | 20.9 / 40.8 / 360.7 |
| option_003 | in_sample | 499 | 11.22 | 4-13 | 0.329 | 1.93 | -8 to +7 | 1 (1-10) / 1 (1-12) | 3 (1-11) / 4 (1-14) | 20.9 / 40.5 / 361.5 | 21.0 / 40.9 / 361.6 |
| option_004 | in_sample | 499 | 10.73 | 4-13 | 0.355 | 6.08 | -90 to +90 | 1 (1-91) / 1 (1-89) | 3 (1-91) / 4 (1-14) | 20.8 / 41.3 / 360.7 | 21.0 / 40.5 / 361.0 |
| option_005 | in_sample | 499 | 10.54 | 4-13 | 0.378 | 1.50 | -5 to +5 | 1 (1-8) / 1 (1-12) | 3 (1-8) / 4 (1-11) | 20.8 / 40.7 / 361.0 | 20.9 / 41.0 / 359.3 |
| option_006 | held_out | 499 | 12.18 | 4-13 | 0.221 | 4.72 | -7 to +90 | 1 (1-91) / 1 (1-89) | 1 (1-10) / 1 (1-16) | 21.0 / 41.2 / 360.9 | 21.1 / 41.4 / 361.3 |
| option_007 | held_out | 499 | 12.67 | 4-13 | 0.161 | 3.17 | -26.5 to +23 | 1 (1-26) / 1 (1-28) | 1 (1-26) / 1 (1-24) | 21.1 / 40.9 / 359.6 | 21.0 / 41.1 / 360.0 |
| option_008 | held_out | 499 | 12.89 | 4-13 | 0.175 | 3.91 | -24 to +48.5 | 1 (1-56) / 1 (1-81) | 1 (1-27) / 1 (1-17) | 20.5 / 41.0 / 360.3 | 21.1 / 41.2 / 361.0 |
| option_009 | held_out | 499 | 12.84 | 4-13 | 0.163 | 3.02 | -11 to +11 | 1 (1-14) / 1 (1-19) | 1 (1-14) / 1 (1-24) | 20.9 / 40.7 / 360.5 | 21.0 / 40.8 / 361.4 |
| option_010 | held_out | 498 | 10.11 | 4-13 | 0.366 | 1.73 | -8 to +13 | 1 (1-15) / 1 (1-14) | 3 (1-11) / 4 (1-12) | 21.0 / 40.8 / 361.8 | 20.9 / 40.3 / 361.2 |
| Options in (Mid >= 80) | in_sample | 107 | 8.77 | 4-13 | 0.336 | 12.35 | -6 to +90 | 3 (1-91) / 4 (1-89) | 1 (1-9) / 1 (1-7) | 21.2 / 41.0 / 362.4 | 21.2 / 40.4 / 361.1 |
| Options in (Mid >= 80) | held_out | 138 | 10.63 | 4-13 | 0.283 | 9.07 | -8 to +90 | 3 (1-91) / 4 (1-89) | 1 (1-8) / 1 (1-9) | 20.6 / 40.4 / 360.9 | 21.0 / 42.4 / 360.1 |
| Options near (20 <= Mid < 80) | in_sample | 1443 | 13.00 | 13-13 | 0.205 | 2.31 | -9 to +9 | 1 (1-12) / 1 (1-17) | 1 (1-12) / 1 (1-14) | 20.6 / 41.0 / 360.5 | 20.9 / 41.0 / 361.2 |
| Options near (20 <= Mid < 80) | held_out | 1798 | 13.00 | 13-13 | 0.169 | 3.00 | -26.5 to +24 | 1 (1-27) / 1 (1-32) | 1 (1-27) / 1 (1-24) | 21.0 / 41.0 / 360.4 | 21.1 / 41.0 / 360.9 |
| Options out (Mid < 20) | in_sample | 945 | 9.22 | 4-13 | 0.434 | 3.28 | -90 to +8 | 1 (1-11) / 1 (1-10) | 3 (1-91) / 4 (1-14) | 20.9 / 40.8 / 361.5 | 21.0 / 40.9 / 359.8 |
| Options out (Mid < 20) | held_out | 558 | 9.74 | 4-13 | 0.355 | 1.88 | -7 to +7 | 1 (1-9) / 1 (1-10) | 3 (1-10) / 4 (1-24) | 20.7 / 40.8 / 361.2 | 20.9 / 40.6 / 361.3 |

Council §1.1 against the rows above (claims: near-money spread usually 13, narrowing to 4; Option L1 / L2 / L3 volume about 21 / 30-40 / 360; Spot Mid 59,454-60,695, spread always 4):

- in_sample: near-money spread 13 on 1.000 of ticks, all-moneyness spread 4-13; Option volume L1 / L2 / L3 20.9 / 40.9 / 360.8; Spot Mid 59568-60518, spread always 4: True.
- held_out: near-money spread 13 on 1.000 of ticks, all-moneyness spread 4-13; Option volume L1 / L2 / L3 21.0 / 40.9 / 360.8; Spot Mid 59454-60695, spread always 4: True.

Moneyness buckets go by the Mid after the change, so the in and out rows' Mid change sd and range carry the +-90 crossings caused by Spot jumps; their spreads and levels are not affected.

Distributions (share per value, or percentiles):

- BTC_SPOT in_sample spread: 4: 1.000
- BTC_SPOT in_sample Mid change: p1: -28.02, p5: -21, p25: -9, p50: +0, p75: +8, p95: +20, p99: +29
- BTC_SPOT held_out spread: 4: 1.000
- BTC_SPOT held_out Mid change: p1: -28, p5: -21, p25: -8, p50: +0, p75: +8, p95: +20, p99: +28
- option_001 in_sample spread: 4: 0.032, 5: 0.008, 6: 0.018, 7: 0.020, 8: 0.018, 9: 0.006, 10: 0.006, 11: 0.004, 12: 0.006, 13: 0.882
- option_001 in_sample Mid change: p1: -5, p5: -4, p25: -2, p50: +0, p75: +2, p95: +4, p99: +6
- option_002 in_sample spread: 4: 0.044, 5: 0.010, 6: 0.012, 7: 0.008, 8: 0.008, 9: 0.016, 10: 0.010, 11: 0.014, 12: 0.022, 13: 0.856
- option_002 in_sample Mid change: p1: -5, p5: -3, p25: -1, p50: +0, p75: +1, p95: +4, p99: +6.03
- option_003 in_sample spread: 4: 0.162, 5: 0.002, 6: 0.004, 7: 0.014, 8: 0.012, 9: 0.020, 10: 0.012, 11: 0.006, 12: 0.004, 13: 0.764
- option_003 in_sample Mid change: p1: -5.03, p5: -3, p25: -1, p50: +0, p75: +1, p95: +3, p99: +4
- option_004 in_sample spread: 4: 0.192, 5: 0.028, 6: 0.014, 7: 0.012, 8: 0.010, 9: 0.012, 10: 0.008, 11: 0.010, 12: 0.006, 13: 0.707
- option_004 in_sample Mid change: p1: -5.03, p5: -4, p25: -1, p50: +0, p75: +1, p95: +3, p99: +6.03
- option_005 in_sample spread: 4: 0.168, 5: 0.032, 6: 0.014, 7: 0.032, 8: 0.014, 9: 0.016, 10: 0.048, 11: 0.042, 12: 0.040, 13: 0.593
- option_005 in_sample Mid change: p1: -4, p5: -3, p25: -1, p50: +0, p75: +0.5, p95: +2.5, p99: +4
- option_006 held_out spread: 4: 0.052, 5: 0.018, 6: 0.016, 7: 0.010, 8: 0.002, 9: 0.002, 10: 0.002, 11: 0.004, 13: 0.894
- option_006 held_out Mid change: p1: -6, p5: -4, p25: -1, p50: +0, p75: +1, p95: +4, p99: +6
- option_007 held_out spread: 4: 0.010, 5: 0.004, 6: 0.014, 7: 0.006, 8: 0.004, 9: 0.006, 10: 0.008, 11: 0.002, 12: 0.002, 13: 0.944
- option_007 held_out Mid change: p1: -6, p5: -4, p25: -2, p50: +0, p75: +2, p95: +5, p99: +7
- option_008 held_out spread: 4: 0.012, 13: 0.988
- option_008 held_out Mid change: p1: -7, p5: -5, p25: -2, p50: +0, p75: +1, p95: +5, p99: +8.03
- option_009 held_out spread: 4: 0.012, 6: 0.004, 8: 0.002, 11: 0.004, 12: 0.002, 13: 0.976
- option_009 held_out Mid change: p1: -7.03, p5: -4.15, p25: -2, p50: +0, p75: +2, p95: +5, p99: +9
- option_010 held_out spread: 4: 0.169, 5: 0.100, 6: 0.036, 7: 0.020, 8: 0.010, 9: 0.018, 10: 0.010, 11: 0.016, 12: 0.014, 13: 0.606
- option_010 held_out Mid change: p1: -4.02, p5: -3, p25: -1, p50: +0, p75: +0.5, p95: +3, p99: +4
- Options in (Mid >= 80) in_sample spread: 4: 0.234, 5: 0.037, 6: 0.084, 7: 0.093, 8: 0.084, 9: 0.028, 10: 0.028, 11: 0.019, 12: 0.028, 13: 0.364
- Options in (Mid >= 80) in_sample Mid change: p1: -4.97, p5: -3, p25: +0, p50: +0, p75: +1, p95: +4.7, p99: +84.96
- Options in (Mid >= 80) held_out spread: 4: 0.167, 5: 0.014, 6: 0.051, 7: 0.022, 8: 0.014, 9: 0.022, 10: 0.029, 11: 0.007, 12: 0.007, 13: 0.667
- Options in (Mid >= 80) held_out Mid change: p1: -4.63, p5: -3, p25: -0.875, p50: +0, p75: +2, p95: +4, p99: +39.065
- Options near (20 <= Mid < 80) in_sample spread: 13: 1.000
- Options near (20 <= Mid < 80) in_sample Mid change: p1: -5, p5: -4, p25: -2, p50: +0, p75: +1, p95: +4, p99: +6
- Options near (20 <= Mid < 80) held_out spread: 13: 1.000
- Options near (20 <= Mid < 80) held_out Mid change: p1: -6, p5: -4, p25: -2, p50: +0, p75: +2, p95: +4, p99: +8
- Options out (Mid < 20) in_sample spread: 4: 0.290, 5: 0.038, 6: 0.023, 7: 0.035, 8: 0.023, 9: 0.034, 10: 0.041, 11: 0.038, 12: 0.038, 13: 0.439
- Options out (Mid < 20) in_sample Mid change: p1: -4.78, p5: -3, p25: -0.5, p50: +0, p75: +0, p95: +2, p99: +4
- Options out (Mid < 20) held_out spread: 4: 0.186, 5: 0.106, 6: 0.050, 7: 0.027, 8: 0.013, 9: 0.018, 10: 0.011, 11: 0.022, 12: 0.014, 13: 0.554
- Options out (Mid < 20) held_out Mid change: p1: -6, p5: -4, p25: -1, p50: +0, p75: +0, p95: +3, p99: +5

### Option books outside the Live window

Expected shapes: pre and settled-0 post: every price 0, every volume 0; expiry: every price the Settlement (100 or 0), every volume 160; post: every price the Settlement, every volume 0. `match` counts rows with exactly that shape. A settled-0 post book is identical to a pre-listing book.

| Option | Half | pre (match) | expiry (match) | post (match) | other Half (prices) |
|---|---|---|---|---|---|
| option_001 | in_sample | 0 (0) | 1 (1) | 2000 (2000) | 0 () |
| option_002 | in_sample | 500 (500) | 1 (1) | 1500 (1500) | 0 () |
| option_003 | in_sample | 1000 (1000) | 1 (1) | 1000 (1000) | 0 () |
| option_004 | in_sample | 1500 (1500) | 1 (1) | 500 (500) | 0 () |
| option_005 | in_sample | 2000 (2000) | 1 (1) | 0 (0) | 0 () |
| option_006 | in_sample | 0 (0) | 0 (0) | 0 (0) | 2500 (0) |
| option_007 | in_sample | 0 (0) | 0 (0) | 0 (0) | 2500 (0) |
| option_008 | in_sample | 0 (0) | 0 (0) | 0 (0) | 2500 (0) |
| option_009 | in_sample | 0 (0) | 0 (0) | 0 (0) | 2500 (0) |
| option_010 | in_sample | 0 (0) | 0 (0) | 0 (0) | 2500 (0) |
| option_001 | held_out | 0 (0) | 0 (0) | 0 (0) | 2499 (100) |
| option_002 | held_out | 0 (0) | 0 (0) | 0 (0) | 2499 (100) |
| option_003 | held_out | 0 (0) | 0 (0) | 0 (0) | 2499 (0) |
| option_004 | held_out | 0 (0) | 0 (0) | 0 (0) | 2499 (0) |
| option_005 | held_out | 0 (0) | 0 (0) | 0 (0) | 2499 (0) |
| option_006 | held_out | 0 (0) | 1 (1) | 1999 (1999) | 0 () |
| option_007 | held_out | 500 (500) | 1 (1) | 1499 (1499) | 0 () |
| option_008 | held_out | 1000 (1000) | 1 (1) | 999 (999) | 0 () |
| option_009 | held_out | 1500 (1500) | 1 (1) | 499 (499) | 0 () |
| option_010 | held_out | 2000 (2000) | 1 (1) | 0 (0) | 0 () |

### Spot dynamics

Robust sd = IQR / 1.349. Jump = |Mid change| > 5 robust sds of its Half. Calm sd = raw sd without jumps. Council: raw sd 20, robust 12.5, lag-1 ACF 0.016, jumps 400-600.

| Half | changes | raw sd | robust sd | calm sd | lag-1 ACF | drift / tick (t) | VR(2,5,10,20) | z* | ADF coef | ADF t | ADF p | Hurst | jumps (tick: size) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| in_sample | 2499 | 19.48 | 12.60 | 12.42 | +0.015 | -0.148 (-0.38) | 1.015, 1.016, 0.858, 0.738 | 1.0, 0.5, -0.9, -0.9 | -0.0028 | -1.52 | 0.523 | 0.412 | 996: +414, 1992: +508, 1998: -365 |
| held_out | 2498 | 20.57 | 11.86 | 12.28 | +0.016 | +0.277 (+0.67) | 1.016, 0.990, 1.007, 1.015 | 1.4, -0.4, 0.2, 0.2 | -0.0026 | -1.97 | 0.299 | 0.500 | 2987: +615, 3254: +124, 3993: +527, 4708: +95 |

Without jumps (jump changes dropped, neighbours joined; a check on the table above, not a test):

| Half | lag-1 ACF | lag-6 ACF | VR(2,5,10,20) |
|---|---|---|---|
| in_sample | -0.016 | -0.005 | 0.983, 0.983, 1.004, 1.036 |
| held_out | +0.015 | +0.001 | 1.015, 0.982, 0.978, 0.924 |

In-sample lag-6 ACF and VR(10), VR(20) come from the +508 / -365 jumps 6 ticks apart. Round 3's per-step-size up/down tests are left out: Spot has hundreds of step sizes, so they would add hundreds of tiny-sample tests.
Figure: `figures/dynamics.png` (bands +-1.96/sqrt(n)). Hurst is shown, not tested.

### Option Fair value (ticket 04)

Fair value = 100·N((S - K) / (σ√τ)), S = Spot Mid, K = inferred Strike, τ = ticks to the inferred Expiry, σ = causal robust sd (IQR / 1.349 of Spot changes so far in the Half; undefined for the first 20 changes, so each Half's first Option has no Fair value on its first ~20 ticks). Live ticks only. Candidates for each Option's Mid: Fair value on Spot at t, on Spot at t - 1, and the previous Mid (the naive baseline). Residual = Mid - candidate. corr = correlation of the Mid change with the candidate's change between consecutive Live ticks.

| Option | Half | ticks with FV | RMSE at t | RMSE at t - 1 | RMSE previous Mid | mean residual at t | mean residual at t - 1 | corr lag 0 | corr lag 1 |
|---|---|---|---|---|---|---|---|---|---|
| option_001 | in_sample | 479 | 3.09 | 1.97 | 2.43 | -0.54 | -0.45 | -0.005 | +0.936 |
| option_002 | in_sample | 499 | 6.39 | 4.37 | 4.52 | -1.78 | -1.68 | -0.000 | +0.964 |
| option_003 | in_sample | 499 | 4.42 | 4.15 | 1.93 | +2.00 | +1.90 | +0.024 | +0.886 |
| option_004 | in_sample | 499 | 6.86 | 2.72 | 6.08 | +0.70 | +0.60 | -0.001 | +0.988 |
| option_005 | in_sample | 499 | 4.07 | 3.91 | 1.50 | +1.61 | +1.51 | +0.016 | +0.677 |
| pooled | in_sample | 2475 | 5.18 | 3.56 | 3.72 | +0.40 | +0.38 | +0.001 | +0.962 |
| option_006 | held_out | 479 | 5.91 | 3.43 | 4.72 | +0.36 | +0.45 | +0.015 | +0.964 |
| option_007 | held_out | 499 | 4.47 | 2.24 | 3.17 | -0.50 | -0.54 | -0.170 | +0.953 |
| option_008 | held_out | 499 | 4.69 | 2.82 | 3.91 | -0.79 | -0.69 | +0.113 | +0.947 |
| option_009 | held_out | 499 | 3.37 | 1.94 | 3.01 | -0.09 | -0.19 | -0.019 | +0.951 |
| option_010 | held_out | 498 | 4.97 | 4.83 | 1.73 | +2.30 | +2.20 | +0.006 | +0.772 |
| pooled | held_out | 2474 | 4.74 | 3.22 | 3.45 | +0.25 | +0.24 | -0.004 | +0.945 |

Implied σ: the constant σ minimising RMSE of Mid against Fair value over the Half's Live ticks (grid 5.0-30.0, step 0.1), against Spot's raw and robust sd of the whole Half.

| Half | implied σ at t (RMSE) | implied σ at t - 1 (RMSE) | robust Spot sd | raw Spot sd |
|---|---|---|---|---|
| in_sample | 12.6 (5.19) | 12.5 (3.56) | 12.60 | 19.48 |
| held_out | 12.8 (4.74) | 12.6 (3.25) | 11.86 | 20.57 |

K + 0.5: Fair value at t - 1 with Strike K against K + 0.5 (Spot Mids are integers, so the payoff S > K is S >= K + 0.5). RMSE by ticks to Expiry τ:

| Half | τ | ticks | RMSE K | RMSE K + 0.5 |
|---|---|---|---|---|
| in_sample | 1-1 | 5 | 5.00 | 5.00 |
| in_sample | 2-5 | 20 | 5.00 | 5.00 |
| in_sample | 6-20 | 75 | 4.49 | 4.49 |
| in_sample | 21-500 | 2374 | 3.50 | 3.49 |
| held_out | 1-1 | 4 | 4.41 | 4.37 |
| held_out | 2-5 | 20 | 4.37 | 4.36 |
| held_out | 6-20 | 75 | 3.84 | 3.79 |
| held_out | 21-500 | 2374 | 3.18 | 3.18 |

Slow offset: residual at t - 1 per Option, its 50-tick rolling mean (sd and range) and lag-1 autocorrelation. Council idea 33 says about +-1.5.

| Option | Half | mean | rolling-50 sd | rolling-50 range | residual lag-1 ACF |
|---|---|---|---|---|---|
| option_001 | in_sample | -0.45 | 1.10 | -3.73 to +1.48 | +0.900 |
| option_002 | in_sample | -1.68 | 3.21 | -8.17 to +3.20 | +0.947 |
| option_003 | in_sample | +1.90 | 3.26 | -3.59 to +8.76 | +0.971 |
| option_004 | in_sample | +0.60 | 2.02 | -2.11 to +4.75 | +0.909 |
| option_005 | in_sample | +1.51 | 3.02 | -4.62 to +5.94 | +0.951 |
| option_006 | held_out | +0.45 | 2.18 | -4.28 to +4.10 | +0.917 |
| option_007 | held_out | -0.54 | 1.42 | -2.93 to +2.71 | +0.902 |
| option_008 | held_out | -0.69 | 1.79 | -4.55 to +2.44 | +0.894 |
| option_009 | held_out | -0.19 | 1.13 | -3.88 to +1.52 | +0.882 |
| option_010 | held_out | +2.20 | 3.50 | -6.01 to +5.62 | +0.967 |

Calibration (for scale only: 5 Options a Half, so ticks within an Option are not independent): Live ticks bucketed by Fair value at t, against the share whose Option settled at 100.

| Half | FV bucket | ticks | Options | mean FV | share settled 100 |
|---|---|---|---|---|---|
| in_sample | 0-20 | 844 | 4 | 6.2 | 0.181 |
| in_sample | 20-40 | 625 | 5 | 29.4 | 0.632 |
| in_sample | 40-60 | 752 | 5 | 50.2 | 0.375 |
| in_sample | 60-80 | 150 | 3 | 67.0 | 0.333 |
| in_sample | 80-100 | 104 | 3 | 92.5 | 0.942 |
| held_out | 0-20 | 555 | 5 | 8.1 | 0.211 |
| held_out | 20-40 | 610 | 5 | 30.5 | 0.282 |
| held_out | 40-60 | 767 | 5 | 49.7 | 0.344 |
| held_out | 60-80 | 408 | 4 | 69.5 | 0.826 |
| held_out | 80-100 | 134 | 3 | 88.4 | 0.657 |

Delta per Lot = 100·φ(d) / (σ√τ) (Fair value at t). Option and Spot each have a limit of the same size (80 or 40), so a full-limit Option Position needs more Spot than the limit allows once delta > 1. Hedge cost per Lot held for the whole life, re-hedged every tick = half-spread 2 × (entry delta + sum |delta change| + last delta).

| Half | τ | ticks | median delta | p95 delta | max delta | share delta > 1 |
|---|---|---|---|---|---|---|
| in_sample | 1-1 | 5 | 0.000 | 0.000 | 0.00 | 0.000 |
| in_sample | 2-5 | 20 | 0.000 | 0.000 | 0.00 | 0.000 |
| in_sample | 6-20 | 75 | 0.000 | 0.348 | 0.45 | 0.000 |
| in_sample | 21-100 | 400 | 0.024 | 0.302 | 0.35 | 0.000 |
| in_sample | 101-500 | 1975 | 0.146 | 0.216 | 0.30 | 0.000 |
| held_out | 1-1 | 4 | 0.000 | 2.559 | 3.01 | 0.250 |
| held_out | 2-5 | 20 | 0.000 | 1.474 | 1.68 | 0.150 |
| held_out | 6-20 | 75 | 0.155 | 0.923 | 1.12 | 0.013 |
| held_out | 21-100 | 400 | 0.243 | 0.584 | 0.73 | 0.000 |
| held_out | 101-500 | 1975 | 0.156 | 0.252 | 0.31 | 0.000 |

Hedge cost per Lot held through the life: option_001 6.6; option_002 8.9; option_003 3.4; option_004 3.3; option_005 4.0; option_006 7.2; option_007 22.9; option_008 10.0; option_009 7.2; option_010 4.3

Council claims (§1); tolerances: lag-1 corr > 0.8 with |lag-0| < 0.1, σ within 1, RMSE within 0.5:

- Lag 1 (corr of Mid change with Fair value change 0.93 at lag 1, 0.006 at lag 0): Confirmed; pooled in_sample 0.962 at lag 1, +0.001 at lag 0, held_out 0.945 at lag 1, -0.004 at lag 0.
- σ about 12.5 (book σ = robust Spot sd, not raw 20): Confirmed; implied σ at t - 1 in_sample 12.5, held_out 12.6.
- Residual RMSE about 3.4: Confirmed; RMSE at t - 1 with the causal σ in_sample 3.56, held_out 3.22.

### Bots (ticket 05)

Bot orders on Live ticks only (the Bot file has volume nowhere else: 0 orders on pre, expiry, post and other-Half rows; 3 Live sides have volume 0 and are dropped). One price level per side per tick by the file's format (`bid_price_1` / `ask_price_1` only).

Bot price against the opposite level: share of orders whose price equals the opposite L1, L2, L3 (ask k for a Bot buy, bid k for a sell), or none.

| product | Half | buy orders | buy = L1 / L2 / L3 / none | sell orders | sell = L1 / L2 / L3 / none |
|---|---|---|---|---|---|
| BTC_SPOT | in_sample | 2498 | 0.000 / 0.000 / 1.000 / 0.000 | 2500 | 0.000 / 0.000 / 1.000 / 0.000 |
| option_001 | in_sample | 499 | 0.000 / 0.000 / 1.000 / 0.000 | 499 | 0.000 / 0.000 / 1.000 / 0.000 |
| option_002 | in_sample | 499 | 0.000 / 0.000 / 1.000 / 0.000 | 499 | 0.000 / 0.000 / 1.000 / 0.000 |
| option_003 | in_sample | 499 | 0.000 / 0.000 / 1.000 / 0.000 | 499 | 0.000 / 0.000 / 1.000 / 0.000 |
| option_004 | in_sample | 499 | 0.000 / 0.000 / 1.000 / 0.000 | 499 | 0.000 / 0.000 / 1.000 / 0.000 |
| option_005 | in_sample | 499 | 0.000 / 0.000 / 1.000 / 0.000 | 499 | 0.000 / 0.000 / 1.000 / 0.000 |
| Options pooled | in_sample | 2495 | 0.000 / 0.000 / 1.000 / 0.000 | 2495 | 0.000 / 0.000 / 1.000 / 0.000 |
| BTC_SPOT | held_out | 2498 | 0.000 / 0.000 / 1.000 / 0.000 | 2499 | 0.000 / 0.000 / 1.000 / 0.000 |
| option_006 | held_out | 499 | 0.000 / 0.000 / 1.000 / 0.000 | 499 | 0.000 / 0.000 / 1.000 / 0.000 |
| option_007 | held_out | 499 | 0.000 / 0.000 / 1.000 / 0.000 | 499 | 0.000 / 0.000 / 1.000 / 0.000 |
| option_008 | held_out | 499 | 0.000 / 0.000 / 1.000 / 0.000 | 499 | 0.000 / 0.000 / 1.000 / 0.000 |
| option_009 | held_out | 499 | 0.000 / 0.000 / 1.000 / 0.000 | 499 | 0.000 / 0.000 / 1.000 / 0.000 |
| option_010 | held_out | 498 | 0.000 / 0.000 / 1.000 / 0.000 | 498 | 0.000 / 0.000 / 1.000 / 0.000 |
| Options pooled | held_out | 2494 | 0.000 / 0.000 / 1.000 / 0.000 | 2494 | 0.000 / 0.000 / 1.000 / 0.000 |

Round 3 beside it (its own Halves, every order):

| product | Half | buy orders | buy = L1 / L2 / L3 / none | sell orders | sell = L1 / L2 / L3 / none |
|---|---|---|---|---|---|
| ANT | in_sample | 2113 | 0.050 / 0.018 / 0.003 / 0.929 | 2143 | 0.044 / 0.014 / 0.001 / 0.941 |
| ETF_AI_TRIO | in_sample | 2123 | 0.000 / 0.000 / 0.000 / 1.000 | 2144 | 0.000 / 0.000 / 0.000 / 1.000 |
| ETF_NVDA_PLUS | in_sample | 2094 | 0.053 / 0.016 / 0.003 / 0.928 | 2129 | 0.055 / 0.016 / 0.001 / 0.927 |
| GOOG | in_sample | 1066 | 0.055 / 0.018 / 0.005 / 0.922 | 1058 | 0.070 / 0.022 / 0.001 / 0.907 |
| NVDA | in_sample | 2087 | 0.050 / 0.014 / 0.001 / 0.935 | 2081 | 0.060 / 0.017 / 0.002 / 0.921 |
| pooled | in_sample | 9483 | 0.040 / 0.013 / 0.002 / 0.945 | 9555 | 0.043 / 0.013 / 0.001 / 0.943 |
| ANT | held_out | 1069 | 0.052 / 0.018 / 0.000 / 0.930 | 1070 | 0.053 / 0.017 / 0.004 / 0.926 |
| ETF_AI_TRIO | held_out | 2115 | 0.000 / 0.000 / 0.000 / 1.000 | 2127 | 0.000 / 0.000 / 0.000 / 1.000 |
| ETF_NVDA_PLUS | held_out | 2058 | 0.049 / 0.017 / 0.003 / 0.931 | 2103 | 0.051 / 0.016 / 0.002 / 0.931 |
| GOOG | held_out | 2115 | 0.049 / 0.023 / 0.002 / 0.926 | 2146 | 0.053 / 0.016 / 0.002 / 0.929 |
| NVDA | held_out | 2124 | 0.056 / 0.014 / 0.003 / 0.927 | 2140 | 0.059 / 0.013 / 0.004 / 0.924 |
| pooled | held_out | 9481 | 0.040 / 0.014 / 0.002 / 0.944 | 9586 | 0.042 / 0.012 / 0.002 / 0.944 |

Council §1.2:

- Bot price = opposite L3 on 100% of orders, Spot and Options: Confirmed; lowest share over every row 1.000.
- Round 3 about 0% at L3: Confirmed (pooled, at most 0.002); about 4% at opposite L1: Confirmed (pooled, per Half and side 0.040, 0.043, 0.040, 0.042).
- At most one Bot price level per side, product and tick: Confirmed by the file's format.
- Bot quantity not visible to the Trader: Confirmed by the state (order book, Positions, products and limit only; spec).

Bot quantity per order. Ramp = an order above 100 Lots (Option orders outside ramps stay 40-90). Moneyness by the Option's Mid on that tick.

| product | side | Half | orders | mean | sd | p1 / p5 / p50 / p95 / p99 | range | share 68-78 | share <= 22 | orders > 100 |
|---|---|---|---|---|---|---|---|---|---|---|
| BTC_SPOT | buy | in_sample | 2498 | 8.8 | 10.4 | 2 / 4 / 8 / 13 / 16 | 1-175 | 0.000 | 0.994 | 14 |
| BTC_SPOT | sell | in_sample | 2500 | 8.0 | 2.8 | 2 / 4 / 8 / 13 / 15 | 1-18 | 0.000 | 1.000 | 0 |
| option_001 | buy | in_sample | 499 | 68.2 | 8.3 | 49.98 / 55 / 68 / 82 / 88.02 | 43-96 | 0.419 | 0.000 | 0 |
| option_001 | sell | in_sample | 499 | 73.1 | 29.5 | 49.98 / 55 / 68 / 91 / 222.38 | 46-301 | 0.385 | 0.000 | 21 |
| option_002 | buy | in_sample | 499 | 75.0 | 28.6 | 49.98 / 55 / 69 / 134.8 / 218.04 | 47-246 | 0.387 | 0.000 | 33 |
| option_002 | sell | in_sample | 499 | 67.8 | 8.6 | 50.96 / 54 / 68 / 83 / 89 | 47-96 | 0.395 | 0.000 | 0 |
| option_003 | buy | in_sample | 499 | 68.7 | 8.5 | 48.98 / 56.9 / 68 / 84 / 89 | 45-92 | 0.397 | 0.000 | 0 |
| option_003 | sell | in_sample | 499 | 68.6 | 8.3 | 50 / 55 / 69 / 82.1 / 89 | 49-94 | 0.427 | 0.000 | 0 |
| option_004 | buy | in_sample | 499 | 76.5 | 37.7 | 49 / 55 / 69 / 114.3 / 282.02 | 46-318 | 0.409 | 0.000 | 27 |
| option_004 | sell | in_sample | 499 | 68.1 | 8.4 | 50 / 55.9 / 68 / 82 / 89 | 46-98 | 0.421 | 0.000 | 0 |
| option_005 | buy | in_sample | 499 | 68.6 | 8.1 | 49 / 55.9 / 68 / 83.1 / 87.02 | 46-95 | 0.429 | 0.000 | 0 |
| option_005 | sell | in_sample | 499 | 67.6 | 8.7 | 47.98 / 53 / 68 / 81 / 87 | 40-93 | 0.399 | 0.000 | 0 |
| Options pooled | buy | in_sample | 2495 | 71.4 | 22.4 | 49 / 55 / 68 / 85 / 197.06 | 43-318 | 0.408 | 0.000 | 60 |
| Options pooled | sell | in_sample | 2495 | 69.0 | 15.4 | 49 / 54 / 68 / 83 / 93.06 | 40-301 | 0.405 | 0.000 | 21 |
| Options out (Mid < 20) | buy | in_sample | 945 | 76.5 | 34.2 | 49 / 56 / 69 / 141 / 252.8 | 47-318 | 0.397 | 0.000 | 60 |
| Options out (Mid < 20) | sell | in_sample | 945 | 67.8 | 8.7 | 49 / 53 / 68 / 82 / 87.56 | 40-96 | 0.403 | 0.000 | 0 |
| Options near (20 <= Mid < 80) | buy | in_sample | 1443 | 68.4 | 8.3 | 49 / 55 / 68 / 82 / 88.58 | 43-96 | 0.416 | 0.000 | 0 |
| Options near (20 <= Mid < 80) | sell | in_sample | 1443 | 68.0 | 8.3 | 50 / 55 / 68 / 82 / 88 | 46-98 | 0.411 | 0.000 | 0 |
| Options in (Mid >= 80) | buy | in_sample | 107 | 67.1 | 8.1 | 51.06 / 54 / 67 / 81 / 85.88 | 50-88 | 0.402 | 0.000 | 0 |
| Options in (Mid >= 80) | sell | in_sample | 107 | 93.8 | 57.5 | 51.06 / 53.6 / 71 / 221.7 / 291.88 | 46-301 | 0.346 | 0.000 | 21 |
| BTC_SPOT | buy | held_out | 2498 | 8.8 | 10.2 | 2 / 4 / 8 / 13 / 17 | 1-160 | 0.000 | 0.994 | 16 |
| BTC_SPOT | sell | held_out | 2499 | 8.4 | 9.0 | 2 / 4 / 8 / 13 / 16 | 1-202 | 0.000 | 0.997 | 7 |
| option_006 | buy | held_out | 499 | 73.8 | 26.5 | 49 / 55 / 68 / 104.6 / 204.12 | 44-250 | 0.389 | 0.000 | 27 |
| option_006 | sell | held_out | 499 | 67.7 | 8.2 | 49 / 54 / 67 / 81 / 88.02 | 47-94 | 0.395 | 0.000 | 0 |
| option_007 | buy | held_out | 499 | 68.0 | 8.2 | 51 / 55 / 68 / 82 / 88 | 46-93 | 0.401 | 0.000 | 0 |
| option_007 | sell | held_out | 499 | 68.2 | 8.0 | 49 / 54.9 / 68 / 81 / 86 | 43-90 | 0.451 | 0.000 | 0 |
| option_008 | buy | held_out | 499 | 77.7 | 39.2 | 49 / 55 / 70 / 154.2 / 289 | 45-323 | 0.437 | 0.000 | 31 |
| option_008 | sell | held_out | 499 | 67.9 | 7.9 | 50 / 55 / 68 / 81 / 88.02 | 48-98 | 0.417 | 0.000 | 0 |
| option_009 | buy | held_out | 499 | 74.9 | 30.2 | 51 / 55 / 69 / 126.6 / 234.1 | 48-264 | 0.383 | 0.000 | 30 |
| option_009 | sell | held_out | 499 | 67.4 | 8.5 | 48.98 / 53 / 67 / 82 / 87.02 | 44-91 | 0.393 | 0.000 | 0 |
| option_010 | buy | held_out | 498 | 73.5 | 30.1 | 48 / 55 / 68.5 / 89 / 259.24 | 46-289 | 0.398 | 0.000 | 21 |
| option_010 | sell | held_out | 498 | 67.9 | 8.0 | 48.97 / 56 / 68 / 81.15 / 87 | 44-90 | 0.440 | 0.000 | 0 |
| Options pooled | buy | held_out | 2494 | 73.6 | 28.9 | 49 / 55 / 69 / 91 / 240.14 | 44-323 | 0.401 | 0.000 | 109 |
| Options pooled | sell | held_out | 2494 | 67.8 | 8.1 | 49 / 55 / 68 / 81 / 87 | 43-98 | 0.419 | 0.000 | 0 |
| Options out (Mid < 20) | buy | held_out | 558 | 79.4 | 38.8 | 48 / 55 / 69 / 174.15 / 254.44 | 46-289 | 0.375 | 0.000 | 54 |
| Options out (Mid < 20) | sell | held_out | 558 | 67.9 | 8.1 | 49 / 54.85 / 68 / 81 / 87 | 44-91 | 0.437 | 0.000 | 0 |
| Options near (20 <= Mid < 80) | buy | held_out | 1798 | 72.1 | 25.9 | 50 / 55 / 68 / 86 / 221.36 | 45-323 | 0.405 | 0.000 | 55 |
| Options near (20 <= Mid < 80) | sell | held_out | 1798 | 67.7 | 8.2 | 49 / 54.85 / 68 / 81 / 87.03 | 43-98 | 0.409 | 0.000 | 0 |
| Options in (Mid >= 80) | buy | held_out | 138 | 68.9 | 7.8 | 53.74 / 56 / 68.5 / 81 / 84.63 | 44-91 | 0.464 | 0.000 | 0 |
| Options in (Mid >= 80) | sell | held_out | 138 | 68.8 | 7.9 | 51.37 / 57.85 / 69 / 81.15 / 87.26 | 50-89 | 0.471 | 0.000 | 0 |

Council §1.2:

- Options about 68-78 Lots a side on every Live tick: Partly; pooled means 71.4, 69.0, 73.6, 67.8, but only 0.40-0.42 of orders fall in 68-78 (in-sample buy, sell; held-out buy, sell).
- About the same at all moneyness: Partly; bucket means 67.1-93.8, without ramp orders 67.1-68.9 (ramps land in whichever bucket the Option is in at the time).
- Spot mean about 9 a side: Confirmed (8.8, 8.0, 8.8, 8.4); normally 22 or fewer: Confirmed (share <= 22 at least 0.994); bursts 105-202: Confirmed (Spot orders above 30: 37, 105-202).

How predictable Bot quantity is from past ticks, per product and side over the Half's Live ticks in time order. ACF = autocorrelation of quantity at lags 1, 2, 5 (Options pooled: mean over the five Options). Errors of three estimates of the next order: previous quantity, causal running mean of all past orders (both causal), and the Half's own mean (not causal: the floor a constant estimate can reach, i.e. the sd). Each Option's first order has no causal estimate and is left out of every error. calm rows drop Spot Burst orders (> 30) and Option ramp orders (> 100), joining their neighbours.

| product | side | Half | orders | ACF 1 / 2 / 5 | RMSE previous | RMSE running mean | RMSE Half mean | MAE previous | MAE running mean | MAE Half mean |
|---|---|---|---|---|---|---|---|---|---|---|
| BTC_SPOT | buy | in_sample | 2498 | +0.799 / +0.671 / +0.246 | 6.6 | 10.4 | 10.4 | 3.4 | 3.0 | 3.1 |
| BTC_SPOT | sell | in_sample | 2500 | +0.012 / +0.010 / -0.011 | 3.9 | 2.8 | 2.8 | 3.1 | 2.2 | 2.2 |
| option_001 | buy | in_sample | 499 | -0.027 / +0.046 / +0.079 | 11.8 | 8.3 | 8.3 | 9.6 | 6.7 | 6.6 |
| option_001 | sell | in_sample | 499 | +0.854 / +0.790 / +0.633 | 16.0 | 29.6 | 29.5 | 10.2 | 11.8 | 12.9 |
| option_002 | buy | in_sample | 499 | +0.874 / +0.839 / +0.741 | 14.3 | 28.6 | 28.6 | 10.3 | 12.9 | 14.6 |
| option_002 | sell | in_sample | 499 | -0.011 / -0.006 / -0.064 | 12.3 | 8.7 | 8.6 | 9.8 | 7.0 | 7.0 |
| option_003 | buy | in_sample | 499 | -0.027 / -0.013 / +0.006 | 12.2 | 8.6 | 8.5 | 9.8 | 6.9 | 6.9 |
| option_003 | sell | in_sample | 499 | +0.028 / +0.056 / +0.002 | 11.6 | 8.4 | 8.3 | 9.4 | 6.7 | 6.7 |
| option_004 | buy | in_sample | 499 | +0.907 / +0.870 / +0.733 | 16.3 | 37.7 | 37.7 | 10.8 | 14.4 | 16.9 |
| option_004 | sell | in_sample | 499 | -0.014 / -0.050 / -0.029 | 11.9 | 8.4 | 8.4 | 9.3 | 6.8 | 6.7 |
| option_005 | buy | in_sample | 499 | -0.045 / +0.058 / +0.027 | 11.7 | 8.1 | 8.1 | 9.1 | 6.3 | 6.3 |
| option_005 | sell | in_sample | 499 | -0.033 / +0.059 / -0.039 | 12.6 | 8.8 | 8.7 | 10.1 | 7.0 | 7.0 |
| Options pooled | buy | in_sample | 2495 | +0.336 / +0.360 / +0.317 | 13.4 | 22.1 | 22.1 | 9.9 | 9.4 | 10.2 |
| Options pooled | sell | in_sample | 2495 | +0.165 / +0.170 / +0.100 | 13.0 | 15.3 | 15.2 | 9.8 | 7.9 | 8.1 |
| BTC_SPOT calm | buy | in_sample | 2484 | -0.022 / +0.014 / -0.008 | 4.0 | 2.8 | 2.8 | 3.2 | 2.2 | 2.2 |
| BTC_SPOT calm | sell | in_sample | 2500 | +0.012 / +0.010 / -0.011 | 3.9 | 2.8 | 2.8 | 3.1 | 2.2 | 2.2 |
| option_001 calm | buy | in_sample | 499 | -0.027 / +0.046 / +0.079 | 11.8 | 8.3 | 8.3 | 9.6 | 6.7 | 6.6 |
| option_001 calm | sell | in_sample | 478 | +0.036 / +0.003 / -0.058 | 11.5 | 8.4 | 8.3 | 9.3 | 6.6 | 6.6 |
| option_002 calm | buy | in_sample | 466 | +0.007 / +0.015 / -0.024 | 12.0 | 8.6 | 8.5 | 9.7 | 6.8 | 6.7 |
| option_002 calm | sell | in_sample | 499 | -0.011 / -0.006 / -0.064 | 12.3 | 8.7 | 8.6 | 9.8 | 7.0 | 7.0 |
| option_003 calm | buy | in_sample | 499 | -0.027 / -0.013 / +0.006 | 12.2 | 8.6 | 8.5 | 9.8 | 6.9 | 6.9 |
| option_003 calm | sell | in_sample | 499 | +0.028 / +0.056 / +0.002 | 11.6 | 8.4 | 8.3 | 9.4 | 6.7 | 6.7 |
| option_004 calm | buy | in_sample | 472 | -0.057 / +0.053 / -0.005 | 12.6 | 8.8 | 8.7 | 10.1 | 6.9 | 6.8 |
| option_004 calm | sell | in_sample | 499 | -0.014 / -0.050 / -0.029 | 11.9 | 8.4 | 8.4 | 9.3 | 6.8 | 6.7 |
| option_005 calm | buy | in_sample | 499 | -0.045 / +0.058 / +0.027 | 11.7 | 8.1 | 8.1 | 9.1 | 6.3 | 6.3 |
| option_005 calm | sell | in_sample | 499 | -0.033 / +0.059 / -0.039 | 12.6 | 8.8 | 8.7 | 10.1 | 7.0 | 7.0 |
| Options pooled calm | buy | in_sample | 2435 | -0.030 / +0.032 / +0.017 | 12.1 | 8.5 | 8.4 | 9.6 | 6.7 | 6.7 |
| Options pooled calm | sell | in_sample | 2474 | +0.001 / +0.012 / -0.038 | 12.0 | 8.5 | 8.5 | 9.6 | 6.8 | 6.8 |
| BTC_SPOT | buy | held_out | 2498 | +0.815 / +0.693 / +0.332 | 6.2 | 10.2 | 10.2 | 3.4 | 3.2 | 3.1 |
| BTC_SPOT | sell | held_out | 2499 | +0.765 / +0.646 / +0.243 | 6.2 | 9.0 | 9.0 | 3.3 | 2.8 | 2.8 |
| option_006 | buy | held_out | 499 | +0.867 / +0.806 / +0.678 | 13.7 | 26.6 | 26.5 | 9.7 | 11.9 | 13.2 |
| option_006 | sell | held_out | 499 | +0.020 / -0.004 / -0.051 | 11.5 | 8.3 | 8.2 | 9.0 | 6.6 | 6.6 |
| option_007 | buy | held_out | 499 | -0.016 / +0.003 / +0.038 | 11.7 | 8.3 | 8.2 | 9.3 | 6.6 | 6.6 |
| option_007 | sell | held_out | 499 | +0.012 / +0.022 / -0.010 | 11.2 | 8.0 | 8.0 | 9.2 | 6.3 | 6.3 |
| option_008 | buy | held_out | 499 | +0.910 / +0.873 / +0.754 | 16.6 | 39.3 | 39.2 | 10.1 | 15.2 | 18.1 |
| option_008 | sell | held_out | 499 | -0.064 / +0.043 / -0.044 | 11.5 | 8.0 | 7.9 | 9.0 | 6.3 | 6.2 |
| option_009 | buy | held_out | 499 | +0.870 / +0.843 / +0.734 | 15.4 | 30.3 | 30.2 | 10.3 | 13.0 | 14.7 |
| option_009 | sell | held_out | 499 | +0.011 / -0.026 / -0.024 | 12.0 | 8.6 | 8.5 | 9.8 | 6.9 | 6.8 |
| option_010 | buy | held_out | 498 | +0.867 / +0.804 / +0.629 | 15.5 | 30.1 | 30.1 | 10.1 | 11.6 | 12.8 |
| option_010 | sell | held_out | 498 | -0.008 / -0.088 / -0.068 | 11.4 | 8.1 | 8.0 | 9.0 | 6.5 | 6.4 |
| Options pooled | buy | held_out | 2494 | +0.700 / +0.666 / +0.567 | 14.7 | 28.8 | 28.7 | 9.9 | 11.7 | 13.1 |
| Options pooled | sell | held_out | 2494 | -0.006 / -0.011 / -0.039 | 11.5 | 8.2 | 8.1 | 9.2 | 6.5 | 6.5 |
| BTC_SPOT calm | buy | held_out | 2482 | +0.004 / +0.010 / -0.003 | 4.0 | 2.8 | 2.8 | 3.1 | 2.2 | 2.2 |
| BTC_SPOT calm | sell | held_out | 2492 | +0.010 / -0.017 / +0.012 | 4.0 | 2.8 | 2.8 | 3.1 | 2.2 | 2.2 |
| option_006 calm | buy | held_out | 472 | +0.037 / -0.043 / +0.013 | 11.7 | 8.5 | 8.5 | 9.3 | 6.7 | 6.7 |
| option_006 calm | sell | held_out | 499 | +0.020 / -0.004 / -0.051 | 11.5 | 8.3 | 8.2 | 9.0 | 6.6 | 6.6 |
| option_007 calm | buy | held_out | 499 | -0.016 / +0.003 / +0.038 | 11.7 | 8.3 | 8.2 | 9.3 | 6.6 | 6.6 |
| option_007 calm | sell | held_out | 499 | +0.012 / +0.022 / -0.010 | 11.2 | 8.0 | 8.0 | 9.2 | 6.3 | 6.3 |
| option_008 calm | buy | held_out | 468 | +0.048 / +0.012 / +0.032 | 11.6 | 8.5 | 8.4 | 9.2 | 6.7 | 6.6 |
| option_008 calm | sell | held_out | 499 | -0.064 / +0.043 / -0.044 | 11.5 | 8.0 | 7.9 | 9.0 | 6.3 | 6.2 |
| option_009 calm | buy | held_out | 469 | -0.046 / +0.043 / -0.055 | 12.1 | 8.5 | 8.4 | 9.4 | 6.7 | 6.7 |
| option_009 calm | sell | held_out | 499 | +0.011 / -0.026 / -0.024 | 12.0 | 8.6 | 8.5 | 9.8 | 6.9 | 6.8 |
| option_010 calm | buy | held_out | 477 | +0.034 / -0.052 / +0.027 | 11.6 | 8.4 | 8.4 | 9.3 | 6.6 | 6.6 |
| option_010 calm | sell | held_out | 498 | -0.008 / -0.088 / -0.068 | 11.4 | 8.1 | 8.0 | 9.0 | 6.5 | 6.4 |
| Options pooled calm | buy | held_out | 2385 | +0.011 / -0.008 / +0.011 | 11.7 | 8.4 | 8.4 | 9.3 | 6.7 | 6.6 |
| Options pooled calm | sell | held_out | 2494 | -0.006 / -0.011 / -0.039 | 11.5 | 8.2 | 8.1 | 9.2 | 6.5 | 6.5 |

Ideas 8, 13, 14 (learning Bot quantity) are Strategy-phase; the rows above are what learning can buy: the gap between the causal errors and the Half-mean floor.

Bot prices against Fair value (Options: Fair value at t; Spot: its Mid). Edge at Lk = side × (opposite Lk price - Fair value): what a Quote of ours resting at that level earns per Lot when the Bot fills it (the Bot's own price is L3). Findings' t treats orders as independent; ramps make them autocorrelated, so t overstates. A Penny Quote sits 1 inside L1, so its Edge is the L1 Edge - 1. Options without Fair value (each Half's first ~20 ticks) are left out.

| product | side | Half | orders | Edge L1 mean (share > 0) | Edge L2 mean (share > 0) | Edge L3 mean (share > 0) | Edge L3 p5 / p95 | Bot price - Mid mean |
|---|---|---|---|---|---|---|---|---|
| BTC_SPOT | buy | in_sample | 2498 | +2.00 (1.000) | +4.00 (1.000) | +6.00 (1.000) | +6.0 / +6.0 | +6.00 |
| BTC_SPOT | sell | in_sample | 2500 | +2.00 (1.000) | +4.00 (1.000) | +6.00 (1.000) | +6.0 / +6.0 | +6.00 |
| option_001 | buy | in_sample | 479 | +5.58 (0.931) | +8.52 (0.958) | +12.08 (0.971) | +2.3 / +20.1 | +12.62 |
| option_001 | sell | in_sample | 479 | +6.65 (0.983) | +9.98 (0.996) | +14.27 (1.000) | +7.4 / +22.9 | +13.73 |
| option_002 | buy | in_sample | 499 | +4.32 (0.810) | +7.63 (0.926) | +11.89 (0.976) | +1.8 / +20.2 | +13.67 |
| option_002 | sell | in_sample | 499 | +7.88 (0.938) | +10.73 (0.958) | +14.23 (0.988) | +1.9 / +24.8 | +12.45 |
| option_003 | buy | in_sample | 499 | +7.61 (0.982) | +10.85 (0.998) | +15.10 (1.000) | +8.3 / +23.2 | +13.10 |
| option_003 | sell | in_sample | 499 | +3.61 (0.691) | +6.21 (0.721) | +9.27 (0.802) | -1.0 / +19.7 | +11.27 |
| option_004 | buy | in_sample | 499 | +6.06 (0.972) | +9.51 (0.986) | +13.77 (0.988) | +6.9 / +20.9 | +13.08 |
| option_004 | sell | in_sample | 499 | +4.67 (0.766) | +7.40 (0.798) | +10.85 (0.856) | -0.9 / +21.4 | +11.54 |
| option_005 | buy | in_sample | 499 | +6.87 (0.968) | +10.08 (0.992) | +14.29 (1.000) | +7.6 / +19.7 | +12.68 |
| option_005 | sell | in_sample | 499 | +3.66 (0.703) | +5.74 (0.752) | +8.07 (0.800) | -1.0 / +18.7 | +9.68 |
| Options pooled | buy | in_sample | 2475 | +6.09 (0.933) | +9.32 (0.972) | +13.44 (0.987) | +5.2 / +20.7 | +13.03 |
| Options pooled | sell | in_sample | 2475 | +5.28 (0.815) | +7.99 (0.844) | +11.31 (0.888) | -1.0 / +21.7 | +11.72 |
| Options out (Mid < 20) | buy | in_sample | 945 | +6.11 (0.899) | +9.50 (0.967) | +13.86 (0.995) | +5.7 / +22.2 | +12.36 |
| Options out (Mid < 20) | sell | in_sample | 945 | +3.11 (0.533) | +4.81 (0.594) | +6.47 (0.708) | -1.0 / +20.4 | +7.97 |
| Options near (20 <= Mid < 80) | buy | in_sample | 1423 | +6.18 (0.970) | +9.45 (0.992) | +13.61 (0.996) | +6.4 / +20.2 | +13.92 |
| Options near (20 <= Mid < 80) | sell | in_sample | 1423 | +6.82 (0.994) | +10.01 (1.000) | +14.10 (1.000) | +7.7 / +22.3 | +13.78 |
| Options in (Mid >= 80) | buy | in_sample | 107 | +4.68 (0.720) | +6.15 (0.748) | +7.44 (0.794) | -1.0 / +18.7 | +7.14 |
| Options in (Mid >= 80) | sell | in_sample | 107 | +4.08 (0.925) | +9.28 (0.972) | +17.08 (0.991) | +5.4 / +77.3 | +17.37 |
| BTC_SPOT | buy | held_out | 2498 | +2.00 (1.000) | +4.00 (1.000) | +6.00 (1.000) | +6.0 / +6.0 | +6.00 |
| BTC_SPOT | sell | held_out | 2499 | +2.00 (1.000) | +4.00 (1.000) | +6.00 (1.000) | +6.0 / +6.0 | +6.00 |
| option_006 | buy | held_out | 479 | +6.43 (0.942) | +9.75 (0.969) | +14.05 (0.973) | +5.6 / +23.3 | +13.69 |
| option_006 | sell | held_out | 479 | +5.71 (0.875) | +8.94 (0.927) | +12.99 (0.958) | +0.6 / +21.1 | +13.35 |
| option_007 | buy | held_out | 499 | +5.83 (0.936) | +9.07 (0.960) | +13.04 (0.988) | +2.8 / +20.7 | +13.54 |
| option_007 | sell | held_out | 499 | +6.84 (0.992) | +10.26 (0.994) | +14.56 (0.994) | +7.3 / +26.0 | +14.05 |
| option_008 | buy | held_out | 499 | +5.66 (0.930) | +9.07 (0.972) | +13.26 (0.980) | +5.4 / +21.8 | +14.05 |
| option_008 | sell | held_out | 499 | +7.23 (0.966) | +10.72 (0.990) | +15.16 (0.996) | +7.0 / +23.1 | +14.38 |
| option_009 | buy | held_out | 499 | +6.33 (0.964) | +9.83 (0.988) | +14.31 (0.996) | +6.9 / +23.7 | +14.40 |
| option_009 | sell | held_out | 499 | +6.51 (0.964) | +9.80 (0.980) | +13.88 (0.992) | +5.2 / +22.1 | +13.79 |
| option_010 | buy | held_out | 498 | +7.35 (0.956) | +10.58 (0.990) | +14.85 (1.000) | +7.8 / +22.1 | +12.55 |
| option_010 | sell | held_out | 498 | +2.76 (0.576) | +4.90 (0.639) | +7.31 (0.679) | -1.0 / +20.0 | +9.60 |
| Options pooled | buy | held_out | 2474 | +6.32 (0.945) | +9.66 (0.976) | +13.90 (0.987) | +5.5 / +22.3 | +13.65 |
| Options pooled | sell | held_out | 2474 | +5.81 (0.875) | +8.93 (0.906) | +12.78 (0.924) | -0.6 / +22.2 | +13.03 |
| Options out (Mid < 20) | buy | held_out | 558 | +6.60 (0.937) | +10.08 (0.977) | +14.80 (0.993) | +7.8 / +22.4 | +13.07 |
| Options out (Mid < 20) | sell | held_out | 558 | +3.14 (0.588) | +5.07 (0.627) | +6.99 (0.674) | -1.0 / +19.6 | +8.72 |
| Options near (20 <= Mid < 80) | buy | held_out | 1778 | +6.27 (0.958) | +9.65 (0.988) | +13.89 (0.996) | +6.3 / +22.4 | +14.13 |
| Options near (20 <= Mid < 80) | sell | held_out | 1778 | +6.73 (0.965) | +10.10 (0.990) | +14.30 (0.998) | +6.5 / +22.6 | +14.06 |
| Options in (Mid >= 80) | buy | held_out | 138 | +5.89 (0.812) | +8.06 (0.819) | +10.34 (0.855) | -1.0 / +21.4 | +9.76 |
| Options in (Mid >= 80) | sell | held_out | 138 | +4.74 (0.870) | +9.46 (0.942) | +16.59 (0.971) | +6.2 / +27.0 | +17.17 |

Spot's book is always L1 / L2 / L3 at Mid ± 2 / 4 / 6, so its Edge per level is fixed.

Option Bot flow over the last 35 Live ticks before each Expiry (by position) against Settlement. Net = Bot buy - sell Lots; the flow calls 100 when net > 0. Ramp ticks = ticks with an order above 100 on that side. Large = any ramp tick in the window (the council's 'large one-sided flow'). Fair value at the window's first tick (calls 100 above 50) beside it as the baseline.

| Option | Half | buy Lots | sell Lots | net | buy / sell ramp ticks | Settlement | flow right | FV at start | FV right |
|---|---|---|---|---|---|---|---|---|---|
| option_001 | in_sample | 2380 | 4830 | -2450 | 0 / 17 | 100 | no | 94.3 | yes |
| option_002 | in_sample | 5549 | 2411 | +3138 | 29 / 0 | 100 | yes | 1.9 | no |
| option_003 | in_sample | 2470 | 2489 | -19 | 0 / 0 | 0 | yes | 0.0 | yes |
| option_004 | in_sample | 6307 | 2363 | +3944 | 24 / 0 | 0 | no | 0.4 | yes |
| option_005 | in_sample | 2367 | 2359 | +8 | 0 / 0 | 0 | no | 0.0 | yes |
| option_006 | held_out | 4700 | 2374 | +2326 | 19 / 0 | 100 | yes | 1.6 | no |
| option_007 | held_out | 2492 | 2495 | -3 | 0 / 0 | 0 | yes | 92.0 | no |
| option_008 | held_out | 6539 | 2344 | +4195 | 25 / 0 | 100 | yes | 22.6 | no |
| option_009 | held_out | 5478 | 2357 | +3121 | 24 / 0 | 0 | no | 44.9 | yes |
| option_010 | held_out | 5154 | 2368 | +2786 | 21 / 0 | 0 | no | 0.0 | yes |

Council §1.2, large one-sided Option Bot flow ~35 ticks before Expiry right in 3 of 6: Partly over both Halves (3 right of 7 windows with a ramp). Per Half: in_sample 1 right of 3 with a ramp, Fair value right in 4 of 5; held_out 2 right of 4 with a ramp, Fair value right in 2 of 5. Too few Options a Half to test.

### Option Level-choice Ceilings (ticket 06)

Edge in price units x Lots against the reference (Fair value at t, or the Option's Mid), Live ticks with a Fair value only (each Half's first ~20 ticks have none). Each Option starts flat at listing; its Position never carries to the next. Ceiling: every Bot Lot at the Bot's own price (the opposite L3) with positive Edge, no limit or priority (story 32; book Takes are ticket 10's Take Ceiling). Rows with ref = mid measure the same quantities against the Option's Mid instead of Fair value. Feasible Ceiling (FC): backward induction over the Position, per tick and side one Level choice among Penny, Skip-1, Skip-2, Clear-1, Clear-2 with any size, Bot quantity known, the book's untaken volume ahead at each price, Takes first (in whichever order fits), Bot BUY before Bot SELL, the limit Fill by Fill. Greedy: per tick the pair with the most expected Edge this tick from the causal running-mean Bot quantity (pooled over the Half's Options), a side Quoting only at positive Edge per Lot. Fixed rules: the same Level choice both sides every tick, sized to the room (Clear-k falls back to Skip-k where its Takes don't fit). Oversized orders (sized past the room at submission, clipped by the engine: mild rule risk) count in the headline columns; `w/o` keeps every side's orders within the room at submission. FC w/o is computed against Fair value only. capture = Edge / FC.

| Option | Half | ref | limit | ticks | Ceiling | FC | FC w/o | greedy | greedy w/o | Penny | Penny w/o | Skip-1 | Clear-1 | Clear-2 | greedy capture | Penny capture | FC / Ceiling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| option_001 | in_sample | fv | 80 | 479 | 893,786 | 483,749 | 439,932 | 452,160 | 398,118 | 329,427 | 324,382 | 368,107 | 407,287 | 280,179 | 93.5% | 68.1% | 54.1% |
| option_001 | in_sample | fv | 40 | 479 | 893,786 | 438,587 | 316,255 | 404,525 | 292,256 | 320,439 | 195,880 | 358,178 | 381,938 | 157,088 | 92.2% | 73.1% | 49.1% |
| option_001 | in_sample | mid | 80 | 479 | 890,852 | 470,333 | - | 452,052 | 410,302 | 329,164 | 323,513 | 367,906 | 407,155 | 279,862 | 96.1% | 70.0% | 52.8% |
| option_001 | in_sample | mid | 40 | 479 | 890,852 | 431,505 | - | 405,742 | 302,906 | 319,626 | 195,880 | 357,994 | 381,480 | 157,031 | 94.0% | 74.1% | 48.4% |
| option_002 | in_sample | fv | 80 | 499 | 940,598 | 518,686 | 472,188 | 446,082 | 367,892 | 342,913 | 337,366 | 380,534 | 421,492 | 292,826 | 86.0% | 66.1% | 55.1% |
| option_002 | in_sample | fv | 40 | 499 | 940,598 | 470,676 | 334,421 | 399,890 | 277,718 | 332,543 | 203,720 | 371,557 | 392,317 | 181,730 | 85.0% | 70.7% | 50.0% |
| option_002 | in_sample | mid | 80 | 499 | 928,654 | 494,485 | - | 472,706 | 431,630 | 342,252 | 336,486 | 381,716 | 422,386 | 293,219 | 95.6% | 69.2% | 53.2% |
| option_002 | in_sample | mid | 40 | 499 | 928,654 | 456,612 | - | 425,842 | 315,463 | 332,072 | 203,720 | 372,515 | 393,310 | 181,621 | 93.3% | 72.7% | 49.2% |
| option_003 | in_sample | fv | 80 | 499 | 841,149 | 439,390 | 409,295 | 380,639 | 309,270 | 313,011 | 306,151 | 353,590 | 389,221 | 274,025 | 86.6% | 71.2% | 52.2% |
| option_003 | in_sample | fv | 40 | 499 | 841,149 | 409,492 | 296,230 | 350,805 | 234,422 | 302,489 | 184,000 | 343,617 | 362,186 | 155,440 | 85.7% | 73.9% | 48.7% |
| option_003 | in_sample | mid | 80 | 499 | 834,672 | 430,668 | - | 416,669 | 390,356 | 312,682 | 306,282 | 354,014 | 389,611 | 274,672 | 96.7% | 72.6% | 51.6% |
| option_003 | in_sample | mid | 40 | 499 | 834,672 | 403,908 | - | 381,570 | 287,200 | 302,597 | 184,000 | 344,445 | 362,642 | 155,614 | 94.5% | 74.9% | 48.4% |
| option_004 | in_sample | fv | 80 | 499 | 909,402 | 490,155 | 441,919 | 440,722 | 367,864 | 295,226 | 290,141 | 352,047 | 393,470 | 298,021 | 89.9% | 60.2% | 53.9% |
| option_004 | in_sample | fv | 40 | 499 | 909,402 | 437,744 | 306,593 | 386,067 | 258,752 | 285,633 | 174,160 | 342,782 | 365,578 | 171,122 | 88.2% | 65.3% | 48.1% |
| option_004 | in_sample | mid | 80 | 499 | 876,384 | 458,492 | - | 440,924 | 395,550 | 295,512 | 290,338 | 351,162 | 393,244 | 298,896 | 96.2% | 64.5% | 52.3% |
| option_004 | in_sample | mid | 40 | 499 | 876,384 | 422,718 | - | 387,980 | 285,820 | 285,995 | 174,160 | 342,460 | 365,680 | 173,454 | 91.8% | 67.7% | 48.2% |
| option_005 | in_sample | fv | 80 | 499 | 769,569 | 395,114 | 371,026 | 348,637 | 280,566 | 288,366 | 282,267 | 322,413 | 355,046 | 231,663 | 88.2% | 73.0% | 51.3% |
| option_005 | in_sample | fv | 40 | 499 | 769,569 | 370,334 | 271,639 | 321,847 | 213,819 | 278,515 | 170,360 | 313,313 | 327,864 | 137,986 | 86.9% | 75.2% | 48.1% |
| option_005 | in_sample | mid | 80 | 499 | 761,418 | 387,180 | - | 374,146 | 352,496 | 288,500 | 282,235 | 322,168 | 354,818 | 231,690 | 96.6% | 74.5% | 50.8% |
| option_005 | in_sample | mid | 40 | 499 | 761,418 | 366,392 | - | 345,004 | 261,746 | 278,502 | 170,360 | 312,810 | 327,579 | 137,783 | 94.2% | 76.0% | 48.1% |
| pooled | in_sample | fv | 80 | 2475 | 4,354,505 | 2,327,094 | 2,134,359 | 2,068,239 | 1,723,711 | 1,568,942 | 1,540,307 | 1,776,691 | 1,966,516 | 1,376,715 | 88.9% | 67.4% | 53.4% |
| pooled | in_sample | fv | 40 | 2475 | 4,354,505 | 2,126,834 | 1,525,138 | 1,863,133 | 1,276,966 | 1,519,618 | 928,120 | 1,729,447 | 1,829,883 | 803,367 | 87.6% | 71.4% | 48.8% |
| pooled | in_sample | mid | 80 | 2475 | 4,291,980 | 2,241,158 | - | 2,156,497 | 1,980,334 | 1,568,109 | 1,538,853 | 1,776,965 | 1,967,214 | 1,378,339 | 96.2% | 70.0% | 52.2% |
| pooled | in_sample | mid | 40 | 2475 | 4,291,980 | 2,081,134 | - | 1,946,139 | 1,453,134 | 1,518,792 | 928,120 | 1,730,224 | 1,830,690 | 805,504 | 93.5% | 73.0% | 48.5% |
| option_006 | held_out | fv | 80 | 479 | 927,372 | 518,794 | 463,216 | 455,370 | 379,697 | 330,808 | 324,250 | 372,509 | 415,422 | 301,411 | 87.8% | 63.8% | 55.9% |
| option_006 | held_out | fv | 40 | 479 | 927,372 | 463,980 | 323,651 | 401,447 | 280,629 | 318,630 | 194,440 | 361,198 | 384,165 | 168,074 | 86.5% | 68.7% | 50.0% |
| option_006 | held_out | mid | 80 | 479 | 904,740 | 487,700 | - | 463,470 | 415,756 | 327,638 | 321,388 | 368,408 | 411,250 | 299,025 | 95.0% | 67.2% | 53.9% |
| option_006 | held_out | mid | 40 | 479 | 904,740 | 446,977 | - | 411,725 | 304,248 | 316,842 | 194,440 | 358,009 | 382,623 | 166,977 | 92.1% | 70.9% | 49.4% |
| option_007 | held_out | fv | 80 | 499 | 938,908 | 527,045 | 479,604 | 490,568 | 430,129 | 356,806 | 350,417 | 397,406 | 442,641 | 309,834 | 93.1% | 67.7% | 56.1% |
| option_007 | held_out | fv | 40 | 499 | 938,908 | 477,967 | 345,344 | 432,811 | 311,217 | 345,809 | 212,960 | 387,719 | 414,632 | 173,273 | 90.6% | 72.4% | 50.9% |
| option_007 | held_out | mid | 80 | 499 | 936,282 | 503,306 | - | 484,430 | 445,294 | 357,998 | 352,300 | 399,366 | 444,766 | 311,351 | 96.2% | 71.1% | 53.8% |
| option_007 | held_out | mid | 40 | 499 | 936,282 | 465,440 | - | 437,676 | 329,142 | 347,918 | 212,960 | 390,890 | 417,062 | 174,079 | 94.0% | 74.8% | 49.7% |
| option_008 | held_out | fv | 80 | 499 | 1,031,575 | 568,039 | 510,120 | 518,694 | 438,327 | 368,172 | 363,312 | 416,778 | 463,303 | 318,298 | 91.3% | 64.8% | 55.1% |
| option_008 | held_out | fv | 40 | 499 | 1,031,575 | 509,872 | 361,610 | 458,378 | 326,748 | 358,827 | 217,400 | 409,161 | 435,584 | 187,905 | 89.9% | 70.4% | 49.4% |
| option_008 | held_out | mid | 80 | 499 | 1,033,452 | 544,638 | - | 516,483 | 472,816 | 367,380 | 362,362 | 415,180 | 462,101 | 315,948 | 94.8% | 67.5% | 52.7% |
| option_008 | held_out | mid | 40 | 499 | 1,033,452 | 498,729 | - | 464,500 | 345,631 | 358,162 | 217,400 | 407,856 | 435,175 | 186,380 | 93.1% | 71.8% | 48.3% |
| option_009 | held_out | fv | 80 | 499 | 1,020,480 | 557,219 | 495,150 | 510,107 | 440,010 | 363,006 | 357,270 | 406,383 | 453,542 | 324,060 | 91.5% | 65.1% | 54.6% |
| option_009 | held_out | fv | 40 | 499 | 1,020,480 | 495,074 | 352,053 | 442,663 | 316,335 | 353,150 | 216,440 | 397,472 | 424,242 | 193,834 | 89.4% | 71.3% | 48.5% |
| option_009 | held_out | mid | 80 | 499 | 1,016,236 | 536,004 | - | 506,893 | 454,720 | 363,558 | 357,708 | 406,122 | 453,386 | 324,049 | 94.6% | 67.8% | 52.7% |
| option_009 | held_out | mid | 40 | 499 | 1,016,236 | 484,724 | - | 443,009 | 332,413 | 353,258 | 216,440 | 397,780 | 424,396 | 194,207 | 91.4% | 72.9% | 47.7% |
| option_010 | held_out | fv | 80 | 498 | 795,945 | 400,854 | 367,888 | 326,059 | 243,979 | 272,047 | 267,179 | 310,444 | 343,207 | 247,276 | 81.3% | 67.9% | 50.4% |
| option_010 | held_out | fv | 40 | 498 | 795,945 | 368,409 | 266,963 | 304,233 | 187,274 | 263,599 | 161,480 | 303,091 | 322,272 | 144,150 | 82.6% | 71.6% | 46.3% |
| option_010 | held_out | mid | 80 | 498 | 775,098 | 391,893 | - | 374,928 | 346,144 | 272,170 | 267,358 | 310,638 | 343,150 | 248,042 | 95.7% | 69.5% | 50.6% |
| option_010 | held_out | mid | 40 | 498 | 775,098 | 364,424 | - | 336,320 | 254,808 | 263,726 | 161,480 | 303,169 | 322,318 | 143,982 | 92.3% | 72.4% | 47.0% |
| pooled | held_out | fv | 80 | 2474 | 4,714,281 | 2,571,950 | 2,315,979 | 2,300,798 | 1,932,142 | 1,690,838 | 1,662,427 | 1,903,521 | 2,118,116 | 1,500,878 | 89.5% | 65.7% | 54.6% |
| pooled | held_out | fv | 40 | 2474 | 4,714,281 | 2,315,302 | 1,649,619 | 2,039,532 | 1,422,202 | 1,640,015 | 1,002,720 | 1,858,640 | 1,980,896 | 867,236 | 88.1% | 70.8% | 49.1% |
| pooled | held_out | mid | 80 | 2474 | 4,665,808 | 2,463,541 | - | 2,346,203 | 2,134,730 | 1,688,744 | 1,661,116 | 1,899,714 | 2,114,654 | 1,498,416 | 95.2% | 68.5% | 52.8% |
| pooled | held_out | mid | 40 | 2474 | 4,665,808 | 2,260,294 | - | 2,093,230 | 1,566,242 | 1,639,907 | 1,002,720 | 1,857,704 | 1,981,573 | 865,626 | 92.6% | 72.6% | 48.4% |

Fixed rules without oversized orders (Edge):

| Half | ref | limit | Penny w/o | Skip-1 w/o | Clear-1 w/o | Clear-2 w/o |
|---|---|---|---|---|---|---|
| in_sample | fv | 80 | 1,540,307 | 1,761,855 | 1,613,413 | -655,349 |
| in_sample | fv | 40 | 928,120 | 1,458,037 | 140,336 | 419,254 |
| in_sample | mid | 80 | 1,538,853 | 1,762,049 | 1,614,458 | -655,115 |
| in_sample | mid | 40 | 928,120 | 1,458,242 | 140,450 | 420,206 |
| held_out | fv | 80 | 1,662,427 | 1,886,716 | 1,746,535 | -461,239 |
| held_out | fv | 40 | 1,002,720 | 1,569,520 | 151,450 | 445,532 |
| held_out | mid | 80 | 1,661,116 | 1,885,004 | 1,746,406 | -464,330 |
| held_out | mid | 40 | 1,002,720 | 1,571,448 | 151,450 | 444,252 |

Feasible Ceiling by Level choice used (pooled, oversized orders allowed): Edge of each side's Quote plus its own Clear Takes; share of the FC.

| Half | ref | limit | side | Penny | Skip-1 | Skip-2 | Clear-1 | Clear-2 |
|---|---|---|---|---|---|---|---|---|
| in_sample | fv | 80 | sell | 228,256 (9.8%) | 21,099 (0.9%) | 3,438 (0.1%) | 638,027 (27.4%) | 361,899 (15.6%) |
| in_sample | fv | 80 | buy | 239,383 (10.3%) | 40,410 (1.7%) | 2,751 (0.1%) | 555,897 (23.9%) | 235,935 (10.1%) |
| in_sample | fv | 40 | sell | 211,485 (9.9%) | 97,654 (4.6%) | 47,711 (2.2%) | 596,825 (28.1%) | 212,888 (10.0%) |
| in_sample | fv | 40 | buy | 170,391 (8.0%) | 186,883 (8.8%) | 18,561 (0.9%) | 490,496 (23.1%) | 93,941 (4.4%) |
| in_sample | mid | 80 | sell | 153,000 (6.8%) | 39,862 (1.8%) | 2,912 (0.1%) | 657,886 (29.4%) | 325,479 (14.5%) |
| in_sample | mid | 80 | buy | 150,654 (6.7%) | 78,558 (3.5%) | 2,022 (0.1%) | 590,042 (26.3%) | 240,742 (10.7%) |
| in_sample | mid | 40 | sell | 152,006 (7.3%) | 120,346 (5.8%) | 37,773 (1.8%) | 608,972 (29.3%) | 185,160 (8.9%) |
| in_sample | mid | 40 | buy | 115,552 (5.6%) | 218,374 (10.5%) | 17,237 (0.8%) | 526,448 (25.3%) | 99,267 (4.8%) |
| held_out | fv | 80 | sell | 253,937 (9.9%) | 24,854 (1.0%) | 20,179 (0.8%) | 631,004 (24.5%) | 443,488 (17.2%) |
| held_out | fv | 80 | buy | 248,643 (9.7%) | 34,193 (1.3%) | 994 (0.0%) | 626,559 (24.4%) | 288,098 (11.2%) |
| held_out | fv | 40 | sell | 204,965 (8.9%) | 106,610 (4.6%) | 85,729 (3.7%) | 625,823 (27.0%) | 221,173 (9.6%) |
| held_out | fv | 40 | buy | 176,836 (7.6%) | 193,081 (8.3%) | 5,975 (0.3%) | 570,185 (24.6%) | 124,925 (5.4%) |
| held_out | mid | 80 | sell | 148,532 (6.0%) | 46,276 (1.9%) | 9,092 (0.4%) | 667,996 (27.1%) | 416,058 (16.9%) |
| held_out | mid | 80 | buy | 146,056 (5.9%) | 73,743 (3.0%) | 0 (0.0%) | 671,974 (27.3%) | 283,812 (11.5%) |
| held_out | mid | 40 | sell | 129,344 (5.7%) | 125,874 (5.6%) | 76,307 (3.4%) | 648,772 (28.7%) | 197,178 (8.7%) |
| held_out | mid | 40 | buy | 104,502 (4.6%) | 203,771 (9.0%) | 6,246 (0.3%) | 630,044 (27.9%) | 138,255 (6.1%) |

Start-of-tick Position (Fair value, oversized orders allowed). myopic(p) = the sum over ticks of the best one-tick Edge from start Position p, as if the Position were reset to p for free every tick; free reset = the same from the best p of each tick, an upper bound on any start-of-tick Position policy. FC with reset = the FC when the Trader may also Take at L1 at the start of each tick to move its Position (an upper bound: those Takes don't remove the L1 volume they take, so a Clear or Skip-1 may count it again). FC buys / sells first: Clear's Takes always listed in that order, against the FC's choice of order each tick (idea 21).

| Half | limit | FC | free reset | best constant p | myopic(best p) | myopic(0) | FC path start p mean / p10 / p50 / p90 | FC with reset | reset Take Edge | FC buys first | FC sells first |
|---|---|---|---|---|---|---|---|---|---|---|---|
| in_sample | 80 | 2,327,094 | 2,561,353 | +25 | 2,453,501 | 2,423,010 | +28.6 / -11 / +30 / +68 | 2,341,117 | -4,583 | 2,318,809 | 2,327,063 |
| in_sample | 40 | 2,126,834 | 2,382,357 | +36 | 2,121,878 | 2,007,453 | +23.8 / +3 / +28 / +40 | 2,138,760 | -13,923 | 2,097,983 | 2,126,673 |
| held_out | 80 | 2,571,950 | 2,804,289 | +26 | 2,673,686 | 2,609,655 | +28.1 / -13 / +28 / +72 | 2,589,256 | -9,889 | 2,558,407 | 2,571,950 |
| held_out | 40 | 2,315,302 | 2,566,513 | +37 | 2,276,148 | 2,156,564 | +23.8 / +2 / +28 / +40 | 2,330,818 | -24,148 | 2,277,409 | 2,314,878 |

Ideas for the verdict table (in-sample / held-out, against Fair value, limit 80 unless stated; council figures are PnL from their own Traders, shown beside, not reproduced):

- 1 Penny: Edge 1,568,942 / 1,690,838 (67.4% / 65.7% of FC); at 40 1,519,618 / 1,640,015. Council 3,233,410 (1,576,576 / 1,655,862); 1,974,683 at 40.
- 2 Penny upper bound ~3.3M: the fixed Penny rule over the round is 1,568,942 / 1,690,838; the no-limit Ceiling 4,354,505 / 4,714,281.
- 3 Skip-1 fixed: 1,776,691 / 1,903,521 (76.3% / 74.0%); at 40 1,729,447 / 1,858,640. Within the FC Skip-1 carries 61,509 / 59,048. Council 2,394,520.
- 4 Clear-1 fixed: 1,966,516 / 2,118,116 (84.5% / 82.4%); at 40 1,829,883 / 1,980,896. Within the FC Clear-1 carries 1,193,924 / 1,257,563. Council 2,741,926 (one build).
- 5 Clear-2 fixed: 1,376,715 / 1,500,878 (59.2% / 58.4%); at 40 803,367 / 867,236. Council about 2.4-2.8M.
- 6 clearing to L3 (Clear-2) inside the FC: 597,834 / 731,586; Skip-2 6,189 / 21,173.
- 7 per-tick Level choice: FC 2,327,094 / 2,571,950, at 40 2,126,834 / 2,315,302; greedy causal floor 2,068,239 / 2,300,798 (88.9% / 89.5%), at 40 1,863,133 / 2,039,532 (87.6% / 88.1%). Knowing Bot quantity (FC - greedy) is worth 258,855 / 271,152 (council ~0.3M). Council 4,360,049 (2.096M / 2.262M).
- 16, 17, 24 oversized orders (buy sized past the room, sell to L + Position), mild rule risk: FC at 80 2,327,094 / 2,571,950 with, 2,134,359 / 2,315,979 without; at 40 2,126,834 / 2,315,302 with, 1,525,138 / 1,649,619 without; Penny at 80 1,568,942 / 1,690,838 with, 1,540,307 / 1,662,427 without; at 40 1,519,618 / 1,640,015 with, 928,120 / 1,002,720 without. Council +47-50k at 80; 1.97M -> 3.21M at 40.
- 18 start each tick long: best constant start Position +25 / +26 at 80, +36 / +37 at 40; the FC path already starts ticks at a mean +28.6 / +28.1 at 80. A free reset to the best start Position every tick bounds what any start-of-tick Position policy can add over the FC: at 80 234,259 / 232,339; at 40 255,524 / 251,211.
- 19 start-of-tick Takes to reset the Position: FC with reset - FC = at 80 14,023 / 17,306; at 40 11,926 / 15,517 (the reset Takes themselves cost -4,583 / -9,889 at 80).
- 21 choosing the Take order each tick, against the better fixed order: at 80 31 / 0; at 40 160 / 423; buys first always costs at 80 8,285 / 13,543; at 40 28,850 / 37,892.
- 25 the limit scales capture: FC at 40 / 80 = 91.4% / 90.0% with oversized orders, 71.5% / 71.2% without.
- 27 Fair value vs Mid as the reference: Ceiling 4,354,505 / 4,714,281 vs Fair value, 4,291,980 / 4,665,808 vs Mid; FC 2,327,094 / 2,571,950 vs 2,241,158 / 2,463,541; Penny 1,568,942 / 1,690,838 vs 1,568,109 / 1,688,744. The council's negative result is about quoting around Fair value in a Trader, not about how Edge is measured.

### Spot: Ceilings, Bursts and detection (ticket 08)

Edge against Spot's Mid. Burst = at least 2 consecutive ticks with a Spot Bot order above 30 Lots on one side. calm = the same ticks with the Burst orders removed (quantity 0). Ceiling, FC and fixed rules as in the Option table (oversized orders allowed; the whole Half is one life from flat). They count Edge only, not Inventory PnL: Penny's (Position x next Mid change) is in the second table.

| Half | flow | limit | Ceiling | FC | Penny | Skip-1 | Skip-2 | Clear-1 | Clear-2 | Penny capture | FC by Level choice |
|---|---|---|---|---|---|---|---|---|---|---|---|
| in_sample | all | 80 | 251,070 | 43,485 | 39,878 | 1,251 | 400 | -41,044 | -466,376 | 91.7% | Penny 86%, Skip-2 2%, Clear-1 7%, Clear-2 5% |
| in_sample | all | 40 | 251,070 | 42,637 | 39,582 | 1,131 | 200 | -40,912 | -407,070 | 92.8% | Penny 88%, Skip-2 2%, Clear-1 7%, Clear-2 3% |
| in_sample | calm | 80 | 239,250 | 40,625 | 39,628 | 1,149 | 0 | -41,285 | -469,108 | 97.5% | Penny 92%, Clear-1 8% |
| in_sample | calm | 40 | 239,250 | 40,567 | 39,272 | 1,131 | 0 | -41,222 | -409,255 | 96.8% | Penny 92%, Clear-1 8% |
| held_out | all | 80 | 258,186 | 45,155 | 39,824 | 2,163 | 2,000 | -39,724 | -460,839 | 88.2% | Penny 83%, Skip-2 3%, Clear-1 7%, Clear-2 8% |
| held_out | all | 40 | 258,186 | 43,950 | 39,610 | 1,563 | 1,000 | -40,241 | -409,325 | 90.1% | Penny 85%, Skip-2 2%, Clear-1 8%, Clear-2 5% |
| held_out | calm | 80 | 238,596 | 40,594 | 39,618 | 1,242 | 0 | -41,130 | -465,685 | 97.6% | Penny 92%, Clear-1 8% |
| held_out | calm | 40 | 238,596 | 40,559 | 39,326 | 1,167 | 0 | -41,149 | -413,023 | 97.0% | Penny 92%, Clear-1 8% |

Penny with its Position capped (idea 50; cap 80 = plain Penny, idea 49). inventory = Inventory PnL, the sum of end-of-tick Position x next Mid change; Burst windows = from a Burst's first tick to 10 ticks after its last; jumps = Mid changes above 5 robust sds (as in Spot dynamics). PnL = Edge + inventory.

| Half | cap | Edge | inventory | PnL | inventory in Burst windows | inventory on jumps | Edge on Burst ticks (from flat) | Position before each jump (tick: Position) |
|---|---|---|---|---|---|---|---|---|
| in_sample | 80 | 39,878 | -16,090 | 23,788 | -44,292 | -42,580 | 338 | 995: -72, 1991: -74, 1997: -68 |
| in_sample | 40 | 39,582 | -28,327 | 11,255 | -21,172 | -20,300 | 258 | 995: -32, 1991: -34, 1997: -28 |
| in_sample | 20 | 39,023 | -21,484 | 17,539 | -9,612 | -9,160 | 218 | 995: -12, 1991: -14, 1997: -8 |
| in_sample | 10 | 37,734 | -10,592 | 27,142 | -3,662 | -3,590 | 198 | 995: -2, 1991: -4, 1997: +2 |
| held_out | 80 | 39,824 | -61,169 | -21,345 | -89,972 | -82,610 | 585 | 2986: -67, 3253: -16, 3992: -73, 4707: -10 |
| held_out | 40 | 39,610 | -28,347 | 11,263 | -38,572 | -28,740 | 465 | 2986: -27, 3253: +24, 3992: -33, 4707: +24 |
| held_out | 20 | 38,938 | -8,000 | 30,938 | -12,872 | -7,987 | 405 | 2986: -7, 3253: +11, 3992: -13, 4707: +19 |
| held_out | 10 | 37,550 | -203 | 37,347 | -347 | +1,243 | 371 | 2986: +3, 3253: +1, 3992: -3, 4707: +9 |

Bursts. Mid move = Mid 10 ticks after the last Burst tick minus Mid on the tick before the start; largest change = the largest |Mid change| in the window (tick, size, ticks after the start). Probe = a Quote at ask + 3 (Bot BUY Burst) or bid - 3 (Bot SELL), behind L1 and L2: its first fill and Lots the Bot leaves there over the Burst; Lots after the largest change = idea 55's sell into the continuing Burst (at a3 - 1 where levels are 2 apart, as on every Spot tick here). Idea 55 Edge = the first `limit` of those Lots (selling a long of the limit) x the probe's own price against Mid. The Trader sees a fill on the next tick. Directional Ceiling = perfect foresight within the limit (L1 prices, no depth, flat to flat) over the window; after detection = the same from the tick after the first fill.

| Half | side | start | length | Lots per tick | Mid move | largest change | probe first fill (delay) | probe Lots (after the largest change) | idea 55 Edge 80 / 40 | Ceiling 80 / 40 | after detection 80 / 40 | Ceiling 80, window 30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| in_sample | buy | 994 | 7 | 155, 144, 154, 175, 164, 164, 164 | +400 | 996: +414 (+2) | 994 (0) | 852 (629) | 400 / 200 | 37,840 / 18,920 | 37,360 / 18,680 | 49,280 |
| in_sample | buy | 1989 | 7 | 109, 123, 134, 122, 118, 127, 117 | +153 | 1992: +508 (+3) | 1989 (0) | 533 (312) | 400 / 200 | 80,560 / 40,280 | 80,240 / 40,120 | 92,640 |
| held_out | buy | 2984 | 8 | 144, 146, 160, 151, 138, 139, 141, 116 | +607 | 2987: +615 (+3) | 2984 (0) | 805 (479) | 400 / 200 | 56,560 / 28,280 | 56,560 / 28,280 | 72,560 |
| held_out | sell | 3492 | 7 | 160, 160, 166, 202, 155, 167, 173 | -85 | 3496: -31 (+4) | 3492 (0) | 892 (370) | 400 / 200 | 10,640 / 5,320 | 10,640 / 5,320 | 20,240 |
| held_out | buy | 3990 | 8 | 117, 135, 119, 106, 128, 113, 105, 124 | +559 | 3993: +527 (+3) | 3990 (0) | 605 (368) | 400 / 200 | 50,080 / 25,040 | 49,120 / 24,560 | 64,320 |

Probe false triggers (fills outside every Burst of that side): in_sample 0; held_out 0. Lots ahead of the probe (L1 + L2, per side) and the largest calm Bot order (outside Bursts): in_sample ahead 22-66 (median 42), calm Bot max 22; held_out ahead 21-66 (median 42), calm Bot max 21.

Outside Burst windows (every Burst tick and the next 10 dropped): correlation of each tick's book or Bot feature with the next Mid change (and its size). imbalance L1 = (bid vol 1 - ask vol 1) / (sum); imbalance 3 = the same over three levels; depth = all six volumes; Bot net = Bot buy - sell Lots (not visible to a Trader). t = corr x sqrt(n). Findings rows below.

| Half | n | imbalance L1 | imbalance 3 | depth | Bot net | depth vs size | Bot total vs size |
|---|---|---|---|---|---|---|---|
| in_sample | 2465 | -0.008 | -0.003 | -0.004 | +0.026 | -0.006 | -0.017 |
| held_out | 2445 | -0.020 | -0.008 | +0.002 | +0.010 | +0.055 | +0.017 |

Ideas for the verdict table (in-sample / held-out; Edge against Mid at limit 80 unless stated):

- 49 Spot Penny: Edge 39,878 / 39,824, Inventory PnL -16,090 / -61,169, PnL 23,788 / -21,345; Inventory PnL in Burst windows -44,292 / -89,972. Council: 4k (24.6k / -21k).
- 50 Penny with a Position cap, PnL at cap 80 23,788 / -21,345; 40 11,255 / 11,263; 20 17,539 / 30,938; 10 27,142 / 37,347. Council: 54-90k, noise.
- 51, 52 Burst detection: 5 Bursts, probe first fill on the Burst's first tick in 5, never in 0; false triggers 0 / 0. Directional Ceiling summed over Bursts at 80 118,400 / 117,280 (after detection 117,600 / 116,320); at 40 59,200 / 58,640 (after detection 58,800 / 58,160). Council: 293,641 (146,437 / 146,409) at 80, 168,133 at 40 (51); +246k / +92k (52).
- 55 sell a long of the limit into the continuing Burst at a3 - 1 after the jump: Edge 800 / 1,200 at 80, 400 / 600 at 40. Council: ~3k.
- 56 pull Spot Quotes around a jump: Penny's Inventory PnL on jump ticks -42,580 / -82,610, against its Edge on Burst ticks 338 / 585 (what pulling during the Burst gives up).
- 58 Spot market making at L3 (Skip-2) calm: 0 / 0; with Bursts 400 / 2,000. Council: +250-400k claimed, rejected.
- 59 Spot Level choice / Clear: calm FC 40,625 / 40,594 against calm Penny 39,628 / 39,618; calm Clear-1 -41,285 / -41,130, Clear-2 -469,108 / -465,685.
- 60 calm predictability: see the correlation table and Findings.

### Option ramps, Spot Bursts and the Live Option (ticket 09)

Ramp = Option Bot orders above 100 Lots on one side, joined across dips of up to 2 ticks. Each Option is Live alone, so its orders are the council's 'total'. A Burst follows a ramp if it starts within 5 ticks of the ramp's last tick. A Trader sees Bot quantity only through its own Fills (the book is reloaded from the CSV each tick, ticket 02): a Penny Quote sits ahead of the whole book, so it fills min(Bot Lots, its size, room). visible = the first ramp tick whose order beats the Half's largest calm Option order (all orders up to 100), and the Position it takes for a Penny Quote to have that much room at limit 80 (room = 80 + Position for a sell against a Bot BUY ramp; at limit 40 room is at most 80, below every calm maximum). Option Mid - Fair value = its mean over the 30 ticks before the ramp, then during it. Idea 53 at 80 = the limit taken at Spot L1 on the tick after visible, in the ramp's direction; for a ramp a Burst follows, against the same entry on the tick after the probe's first fill (ticket 08); for one with none, closed at L1 on the tick after the ramp's last (a round trip). L1 prices, no depth, as the directional Ceiling.

| Half | Option | side | ticks | length | peak | ticks to Expiry (from end) | visible from (Position at 80) | Burst after (from start / end) | Spot Mid change over ramp | Option Mid - FV before / during | idea 53 at 80 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| in_sample | option_001 | sell | 461-481 | 21 | 301 | 19 | 461 (-22) | none | +10 | -1.4 / -0.1 | -1,040 |
| in_sample | option_002 | buy | 959-993 | 35 | 246 | 7 | 959 (+24) | buy 994 (+35 / +1) | +102 | +3.2 / +1.4 | +6,480 |
| in_sample | option_004 | buy | 1962-1988 | 27 | 318 | 12 | 1962 (+33) | buy 1989 (+27 / +1) | -73 | +4.4 / +4.9 | -6,080 |
| held_out | option_006 | buy | 2957-2983 | 27 | 250 | 17 | 2957 (+23) | buy 2984 (+27 / +1) | +4 | +1.9 / +4.3 | +1,600 |
| held_out | option_008 | buy | 3958-3989 | 32 | 323 | 11 | 3958 (+26) | buy 3990 (+32 / +1) | +100 | +0.7 / -1.6 | +4,240 |
| held_out | option_009 | buy | 4459-4488 | 30 | 264 | 12 | 4459 (+23) | none | -19 | +2.0 / +1.1 | -1,840 |
| held_out | option_010 | buy | 4966-4986 | 21 | 289 | 13 | 4966 (+27) | none | +21 | +4.7 / +5.0 | +560 |

Bursts with no ramp before them: in_sample none; held_out sell 3492. Largest calm Option order: in_sample 100; held_out 100. Every Burst start against the Live Option's Expiry (ticks before): in_sample 994 (6), 1989 (11); held_out 2984 (16), 3492 (8), 3990 (10).

Each Burst and the Live Option. Bid / ask (Fair value) on the tick before the Burst, on the tick after the probe's first fill (when a Trader can act), on the tick of the largest Spot change and the tick after; then the last Live tick and Settlement. Later Spot jumps = Spot changes above 5 robust sds after the largest one, up to Expiry. Idea 54 = the limit taken through the Option's levels in the Burst's direction on the tick after the first fill, held to Settlement; exit after jump = the same closed through the levels on the tick after the largest change.

| Half | Burst | Option | Expiry | before | after detection | jump tick | after the jump | last Live | Settlement | later Spot jumps | idea 54 80 / 40 | exit after jump 80 / 40 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| in_sample | buy 994 | option_002 | 1000 | 3 / 7 (0) | 3 / 7 (0) | 3 / 7 (100) | 93 / 97 (100) | 93 / 97 (100) | 100 | none | +7,234 / +3,690 | +1,200 / +1,590 |
| in_sample | buy 1989 | option_004 | 2000 | 3 / 7 (0) | 3 / 7 (0) | 3 / 7 (100) | 93 / 97 (100) | 3 / 7 (0) | 0 | 1998: -365 | -764 / -316 | +1,842 / +2,221 |
| held_out | buy 2984 | option_006 | 3000 | 3 / 7 (0) | 3 / 7 (0) | 3 / 7 (100) | 93 / 97 (100) | 93 / 97 (100) | 100 | none | +7,161 / +3,645 | +1,856 / +2,273 |
| held_out | sell 3492 | option_007 | 3500 | 84 / 97 (92) | 91 / 97 (97) | 87 / 97 (65) | 59 / 72 (66) | 81 / 94 (38) | 0 | none | +6,645 / +3,535 | -670 / +161 |
| held_out | buy 3990 | option_008 | 4000 | 41 / 54 (45) | 40 / 53 (31) | 40 / 53 (100) | 93 / 97 (100) | 93 / 97 (100) | 100 | none | +3,543 / +1,857 | +11 / +905 |

Ideas for the verdict table (in-sample / held-out):

- 53 enter Spot off the ramp: -640 / +4,560 at 80 (sum of the idea 53 column). Council: ~+50k, false positives a risk.
- 54 take the Live Option on Burst detection, held to Settlement: +6,470 / +17,349 at 80, +3,374 / +9,037 at 40. Council: ~7k an event, ~28k total.
- 61 Options as a signal for Spot: see ideas 53 and the Option Fair value section (Option Mid lags Spot).

### Fair value and expiry ideas (ticket 10)

Edge against Fair value at t on Option Live ticks with a Fair value, each Option from flat at listing. Take Ceiling (story 41): every book Lot priced through Fair value (an ask below it or a bid above it; |Fair value - Mid| beyond the half-spread at L1, and deeper levels when further), worth |Fair value - price| a Lot; each tick's book is fresh. `at 80` / `at 40`: backward induction over the Position, holding free. `realised` values the same Lots against the Option's Settlement instead (5 Options a Half: for scale only). Tails: Fair value below 5 or above 95; Spot move: |Spot Mid change| that tick above 2 robust sds of the Half (the book prices off Spot at t - 1, so this is idea 32's stale book).

| Half | ticks | n | mispriced ticks | Lots | Take Ceiling | realised | at 80 | at 40 | at 80 realised |
|---|---|---|---|---|---|---|---|---|---|
| in_sample | all | 2475 | 625 | 143,168 | 251,815 | 96,563 | 47,692 | 24,923 | 15,406 |
| in_sample | tails | 524 | 461 | 135,120 | 239,963 | -325,760 | 43,653 | 22,330 | 19,957 |
| in_sample | body | 1951 | 164 | 8,048 | 11,852 | 422,323 | 3,340 | 2,363 | 5,794 |
| in_sample | body, Spot move > 2 sd | 66 | 21 | 556 | 1,004 | 4,415 | 968 | 800 | 3,064 |
| in_sample | last 20 Live ticks | 100 | 91 | 35,186 | 144,131 | -274,239 | 43,477 | 22,276 | 19,005 |
| held_out | all | 2474 | 445 | 100,981 | 177,608 | -862,865 | 36,401 | 21,562 | 13,363 |
| held_out | tails | 274 | 243 | 88,422 | 134,316 | -756,240 | 18,596 | 9,488 | 2,693 |
| held_out | body | 2200 | 202 | 12,559 | 43,291 | -106,625 | 15,262 | 11,120 | 278 |
| held_out | body, Spot move > 2 sd | 133 | 43 | 4,250 | 28,733 | 90,222 | 8,664 | 5,713 | 2,065 |
| held_out | last 20 Live ticks | 100 | 68 | 24,396 | 98,136 | -248,880 | 28,003 | 15,684 | 13,478 |

Last Live tick (story 42, ideas 40, 42). τ = ticks to the inferred Expiry (option_010's is one high: it expires a tick early). Take at 80 = the Take Ceiling on that tick alone at limit 80, vs Fair value and realised at Settlement. Lean = take up to 80 Lots walking the levels on the side Fair value favours (idea 42), vs Fair value and at Settlement.

| Option | Half | tick | τ | S - K | σ | Fair value | bid (vol) | ask (vol) | Settlement | Take at 80 | realised | lean | lean vs FV | lean realised |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| option_001 | in_sample | 499 | 1 | +97 | 13.34 | 100.0 | 93 (19) | 97 (16) | 100 | 161 | 161 | buy 80 | 161 | 161 |
| option_002 | in_sample | 999 | 1 | +306 | 12.60 | 100.0 | 93 (18) | 97 (25) | 100 | 169 | 169 | buy 80 | 169 | 169 |
| option_003 | in_sample | 1499 | 1 | -376 | 12.60 | 0.0 | 3 (21) | 7 (24) | 0 | 151 | 151 | sell 80 | 151 | 151 |
| option_004 | in_sample | 1999 | 1 | -78 | 12.60 | 0.0 | 3 (10) | 7 (23) | 0 | 142 | 142 | sell 80 | 142 | 142 |
| option_005 | in_sample | 2499 | 1 | -350 | 12.60 | 0.0 | 3 (24) | 7 (10) | 0 | 181 | 181 | sell 80 | 181 | 181 |
| option_006 | held_out | 2999 | 1 | +474 | 12.42 | 100.0 | 93 (21) | 97 (26) | 100 | 186 | 186 | buy 80 | 186 | 186 |
| option_007 | held_out | 3499 | 1 | -4 | 12.60 | 37.5 | 81 (17) | 94 (19) | 0 | 1,815 | 4,819 | sell 80 | 1,815 | 4,819 |
| option_008 | held_out | 3999 | 1 | +521 | 12.60 | 100.0 | 93 (16) | 97 (23) | 100 | 169 | 169 | buy 80 | 169 | 169 |
| option_009 | held_out | 4499 | 1 | -72 | 11.86 | 0.0 | 3 (18) | 7 (22) | 0 | 158 | 158 | sell 80 | 158 | 158 |
| option_010 | held_out | 4998 | 2 | -202 | 11.86 | 0.0 | 3 (15) | 7 (27) | 0 | 152 | 152 | sell 80 | 152 | 152 |

Holding the limit on Fair value's side from 20 Live ticks before the last (ideas 31, 43): take up to 80 Lots walking the levels, hold to Settlement. sd = Lots x sqrt(FV (100 - FV)), the Settlement's sd under Fair value.

| Option | Half | Fair value at entry | vs Fair value | realised | sd |
|---|---|---|---|---|---|
| option_001 | in_sample | 99.2 | 87 | 150 | 709 |
| option_002 | in_sample | 12.8 | -868 | -7,843 | 2,673 |
| option_003 | in_sample | 0.0 | 154 | 154 | 0 |
| option_004 | in_sample | 0.0 | 165 | 165 | 3 |
| option_005 | in_sample | 0.0 | 172 | 172 | 0 |
| option_006 | held_out | 0.4 | 136 | -7,831 | 511 |
| option_007 | held_out | 98.6 | 68 | -7,821 | 936 |
| option_008 | held_out | 40.9 | -376 | -5,106 | 3,933 |
| option_009 | held_out | 48.5 | -732 | 3,148 | 3,998 |
| option_010 | held_out | 0.0 | 179 | 179 | 13 |
| all | in_sample | | -290 | -7,202 | 2,766 |
| all | held_out | | -725 | -17,431 | 5,709 |

Fair value guard (story 43, idea 28) within the FC and on Penny: a Quote whose Edge against Fair value is below -margin is not placed (margins 6, 0); change against no guard in brackets. Idea 34: the greedy causal floor choosing its Level by Edge against Fair value (as ticket 06) and against Mid, both scored against Fair value.

| Half | limit | FC | FC guard 6 | FC guard 0 | Penny | Penny guard 6 | Penny guard 0 | greedy on FV | greedy on Mid |
|---|---|---|---|---|---|---|---|---|---|
| in_sample | 80 | 2,327,094 | 2,326,819 (-275) | 2,210,518 (-116,576) | 1,568,942 | 1,580,259 (11,316) | 1,321,566 (-247,376) | 2,068,239 | 2,162,255 |
| in_sample | 40 | 2,126,834 | 2,126,223 (-611) | 2,006,465 (-120,369) | 1,519,618 | 1,519,704 (86) | 1,264,647 (-254,971) | 1,863,133 | 1,944,817 |
| held_out | 80 | 2,571,950 | 2,571,675 (-275) | 2,499,290 (-72,660) | 1,690,838 | 1,703,767 (12,929) | 1,478,139 (-212,699) | 2,300,798 | 2,352,540 |
| held_out | 40 | 2,315,302 | 2,314,124 (-1,178) | 2,241,761 (-73,540) | 1,640,015 | 1,636,761 (-3,254) | 1,405,061 (-234,954) | 2,039,532 | 2,091,886 |

Risk controls on the FC path (story 44, ideas 37, 39). cap: end-of-tick Position within +-20 on the last 20 Live ticks while Fair value is 20-80; flatten: on the last 20 Live ticks the end Position moves only toward 0. The DP re-plans the whole life under each. Inventory PnL = each end-of-tick Position over the next Fair value change, the last to Settlement; Position-value sd = sqrt of the sum of those terms squared (realised; Fair value is a martingale under its own model), `last` the same over the last 20 ticks. Per-Option Inventory PnL sd and worst over the Half's 5 Options (too few for a 5th percentile: the worst stands in). |end| = mean |Position| on the last Live tick.

| Half | limit | control | Edge | Edge given up | Inventory PnL | Position-value sd | sd last | per-Option Inventory PnL sd | worst Option | mean |end| |
|---|---|---|---|---|---|---|---|---|---|---|
| in_sample | 80 | FC | 2,327,094 | 0 | -38,146 | 14,348 | 13,864 | 7,833 | -18,879 | 80.0 |
| in_sample | 80 | cap | 2,327,094 | 0 | -38,146 | 14,348 | 13,864 | 7,833 | -18,879 | 80.0 |
| in_sample | 80 | flatten | 2,296,248 | 30,846 | -13,947 | 11,955 | 11,369 | 1,275 | -4,889 | 14.6 |
| in_sample | 40 | FC | 2,126,834 | 0 | -27,939 | 7,404 | 6,939 | 4,290 | -11,628 | 40.0 |
| in_sample | 40 | cap | 2,126,834 | 0 | -27,939 | 7,404 | 6,939 | 4,290 | -11,628 | 40.0 |
| in_sample | 40 | flatten | 2,108,254 | 18,580 | -11,488 | 7,408 | 6,941 | 1,250 | -3,628 | 17.8 |
| held_out | 80 | FC | 2,571,950 | 0 | -42,487 | 10,741 | 9,640 | 4,664 | -14,286 | 80.0 |
| held_out | 80 | cap | 2,569,299 | 2,651 | -43,133 | 10,545 | 9,421 | 4,554 | -14,286 | 68.0 |
| held_out | 80 | flatten | 2,547,614 | 24,337 | -36,934 | 9,644 | 8,399 | 4,782 | -14,178 | 2.0 |
| held_out | 40 | FC | 2,315,302 | 0 | -35,914 | 6,465 | 5,482 | 2,627 | -10,100 | 40.0 |
| held_out | 40 | cap | 2,311,216 | 4,085 | -33,439 | 5,952 | 4,867 | 2,562 | -10,100 | 36.0 |
| held_out | 40 | flatten | 2,297,477 | 17,825 | -22,300 | 5,951 | 4,866 | 2,329 | -7,190 | 14.2 |

Ideas 44-46:

- in_sample: pin ticks (last 20 Live ticks with Fair value 20-80): 0 (). Bot orders on Option ticks that are not Live: 0 (expiry, post, pre or other Half). First Live tick spread / median spread: option_001 13 / 13, option_002 13 / 13, option_003 13 / 13, option_004 13 / 13, option_005 13 / 13; Bot Lots on first Live ticks: 714 across 10 orders.
- held_out: pin ticks (last 20 Live ticks with Fair value 20-80): 21 (option_007, option_008, option_009). Bot orders on Option ticks that are not Live: 0 (expiry, post, pre or other Half). First Live tick spread / median spread: option_006 13 / 13, option_007 13 / 13, option_008 13 / 13, option_009 13 / 13, option_010 13 / 13; Bot Lots on first Live ticks: 693 across 10 orders.

### Robustness (ticket 11)

Option Ceiling, Feasible Ceiling (FC) and fixed-rule Edge against Fair value on perturbed Bot files (the book unchanged), from flat at each listing, oversized orders allowed. `% base` = FC against the Base FC of the same Half and limit. Council idea 63 (realised PnL at 80, both Halves together, Penny / combo) beside, on the in-sample rows.

| perturbation | Half | limit | Ceiling | FC | % base | Penny | Skip-1 | Clear-1 | Clear-2 | best rule | council 63 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Base (L3, x1) | in_sample | 80 | 4,354,505 | 2,327,094 | 100% | 1,568,942 | 1,776,691 | 1,966,516 | 1,376,715 | Clear-1 | 3.23M / 4.79M |
| Base (L3, x1) | in_sample | 40 | 4,354,505 | 2,126,834 | 100% | 1,519,618 | 1,729,447 | 1,829,883 | 803,367 | Clear-1 |  |
| price = opposite L1 | in_sample | 80 | 2,098,900 | 1,631,897 | 70% | 1,568,942 | 252,039 | -145,076 | -2,228,214 | Penny | 3.23M / 3.34M |
| price = opposite L1 | in_sample | 40 | 2,098,900 | 1,567,522 | 74% | 1,519,618 | 205,773 | -167,107 | -406,938 | Penny |  |
| price = opposite L2 | in_sample | 80 | 3,087,770 | 2,145,515 | 92% | 1,568,942 | 1,776,691 | 1,966,516 | -1,400,437 | Clear-1 | - |
| price = opposite L2 | in_sample | 40 | 3,087,770 | 2,034,720 | 96% | 1,519,618 | 1,729,447 | 1,829,883 | -906,733 | Clear-1 |  |
| price random L1-L3 (seed 0) | in_sample | 80 | 3,183,227 | 2,033,420 | 87% | 1,568,942 | 1,225,330 | 1,136,767 | -837,012 | Penny | 3.23M / 3.04M |
| price random L1-L3 (seed 0) | in_sample | 40 | 3,183,227 | 1,899,475 | 89% | 1,519,618 | 1,118,954 | 968,447 | -503,832 | Penny |  |
| quantity x0.5 | in_sample | 80 | 2,177,170 | 1,007,858 | 43% | 788,721 | 498,798 | 692,817 | -425,575 | Penny | 1.62M / 2.15M |
| quantity x0.5 | in_sample | 40 | 2,177,170 | 971,099 | 46% | 784,094 | 490,120 | 668,585 | -18,627 | Penny |  |
| quantity x2 | in_sample | 80 | 8,709,011 | 5,431,332 | 233% | 3,039,236 | 4,230,103 | 4,332,697 | 4,721,475 | Clear-2 | 3.95M / 10.14M |
| quantity x2 | in_sample | 40 | 8,709,011 | 3,962,696 | 186% | 1,855,151 | 3,024,523 | 2,672,335 | 2,785,241 | Skip-1 |  |
| Base (L3, x1) | held_out | 80 | 4,714,281 | 2,571,950 | 100% | 1,690,838 | 1,903,521 | 2,118,116 | 1,500,878 | Clear-1 |  |
| Base (L3, x1) | held_out | 40 | 4,714,281 | 2,315,302 | 100% | 1,640,015 | 1,858,640 | 1,980,896 | 867,236 | Clear-1 |  |
| price = opposite L1 | held_out | 80 | 2,217,632 | 1,760,341 | 68% | 1,690,838 | 281,731 | -146,106 | -2,404,720 | Penny |  |
| price = opposite L1 | held_out | 40 | 2,217,632 | 1,688,167 | 73% | 1,640,015 | 227,141 | -182,317 | -292,789 | Penny |  |
| price = opposite L2 | held_out | 80 | 3,309,735 | 2,318,417 | 90% | 1,690,838 | 1,903,521 | 2,118,116 | -1,449,802 | Clear-1 |  |
| price = opposite L2 | held_out | 40 | 3,309,735 | 2,195,759 | 95% | 1,640,015 | 1,858,640 | 1,980,896 | -999,547 | Clear-1 |  |
| price random L1-L3 (seed 0) | held_out | 80 | 3,434,997 | 2,229,589 | 87% | 1,690,838 | 1,314,034 | 1,234,428 | -842,398 | Penny |  |
| price random L1-L3 (seed 0) | held_out | 40 | 3,434,997 | 2,065,380 | 89% | 1,640,015 | 1,200,532 | 1,044,099 | -523,423 | Penny |  |
| quantity x0.5 | held_out | 80 | 2,356,929 | 1,114,130 | 43% | 850,570 | 528,339 | 751,339 | -432,242 | Penny |  |
| quantity x0.5 | held_out | 40 | 2,356,929 | 1,060,191 | 46% | 845,416 | 518,013 | 721,594 | -11,321 | Penny |  |
| quantity x2 | held_out | 80 | 9,428,562 | 5,930,456 | 231% | 3,280,030 | 4,565,657 | 4,686,922 | 5,149,282 | Clear-2 |  |
| quantity x2 | held_out | 40 | 9,428,562 | 4,300,707 | 186% | 2,004,526 | 3,273,195 | 2,905,107 | 3,040,038 | Skip-1 |  |

Seed-specific facts (council idea 72) per Half:

| fact | in_sample | held_out |
|---|---|---|
| Bot price = opposite L3 (Options; Spot) | 1.000; 1.000 | 1.000; 1.000 |
| Bot quantity median (Options; Spot) | 68; 8 | 68; 8 |
| Spot Bursts (buy, sell; start ticks) | 2, 0; 994, 1989 | 2, 1; 2984, 3492, 3990 |
| Book prices off Spot at t - 1 (RMSE at t - 1; at t) | 3.56; 5.18 | 3.22; 4.74 |
| robust Spot σ (whole Half) | 12.60 | 11.86 |
| Strike = Spot Mid at listing; Expiry = listing + 499 | 5 / 5; 5 / 5 | 5 / 5; 4 / 5 |

Book shapes for crash guards (rows = product-ticks):

| Half | products per tick | Option rows pre / expiry / post / other Half | settled prices | Option Live spread | Option Live L1 bid / ask range | Option Live L3 bid / ask range | Live rows with a 0-volume level | Spot spread |
|---|---|---|---|---|---|---|---|---|
| in_sample | 11 | 5000 / 5 / 5000 / 12500 | 0, 100 | 4-13 | 3-93 / 7-97 | 1-86 / 14-99 | 0 | 4-4 |
| held_out | 11 | 5000 / 5 / 4996 / 12495 | 0, 100 | 4-13 | 3-93 / 7-97 | 1-86 / 14-99 | 0 | 4-4 |

Tests run: 43, holding: 3

| test | in-sample effect | in-sample t | held-out effect | held-out t | verdict |
|---|---|---|---|---|---|
| BTC_SPOT autocorrelation lag 1 | 0.01491 | 0.75 | 0.01576 | 0.79 | does not hold |
| BTC_SPOT autocorrelation lag 2 | -0.01042 | -0.52 | -0.03018 | -1.51 | does not hold |
| BTC_SPOT autocorrelation lag 3 | -0.003531 | -0.18 | 0.001124 | 0.06 | does not hold |
| BTC_SPOT autocorrelation lag 4 | 0.0141 | 0.70 | -0.003912 | -0.20 | does not hold |
| BTC_SPOT autocorrelation lag 5 | -0.02428 | -1.21 | 0.03268 | 1.63 | does not hold |
| BTC_SPOT autocorrelation lag 6 | -0.1996 | -9.98 | -0.01909 | -0.95 | does not hold |
| BTC_SPOT autocorrelation lag 7 | 0.02848 | 1.42 | 0.01085 | 0.54 | does not hold |
| BTC_SPOT autocorrelation lag 8 | -0.0005033 | -0.03 | 0.01052 | 0.53 | does not hold |
| BTC_SPOT autocorrelation lag 9 | -0.007016 | -0.35 | -0.01571 | -0.79 | does not hold |
| BTC_SPOT autocorrelation lag 10 | -0.01905 | -0.95 | -0.0205 | -1.02 | does not hold |
| BTC_SPOT autocorrelation lag 11 | 0.03681 | 1.84 | 0.03743 | 1.87 | does not hold |
| BTC_SPOT autocorrelation lag 12 | -0.01153 | -0.58 | -0.01806 | -0.90 | does not hold |
| BTC_SPOT autocorrelation lag 13 | -0.01282 | -0.64 | 0.000428 | 0.02 | does not hold |
| BTC_SPOT autocorrelation lag 14 | -0.01174 | -0.59 | -0.01601 | -0.80 | does not hold |
| BTC_SPOT autocorrelation lag 15 | 0.004333 | 0.22 | 0.01331 | 0.67 | does not hold |
| BTC_SPOT autocorrelation lag 16 | 0.004518 | 0.23 | 0.005445 | 0.27 | does not hold |
| BTC_SPOT autocorrelation lag 17 | -0.01306 | -0.65 | 0.005359 | 0.27 | does not hold |
| BTC_SPOT autocorrelation lag 18 | 0.008027 | 0.40 | 0.01399 | 0.70 | does not hold |
| BTC_SPOT autocorrelation lag 19 | -0.004339 | -0.22 | -0.009451 | -0.47 | does not hold |
| BTC_SPOT autocorrelation lag 20 | -0.003635 | -0.18 | 0.008427 | 0.42 | does not hold |
| BTC_SPOT VR(2) - 1 | 0.0152 | 0.96 | 0.01629 | 1.40 | does not hold |
| BTC_SPOT VR(5) - 1 | 0.01639 | 0.51 | -0.01027 | -0.40 | does not hold |
| BTC_SPOT VR(10) - 1 | -0.1416 | -0.86 | 0.006714 | 0.16 | does not hold |
| BTC_SPOT VR(20) - 1 | -0.2617 | -0.92 | 0.01479 | 0.21 | does not hold |
| BTC_SPOT ADF level coefficient (t = normal quantile of ADF p) | -0.00277 | 0.00 | -0.00256 | -0.53 | does not hold |
| BTC_SPOT drift (mean Mid change per tick) | -0.1485 | -0.38 | 0.277 | 0.67 | does not hold |
| BTC_SPOT all steps up/down symmetry | -0.02445 | -1.20 | -0.003736 | -0.18 | does not hold |
| BTC_SPOT Bot buy quantity lag-1 ACF | 0.7994 | 39.95 | 0.8155 | 40.76 | holds |
| BTC_SPOT Bot buy quantity lag-1 ACF (calm) | -0.0219 | -1.09 | 0.004201 | 0.21 | does not hold |
| BTC_SPOT Bot sell quantity lag-1 ACF | 0.01177 | 0.59 | 0.7652 | 38.25 | does not hold |
| BTC_SPOT Bot sell quantity lag-1 ACF (calm) | 0.01177 | 0.59 | 0.009559 | 0.48 | does not hold |
| Options pooled Bot buy quantity lag-1 ACF | 0.3363 | 16.80 | 0.6997 | 34.94 | does not hold |
| Options pooled Bot buy quantity lag-1 ACF (calm) | -0.02976 | -1.47 | 0.0114 | 0.56 | does not hold |
| Options pooled Bot sell quantity lag-1 ACF | 0.1646 | 8.22 | -0.005796 | -0.29 | does not hold |
| Options pooled Bot sell quantity lag-1 ACF (calm) | 0.001157 | 0.06 | -0.005796 | -0.29 | does not hold |
| Options Bot buy Edge at opposite L3 vs Fair value | 13.44 | 110.83 | 13.9 | 119.89 | holds |
| Options Bot sell Edge at opposite L3 vs Fair value | 11.31 | 64.26 | 12.78 | 80.61 | holds |
| BTC_SPOT next Mid change vs imbalance L1 outside Bursts (corr) | -0.007666 | -0.38 | -0.01955 | -0.97 | does not hold |
| BTC_SPOT next Mid change vs imbalance 3 outside Bursts (corr) | -0.003472 | -0.17 | -0.007526 | -0.37 | does not hold |
| BTC_SPOT next Mid change vs depth outside Bursts (corr) | -0.004418 | -0.22 | 0.002258 | 0.11 | does not hold |
| BTC_SPOT next Mid change vs Bot net outside Bursts (corr) | 0.02623 | 1.30 | 0.01034 | 0.51 | does not hold |
| BTC_SPOT size of next Mid change vs depth vs size outside Bursts (corr) | -0.006101 | -0.30 | 0.05479 | 2.71 | does not hold |
| BTC_SPOT size of next Mid change vs Bot total vs size outside Bursts (corr) | -0.0171 | -0.85 | 0.01666 | 0.82 | does not hold |
<!-- analysis:end -->

## Council verdicts (ticket 12)

One row per idea in `Round4_council_ideas.md` (1-88). Status: Confirmed / Contradicted / Partly / Needs organiser answer / Strategy-phase (a Trader design whose inputs were measured, not the design itself). Ceilings are Edge (not PnL), in-sample / held-out, Option Edge against Fair value, Spot against Mid, oversized orders allowed unless stated; "-" = no Ceiling applies. Verdict: Viable / Not viable / Rule risk ("-" for a fact with no tactic). Evidence is in the ticket sections above (T02-T11) and the generated block. Council PnL figures are not reproduced.

| # | claim | status | at 80 | at 40 | verdict | evidence |
|---|---|---|---|---|---|---|
| 1 | Penny inside L1, sized to room (3.23M) | Confirmed | 1.57M / 1.69M (67% / 66% of FC) | 1.52M / 1.64M | Viable: the robust floor, same Edge at every Bot price | T06, T11 |
| 2 | Pennying upper bound ~3.3M | Partly: matches Penny's Edge (3.26M over the round), but is no upper bound | Ceiling 4.35M / 4.71M; FC 2.33M / 2.57M | FC 2.13M / 2.32M | - | T06 |
| 3 | Fixed Skip-1 (2.39M) | Partly: ours 3.68M Edge over the round; 3% / 2% of the FC | 1.78M / 1.90M | 1.73M / 1.86M (best fixed rule without oversized orders: 1.46M / 1.57M) | Not viable fixed; a Level inside 7 | T06 |
| 4 | Fixed Clear-1 (2.74M; contrarian 4.03M base, -0.27M with Bots at L1) | Confirmed (4.08M over the round; -145k / -146k with Bots at L1) | 1.97M / 2.12M | 1.83M / 1.98M (0.14M / 0.15M without oversized orders) | Not viable fixed (costs 1.7-1.8M a Half if the Bot reaches only L1); the FC's main Level | T06, T11 |
| 5 | Fixed Clear-2 rejected | Confirmed | 1.38M / 1.50M; -2.2M / -2.4M with Bots at L1 | 0.80M / 0.87M | Not viable | T06, T11 |
| 6 | Clearing to L3 per tick ~3.15M, worse than Penny | Contradicted: Clear-2 carries 26% / 28% of the FC | Clear-2 inside the FC 598k / 732k | 14-15% of the FC | Viable inside 7 only | T06 |
| 7 | Per-tick Level choice (4.36M) | Confirmed | FC 2.33M / 2.57M; greedy causal floor 2.07M / 2.30M (89% / 90%) | FC 2.13M / 2.32M; floor 1.86M / 2.04M | **Viable**: the core tactic | T06 |
| 8 | Executor joint plan, learned Bot size (4.50M) | Strategy-phase. Inputs: calm Bot quantity is white noise, the running mean is the floor; knowing it exactly is worth 0.26M / 0.27M | as 7 | as 7 | Viable as a design; learning beyond a running mean adds nothing | T05, T06 |
| 9 | V(pos) plan, peaks near +30; knowing future Bot quantity worth ~0.3M | Strategy-phase; "+30" Confirmed (FC path starts ticks at +28.6 / +28.1), oracle ~0.3M Confirmed | as 7 | as 7 | Viable as a design; overlaps 8 | T06 |
| 10 | Capacity-aware Level choice, insensitive to Q 60-80 | Strategy-phase; consistent with calm Q as white noise around 68 | as 7 | as 7 | Viable as a design; overlaps 8 | T05 |
| 11 | Gated probing, Penny by default | Strategy-phase; Penny is invariant to the Bot's reach, so it is the right default | as 7 | as 7 | Viable (with 77) | T11 |
| 12 | Ladders | Strategy-phase; not measured (the FC uses one price a side) | - | - | Not viable: no gain on the council's test, none measured here | - |
| 13 | Infer Bot size from our own Fills | Partly: a Fill shows min(Q, size, room); calm Q is white noise, so the running mean is all there is to learn | - | - | Not viable beyond a running mean | T05 |
| 14 | Online S(d) curve | Strategy-phase; S(d) is the Bot's reach, 1.000 at L3 on this seed | - | - | Viable as the reach gate (= 77) | T05, T11 |
| 15 | Live gate on the Bot-at-L3 rule | Strategy-phase; a wrong reach costs 1.7-1.8M a Half | - | - | Viable, needed | T11 |
| 16 | Buy sized up to 2L | Confirmed | FC +193k / +256k (+9% / +11% over the FC without); Penny +29k / +28k | FC +0.60M / +0.67M (+39% / +40%); Penny +0.59M / +0.64M | **Rule risk** (mild) | T02, T06 |
| 17 | Sell sized to L + q | Confirmed, part of 16 | as 16 | as 16 | Rule risk (mild) | T06 |
| 18 | Start each tick long (+1.0-1.4M at 40) | Contradicted: the FC path already starts ticks at +28; a free reset adds at most 0.23M / 0.23M | free reset bound 234k / 232k | 256k / 251k | Not viable | T06 |
| 19 | Start-of-tick Takes to reset the Position | Partly: they pay a little | +14k / +17k (upper bound) | +12k / +16k | Not viable (tiny) | T06 |
| 20 | List Takes before resting sells | Confirmed by the engine (Takes match first; the limit is checked Fill by Fill) | in every FC | in every FC | Viable, free | T02 |
| 21 | Reverse the Take order near the limit | Confirmed tiny | +31 / 0; buys first costs 8k / 14k | +160 / +423; buys first costs 29k / 38k | Not viable: always sell first | T06 |
| 22 | Shade by inventory (council: "skew of the reservation price", m - 0.02q; tested +7-20k, noisy) | Strategy-phase; not measured here. The FC's held inventory loses 38k / 42k | - | - | Viable only if it passes the keep rule at bench. Ticket 08: `SHADE` costs 4-39% of PnL, off. | T10 |
| 23 | Inventory target or penalty size (<30k) | Strategy-phase; as 22 | - | - | Viable only if it passes the keep rule at bench. Ticket 08: `LC_PENALTY` and `SOFT_CAP` off (the penalty loses 48-60k in-sample at L2, ticket 09). | T10 |
| 24 | Oversized quotes (±1000) clipped by the engine | Confirmed (engine clips, never rejects) | as 16 | as 16 | Rule risk (mild) | T02 |
| 25 | "The limit scales capture" rejected | Confirmed: FC at 40 is 91% / 90% of 80 with oversized orders (71% without) | - | - | - | T06 |
| 26 | Per-Fill loophole (sell room 160 at +80) not binding | Confirmed (engine), covered by 16 | - | - | - | T02 |
| 27 | Fair value as the reference is negative | Partly: as the Edge measure Fair value adds 86k / 108k to the FC over Mid; as a myopic side filter it loses (34) | FC vs Mid 2.24M / 2.46M | 2.08M / 2.26M | Viable only inside a Position-aware Level choice | T06, T10 |
| 28 | Fair-value guard, margin 6 (+14-18k a Half) | Confirmed | Penny +11k / +13k; inside the FC -275 / -275 | Penny +0.1k / -3.3k | Viable as a Penny patch; redundant with Level choice | T10 |
| 29 | 0.3 Fair-value tilt (+47k) | Strategy-phase; not measured | - | - | Viable inside a Position-aware choice only (as 34) | T10 |
| 30 | Take mispriced L1/L2 | Confirmed: 0 or negative | Take Ceiling 48k / 36k, but 44k / 19k of it in the tails, which lose at Settlement; body 3k / 15k | 25k / 22k (body 2.4k / 11.1k) | Not viable | T10 |
| 31 | Lean inventory toward Fair value into Expiry | Confirmed negative | -7.2k / -17.4k realised | not run | Not viable | T10 |
| 32 | Stale-quote pick-off (Option lags Spot a tick) | Confirmed: the lag is real, the Take is tiny | 1.0k / 8.7k | 0.8k / 5.7k | Not viable as a Take; as Level choice it is 34 | T04, T10 |
| 33 | Correct each Option's slow offset (~±1.5) | Partly: 50-tick rolling sd 1.1-3.5, swings to -8 / +9 | - | - | Viable inside Level choice; untested | T04 |
| 34 | Use Fair value to choose the Level | Strategy-phase: greedy choosing by Mid beats choosing by Fair value by 94k / 52k | greedy on Mid 2.16M / 2.35M vs on FV 2.07M / 2.30M | +82k / +52k | Viable only Position-aware | T10 |
| 35 | Implied σ ≈ robust Spot σ ≈ 12.5 | Confirmed: 12.5 / 12.6 against 12.60 / 11.86 | - | - | - | T04 |
| 36 | Delta-hedge with Spot rejected | Partly: delta > 1 only in the last ~20 ticks; 3-23 a Lot over a life | - | - | Not viable | T04, T10 |
| 37 | Pin-risk cap rejected | Confirmed: never binds in-sample; held-out 2.7k Edge for 0.2k sd | 0 / -2.7k | 0 / -4.1k | Not viable | T10 |
| 38 | Bot quantity by moneyness: nothing | Partly: calm buckets 67-69; ramps land in whatever bucket | - | - | Not viable | T05 |
| 39 | Flatten in the last N ticks (±10k) | Confirmed in kind: gives up 31k / 24k Edge, fails the keep rule at 80 held-out | -31k / -24k Edge; Inventory PnL +24k / +5.5k | -19k / -18k | Not viable as a risk control. Ticket 08: kept at 40 under Miles's rule, then dropped in ticket 09. | T10 |
| 40 | Last Live tick as a one-step bet (+0.1k) | Partly: option_007 the one real case | 0.8k / 2.5k | not run | Viable but tiny | T10 |
| 41 | Near-expiry sniping (<20k) | Partly: a bet that no Burst comes | 43k / 28k vs FV, 19k / 13k realised | 22k / 16k | Not viable | T10 |
| 42 | Settlement-jump lean (~4k) | Partly: 3.3k over the round | = the 40 Take | not run | Viable but tiny | T10 |
| 43 | Hold the limit at pin ticks, EV ~0 | Confirmed | -7.2k / -17.4k realised | not run | Not viable | T10 |
| 44 | Trade the expiry-tick or post-Expiry book | Confirmed: nothing (0 Bot orders) | 0 | 0 | Not viable | T10 |
| 45 | Unlisted or settled Options | Confirmed: nothing; a negative price there fills | 0 | 0 | Not viable; guard needed | T02, T10 |
| 46 | Quote the first Live tick | Confirmed: spread 13 like any tick, nothing special | - | - | Viable (any quoter does it); quote against Mid until σ exists | T10 |
| 47 | Detect the Live Option from the book | Confirmed needed: option_010 expires a tick early | - | - | Viable (robustness) | T04, T11 |
| 48 | Infer Strike and Expiry causally | Confirmed: Strike 10 / 10, Expiry 9 / 10 (option_010) | - | - | Viable, with Expiry from the book | T04 |
| 49 | Spot Penny (~4k: 24.6k / -21k) | Confirmed: PnL 23.8k / -21.3k | Edge 40k / 40k (FC 43k / 45k) | Edge 40k / 40k | Viable only with Burst handling (51, 56) | T08 |
| 50 | Spot Penny with a Position cap | Confirmed noise | PnL 11-27k / 11-37k over caps 40-10 | - | Not viable | T08 |
| 51 | Spot Burst detector, probe at ask + 3 | Confirmed: 5 / 5 Bursts on their first tick, 0 false triggers | directional Ceiling 118k / 117k | 59k / 59k | **Viable**. The Trader uses 52's net-Fill detector instead (ticket 05). | T08 |
| 52 | Spot Burst detector, net Fill | Confirmed ("a Burst is visible"); position-based detection needs room | as 51 | as 51 | Viable; the probe is cleaner | T08 |
| 53 | Enter Spot off the Option ramp (~+50k) | Contradicted | -0.6k / +4.6k | not run | Not viable | T09 |
| 54 | Buy the expiring Option on Burst detection (~28k) | Confirmed: 23.8k over 5 Bursts | +6.5k / +17.3k | +3.4k / +9.0k | Viable (2-3 events a Half). Ticket 06: dropped, lost to market making in both Halves. | T09 |
| 55 | Sell Spot into the continuing Burst at a3 - 1 (~3k) | Partly: smaller | 0.8k / 1.2k | 0.4k / 0.6k | Viable but tiny | T08 |
| 56 | Pull Spot Quotes on a detected Burst | Partly: gives up 338 / 585 Edge against -43k / -83k Inventory PnL on jump ticks; net not simulated | - | - | Viable; size it at bench. Ticket 05: Spot Quotes pulled while a Burst is held. | T08 |
| 57 | Spot inventory penalty | Strategy-phase; caps (50) are noise | - | - | Viable only if it passes the keep rule at bench. Ticket 08: `SPOT_SHADE` on, 8 at 80 / 2 at 40 (Miles's rule); a Spot cap starves the detector. | T08 |
| 58 | Spot market making at L3 (+250-400k) rejected | Confirmed: calm Skip-2 earns 0 / 0 | 0 / 0 | 0 / 0 | Not viable | T08 |
| 59 | Spot Level choice / Clear rejected | Confirmed: Clear-1 -41k, Clear-2 -0.47M | calm FC 41k / 41k vs Penny 40k / 40k | calm FC 41k / 41k vs Penny 39k / 39k | Not viable | T08 |
| 60 | Spot predictability outside Bursts: none | Confirmed: \|corr\| <= 0.026 | - | - | Not viable | T08 |
| 61 | Options as a signal for Spot: weak | Confirmed: Option lags Spot a tick; ramp warning worthless after the probe | - | - | Not viable | T09 |
| 62 | Combo (Executor + Spot detector), 4.79M | Strategy-phase; not reproduced. Beside it: Option FC 4.90M + Spot FC 89k + Burst Ceiling 236k over the round | - | - | Viable as a design | T06, T08 |
| 63 | Stress of 62 vs Penny on perturbed Bot files | Partly: Penny flat across Bot prices Confirmed; combo above Penny at Bots-at-L1 not shown (FC only 4% over Penny there) | FC 68-70% of Base at L1, 87% random | 73-74% / 89% | - | T11 |
| 64 | `inv_best.py` (4.13M) | Strategy-phase; not reproduced | - | - | Viable as a design; overlaps 8 | - |
| 65 | Overlaps: V(pos) / capacity / Executor; guard vs tilt; Spot and Options additive | Confirmed where measured: guard redundant inside the FC; separate limits | - | - | - | T10 |
| 66 | Run-1 stretch total 4.5-5M | Partly: Option FC 4.90M over the round at 80, 4.44M at 40, plus Spot | - | - | - | T06 |
| 67 | Non-integer prices (5.12M) | Confirmed accepted by the engine; kept out of every Ceiling | - | - | **Rule risk** | T02 |
| 68 | Zero or negative prices | Confirmed accepted; a negative sell on a settled-0 book fills and costs | - | - | Rule risk; guard prices | T02 |
| 69 | Fractional quantities | Confirmed accepted | - | - | Rule risk | T02 |
| 70 | Oversized orders | Confirmed accepted, clipped | as 16 | as 16 | Rule risk (mild) | T02 |
| 71 | No self-trade check | Confirmed; our orders never meet (self-cross Contradicted) | - | - | Not viable (no gain) | T02 |
| 72 | Seed-specific facts | Confirmed per Half, except the sell Burst (held-out only) and option_010's Expiry; carrying to the scored file: Needs organiser answer | - | - | - | T11 |
| 73 | Structural engine facts (6) | Confirmed, all six | - | - | - | T02 |
| 74 | Bot-price rule changed between rounds (L3 0% -> 100%) | Confirmed; CSV or fresh draw: Needs organiser answer | Level choice tuned to L3 loses 1.7-1.8M a Half at L1 | - | - | T05, T11 |
| 75 | No fresh-draw test | Confirmed (only the Bot file perturbed, by spec) | - | - | - | T11 |
| 76 | Crash guards | Confirmed, three added (Expiry from the book, Mid before σ, `state.pos_limit`) | - | - | Viable, needed | T11 |
| 77 | Data-drift check with downsizing | Strategy-phase: start at Penny, move to Level choice once Fills past L1 show the reach | costs < 1k a Half on Base; saves 1.7-1.8M a Half at L1 | similar | **Viable**, cheap insurance. Ticket 04 measured the gate at 65k / 29k at 80, 33k / 42k at 40, not < 1k. | T11 |
| 78 | Organiser questions (limit, CSV vs draw, integer prices, oversized orders, leaderboard, shared book, hosted engine) | Needs organiser answer; partly answered below | - | - | - | below |
| 79 | Public repo: others find Penny (~3.2M) | Partly: Penny is 67% / 66% of the FC; Level choice, oversized sizing and Bursts separate | FC - Penny 0.76M / 0.88M | 0.61M / 0.68M | - | below |
| 80 | (removed: leaderboard arithmetic) | - | - | - | - | below |
| 81 | A shared book changes everything | Needs organiser answer; the repo engine runs one Trader per book | - | - | - | below |
| 82 | Validate the engine against R2 / R3 posted scores | Needs organiser answer: no posted score is in the repo | - | - | - | below |
| 83 | Submit Penny early as insurance | Strategy-phase (Miles's decision); Penny's Edge is the same at every Bot price | 1.57M / 1.69M | 1.52M / 1.64M | - | below |
| 84 | Risk stance: max variance on allowed Edge, zero rule risk | Strategy-phase (Miles's decision) | - | - | - | below |
| 85 | Ask others whether Bot behaviour changed between rounds | Needs organiser answer (Miles to ask) | - | - | - | below |
| 86 | R3 capacity understated if the scorer used 80 | Contradicted for the repo: `main.py` had `POSITION_LIMIT = 40` at the `r3` commit; 80 arrived in `r4` | - | - | - | below |
| 87 | R3 Bot rule different, R4 depth logic doesn't carry | Confirmed: R3 L3 0.001-0.002, L1 0.040-0.043 | - | - | - | T05 |
| 88 | Per-Fill limit and BUY-before-SELL applied in R3 too: an unused edge | Partly: `ordermatching.py` is unchanged since its first upload, so the rules held; the R3 Trader sizes to `limit - position` at submission. Size untested (out of scope) | - | - | - | below |

### Competition-level questions (78-88)

For Miles. Answered from the repo where it can; the rest need the organisers.

| question | answer from the repo |
|---|---|
| Is the R4 limit 40 or 80? | Unknown. Simulator `main.py` 80 since `r4` (`5edd7e8`), launch deck 40. A Trader that sizes from `state.pos_limit` is right either way. Every Ceiling here is at both |
| Scored on this CSV or a fresh draw, same Bot behaviour? | Unknown. The Bot-price rule changed between rounds (74), and that decides 1.7-1.8M a Half for Level choice: gate it on Fills (77) |
| Are non-integer prices allowed? May an order exceed the remaining room? | The engine accepts both (T02); the scorer is unseen. Non-integer prices are out of every Ceiling; oversized orders are in, marked mild rule risk (FC +9% / +11% at 80, +39% / +40% at 40, over the FC without them) |
| Leaderboard cumulative? Last or best submission? | Not in the repo or `docs/COMPETITION_BRIEF.md` |
| Each team its own book, or shared? | The repo engine runs one Trader against the CSV each run; the hosted setup is unknown |
| Is the hosted engine the repo's `main.py` / `ordermatching.py`? | Unknown. No posted R2 / R3 score is in the repo to compare with a backtest (82) |
| Did R3 run at 80? (86) | Not in the repo: `POSITION_LIMIT = 40` at the `r3` commit (`a0fdda6`). The R3 Trader reads `state.pos_limit`, so it would have used 80 if given |
| Did R3 leave the per-Fill sizing edge unused? (88) | Yes, in the repo engine: `ordermatching.py` is unchanged since `18c434b`, and the R3 Trader sizes to `limit - position` (`trading/rounds/round_3/trader.py:186`). Not sized; R3 is not re-submitted |
| 83-85 (insurance submission, risk stance, asking others) | Miles's decisions. Repo fact: Penny's Edge is the same at every Bot price (T11) |

### Opportunity checklist (not in the council file)

| item | evidence | for the strategy phase |
|---|---|---|
| Every Burst and ramp falls 6-19 ticks before an Expiry, and the Trader knows each Expiry | T09: Bursts 994, 1989, 2984, 3492, 3990 against Expiries 1000-4000 | Arm the probe and limit tail exposure in that window; 5 events on one seed, not a rule |
| Fair value's tails are too thin: the 3 / 7 floor prices Burst risk | T10: tail Lots "mispriced" by 240k / 134k lose 326k / 756k at Settlement | Never Take or lean on tail Fair value near Expiry; a Burst-aware Fair value is untested |
| The FC ends every Option at the limit; its inventory loses 38k / 42k | T10: \|end\| 80.0 on the FC path | The Edge-only plan holds Settlement risk; flatten fails the keep rule, so test an end-of-life rule at bench against Inventory PnL |
| Choose Levels by Mid unless the choice is Position-aware | T10: greedy on Mid +94k / +52k over greedy on FV | Fair value pays inside a planner (FC +86k / +108k over Mid) and loses as a side filter |
| First ~20 ticks of each Half's first Option have no Fair value | T04, T10 | Quote against Mid there; that Edge is outside every FC here |
| Without oversized orders the best fixed rule changes | T06: at 40 Skip-1 1.46M / 1.57M, Clear-1 0.14M / 0.15M | If the scorer rejects oversized orders, Level choice must re-plan, not just shrink |
| Spot's PnL sign is set by Bursts, not by Edge | T08: Penny Edge 40k / 40k, Burst-window Inventory PnL -44k / -90k | Pull the sell on probe detection (56) and run 51; net effect at bench |
| The self-cross hazard is Contradicted | T02: our orders never meet | No guard needed; both sides filling at spread 2 is a zero-Edge round trip |
| option_010 expires a tick early | T04, T11 | Expiry from the one-price book, not listing + 499 |
