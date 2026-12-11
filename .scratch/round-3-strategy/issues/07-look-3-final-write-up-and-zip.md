# 07: Look 3 of 3: final write-up and submission zip

**What to build:** the last permitted look at held-out results, a write-up, and the submission zip. One `just bench --round 3 --attribution` run on the final `trader.py`. The write-up in the Round 3 notes states, clearly and up front, the PnL of `trader.py` in both Halves, then breaches, capture per product, and the choices made (v1 defaults, 04's verdict, 06's adopt or revert). Only once every check passes is `trader.py` zipped in the same way as rounds 1 and 2, ready for the user to email. The zip is committed to `submissions/` only after the user confirms they sent it.

**Blocked by:** 06 (Look 2: held-out check of the chosen combination)

**Status:** resolved

- [x] Write-up opens with: "trader.py PnL: in-sample X, held-out Y" (from this run's `total_pnl`)
- [x] `position_limit_breaches` is 0 for every product in both Halves; if not, stop and do not zip
- [x] `just check` clean, including the Python 3.11 compile of `trader.py`
- [x] The zip contains exactly the final `trader.py`, named like the earlier rounds' zips; the user is told where it is
- [x] Notes record this as Look 3 of 3; no changes to `trader.py` after this run
