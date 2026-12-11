# 01: A Trader that quotes around the Wall mid, sized to stay within the limit

**What to build:** The Round 1 Trader replaces the baseline. On every tick, for each product, it takes the Wall mid as Fair value (falling back to the Mid when either side shows fewer than three levels, and skipping the product when a side is empty). It Quotes a bid at floor(Fair value - k) and an ask at ceil(Fair value + k), with k = 1 for ANCHOR and k = 3 for WALK. Sizes use the Skew form with g = 0 (bid = clip(S, 0, 40 - Position), ask = clip(S, 0, 40 + Position), S at full room), so Position can never pass ±40. It has no Takes yet, no absolute price levels and no state between ticks. Spec stories 1-8, 15, 19-31.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] The Trader is one standalone file with one `Trader` class, importing only the standard library and `Order` from `datamodel`
- [x] A static test finds no price-level literals (such as 10000 or 1000) and no other imports in the Trader
- [x] Hand-made books through the section runner: Quotes sit at floor(fair - k) and ceil(fair + k), the Fair value is the Wall mid with three levels on both sides and the Mid otherwise
- [x] Trader `run` on a hand-built state: an empty side, fewer than three levels and the first call raise no exception
- [x] Shift test a: Round 1 in-sample with ANCHOR +50 (book and Bots) gives PnL and per-tick Position equal to the unshifted run (atol 1e-9)
- [x] Shift test b: ANCHOR +50 from tick 1250; the quote centre from `run` on the tick-1250 state equals the new Wall mid; the run's PnL is at least 80% of unshifted; the 20-tick PnL after the jump is printed
- [x] Shift test c: WALK mirrored about 1000 (p to 2000 - p, bids and asks swapped, Bot buys and sells swapped) gives equal WALK PnL and Position negated on every tick
- [x] Shift test d: WALK +500 gives PnL and per-tick Position equal to the unshifted run
- [x] 0 breaches in every shift test
- [x] In-sample bench total PnL, breaches and max |Position| per product recorded in the round notes beside the baseline's (no held-out run)
- [x] `just check` passes
