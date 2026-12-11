# 02: Bench metrics for risk and tactic contribution

**What to build:** bench reports what the risk-control decision needs, and a way to price any tactic or control by switching one constant. From the per-product trace, per Half: PnL per Option, its sd across Options, the worst Option, and mean |Position| beside the existing max. Both keep-rule verdicts for a variant against a base: the CLAUDE.md rule (Edge given up against the cap, Inventory PnL sd and 5th percentile from the attribution) and Miles's (held-out PnL improves, or variance falls clearly for under 1% PnL). A variant runner writes a copy of a Trader with one constant rewritten (as the Round 2 offset report does) and benches it, so a tactic's contribution is the difference with it switched off.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Per-Option PnL, sd across Options, worst Option and mean |Position| per Half; tested on a hand-built two-Option run with worked numbers
- [x] Keep-rule verdicts for a variant against a base, both rules side by side; tested on literal inputs where the two rules disagree
- [x] Variant runner: fails loudly if the constant's line is missing or appears twice; tested
- [x] Usable from the bench command (or a small report script) on any Round 4 Trader file
- [x] `just check` passes

## Decisions (Miles, after review)

- Variance measure: Inventory PnL sd over 50-tick blocks (about 50 a Half), Options and Spot apart. The sd across 5 Options is too noisy (about ±30%) to judge a control; per-Option PnL, its sd and the worst Option stay as description, with per-Option paired differences (variant − base).
- "Clearly lower" (Miles's rule) means the Options' block sd is lower in both Halves; no threshold.
- CLAUDE.md rule: Edge cap on Option Edge only, 1% (not 4% of all Edge). The 5th percentile is of 50-tick block PnL (the worst Option stays as description: it covers Settlement swings, which land in one block each at Expiry).
- Options and Spot each get their own verdicts, on their own PnL, block sd and block 5th percentile. Spot's cost test is its PnL (no fall), in place of the Edge cap. A group a control leaves unchanged is not judged, so the Burst trade (ticket 05) is measured on Spot's own numbers.
