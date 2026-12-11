"""Round 1 gap attribution: a Trader's PnL against the Ceiling, per product per Half.

Run: uv run python -m trading.rounds.round_1.gap [--no-skew] [trader.py]
Runs the Trader like bench (fresh Trader and portfolio per Half). On every tick, from the real run's Position before
the tick, it re-matches what-if orders through the vendor's own matching (match_order then add_bot_orders) on fresh
copies of the book, and measures each one's Edge against Fair value (Wall mid):

  A   rules Ceiling: Take every book level at or better than Fair value, Quote at each Bot's own price with unlimited
      size, no limit. Book levels between Fair value and a Bot's price still fill first (vendor book priority).
  B1  A without the Takes at exactly Fair value
  B   the Trader's own prices (its Takes at full book size, its Quotes unlimited), no limit
  C   B under the real limit
  D   the real orders (checked equal to the real run)

Gap to A = (A - B1) book priority + (B1 - B) Quote price + (B - C) limit + (C - D) Skew size
           - Inventory PnL (Position x Fair value change) - end marking (final Position x (final Mid - Fair value)).
"""

import argparse
import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd

from trading.bench import POSITION_LIMIT, SIM, build_book_index, import_trader, initialise_portfolio, process_tick
from trading.bench import State as SimState

# isort: split
# vendor modules: on sys.path only once trading.bench is imported
from bots_functions import add_bot_orders
from datamodel import Order, Portfolio
from ordermatching import match_order

HERE = Path(__file__).parent
BIG = 10**6
LAYERS = ("A", "B1", "B", "C", "D")


def fair_value(book: dict) -> float:
    """Trader's Fair value: Wall mid on three levels a side, else the Mid."""
    bids, asks = list(book["BUY"]), list(book["SELL"])
    if len(bids) >= 3 and len(asks) >= 3:
        return (bids[2] + asks[2]) / 2
    return (bids[0] + asks[0]) / 2


def glossary_ceiling(book: dict, bots: dict, fair: float) -> float:
    """Glossary Ceiling for one tick: Bot volume at its own price plus book levels better than Fair value."""
    edge = sum(v * max(p - fair, 0) for p, v in bots["BUY"].items())
    edge += sum(v * max(fair - p, 0) for p, v in bots["SELL"].items())
    edge += sum(v * max(fair - p, 0) for p, v in book["SELL"].items())
    return edge + sum(v * max(p - fair, 0) for p, v in book["BUY"].items())


def ideal_orders(product: str, book: dict, bots: dict, fair: float, at_fair: bool) -> list:
    """Layer A (at_fair) or B1: Takes at or strictly better than Fair value, Quotes at each Bot's price."""
    orders = [Order(product, p, v) for p, v in book["SELL"].items() if p < fair or (at_fair and p == fair)]
    orders += [Order(product, p, -v) for p, v in book["BUY"].items() if p > fair or (at_fair and p == fair)]
    orders += [Order(product, p, -BIG) for p in bots["BUY"] if p > fair]
    return orders + [Order(product, p, BIG) for p in bots["SELL"] if p < fair]


def match(product: str, orders: list, book: dict, bots: dict, position: int, limit: int, fair: float):
    """Vendor matching on copies; returns (Edge against fair, units filled)."""
    pf = Portfolio()
    pf.quantity = {product: position}
    book, limits = copy.deepcopy(book), {product: limit}
    traded = {"n": 0}
    fill = pf.apply_fill

    def apply_fill(product, price, signed_quantity) -> None:
        traded["n"] += abs(signed_quantity)
        fill(product, price, signed_quantity)

    pf.apply_fill = apply_fill
    resting = match_order(orders, {product: book}, pf, limits) if orders else {}
    add_bot_orders({product: copy.deepcopy(bots)}, {product: book}, resting, pf, limits)
    return fair * (int(pf.quantity[product]) - position) + pf.cash, traded["n"]


