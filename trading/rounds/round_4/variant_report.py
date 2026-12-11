"""A Round 4 Trader against a copy with one constant rewritten, per Half: PnL, breaches, max and mean |Position|,
Edge (all and Options), per-Option PnL with its sd and worst, per group (Options, Spot) PnL, Inventory PnL sd and PnL
5th percentile over 50-tick blocks, pooled Option capture against the Feasible Ceiling, the per-Option PnL change, and
both keep-rule verdicts. A tactic's contribution is the PnL change with its switch off; a risk control's verdicts come
from switching it on.

uv run python -m trading.rounds.round_4.variant_report --algo trading/rounds/round_4/trader.py --set PENNY=False
"""

import argparse
import json
import re
import tempfile
from pathlib import Path

import pandas as pd

from trading.bench import (
    SIM,
    build_book_index,
    keep_rules,
    option_metrics,
    round4_capture,
    round4_fair,
    round4_feasible,
    run_section,
)


def variant(trader: Path, name: str, value: str, folder: Path) -> Path:
    """A copy of trader, written into folder, with the top-level line `name = ...` set to value (a Python literal);
    a trailing comment stays. Raises unless exactly one such line exists."""
    src = trader.read_text()
    out, n = re.subn(rf"^{re.escape(name)} = .*?(?=\s+#|$)", lambda _: f"{name} = {value}", src, flags=re.M)
    if n != 1:
        raise ValueError(f"{trader.name} has {n} lines setting {name}; a variant needs exactly one")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{trader.stem}_variant.py"  # value may hold "/" or quotes
    path.write_text(out)
    return path


def half_report(algo: Path, fair: pd.DataFrame, feasible: dict, book, bots, products, ticks, limit: int) -> dict:
    """fair and feasible: the Half's round4_fair and round4_feasible, which don't depend on the Trader."""
    r = run_section(algo, book, bots, products, ticks, trace=True, attribution=True, fair=fair, limit=limit)
    cap = round4_capture(r["fills"], feasible, fair, products)
    return {
        "total_pnl": r["total_pnl"],
        "position_limit_breaches": r["position_limit_breaches"],
        "max_abs_position": r["max_abs_position"],
        "edge": float(r["fills"]["edge"].sum()),
        "option_edge": float(r["fills"].loc[r["fills"]["product"].str.startswith("option"), "edge"].sum()),
        "options_fc_capture": float(cap.loc[("options", "all"), "feasible_capture"]),  # pyright: ignore[reportArgumentType]
    } | option_metrics(r["trace"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--algo", type=Path, required=True, help="a Round 4 Trader file (the base)")
    parser.add_argument("--set", required=True, help="NAME=VALUE: the constant the variant rewrites")
    parser.add_argument(
        "--limit",
        type=int,
        default=80,
        help="position limit per product (80 as the simulator; rerun at 40, unresolved)",
    )
    args = parser.parse_args()
    name, value = args.set.split("=", 1)
    df = pd.read_csv(SIM / "Data" / "Round_4.csv")
    bot_df = pd.read_csv(SIM / "Data" / "Round_4_bots.csv")
    bots = build_book_index(bot_df, levels=1)
    book, products = build_book_index(df), df["product"].unique().tolist()
    ts = sorted(df["timestamp"].unique())
    mid = (len(ts) + 1) // 2  # as bench: in-sample ends with option_005's Expiry
    halves = {"in_sample": ts[:mid], "held_out": ts[mid:]}
    spans = {h: f"{v[0]} <= timestamp <= {v[-1]}" for h, v in halves.items()}
    fair = {h: round4_fair(df.query(s)) for h, s in spans.items()}
    feasible = {h: round4_feasible(df.query(s), bot_df.query(s), args.limit) for h, s in spans.items()}  # ~22 s each
    with tempfile.TemporaryDirectory() as tmp:
        algos = {"base": args.algo, "variant": variant(args.algo, name, value, Path(tmp))}
        runs = {
            k: {h: half_report(a, fair[h], feasible[h], book, bots, products, v, args.limit) for h, v in halves.items()}
            for k, a in algos.items()
        }
    change = {h: runs["variant"][h]["total_pnl"] - runs["base"][h]["total_pnl"] for h in halves}
    # paired per Option, variant - base: a description (one Settlement swing an Option), not the test
    base_pnl, var_pnl = ({h: runs[k][h]["option_pnl"] for h in halves} for k in ("base", "variant"))
    paired = {h: {p: round(v - base_pnl[h][p], 2) for p, v in var_pnl[h].items()} for h in halves}
    better = {h: f"{sum(d > 0 for d in v.values())} of {len(v)} Options up" for h, v in paired.items()}
    report = {"limit": args.limit, "set": args.set, **runs, "pnl_change": change, "option_pnl_change": paired}
    report |= {"options_up": better}
    print(json.dumps(report | {"keep_rules": keep_rules(runs["base"], runs["variant"])}, indent=2))


if __name__ == "__main__":
    main()
