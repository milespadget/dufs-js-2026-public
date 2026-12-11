# Round 4 analysis (Options on Spot)

Status: resolved

## Problem Statement

Round 4 opened Mon 8 Dec 17:00 UK and is due Wed 10 Dec 17:00 UK. The organisers' simulator repo shipped `Round_4.csv` and `Round_4_bots.csv` in its `r4` commit, but no brief yet. Eleven products trade: Spot (BTC_SPOT) and ten Options (option_001 to option_010), digital calls that are Live one after another, each for about 500 ticks. The same commit changed the simulator's position limit from 40 to 80, and the launch deck still says 40.

Two chat council sessions produced `trading/rounds/round_4/Round4_council_ideas.md`: 88 numbered facts, engine claims, ideas and PnL figures, all unverified, many from Trader runs on a replica simulator I don't have. Every one of them must be checked before any of it can feed the strategy. I am not strategising now: I want the disciplined, blind-by-Half analysis we ran for Round 3, tailored to Options, plus a verdict on every council idea, so that the later strategy phase can combine the viable ideas with whatever else the data shows.

Our bench can't run Round 4 yet: the simulator submodule pointer predates the Round 4 data, and bench takes its position limit from the simulator's `main.py`, so pulling the new data would silently change Round 1-3 bench numbers from limit 40 to 80.

## Solution

A repeatable Round 4 analysis (`just analyse 4`) that pulls the data, records what is known of the brief, and runs per product and Half: the descriptive sections from earlier rounds, the Option Fair value with the Strike and Expiry a Trader can infer, Bots against the book and against Fair value, a Ceiling, Feasible Ceiling and greedy causal floor for Option Level choice and for Spot, Spot Burst detection and a directional bound per Burst, an Option-ramp event study, robustness under perturbed Bot files, and a verdict table covering all 88 council ideas. Bench gains a `--limit` option and runs Round 4 with attribution. Every Ceiling is reported at limit 80 (headline) and 40. Output is a generated section in the round's notes plus figures, with a hand-written summary on top. No strategy and no Trader are written.

## User Stories

### Data, brief and bench
1. As a competitor, I want Round 4's book and Bot data pulled into the simulator submodule and the pointer committed, so that every analysis and bench run uses the same data.
2. As a competitor, I want bench to take the position limit from a `--limit` option defaulting to 40, so that pulling the new simulator (whose `main.py` now says 80) leaves Rounds 1-3 unchanged.
3. As a competitor, I want Round 1-3 bench numbers re-run after the pull and shown unchanged, so that I know the update changed nothing under us.
4. As a competitor, I want the round doc to record what is known: products, Option payoff, Live windows, data files, Halves, the limit conflict (80 in the simulator, 40 in the launch deck) and that the brief is not yet released, so that I never need the repo or chat to recall the rules.
5. As a competitor, I want the round doc to state that `strike` and `expiry_timestamp` are CSV columns the Trader's state does not carry, so that no analysis or Trader assumes it can read them.
6. As a competitor, I want bench to run Round 4 in normal mode at limit 80 and at 40, so that I can backtest any Trader on it under either limit.
7. As a competitor, I want bench's Round 3 attribution extended to Round 4: Edge against Fair value (Options) or Mid (Spot), mark term, capture % against the Feasible Ceiling, Limit-blocked and book-priority Lots, per product (Options also pooled), side and Half, so that capture is reported on every bench run as CLAUDE.md requires.
8. As a competitor, I want a Position held through an Expiry shown to mark at exactly the Settlement, and no Option shown Live across the Half boundary, so that I know bench needs no settlement logic.

