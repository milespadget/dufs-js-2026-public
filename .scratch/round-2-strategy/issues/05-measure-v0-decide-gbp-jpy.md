# 05: Measure v0 and decide GBP_JPY

**What to build:** A full attribution of the v0 Trader (03 + 04) per Half, recorded in the Round 2 notes: USD PnL, breaches per currency, capture % per Pair and tactic, each tactic's contribution separately (cross Takes, Quotes per Pair), every gap over 1% of a Ceiling named (Quote price, book priority, Limit-blocked Edge, Markout, Inventory PnL), and EUR and GBP Inventory PnL labelled as variance, not signal. The verdict on Limit-blocked Edge for USD_JPY and EUR_JPY with GBP_JPY never quoted: if it is near zero, the JPY limit doesn't bind, GBP_JPY stays off, and tickets 07 and 08 close as not needed. Also states whether JPY-using Takes push out higher-Edge Quote Fills later in the same tick. Spec stories 30-31, 40-43.

**Blocked by:** 02 (Limit-blocked Edge and capture % in the attribution), 04 (Crosses).

**Status:** resolved

- [x] Attribution tables for both Halves in the Round 2 notes, with in-sample and held-out USD PnL and breaches
- [x] Each gap over 1% attributed to a named cause
- [x] GBP_JPY verdict written down with the Limit-blocked Edge numbers behind it; 07 and 08 marked not needed if it is near zero
- [x] No parameter added in this ticket
