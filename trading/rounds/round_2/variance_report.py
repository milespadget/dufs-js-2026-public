"""Ticket 10: variance price of a Balance cap and a Shade on EUR and GBP. "off" and every variant's base is the
Trader with its Shade at 0 (v1); "trader.py (shipped)" is the Trader as submitted and must equal "shade 1/100".

uv run python -m trading.rounds.round_2.variance_report
"""

from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from trading import bench
from trading.bench import SIM, build_book_index, import_trader, run_section
from trading.rounds.round_2.analysis import usd_value

TRADER = Path(__file__).with_name("trader.py")
CONTROLLED = ("EUR", "GBP")
SHADED = {"EUR_USD": "EUR", "GBP_USD": "GBP"}
BLOCK, DRAWS = 10, 1_000
CAP_SHARES = (0.25, 0.5, 1.0)  # of "off"'s in-sample max |Balance|
SHADE_LOTS = (25, 50, 100)  # Lots of Balance per tick of Shade


def block_indices(n: int, block: int, draws: int, rng: np.random.Generator) -> np.ndarray:
    """(draws, n) tick indices: each row is consecutive runs of block indices from random starts in [0, n - block],
    the last run cut to fit. One row indexes every currency, so their same-tick moves stay together."""
    starts = rng.integers(0, n - block + 1, size=(draws, -(-n // block)))
    return (starts[:, :, None] + np.arange(block)).reshape(draws, -1)[:, :n]


def bootstrap_inventory(held: np.ndarray, du: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """Inventory PnL per draw: Balances held (n, currencies), fixed, times USD value moves du (n, currencies)
    redrawn at idx (draws, n), summed over ticks and currencies."""
    return np.einsum("nc,dnc->d", held, du[idx])


def control_quote(order, book, balance: dict, pairs: dict, lot: int, scale: int, cap=None, shade=None):
    """One order after the control, or None to drop it. Takes (priced at or through the book) pass unchanged.

    cap {currency: units}: a Quote's Lots are cut so a full Fill leaves |Balance| <= cap in each capped currency.
    shade Lots per tick: on EUR_USD and GBP_USD the side that grows |Balance| moves floor(|Balance| / lot / shade)
    ticks away from Fair value. shortcut: each Quote is capped alone, so Fills on two Pairs in one tick can pass the
    cap; fine for pricing variance, track the tick's running Balance if a cap is ever adopted.
    """
    side = 1 if order.quantity > 0 else -1
    if (side > 0 and order.price >= min(book["SELL"])) or (side < 0 and order.price <= max(book["BUY"])):
        return order
    base, quote = pairs[order.product]
    price, lots = order.price, abs(order.quantity)
    if shade and order.product in SHADED:
        b = float(balance[SHADED[order.product]])
        if b * side > 0:
            price -= side * int(abs(b) / lot / shade)
    if cap:
        per_lot = {base: side * lot, quote: -side * lot * price / scale}  # currency change per Lot filled
        for c, d in per_lot.items():
            if c in cap:
                lots = min(lots, int((cap[c] - np.sign(d) * float(balance[c])) // abs(d)))
    return type(order)(order.product, price, side * lots) if lots > 0 else None


def controlled(base: type, cap=None, shade=None) -> type:
    """base Trader with every Quote passed through control_quote."""

    class Variant(base):
        def run(self, state):
            out = (
                control_quote(o, state.orderbook[o.product], state.positions, state.currency_pairs,
                              state.lot_size, state.price_scale, cap, shade)
                for o in super().run(state)
            )  # fmt: skip
            return [o for o in out if o is not None]

    return Variant


def shade_off(trader: type) -> type:
    """trader with its Shade at 0 (v1): "off" and every variant's base, ticket 10's table is priced against it."""
    return type("Off", (trader,), {"SHADE_LOTS": 0})


def run_half(cls: type, book, bots, products, ticks) -> dict:
    with patch.object(bench, "import_trader", lambda _: cls):
        return run_section(TRADER, book, bots, products, ticks, fx=True, attribution=True, balances=True)


def summarise(r: dict, du: pd.DataFrame, idx: np.ndarray) -> dict:
    """Edge, mark term, realised totals, and bootstrap Inventory PnL sd and total PnL percentiles for one run."""
    held = r["balances"][list(du.columns)].shift(1, fill_value=0.0).to_numpy()[1:]  # first tick holds nothing
    inv = bootstrap_inventory(held, du.to_numpy()[1:], idx)
    edge, mark = r["fills"]["edge_usd"].sum(), r["fills"]["mark_usd"].sum()
    assert np.isclose(edge + mark + sum(r["inventory"].values()), r["total_pnl"], atol=1e-3), (
        "split disagrees with bench"
    )
    assert not any(r["position_limit_breaches"].values()), "a currency breached its limit"
    total = edge + mark + inv
    return {
        "edge": edge,
        "mark": mark,
        "inv_realised": sum(r["inventory"].values()),
        "total_realised": r["total_pnl"],
        "inv_sd": inv.std(ddof=1),
        "p5": np.percentile(total, 5),
        "p95": np.percentile(total, 95),
        "max_eur": r["max_abs_position"]["EUR"],
        "max_gbp": r["max_abs_position"]["GBP"],
    }


def main() -> None:
    df = pd.read_csv(SIM / "Data" / "Round_2.csv")
    bots = build_book_index(pd.read_csv(SIM / "Data" / "Round_2_bots.csv"), levels=1)
    book, products = build_book_index(df), df["product"].unique().tolist()
    ts = sorted(df["timestamp"].unique())
    mids = df.assign(mid=(df["bid_price_1"] + df["ask_price_1"]) / 2).pivot(
        index="timestamp", columns="product", values="mid"
    )
    usd = pd.DataFrame(usd_value(mids))[["EUR", "GBP", "JPY"]]
    halves = {"in-sample": ts[: len(ts) // 2], "held-out": ts[len(ts) // 2 :]}
    shipped = import_trader(str(TRADER))
    base = shade_off(shipped)
    rng = np.random.default_rng(10)
    idx = {h: block_indices(len(v) - 1, BLOCK, DRAWS, rng) for h, v in halves.items()}  # one draw set per Half
    du = {h: usd.loc[v].diff() for h, v in halves.items()}
    off = {h: run_half(base, book, bots, products, v) for h, v in halves.items()}
    cap_units = {c: off["in-sample"]["max_abs_position"][c] for c in CONTROLLED}
    variants: dict = {"off": None}
    variants |= {f"cap {s:.0%}": controlled(base, cap={c: s * u for c, u in cap_units.items()}) for s in CAP_SHARES}
    variants |= {f"shade 1/{n}": controlled(base, shade=n) for n in SHADE_LOTS} | {"trader.py (shipped)": shipped}
    print(f"cap base (off, in-sample max |Balance|): EUR {cap_units['EUR']:,.0f}, GBP {cap_units['GBP']:,.0f}\n")
    rows = []
    for name, cls in variants.items():
        for h, v in halves.items():
            r = off[h] if cls is None else run_half(cls, book, bots, products, v)
            rows.append({"variant": name, "half": h} | summarise(r, du[h], idx[h]))
    t = pd.DataFrame(rows).set_index(["variant", "half"])
    base_row = t.xs("off", level="variant").reindex(t.index, level="half")
    t["edge_given_up"] = base_row["edge"] - t["edge"]
    t["given_up_pct"] = t["edge_given_up"] / base_row["edge"]
    t["inv_sd_off"] = base_row["inv_sd"]
    print(t.to_string(float_format=lambda x: f"{x:,.3f}" if abs(x) < 1 else f"{x:,.0f}"))
    cols = ["edge", "mark", "total_realised", "inv_sd", "p5", "p95"]
    np.testing.assert_allclose(
        t.loc["trader.py (shipped)", cols].to_numpy(), t.loc["shade 1/100", cols].to_numpy(), rtol=0, atol=1e-6,
        err_msg="trader.py's Shade drifted from ticket 10's shade 1/100",
    )  # fmt: skip


if __name__ == "__main__":
    main()
