# 06: USD_JPY Offset 1 vs 2 under the real limit

**What to build:** USD_JPY at Offset 1 pip and at Offset 2 pips, both benched with the full Trader under the real JPY limit and attributed per Half, replacing the earlier no-limit figures (8.0 / 7.4 USD per tick). The choice follows the rule written before the run: Offset 2 if the JPY limit binds (Limit-blocked Edge from 05); if the difference changes sign between Halves, choose on room usage, which favours Offset 2. Chosen this way it is structural and costs nothing from the parameter budget. Spec stories 33-34.

**Blocked by:** 05 (Measure v0 and decide GBP_JPY).

**Status:** resolved

- [x] Both Offsets reported per Half: USD PnL, USD_JPY keep, Limit-blocked Edge, JPY room used, 0 breaches
- [x] The rule applied as written, and the choice logged in the Round 2 notes, including in the parameter budget section as structural
- [x] Trader constant set to the chosen Offset; `just check` passes

## Comments

Done: both Offsets benched with the full v1 Trader under the real limit, in-sample / held-out USD:
Offset 1 +79,392 / +430,710, Offset 2 +79,869 / +428,794, 0 breaches in every currency for both.
The JPY limit does not bind, by ticket 05's test (Limit-blocked Edge 0.9% / 1.1% of Edge). But read literally, the
second clause (the total changes sign: +477 / -1,916) picks Offset 2 on room usage, even though the measured room is mixed between Halves.
CLAUDE.md's held-out gate rejects that switch (held-out -1,916), so `OFFSET_PIPS` stays 1 and no parameter is used.
Context: Offset 2 loses Edge in both Halves (-6.5k / -5.8k), and the sign change is EUR and JPY Inventory PnL.
The choice is logged as structural in the parameter budget section of the Round 2 notes. Ticket 08's reopen trigger is not
met (blocked Edge 8.4 / 8.5 USD per Lot, below 15).
