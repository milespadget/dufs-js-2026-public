"""Quote Fills at a fixed Offset, matched by the simulator's own engine, over one Half's ticks.

Fill here means what the bench means: each tick goes through vendor process_tick (match_order takes from
the book, then add_bot_orders lets Bots hit our Quotes after the book's volume at the same price).
"""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vendor" / "dufs-sim"))

from dataimport import bot_orders_from_index, orders_from_index  # noqa: E402
from datamodel import Order, Portfolio  # noqa: E402
from main import State, process_tick  # noqa: E402

SIZE = 10**6  # above any Bot size (checked in quote_fills), so a Bot is never short of our Quote
NO_LIMIT = 10**9  # position limit nobody reaches: fills measure the Bots, not our limit


class _Quoter:
    """Trader that quotes Offset k: bid floor(Mid - k), ask ceil(Mid + k), so half-tick Mids round away."""

    def __init__(self, offset: int) -> None:
        self.offset = offset
        self.mids: dict[str, float] = {}

    def run(self, state: State) -> list[Order]:
        orders = []
        for product, ob in state.orderbook.items():
            mid = self.mids[product] = (next(iter(ob["BUY"])) + next(iter(ob["SELL"]))) / 2
            orders += [Order(product, math.floor(mid - self.offset), SIZE)]
            orders += [Order(product, math.ceil(mid + self.offset), -SIZE)]
        return orders


class _Recorder(Portfolio):
    """Vendor Portfolio that logs every Fill with the Mid it was quoted around."""

    def __init__(self, products: list[str], quoter: _Quoter) -> None:
        super().__init__()
        self.quantity = dict.fromkeys(products, 0)
        self.quoter, self.timestamp, self.fills = quoter, None, []

    def apply_fill(self, product, price, signed_quantity) -> None:
        super().apply_fill(product, price, signed_quantity)
        mid = self.quoter.mids[product]
        side = 1 if signed_quantity > 0 else -1
        self.fills.append(
            dict(
                timestamp=self.timestamp, product=product, side="buy" if side > 0 else "sell", price=price,
                size=abs(signed_quantity), mid=mid, edge=side * (mid - price),
            )
        )  # fmt: skip


def quote_fills(book: dict, bots: dict, products: list[str], timestamps: list, offset: int) -> pd.DataFrame:
    """One row per Fill: timestamp, product, side, price, size, Mid at the Fill, and per-unit Edge against that Mid.

    book and bots are vendor build_book_index tables; timestamps are one Half's. Quotes last one tick.
    """
    assert max(v for side in bots.values() for level in side for _, v in level) < SIZE, "a Bot outsizes our Quote"
    quoter = _Quoter(offset)
    portfolio = _Recorder(products, quoter)
    limits = dict.fromkeys(products, NO_LIMIT)
    for ts in timestamps:
        portfolio.timestamp = ts
        orderbook = {p: orders_from_index(book, ts, p) for p in products}
        state = State(orderbook, portfolio.quantity, products, limits)  # pyright: ignore[reportArgumentType]
        process_tick(state, {p: bot_orders_from_index(bots, ts, p) for p in products}, quoter, portfolio)
    cols = ["timestamp", "product", "side", "price", "size", "mid", "edge"]
    return pd.DataFrame(portfolio.fills, columns=cols)


def markouts(fills: pd.DataFrame, mids: pd.DataFrame, horizons=(1, 5, 10), ref: float | None = None) -> pd.DataFrame:
    """fills plus per-unit Edge and markout_h columns, both against ref (None: the Fill's Mid; else a constant).

    mids: one Half's Mid, index timestamp (sorted), one column per product. Markout_h = side * (ref - Mid at t+h),
    positive when the Mid moves against us, so Edge - Markout = side * (Mid at t+h - price) whatever ref is.
    A horizon past the Half's last tick is NaN, never borrowed from the other Half.
    """
    side = np.where(fills["side"] == "buy", 1, -1)
    r = fills["mid"].to_numpy(dtype=float) if ref is None else ref
    rows = mids.index.get_indexer(fills["timestamp"].to_numpy())
    cols = mids.columns.get_indexer(fills["product"].to_numpy())
    assert (rows >= 0).all() and (cols >= 0).all(), "a Fill outside this Half's Mids"
    grid = mids.to_numpy(dtype=float)
    out = fills.assign(edge=side * (r - fills["price"].to_numpy(dtype=float)))
    for h in horizons:
        ahead, ok = rows + h, rows + h < len(grid)
        future = np.full(len(rows), np.nan)
        future[ok] = grid[ahead[ok], cols[ok]]
        out[f"markout_{h}"] = side * (r - future)
    return out
