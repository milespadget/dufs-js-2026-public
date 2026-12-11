# 04: Covariance reset check (in-sample windows only)

**What to build:** a truth-scored check of the filter's covariance reset at Closed-set changes, on **in-sample windows only** (no held-out look). Over the first 10 ticks after each change, it measures z sd and retained Edge for two arms: reset (v1) and carrying each still-Closed group's variance (diagonal only). The cases are the real NVDA 1501/1576 change inside GOOG's window and in-sample pseudo cases with two Stocks Closed (from the analysis's stress cases). Bench can't judge this, because it scores Edge against the reset filter's own NAV.

**Blocked by:** 02 (Filtered price on Closed ticks)

**Status:** resolved

- [x] The check lives with the Round 3 analysis code, uses the Trader's own Fair value step for both arms, and reads in-sample ticks only
- [x] z sd and retained Edge reported per arm over ticks 1-10 after each change
- [x] Carry adopted in the Trader only if reset's z sd is over 1.3 **and** carrying improves retained Edge; otherwise reset stays. Verdict in the notes
- [x] `just check` passes
