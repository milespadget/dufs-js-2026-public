"""Inventory PnL of the Round 2 Trader per currency and Half: drift or noise, and its size against Edge.

uv run python -m trading.rounds.round_2.inventory
"""

from pathlib import Path

import numpy as np
import pandas as pd

from trading.bench import SIM, build_book_index, run_section
from trading.rounds.round_2.analysis import usd_value

TRADER = Path(__file__).with_name("trader.py")


def inventory_split(held: np.ndarray, du: np.ndarray) -> dict[str, float]:
    """Inventory PnL sum(held * du) for Balances held into each tick and that tick's USD value change, split into

    drift: mean Balance x the Half's total rate change (what holding the average Balance throughout made);
    timing: the rest, sum((held - mean held) * du), how the Balance's changes lined up with rate moves;
    noise_sd: its sd if the rate moves were zero-mean iid with the Half's sd, the Balance path held fixed;
    rate_t: t-stat of the rate's mean change (drift in the rate itself).
    """
    total, drift = float(held @ du), float(held.mean() * du.sum())
    sd = du.std(ddof=1)
    return {
        "total": total,
        "drift": drift,
        "timing": total - drift,
        "noise_sd": float(sd * np.sqrt(held @ held)),
        "rate_t": float(du.mean() / (sd / np.sqrt(len(du)))),
    }


def main() -> None:
    df = pd.read_csv(SIM / "Data" / "Round_2.csv")
    bots = build_book_index(pd.read_csv(SIM / "Data" / "Round_2_bots.csv"), levels=1)
    book, products = build_book_index(df), df["product"].unique().tolist()
    ts = sorted(df["timestamp"].unique())
    mids = df.assign(mid=(df["bid_price_1"] + df["ask_price_1"]) / 2).pivot(
        index="timestamp", columns="product", values="mid"
    )
    usd = pd.DataFrame(usd_value(mids))
    print("| Half | currency | Inventory PnL | drift | timing | noise sd | z | rate t | mean Balance | max abs |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for half, v in (("in-sample", ts[: len(ts) // 2]), ("held-out", ts[len(ts) // 2 :])):
        r = run_section(TRADER, book, bots, products, v, fx=True, attribution=True, balances=True)
        held = r["balances"].shift(1, fill_value=0.0)  # Balance after the previous tick; each Half starts empty
        du = usd.loc[v].diff().fillna(0.0)
        for c in ("EUR", "GBP", "JPY"):
            s = inventory_split(held[c].to_numpy(), du[c].to_numpy())
            assert np.isclose(s["total"], r["inventory"][c], rtol=1e-9, atol=1e-3), "split disagrees with bench"
            print(
                f"| {half} | {c} | {s['total']:,.0f} | {s['drift']:,.0f} | {s['timing']:,.0f} | {s['noise_sd']:,.0f} "
                f"| {s['total'] / s['noise_sd']:.2f} | {s['rate_t']:.2f} | {held[c].mean():,.0f} "
                f"| {held[c].abs().max():,.0f} |"
            )
        edge = r["fills"]["edge_usd"].sum()
        print(f"| {half} | Edge (all Fills) | {edge:,.0f} | | | | | | | |")
        print(f"| {half} | total PnL | {r['total_pnl']:,.0f} | | | | | | | |")


if __name__ == "__main__":
    main()
