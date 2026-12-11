# 07: GBP_JPY on the JPY-reducing side only (conditional)

**What to build:** Only if 05 found large Limit-blocked Edge. GBP_JPY is quoted only on the side that brings the JPY Balance toward zero, one tick inside as on the other Pairs, and benched per Half against "never quote". It is kept only if the room it frees earns more on the other JPY Pairs than the up-to-7 USD per Lot each unwind costs, and held-out PnL does not fall. Zero-parameter rule: the simple test applies (Round 1 lesson 1). Spec story 32.

**Blocked by:** 06 (USD_JPY Offset 1 vs 2 under the real limit).

**Status:** wontfix

- [x] If 05 marked this not needed: close with a note pointing at 05's numbers
- [x] When closing as not needed, delete the unread GBP_JPY mode constant from the Trader (and any test of it); `just check` passes
- [ ] Otherwise, hand-worked Trader test: GBP_JPY orders only on the JPY-reducing side, none when JPY is zero
- [ ] Both variants per Half: USD PnL, GBP_JPY keep, Limit-blocked Edge on USD_JPY and EUR_JPY, 0 breaches, recorded in the Round 2 notes
- [ ] Trader GBP_JPY mode set by the result; `just check` passes

## Comments

Closed as not needed by 05. The numbers are in the Round 2 notes, section "v1 attribution and the GBP_JPY decision": the blocked Edge is near zero, so GBP_JPY stays off.
