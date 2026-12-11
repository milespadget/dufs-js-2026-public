"""A Round 4 Trader against Bot files changed by the analysis's perturbation (`analysis.perturb`: the Option Bot at
the opposite L1, L2 or random L1-L3, the book unchanged), beside Penny (the same file with `LEVEL_CHOICE = False`,
so Spot is the same in both and the gap is the Options'), per Half, at each limit. Prints a markdown table.

uv run python -m trading.rounds.round_4.perturbed_bench --algo trading/rounds/round_4/trader.py
"""

import argparse
import tempfile
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from trading.bench import SIM, build_book_index, run_section
from trading.rounds.round_4.analysis import PERTURB, perturb
from trading.rounds.round_4.variant_report import variant


def perturbed_bots(bots: pd.DataFrame, book: pd.DataFrame, reach: int | None, seed: int = 0) -> pd.DataFrame:
    """The Bot file with each Option Bot's price moved to the book's opposite level `perturb` gives it (BUY: ask k,
    SELL: bid k); quantities, Spot and empty sides unchanged."""
    rows = bots.index[bots["product"].str.startswith("option")]
    px = [f"{s}_price_{k}" for s in ("bid", "ask") for k in (1, 2, 3)]
    t = bots.loc[rows, ["timestamp", "product", "bid_volume_1", "ask_volume_1"]].merge(
        book[["timestamp", "product", *px]], on=["timestamp", "product"], how="left"
    )
    p = perturb(t.rename(columns={"bid_volume_1": "q_buy", "ask_volume_1": "q_sell"}), reach, 1.0, seed)
    out, i = bots.copy(), np.arange(len(p))
    for bot, own, side, q in (("bid", "ask", "buy", "bid_volume_1"), ("ask", "bid", "sell", "ask_volume_1")):
        level = p[[f"{own}_price_{k}" for k in (1, 2, 3)]].to_numpy()[i, p[f"reach_{side}"].to_numpy() - 1]
        old = bots.loc[rows, f"{bot}_price_1"].to_numpy()
        out.loc[rows, f"{bot}_price_1"] = np.where(t[q].to_numpy() > 0, level, old).astype(old.dtype)
    return out


def _pair(v: Sequence[float]) -> str:
    return f"{v[0]:,.0f} / {v[1]:,.0f}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--algo", type=Path, required=True, help="a Round 4 Trader file with a LEVEL_CHOICE switch")
    parser.add_argument("--limits", type=int, nargs="+", default=[80, 40])
    args = parser.parse_args()
    df = pd.read_csv(SIM / "Data" / "Round_4.csv")
    bot_df = pd.read_csv(SIM / "Data" / "Round_4_bots.csv")
    book, products = build_book_index(df), df["product"].unique().tolist()
    ts = sorted(df["timestamp"].unique())
    mid = (len(ts) + 1) // 2  # as bench
    halves = (ts[:mid], ts[mid:])
    print("| Bot Reach | limit | Trader | Penny | Trader - Penny | breaches |")
    print("|---|---|---|---|---|---|")
    with tempfile.TemporaryDirectory() as tmp:
        algos = (args.algo, variant(args.algo, "LEVEL_CHOICE", "False", Path(tmp)))
        for label, (reach, qty, _) in PERTURB.items():
            if qty != 1.0:  # the quantity rows change the Bot's size, not its Reach
                continue
            bots = build_book_index(perturbed_bots(bot_df, df, reach), levels=1)
            for lim in args.limits:
                r = [[run_section(a, book, bots, products, h, limit=lim) for h in halves] for a in algos]
                pnl = [[x["total_pnl"] for x in runs] for runs in r]
                gap = [a - b for a, b in zip(*pnl, strict=True)]
                breaches = [sum(runs[h]["position_limit_breaches"] for runs in r) for h in (0, 1)]  # both runs
                print(f"| {label} | {lim} | " + " | ".join(_pair(v) for v in (*pnl, gap, breaches)) + " |")


if __name__ == "__main__":
    main()
