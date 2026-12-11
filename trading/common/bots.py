"""Bot orders in long form, shared by every round's analysis."""

import numpy as np
import pandas as pd


def bot_sides(bots: pd.DataFrame) -> pd.DataFrame:
    """One row per (product, timestamp, side) from a `_bots.csv` table; bid is the Bot's buy, ask its sell.

    A side with volume 0 is no Bot trade (the simulator skips it too): its price and volume are NaN,
    so size statistics and runs tests drop it, and `volume.isna()` counts it. For signed volume (buy - sell)
    an absent side is 0: use `fillna(0)` there. Applied to every product; only WALK has zero-volume sides in Round 1.
    """
    parts = []
    for side, col in (("buy", "bid"), ("sell", "ask")):
        p = bots[["product", "timestamp", f"{col}_price_1", f"{col}_volume_1"]].copy()
        p.columns = ["product", "timestamp", "price", "volume"]
        p = p.astype({"price": float, "volume": float})
        p.loc[p["volume"] == 0, ["price", "volume"]] = np.nan
        parts.append(p.assign(side=side))
    return pd.concat(parts, ignore_index=True)
