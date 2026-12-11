# 03: Confirm the shipped Trader against ticket 10, and the Bench runs row

**What to build:** Proof that the Trader we submit is the setting ticket 10 adopted. The variance report gains a
"trader.py (shipped)" row, running the Trader as it is, and asserts that row's Edge, mark term, realised total,
Inventory PnL sd and 5th and 95th percentiles equal the "shade 1/100" row. The report is run by hand (too slow for
`just check`). Then bench with FX attribution on the shipped Trader, and one row in the Round 2 notes. Spec:
`.scratch/round-2-shade/spec.md`.

**Blocked by:** 01 (Shade in the Trader, with the report's "off" pinned).

**Status:** resolved

- [x] The report's shipped row equals "shade 1/100", and the run reproduces ticket 10, USD in-sample / held-out:
      Edge given up 7,815 / 5,535; Inventory PnL sd 73,598 / 62,593; 5th percentile +107,624 / +205,242; realised total
      +236,027 / +419,605. The ticket 10 table's other rows are unchanged
- [x] `just bench --round 2 --fx --attribution` on the shipped Trader: in-sample and held-out `total_pnl`, max |Balance|
      and breaches per currency (0 in every currency, both Halves), capture %
- [x] Round 2 notes, Bench runs table: one "v2 Shade 1/100" row, and one line that held-out falls 11,105 USD against v1
      as ticket 10 predicted, which the keep rule for risk controls accepts. The parameter budget table is unchanged
- [x] `just check` passes
