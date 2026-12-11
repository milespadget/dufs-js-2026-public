# 03: Analysis skeleton and descriptive facts

**What to build:** `just analyse 4` runs and writes a generated block into the Round 4 notes plus figures, with ticks split into Halves before any calculation. It reports: each Option's Live window, Strike and Settlement per Half; the test of "Strike = Spot Mid on first Live tick, Expiry = listing + 499" on all ten Options against the CSV columns; Mid / bid / ask / spread plots with Expiries marked; spread, Mid-change, no-change share and level structure (gaps, volume at L1-L3) per product and Half, Options split by moneyness; pre-listing and post-Expiry books; Spot raw and robust sd, lag-1 autocorrelation, jumps, and the earlier rounds' dynamics tests. Spec stories 13-20.

**Blocked by:** 01

**Status:** resolved

- [x] `just analyse 4` regenerates the block idempotently
- [x] No statistic uses a tick from the other Half
- [x] Strike/Expiry rule result stated per Option
- [x] Every number reported for both Halves
- [x] `just check` passes

## Result

`trading/rounds/round_4/analysis.py` (`just analyse 4`) writes the generated block into `trading/rounds/round_4/notes.md` and `figures/BTC_SPOT.png`, `figures/options.png`, `figures/dynamics.png`. A second run leaves notes.md byte-identical. Halves are split at (n + 1) // 2 (1-2500 / 2501-4999) before `describe`. Each Option is Live in one Half only, so its Live statistics exist for that Half alone. Its dormant book in the other Half is reported as book shape.

- Strike rule (Strike = Spot Mid on the first Live tick) holds on 10 of 10 Options. Expiry rule (listing + 499) holds on 9 of 10: option_010 lists at tick 4501 and expires on the round's last tick, 4999. Settlement equals the payoff on 10 of 10. Council §1.1 windows, Strikes and Settlements are Confirmed.
- Near-money (20 <= Mid < 80) spread is 13 on every tick in both Halves, narrowing to 4 at the extremes. Option volume L1 / L2 / L3 is about 21 / 41 / 361 (council: 30-40 at L2).
- Book shapes outside the Live window match on every row:
  - pre: all 0
  - expiry: one price, volume 160
  - post: the Settlement at volume 0

  A settled-0 post book is identical to a pre-listing book.
- Spot: raw sd 19.5 / 20.6, robust sd 12.6 / 11.9, lag-1 ACF +0.015 / +0.016. Jumps: in-sample +414, +508, -365; held-out +615, +124, +527, +95. None of the 27 dynamics tests holds. The in-sample lag-6 ACF of -0.20 comes from the +508 / -365 pair 6 ticks apart and disappears once jumps are dropped.
