# CLAUDE.md

Run `just check` after every change. Typecheck and test always means `just check`.

## Commands
- `just check`: ruff check, ruff format --check, pyright, pytest. Silent on pass.
- `just test`: pytest only.
- `just bench --round N [--fx] [--limit L] [--attribution] --algo <file>`: backtest a strategy file on `vendor/dufs-sim/Data/Round_N.csv`; prints JSON with `in_sample` and `held_out`. `--limit` is the normal-round position limit (default 40, not the simulator's `main.py`). `--attribution` (FX rounds, and Rounds 3 and 4 in normal mode) adds each Half's Edge, mark term and capture % per Pair (or product) and tactic, Inventory PnL per currency (or product), and Limit-blocked and book-priority Lots per Pair (or product) and side. Round 3 adds capture against the Feasible Ceiling per product; Round 4 adds it per Option, pooled (`options`) and book side (`ask` / `bid`), at `--limit` (Spot has no Feasible Ceiling yet); Option Fills before a Fair value exists go to a `no_fair` row, outside capture.
- `uv run python -m trading.rounds.round_4.variant_report --algo <file> --set NAME=VALUE [--limit 80]`: a Round 4 Trader against a copy with one constant rewritten, per Half: PnL, breaches, max and mean |Position|, Edge (all and Options), per-Option PnL with sd and worst (description only), per group (Options, Spot) PnL, Inventory PnL sd and PnL 5th percentile over 50-tick blocks (the measures), pooled Option capture against the Feasible Ceiling, PnL change in total and paired per Option, and both keep-rule verdicts per group (an unchanged group is not judged) and overall. Default limit 80.
- `uv run python -m trading.rounds.round_4.perturbed_bench --algo <file>`: a Round 4 Trader and its Penny (`LEVEL_CHOICE = False`) on Bot files with the Option Bot at the opposite L1, L2, random L1-L3 and Base (`analysis.perturb`, book unchanged), at 80 and 40, per Half: total PnL, the gap, breaches (both runs). A markdown table.

## Layout
Every session follows this per-round layout:
- `docs/rounds/round-N.md`: round N's brief (dates, products, data, rules).
- `trading/rounds/round_N/trader.py`: round N's strategy, the file that gets submitted. `notes.md` beside it holds findings and decisions for that round.
- `trading/common/`: shared helpers for analysis and tooling. A round's `trader.py` must stay a standalone single file, so it can never import from `common/`; copy code in instead.
- `submissions/`: the exact zip emailed for each round, committed as sent.

## Python rules
- Use uv for everything (`uv add`, `uv run`). Never pip.
- Numeric tests use `np.testing.assert_allclose` with stated tolerances (`rtol`/`atol`).
- Expected values come from an independent source (literal, worked example,
  textbook), never recomputed the way the code does it.
- Vectorise with numpy before optimising anything else.

## Trading rules
- The submission is `trading/rounds/round_N/trader.py`: one standalone file, one `Trader` class.
- DUFS strategies must import `Order` with `from datamodel import Order`, which resolves to `vendor/dufs-sim/datamodel.py`.
- Respect the competition's allowed libraries and per-iteration time limit.
- Tune only on in-sample ticks (first half of each round's ticks). Never tune on the held-out second half.
- A change counts only if `held_out.total_pnl` does not fall and
  `position_limit_breaches` stays 0 in both sections.
- Always report both numbers: in-sample and held-out `total_pnl`, plus breaches.
- Keep rule for risk controls (Skew, Shade, cap, Hedge): adopt if the ticket's 5th-percentile rule picks it in-sample, and on held-out the Edge given up stays within the cap and both the Inventory PnL sd and the 5th percentile improve. Realised held-out PnL is not the test for these. Edge changes keep the existing rule.
- Round 4 risk controls: bench reports this rule's verdict beside Miles's (keep if held-out PnL improves, or variance falls clearly for under 1% PnL); Miles decides.

## Per-product method (before tuning)
For every product:
- Name the tactic(s) the mechanics support (market making, taking, arbitrage, directional) and the evidence for each, with numbers from both halves.
- Compute a ceiling per tactic per half:
  - Market making: all available bot volume × best fill edge against fair.
  - Taking / arbitrage: every mispriced unit available × its mispricing, within limits.
  - Directional: perfect-foresight PnL within the position limit. A loose upper bound, for scale only.
- Report capture % against the relevant ceiling on every bench run.
- Attribute any gap over 1% to a named cause before adding parameters.
- Price every risk control: report the PnL it costs against the risk it removes. Drop it if the cost exceeds the risk it removes.
- Start from the simplest version that gets near the ceiling. Add complexity only to close a gap you've measured.
- When tactics share a product, report each one's contribution separately, so one can't hide losses in the other.

## Competition specifics
<!-- Fill in for each competition. -->
- Competition / round: DUFS Quant Fund x Jane Street 2026, 4 rounds (R1 due Thu 4 Dec 17:00 UK). Full facts: `docs/COMPETITION_BRIEF.md`; per round: `docs/rounds/round-N.md`.
- Rules and submission format: one .py file with `class Trader`, `run(self, state)` returning a flat list of `Order`s, Python 3.11; zipped and emailed. Scored on unseen data from the same generator: final PnL = cash + positions at the final mid.
- Allowed libraries: not stated. Use the standard library plus `from datamodel import Order` only.
- Per-iteration time limit: not stated. Keep `run()` constant-time per tick; never recompute over the full history.
- Products: per round, see `docs/rounds/round-N.md` (Round 1: ANCHOR, WALK).
- Position limits: 40 per product in normal rounds (Round 4: 80 in the simulator, 40 in the launch deck, unresolved); Fills are clipped to the limit, not rejected. FX rounds: per currency, see the brief.
- Data location and tick ranges: `vendor/dufs-sim/Data/<round>.csv` plus `<round>_bots.csv`; pick one with `--round N`. Each round's ticks split in half: in-sample first half, held-out second half (Round_1: ticks 1-2500 / 2501-5000). Vendor main.py ran ticks 1-1499 until Round 4 (now all); bench uses every tick.
- New round data: `git submodule update --remote vendor/dufs-sim` pulls the simulator's latest `main` (new `Data/Round_N.csv` + `_bots.csv`); then commit the updated `vendor/dufs-sim` pointer. Never edit files inside `vendor/`.
- FX rounds: pass `--fx` to bench (`just bench --round N --fx --algo <file>`). It reports USD PnL, and `max_abs_position` and `position_limit_breaches` per currency. Without `--fx` an FX round runs with normal-round accounting, so its numbers are wrong but it raises no error. Tracing (per-product cash) raises in FX mode.

## Agent skills

### Issue tracker

Issues live as local markdown files under `.scratch/<feature>/`, with the feature prefixed by round: `.scratch/round-1-<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), recorded as a `Status:` line. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