def run(trader: Path, book_ix: dict, bot_ix: dict, products: list[str], timestamps: list, skew=None) -> dict:
    """One Half like bench.run_section, plus per-tick what-if layers. skew overrides the Trader's SKEW."""
    cls = import_trader(str(trader))
    algo, glob = cls(), cls.run.__globals__
    if skew is not None:
        glob["SKEW"] = skew
    real_skew = glob["SKEW"]
    portfolio = initialise_portfolio(products)
    rows = []
    for ts in timestamps:
        books = {p: {s: dict(lv) for s, lv in zip(("BUY", "SELL"), book_ix[(ts, p)], strict=True)} for p in products}
        bots = {p: _bots(bot_ix[(ts, p)]) for p in products}
        before = {p: int(portfolio.quantity[p]) for p in products}
        cash0 = portfolio.cash
        # what-if B/C: the Trader's own prices with room and size unlimited
        glob["SKEW"] = {p: (BIG, 0) for p in products}
        wide = algo.run(SimState(copy.deepcopy(books), dict(before), products, dict.fromkeys(products, BIG)))
        glob["SKEW"] = real_skew
        seen: list = []
        real_run = algo.run

        def capture(state, real_run=real_run, seen=seen):
            seen.extend(real_run(state))
            return seen

        algo.run = capture
        state = SimState(copy.deepcopy(books), portfolio.quantity, products, dict.fromkeys(products, POSITION_LIMIT))
        process_tick(state, copy.deepcopy(bots), algo, portfolio)
        algo.run = real_run
        for p in products:
            f, b, pos = fair_value(books[p]), books[p], before[p]
            mine = [o for o in wide if o.product == p]
            got = {
                "A": match(p, ideal_orders(p, b, bots[p], f, True), b, bots[p], pos, BIG, f),
                "B1": match(p, ideal_orders(p, b, bots[p], f, False), b, bots[p], pos, BIG, f),
                "B": match(p, mine, b, bots[p], pos, BIG, f),
                "C": match(p, mine, b, bots[p], pos, POSITION_LIMIT, f),
                "D": match(p, [o for o in seen if o.product == p], b, bots[p], pos, POSITION_LIMIT, f),
            }
            mid = (next(iter(b["BUY"])) + next(iter(b["SELL"]))) / 2
            row = {"ts": ts, "product": p, "fair": f, "mid": mid, "pos": int(portfolio.quantity[p])}
            row |= {"glossary": glossary_ceiling(b, bots[p], f)}
            row |= {f"edge_{k}": v[0] for k, v in got.items()} | {f"units_{k}": v[1] for k, v in got.items()}
            rows.append(row)
        # layer D re-matched from the same orders must equal the real tick (all products together)
        real_edge = sum(r["fair"] * (r["pos"] - before[r["product"]]) for r in rows[-len(products) :])
        real_edge += portfolio.cash - cash0
        np.testing.assert_allclose(sum(r["edge_D"] for r in rows[-len(products) :]), real_edge, atol=1e-6)
    glob["SKEW"] = real_skew
    return {"table": _attribute(pd.DataFrame(rows)), "total_pnl": float(portfolio.pnl)}


def _bots(levels: tuple) -> dict:
    (bid_p, bid_v), (ask_p, ask_v) = levels[0][0], levels[1][0]
    return {"BUY": {bid_p: bid_v} if bid_v > 0 else {}, "SELL": {ask_p: ask_v} if ask_v > 0 else {}}


def _attribute(t: pd.DataFrame) -> pd.DataFrame:
    out = {}
    for p, g in t.groupby("product"):
        e = {k: g[f"edge_{k}"].sum() for k in LAYERS}
        inventory = float((g["pos"] * g["fair"].shift(-1).sub(g["fair"])).iloc[:-1].sum())
        marking = float(g["pos"].iloc[-1] * (g["mid"].iloc[-1] - g["fair"].iloc[-1]))
        pnl = e["D"] + inventory + marking
        out[p] = {
            "glossary Ceiling": g["glossary"].sum(),
            "Ceiling (rules, A)": e["A"],
            "book priority (A-B1)": e["A"] - e["B1"],
            "Quote price (B1-B)": e["B1"] - e["B"],
            "limit (B-C)": e["B"] - e["C"],
            "Skew size (C-D)": e["C"] - e["D"],
            "Edge captured (D)": e["D"],
            "Inventory PnL": inventory,
            "end marking": marking,
            "PnL": pnl,
            "% of Ceiling": 100 * pnl / e["A"],
            "units A / D": f"{g['units_A'].sum()} / {g['units_D'].sum()}",
            "units lost to limit / Skew": f"{g['units_B'].sum() - g['units_C'].sum()} / "
            f"{g['units_C'].sum() - g['units_D'].sum()}",
        }
    return pd.DataFrame(out)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("trader", type=Path, nargs="?", default=HERE / "trader.py")
    parser.add_argument("--no-skew", action="store_true", help="SKEW = (max in-sample Bot order size, 0)")
    args = parser.parse_args()
    df = pd.read_csv(SIM / "Data" / "Round_1.csv")
    bot_df = pd.read_csv(SIM / "Data" / "Round_1_bots.csv")
    book_ix, bot_ix = build_book_index(df), build_book_index(bot_df, levels=1)
    products = df["product"].unique().tolist()
    ts = sorted(df["timestamp"].unique())
    halves = {"in_sample": ts[: len(ts) // 2], "held_out": ts[len(ts) // 2 :], "full_run": ts}
    skew = None
    if args.no_skew:
        ins = bot_df[bot_df["timestamp"] < ts[len(ts) // 2]]
        vols = ["bid_volume_1", "ask_volume_1"]
        skew = {p: (int(ins.loc[ins["product"] == p, vols].to_numpy().max()), 0) for p in products}
        print("SKEW", json.dumps(skew))
    for name, half in halves.items():
        r = run(args.trader, book_ix, bot_ix, products, half, skew)
        tab = r["table"]
        np.testing.assert_allclose(tab.loc["PnL"].sum(), r["total_pnl"], atol=1e-6)
        print(f"\n## {name}: total_pnl {r['total_pnl']:.1f}, Ceiling {tab.loc['Ceiling (rules, A)'].sum():.1f}")
        print(tab.to_string(float_format=lambda x: f"{x:.1f}"))


if __name__ == "__main__":
    main()