### Engine facts (council §2)
9. As a competitor, I want each engine claim confirmed on a hand-built book through the vendor engine: Bot BUY before Bot SELL; market volume filling before ours at each price; Fills at our price; the limit checked Fill by Fill; the book reloaded each tick (our Takes don't persist); the mark from the CSV's L1; the expiry-tick book collapsing to one level; an order for an unknown product raising, so that every Ceiling rests on rules I have seen hold.
10. As a competitor, I want the limit arithmetic of council §2.1 (sell 40 then buy 70 from flat at limit 40; the start-of-tick Position range that keeps full capture on both sides at 80) checked by hand-built example, so that the sizing claims are either confirmed or dropped.
11. As a competitor, I want the self-cross at spread 2 and the inside Quote at spread 1 checked, so that those hazards are facts, not guesses.
12. As a competitor, I want each rule-risk mechanism (non-integer, zero or negative prices, fractional quantities, oversized orders, no self-trade check) confirmed accepted or not by the engine, so that their status is known; all but oversized orders stay out of every Ceiling.

### Halves and descriptive facts (council §1)
13. As a competitor, I want the ticks split into Halves (1-2500 in-sample, 2501-5000 held-out) before any calculation, with anything that would need a tick outside its Half dropped, so that no statistic for one Half sees the other.
14. As a competitor, I want each Option's Live window, first and last Live tick, Strike and Settlement listed per Half, and the council's listing and expiry timestamps checked, so that the product calendar is a fact.
15. As a competitor, I want the council's rule "Strike = Spot Mid on the first Live tick, Expiry 499 ticks later" tested on all ten Options against the CSV columns, so that I know whether a Trader can infer both.
16. As a competitor, I want plots of Mid, best bid/ask and spread over time for Spot and each Live Option, with Expiries marked, so that I see each product's shape first.
17. As a competitor, I want the spread distribution, Mid-change distribution, share of no-change ticks and level structure (gaps and volume at L1-L3) per product and Half, with Options split by moneyness, so that I can check the council's spread-13-narrowing-to-4 and volume claims.
18. As a competitor, I want the pre-listing and post-Expiry books described (all zeros; 100/100 or 0/0, with volume and levels), so that the crash guards a Trader needs are known.
19. As a competitor, I want Spot's Mid-change sd, robust (IQR-based) sd, lag-1 autocorrelation and its jumps (size, tick) per Half, so that I can check the 20 vs 12.5 claim and the 400-600 jumps.
20. As a competitor, I want the dynamics tests earlier rounds ran (lag autocorrelation, variance ratios, drift) on Spot per Half, so that I know whether Spot is a random walk.

### Option Fair value
21. As a competitor, I want an Option Fair value per tick from the books alone: the Bachelier digital 100·N((S − K)/(σ√τ)) on Spot's Mid at tick t, with the inferred Strike and Expiry and a robust σ from past Spot changes inside the Half, so that Edge and Ceilings use a value a Trader could compute.
22. As a competitor, I want the fit of three candidates to each Option's Mid per Half (Fair value on Spot at t, Fair value on Spot at t − 1, the Mid itself) reported as RMSE, mean residual per Option and the lag-0 and lag-1 correlation of Mid change with Fair value change, so that the council's lag-1 and σ ≈ 12.5 claims are confirmed or not.
23. As a competitor, I want the implied σ backed out of Option Mids compared with robust and raw Spot σ, so that I know which σ the book uses.
24. As a competitor, I want the K + 0.5 continuity question and the size of each Option's slow Mid-minus-Fair-value offset measured, so that ideas 33 and the continuity note get numbers.
25. As a competitor, I want Fair value compared with Settlement (calibration of Fair value against outcome per Half), so that I see whether Fair value is biased, for scale only.
26. As a competitor, I want the delta per Lot over an Option's life measured against Spot's limit and spread, so that the hedging idea (36) gets a cost.

### Bots
27. As a competitor, I want the share of ticks where each Bot's price equals the opposite L1, L2 and L3 per product and Half, so that the "Bot at opposite L3 100% of the time" claim is checked, and the same shares for Round 3 beside it.
28. As a competitor, I want Bot quantity distributions per side, product and Half, Options split by moneyness, so that the ~70 Lots on Options, ~9 on Spot and "same at all moneyness" claims are checked.
29. As a competitor, I want how predictable Bot quantity is from past ticks (autocorrelation, error of a causal running estimate), so that the strategy phase knows what learning Bot quantity can do (ideas 8, 13, 14).
30. As a competitor, I want each Bot's price against Fair value, so that I know whether Bots trade at Edge to us at every Level choice.
31. As a competitor, I want the Option Bot flow in the last ~35 ticks before each Expiry compared with Settlement, so that the "right in only 3 of 6" claim is checked.

### Option Level choice Ceilings (ideas 1-26)
32. As a competitor, I want a Ceiling per Option and Half: every Bot Lot filled at the best price that still fills it, measured against Fair value, ignoring the limit, so that I know the scale.
33. As a competitor, I want the Feasible Ceiling per Option and Half: the per-tick, per-side Level choice (Penny, Skip-k, Clear-k) with Bot quantity known, book priority, Bot BUY before SELL and the Fill-by-Fill limit, so that I know the most a Trader could earn.
34. As a competitor, I want the greedy causal floor beside it: Level choice from Bot quantity estimated from past ticks only, so that the gap measures what knowing Bot quantity is worth (the council claims ~0.3M).
35. As a competitor, I want the Edge of each fixed rule (Penny only, Skip-1, Clear-1, Clear-2) per Half, so that ideas 1, 3, 4 and 5 get numbers against the Feasible Ceiling.
36. As a competitor, I want the Feasible Ceiling split by Level choice used (Penny, Skip-1, Clear-1, Clear-2), so that I see where the Edge comes from.
37. As a competitor, I want Edge with and without oversized orders (buy sized to 2L, sell to L + Position), marked mild rule risk, so that ideas 16, 17, 24 and 25 get numbers at both limits.
38. As a competitor, I want the start-of-tick Position that maximises the Feasible Ceiling, and Edge with start-of-tick Takes to reset Position, so that ideas 18, 19 and 21 are checked.
39. As a competitor, I want the Ceiling and the Feasible Ceiling against both Fair value and Mid, so that the council's "Fair value as reference is negative" (27) is separated from how we measure Edge.
40. As a competitor, I want every figure at limit 80 and 40, so that the limit question doesn't change any verdict unseen.

### Fair value and expiry ideas (27-48)
41. As a competitor, I want the mispriced Lots on the book (|Fair value − Mid| beyond the half-spread) counted and valued as a Take Ceiling per Half, so that ideas 30 and 32 get a Ceiling.
42. As a competitor, I want the last-Live-tick value (Fair value from known Spot against the book) per Option, so that ideas 40-42 get numbers.
43. As a competitor, I want the Edge of Quotes a Fair value guard (idea 28) would have blocked, measured within the Feasible Ceiling, so that the guard's cost or gain is priced.
44. As a competitor, I want the pin-risk exposure (Fair value between 20 and 80 in the last ~20 ticks) priced as a risk control: Edge given up against Position-value variance removed, so that ideas 37 and 39 follow the keep rule.

### Spot (ideas 49-61)
45. As a competitor, I want a Spot market-making Ceiling and Feasible Ceiling with book priority per Half, so that ideas 49, 50, 58 and 59 are checked against "Bots ~9 Lots never reach past L1".
46. As a competitor, I want every Spot Burst found from the Bot file (side, start, length, Lots per tick) and the Spot move after it, per Half, so that the 4-buy-1-sell and "jump 2-3 ticks later" claims are checked.
47. As a competitor, I want a directional Ceiling per Burst (perfect foresight within the limit), so that the Burst idea has a loose bound for scale.
48. As a competitor, I want the ticks on which a Quote at ask + 3 or bid − 3 would have filled, from the book and the Bot file, matched to Bursts, with false triggers and detection delay per Half, so that I know whether a Trader can see a Burst (ideas 51, 52, 55, 56).
49. As a competitor, I want Spot book imbalance, depth and Bot quantity outside Bursts correlated with the next Mid change, so that idea 60 is checked.
50. As a competitor, I want an event study of Option-Bot ramps against Spot Bursts (which ramp came first and by how many ticks, ramps without a Burst) and whether a ramp is visible to a Trader, so that ideas 53 and 61 are checked, descriptive only.
51. As a competitor, I want each Burst's effect on the Live Option (book before and after, Settlement) shown, so that ideas 54 and the option_004 reversion are checked.

### Robustness (ideas 72-77)
52. As a competitor, I want each seed-specific fact (council idea 72) reported separately per Half, so that I see which facts held in both.
53. As a competitor, I want the main Option Feasible Ceiling and the fixed-rule Edges recomputed on perturbed Bot files (Bot price at opposite L1, at L2, random L1-L3; quantity ×0.5 and ×2), so that I see how each Level choice degrades on a fresh draw.
54. As a competitor, I want a list of the crash guards a Trader needs, each tied to a book shape seen in the data, so that the strategy phase starts with them known.

### Verdicts and summary
55. As a competitor, I want one row per council idea (1-88): the claim, its measured status (Confirmed / Contradicted / Partly / Needs organiser answer / Strategy-phase), the Ceiling where one applies at 80 and 40, and a verdict (Viable / Not viable / Rule risk), so that the strategy phase can pick from a checked list.
56. As a competitor, I want the competition-level points (78-85, 86-88) listed as questions for me, with any I can answer from the repo answered, so that nothing is lost.
57. As a competitor, I want an opportunity checklist (as in Round 3) listing anything the data shows that the council missed, so that the strategy phase isn't limited to the council's ideas.
58. As a competitor, I want a hand-written summary at the top of the notes, with the headline Feasible Ceiling per Half at 80 and 40 and the top viable ideas, so that the strategy phase starts from one page.

## Implementation Decisions

- Session shape is Round 3's: a round analysis module run by `just analyse 4`, writing a generated block into the round's notes and figures into the round's figures folder, with findings recorded through the shared findings recorder and its holds rule. Every number for both Halves.
- Bench gains a `--limit` option, default 40. Round 4 runs at 80 (headline) and 40. No other change to how bench reads the simulator; nothing inside the simulator is edited.
- Bench attribution for Round 4 reuses the Round 3 normal-mode attribution path. Options are measured against Option Fair value, Spot against its Mid; Option rows are reported per Option and pooled.
- Halves are 1-2500 and 2501-5000; they coincide with options 1-5 and 6-10. Statistics never cross the boundary.
- Option Fair value is the Bachelier digital on Spot's Mid at tick t (not t − 1: a book priced off t − 1 is staleness to earn, not to copy), σ a robust IQR-based estimate from past Spot Mid changes inside the Half, Strike and Expiry inferred from the books (Strike = Spot Mid on the first Live tick, Expiry = listing + 499), only after that rule is shown to hold on all ten Options. The CSV `strike` and `expiry_timestamp` columns are used only to check the rule. Fit candidates: Fair value at t, at t − 1, and the Mid; Settlement is a check only.
- Spot's Fair value is its Mid.
- Option Ceilings come in three levels per Half and limit: Ceiling (all Bot Lots at the best filling price, no limit), Feasible Ceiling (per-tick Level choice with Bot quantity known, book priority, Bot BUY before SELL, Fill-by-Fill limit; look-ahead on opportunities as the Glossary definition allows), and the greedy causal floor (Bot quantity from past ticks only). Spot's market-making Ceiling uses the same Level-choice computation.
- Oversized orders count in Ceilings, marked mild rule risk. Non-integer, zero and negative prices, fractional quantities and self-trades are confirmed in the engine and kept out of every Ceiling.
- Council claims are re-measured from scratch. Their PnL figures are shown beside our numbers but not reproduced; no council Trader is run or rebuilt (the council's zip isn't available, and we will write our own Trader in the strategy phase). The council file stays unchanged as an input.
- Ideas that are Trader designs (e.g. 8, 9, 10, 11, 13, 14, 15, 77) are marked Strategy-phase; the analysis measures the facts they depend on (Bot quantity predictability, Feasible Ceiling vs greedy floor, Burst detectability).
- Risk controls (pin-risk cap, flatten near Expiry, delta hedge, inventory penalty) are priced as cost in Edge against Position-value variance removed, per the CLAUDE.md keep rule, with no Ceiling.
- Robustness perturbs only the Bot file (price rule and quantity), recomputing Ceilings; no fresh book draw is synthesised.
- Glossary terms added in the grilling session: Spot, Option, Strike, Expiry, Live, Settlement, Burst, Penny, Skip-k, Clear-k, Level choice.
- Priority order if time runs short: (1) data, round doc, bench `--limit` and Round 4 run with attribution; (2) engine facts and descriptive facts (§1-2); (3) Option Fair value and Option Level-choice Ceilings, Feasible Ceiling and floor (ideas 1-26); (4) Spot Bursts and Spot Ceilings (49-61); (5) Fair value and expiry ideas (27-48); (6) robustness (72-77). The verdict table is filled as each section lands. Target: analysis finished by Thu 10 Dec 10:00 UK, leaving the rest of the day for strategy.

## Testing Decisions

- Good tests check external behaviour against values worked out by hand from small books, never recomputed the way the code does it; numeric checks use `assert_allclose` with stated tolerances.
- Seam 1, bench's per-Half run (existing seam): hand-built Round 4 books through the vendor engine. Cases: Bot BUY processed before Bot SELL; market volume at a price filling before ours; Fill at our price; a Fill clipped mid-order by the limit; a Take not persisting to the next tick; mark from CSV L1 unaffected by our Takes; an expiry-tick book with one level; an order for an unknown product raising; `--limit` 40 vs 80 changing a clipped Fill by a known amount; a Position held through Expiry marking at Settlement; attribution Edge against Fair value. Expected cash, Positions and PnL by hand in comments.
- Seam 2, Option Fair value: a short book sequence where Spot's first Live-tick Mid gives the Strike, with Expiry inferred; Fair value at known S, K, σ, τ checked against a textbook normal-CDF value; robust σ on a series with one jump checked against its hand-computed IQR value; behaviour on the last Live tick and on the expiry tick.
- Seam 3, Option Level-choice Edge: one tick with a known book and Bot price and quantity where Penny, Skip-1 and Clear-1 each give a hand-computed Edge; a case where the limit clips the Bot SELL after the Bot BUY freed room; a 3-tick sequence where the Feasible Ceiling and greedy floor differ by a known amount; a case with no positive Edge (both 0).
- Seam 4, Burst detection: a short Bot and book sequence with one Burst and one isolated large Bot order, where a Quote at ask + 3 fills on known ticks, giving a known detection delay and one false trigger.
- Descriptive and event-study sections stay untested in the round module, as in Rounds 1-3; their shared helpers already have tests.
- Prior art: the bench tests and the Round 3 analysis tests (hand-built books, independent arithmetic in comments), and the shared fill and stats tests.
- `just check` after every change.

## Out of Scope

- Any strategy, Trader, tuning or submission for Round 4.
- Running, rebuilding or reproducing the council's Traders or PnL figures.
- Changing anything inside the simulator.
- Synthesising a fresh book draw (only Bot-file perturbations).
- Answering the competition-level questions (78-85); they are listed for me.
- Re-tuning or re-submitting Round 3 (ideas 86-88 are recorded, not acted on).

## Further Notes

- Decisions from the grilling session on 2026-12-09 (Q1-Q21): Round 3 session shape (Q1); pull `r4` and check Rounds 1-3 (Q2); limit 80 headline with 40 beside (Q3); facts re-measured, tactic ideas get mechanism, Ceiling and verdict, competition points as questions (Q4); no council zip, our own Trader later (Q5); rule-risk handling (Q6); priority and cutoff (Q7); bench `--limit` default 40 (Q8); Glossary terms (Q9); Fair value on Spot at t (Q10); inferred Strike and Expiry (Q11); Ceiling, Feasible Ceiling and greedy floor (Q12); Settlement verified, not coded (Q13); Bot-file perturbations (Q14); Spot Fair value and robust σ (Q15); Spot Ceilings and Burst detection (Q16); ramp event study (Q17); engine facts on hand-built books (Q18); Round 4 bench attribution (Q19); verdict table (Q20).
- Already seen while grilling: bench imports the limit from the simulator's `main.py` (now 80, `MAX_TICKS` 5000); the Trader's state carries only orderbook, positions, products and pos_limit; the Bot file's first row matches the opposite L3 for Spot and option_001.
- The council's "Half 1 = ticks 0-2500, options 1-5" matches our in-sample Half.
- The Round 4 brief is not yet released; when it is, it overrides anything here, especially the limit.
