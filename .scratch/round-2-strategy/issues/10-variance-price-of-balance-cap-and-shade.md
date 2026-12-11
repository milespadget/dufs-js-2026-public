# 10: Variance price of a Balance cap and a Shade on EUR and GBP (report only)

**What to build:** A section in the Round 2 notes that prices two ways to cut EUR and GBP Balance variance, and a written decision. No change to `trader.py`: variants run as scratch subclasses of the v0 Trader only.

- **Balance cap:** stop quoting the side that would grow |EUR| or |GBP| past the cap. Settings: 25%, 50% and 100% of v0's in-sample max |EUR| and |GBP|.
- **Shade:** move EUR_USD and GBP_USD Quote prices away from Fair value in proportion to the Balance. Settings: 1 tick per 25, 50 and 100 Lots.
- Both are compared against "off" (v0).

For each variant and each Half, report, using ticket 01/02's attribution:
- Edge given up in USD, against "off";
- Inventory PnL sd before ("off") and after;
- spread of total PnL: 5th and 95th percentiles from the noise model below, beside the Half's realised total and Inventory PnL as a sanity check.

**Noise model:** hold each variant's Balance path fixed. Redraw per-tick USD-value changes by block bootstrap from the same Half, block length 10, 1,000 draws. Each block takes the **same tick indices for every currency** (EUR, GBP, JPY together), so correlation between EUR/USD and GBP/USD moves is kept. Total PnL per draw = Edge + Mark term + resampled Inventory PnL. Assumption, stated in the notes: changing a few Fills does not change prices, which holds because the book reloads every tick.

**Decision rule (written before the run):**
1. Choose on in-sample: the setting, or "off", with the highest in-sample 5th percentile of total PnL, provided its Edge given up is under 4% of total Edge in-sample. Ties go to less Edge given up.
2. Confirm on held-out: Edge given up still under 4% of total Edge, and the 5th percentile not below "off". If either fails, the decision is "off".
3. An adopted setting is a fitted number: log it in the Round 2 parameter budget table (cap 2) with its in-sample and held-out effect. If the budget is already full, the decision is "off".

The sweep settings themselves use no budget. Implementing an adopted setting in `trader.py` is a separate change, not part of this ticket.

**Blocked by:** 05 (Measure v0 and decide GBP_JPY). Can run alongside 06-09.

**Status:** resolved

- [x] Bootstrap tested on a small hand-built series: blocks share tick indices across currencies (perfectly correlated inputs stay perfectly correlated in every draw), and block length and draw count are as stated
- [x] Table per variant per Half: Edge given up, Inventory PnL sd before and after, 5th and 95th percentiles of total PnL, realised totals, 0 breaches per currency
- [x] Decision written in the Round 2 notes by the rule above, with the numbers behind it, and the budget table updated if a setting is adopted
- [x] `trader.py` unchanged
- [x] `just check` passes

## Comments

Done: `trading/rounds/round_2/variance_report.py`, with tests in `trading/tests/test_round_2_variance.py`. The table
and the decision are in the Round 2 notes, section "Variance price of a Balance cap and a Shade on EUR and GBP
(ticket 10)". "Off" is v1, the current `trader.py`, not the v0 tracer, because the setting would be built on v1.
The rule picks Shade 1 tick per 100 Lots. In-sample it gives up 2.6% of Edge, and its 5th percentile is +107,624 vs
off's -434,493. Held-out it gives up 1.7%, and its 5th percentile is +205,242 vs +136,176. CLAUDE.md's held-out gate
rejects it: realised held-out falls by 11,105 (+419,605 vs +430,710; 5,535 Edge, 5,570 Inventory PnL noise). That made the
decision "off" at first, following ticket 06's precedent. Revised after review: the 5th-percentile rule wins for risk
controls (new keep rule in CLAUDE.md), so the decision is adopt Shade 1/100, budget slot 1. On held-out: Edge given
up 1.7%, Inventory PnL sd 102k → 63k, 5th percentile +136k → +205k. Building it into `trader.py` is a separate change. 0 breaches per currency
for every variant.
