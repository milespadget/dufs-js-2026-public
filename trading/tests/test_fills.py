"""quote_fills on two-tick, one-product books and Bot rows worked by hand."""

import numpy as np
import pandas as pd

from trading.bench import build_book_index
from trading.common.fills import markouts, quote_fills

COLS = [f"{side}_{kind}_{i}" for side in ("bid", "ask") for i in (1, 2, 3) for kind in ("price", "volume")]
BOT_COLS = ["bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1"]


def run(book_rows, bot_rows, offset):
    """book_rows: (best bid, bid vol, best ask, ask vol) per tick; bot_rows: (buy price, size, sell price, size)."""
    ts = [100 * (i + 1) for i in range(len(book_rows))]
    book = pd.DataFrame(
        [
            [t, "X", b, bv, b - 1, 5, b - 2, 5, a, av, a + 1, 5, a + 2, 5]
            for t, (b, bv, a, av) in zip(ts, book_rows, strict=True)
        ],
        columns=["timestamp", "product", *COLS],
    )
    bots = pd.DataFrame(
        [[t, "X", *r] for t, r in zip(ts, bot_rows, strict=True)], columns=["timestamp", "product", *BOT_COLS]
    )
    return quote_fills(build_book_index(book), build_book_index(bots, levels=1), ["X"], ts, offset)


def test_quote_better_than_book_fills_ahead_and_half_tick_mid_rounds_away():
    # Mid 100.5, Offset 1: bid floor(99.5) = 99, ask ceil(101.5) = 102, both inside the 98/103 book.
    # Tick 1: Bot buys 4 at 103 -> takes our 102 ask before the book's 103. Bot sells 3 at 98 -> hits our 99 bid.
    # Tick 2: no Bots.
    f = run([(98, 5, 103, 5), (98, 5, 103, 5)], [(103, 4, 98, 3), (0, 0, 0, 0)], offset=1)
    assert f[["timestamp", "product", "side"]].values.tolist() == [[100, "X", "sell"], [100, "X", "buy"]]
    np.testing.assert_allclose(f["price"], [102, 99], rtol=0, atol=0)
    np.testing.assert_allclose(f["size"], [4, 3], rtol=0, atol=0)
    np.testing.assert_allclose(f["mid"], [100.5, 100.5], rtol=0, atol=0)
    np.testing.assert_allclose(f["edge"], [1.5, 1.5], rtol=0, atol=0)


def test_quote_at_book_price_fills_only_after_book_volume():
    # Mid 100, Offset 1: bid 99 and ask 101, the book's own prices with 5 each.
    # Bot buys 8 at 101: book's 5 first, we sell 3. Bot sells 4 at 99: book absorbs all 4, we get nothing.
    f = run([(99, 5, 101, 5)], [(101, 8, 99, 4)], offset=1)
    assert f["side"].tolist() == ["sell"]
    np.testing.assert_allclose(f["size"], [3], rtol=0, atol=0)
    np.testing.assert_allclose(f["edge"], [1.0], rtol=0, atol=0)


def test_quote_outside_bot_price_never_fills():
    # Mid 100, Offset 2: bid 98, ask 102. Bots buy 50 at 101 and sell 50 at 99: neither reaches our Quotes.
    f = run([(99, 5, 101, 5), (99, 5, 101, 5)], [(101, 50, 99, 50)] * 2, offset=2)
    assert f.empty


MIDS = pd.DataFrame({"X": [100.0, 99.0, 98.0, 103.0]}, index=[100, 200, 300, 400])  # one Half's Mid by timestamp
FILLS = pd.DataFrame(
    [[100, "X", "buy", 99, 2, 100.0], [100, "X", "sell", 101, 1, 100.0], [300, "X", "buy", 97, 1, 98.0]],
    columns=["timestamp", "product", "side", "price", "size", "mid"],
)


def test_markout_is_positive_when_mid_moves_against_us_and_dropped_past_the_half():
    # Buy at 99 on Mid 100; Mid 99 at t+1 (fell 1: against a buyer, +1), 98 at t+2 (+2), t+3 lands 103 (-3).
    # Sell at 101 on Mid 100: the same falls are in a seller's favour, so -1, -2, +3.
    # Buy at tick 3 (Mid 98): t+1 is 103 (+5 in our favour, -5); t+2 and t+3 would leave the Half -> NaN.
    m = markouts(FILLS, MIDS, horizons=(1, 2, 3))
    np.testing.assert_allclose(m["edge"], [1.0, 1.0, 1.0], rtol=0, atol=0)
    np.testing.assert_allclose(m["markout_1"], [1.0, -1.0, -5.0], rtol=0, atol=0)
    np.testing.assert_allclose(m["markout_2"], [2.0, -2.0, np.nan], rtol=0, atol=0)
    np.testing.assert_allclose(m["markout_3"], [-3.0, 3.0, np.nan], rtol=0, atol=0)


def test_markout_against_a_constant_reference():
    # Reference 100 throughout. Buy 99: Edge 1; t+1 Mid 99 -> Markout 100 - 99 = +1. Sell 101: Edge 1, -1.
    # Buy 97 at Mid 98: Edge 100 - 97 = 3; t+1 Mid 103 -> Markout 100 - 103 = -3.
    m = markouts(FILLS, MIDS, horizons=(1,), ref=100.0)
    np.testing.assert_allclose(m["edge"], [1.0, 1.0, 3.0], rtol=0, atol=0)
    np.testing.assert_allclose(m["markout_1"], [1.0, -1.0, -3.0], rtol=0, atol=0)
