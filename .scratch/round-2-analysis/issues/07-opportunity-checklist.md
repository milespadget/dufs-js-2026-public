# 07: Opportunity checklist

**What to build:** Every item on the opportunity checklist is reported found or absent, with numbers from both Halves.

**Blocked by:** 04, 06

**Status:** resolved

- [x] Stable / drifting assets (drift, trend, Fair value choice).
- [x] Wide fills: empty or thin book sides, and how far from Fair value Bots trade on those ticks.
- [x] Predictable Bots: activity, size or direction repeating at fixed timestamps or periods, within and across Halves and Pairs.
- [x] Mean reversion to a fixed long-run level per Pair.
- [x] Options: absent (no option products), stated with evidence.
- [x] Named counterparties: absent (Bot file has no buyer/seller IDs), stated with evidence.
- [x] Product groups: constant sums/products, mirrored Pairs, beta-linked returns (beta, R²), discrete jumps that snap back.
- [x] Market making: Bot volume reachable inside the spread and its Edge against Fair value per Pair.
- [x] `just check` passes.

Done: `checklist_section` in `round_2/analysis.py` writes a found / absent table plus detail per item, after the Ceilings; new helpers `fisher_g` (common/stats, tested on two hand-worked cycles and white noise) and `inside_quote` (tested on hand books). 557 tests, 103 hold. Absent: drift (no |t| above 1.1), wide fills (no empty sides; thin 2-Lot best levels only on EUR_GBP and EUR_JPY, 1-2% of ticks, Bot Edge facing them no different), predictable Bots (no Fisher-g period holds, no same-tick repeat across Halves, no Bot activity, size or direction link across Pairs), mean reversion to a fixed level (no ADF holds; Half means shift 1-4 in-sample sds), options, named counterparties (Bot columns are prices, volumes, product, timestamp). Found: product groups (GBP_JPY - GBP_USD - USD_JPY in logs, ratio 0.06 / 0.08, which is the triangle identity already in ticket 06; the other two triangles 0.36-0.44; EUR_GBP and EUR_JPY 3-sd jumps reverse about half within 5 ticks, t about 10, likely the same Mid noise as their lag-1 ACF; GBP_JPY returns on GBP_USD R^2 0.87 / 0.89), market making (99% of Bot Lots reachable one tick inside the spread, same-tick Edge vs Fair value positive and holding on every Pair: 6.3-6.8 USD per Lot on EUR_USD and GBP_USD, 5.9-6.2 on USD_JPY, about 10 on GBP_JPY, 2.3-4 on the crosses; EUR_GBP only just holds at t 2.1 / 2.2; this is before Markout, and ticket 05's keep is positive only on USD_JPY). Thin = best level under 3 Lots, jump = 3 sd, snap-back read at 5 ticks, constant = ratio under 0.1: all fixed before looking at the verdicts, none tuned.
Not findings tests, stated as descriptive in the notes: beta / R² of returns (the Mid-change correlations are the test), same-tick correlation across Halves (one number), constant-combination ratios.
