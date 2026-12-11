# 05: In-sample variant selection

**What to build:** choose one combination of variants using **in-sample numbers only**. Each variant is a module-constant switch, judged in order against the previous step by the keep rule applied to in-sample (`total_pnl` and Edge do not fall, breaches 0):
1. λ on Open-tick Takes (TRIO −0.3, PLUS −0.1, F-06's in-sample choice, no refit)
2. λ also on Closed ticks
3. λ also on Quotes
4. TRIO Offset 2 Quotes
5. Quote price clamped to Fair value: `min(Mid − 1, ceil(Fair) − 1)`, mirrored on the sell side

**Blocked by:** 02 (Filtered price on Closed ticks), 04 (Covariance reset check)

**Status:** resolved

- [x] Every bench comparison reads in-sample numbers only; held-out output is not looked at or recorded
- [x] Each step's in-sample `total_pnl`, Edge and breaches recorded in the notes with its verdict
- [x] One chosen combination set in the Trader's constants and recorded in the notes; any tuned constant carries a one-line source
- [x] `just check` passes
