# 01: Data, round doc and bench `--limit`

**What to build:** Round 4's book and Bot files are pulled into the simulator submodule and the pointer committed. Bench takes the position limit from a `--limit` option (default 40) instead of the simulator's `main.py` (now 80), so Rounds 1-3 reproduce their committed numbers, and Round 4 runs in normal mode at 80 and at 40. The round doc records what is known: products, Option payoff, Live windows, data files, Halves, the limit conflict (80 in the simulator, 40 in the launch deck), the brief not yet released, and that the Trader's state carries no Strike or Expiry. Spec stories 1-6.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Submodule at the `r4` commit, pointer committed
- [x] Bench `--limit` option, default 40, with a test showing a clipped Fill changes by a known amount between 40 and 80
- [x] Round 1-3 bench in-sample and held-out `total_pnl` and breaches shown unchanged
- [x] `just bench --round 4 --limit 80` and `--limit 40` run end to end on a do-nothing Trader
- [x] Round doc filled in as above
- [x] `just check` passes

## Answer

- Submodule at `5edd7e8` (`r4`): adds `Round_4.csv`, `Round_4_bots.csv`; `main.py` `POSITION_LIMIT` 40 -> 80, `MAX_TICKS` 1500 -> 5000. Nothing else.
- Bench owns `POSITION_LIMIT = 40` (no longer imported from `main.py`); `run_section(limit=)` and `--limit` (an error with `--fx`). Test: a greedy buyer clipped at 40 (PnL -105) vs 80 (PnL -225, 40 more Lots at 3 over the Mid). Without the fix the pull broke two existing bench tests.
- Halves now split at `(n + 1) // 2` ticks: Round 4 has 4999 ticks, and `n // 2` put tick 2500 (option_005's Expiry) into held-out. Round 4 Halves are 1-2500 / 2501-4999; 5000-tick rounds unchanged.
- Round 1-3 bench before and after the pull, byte-identical JSON:
  - R1: in-sample 124,764 / held-out 129,397, 0 / 0 breaches.
  - R2 (`--fx`): 236,027 / 419,605, 0 / 0 per currency.
  - R3: 1,568,797 / 1,572,712, 0 / 0.
- Round 4, do-nothing Trader, `--limit 80` and `--limit 40`: ticks 1-2500 / 2501-4999, total_pnl 0 / 0, 0 / 0 breaches.
- Round doc `docs/rounds/round-4.md` filled in. Settlement (100 if Spot Mid on the expiry tick > `strike`, else 0) holds on all ten Options.
