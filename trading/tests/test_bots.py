"""Bot sides: one row per side, zero volume means no Bot trade on that side."""

import numpy as np
import pandas as pd

from trading.common.bots import bot_sides


def test_zero_volume_side_is_absent():
    bots = pd.DataFrame(
        {
            "bid_price_1": [1003, 1002],
            "bid_volume_1": [6, 0],
            "ask_price_1": [997, 996],
            "ask_volume_1": [0, 4],
            "product": ["WALK", "WALK"],
            "timestamp": [100, 200],
        }
    )
    got = bot_sides(bots).sort_values(["timestamp", "side"]).reset_index(drop=True)
    assert got[["timestamp", "side"]].values.tolist() == [[100, "buy"], [100, "sell"], [200, "buy"], [200, "sell"]]
    # absent sides have no price and no size, so size stats and runs tests skip them
    np.testing.assert_allclose(got["price"], [1003, np.nan, np.nan, 996], rtol=0, atol=0)
    np.testing.assert_allclose(got["volume"], [6, np.nan, np.nan, 4], rtol=0, atol=0)
    np.testing.assert_allclose(got["volume"].mean(), 5.0, rtol=0, atol=1e-12)
