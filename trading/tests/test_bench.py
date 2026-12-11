"""bench.run_section against small books worked by hand (one product, and one tick of six FX Pairs)."""

import json

import numpy as np
import pandas as pd
import pytest

from trading.bench import (
    SIM,
    build_book_index,
    capture,
    limit_blocked,
    pnl_split,
    product_capture,
    round3_fair,
    run_section,
)

COLS = [f"{side}_{kind}_{i}" for side in ("bid", "ask") for i in (1, 2, 3) for kind in ("price", "volume")]
BOOK_ROW = [99, 5, 98, 5, 97, 5, 101, 5, 102, 5, 103, 50]  # mid 100

GREEDY = """
from datamodel import Order
class Trader:
    def run(self, state):
        return [Order("X", 103, 50)]
"""


def test_greedy_buyer_is_clipped_at_limit_and_marked_at_mid(tmp_path):
    trader = tmp_path / "greedy.py"
    trader.write_text(GREEDY)
    book = pd.DataFrame([[ts, "X", *BOOK_ROW] for ts in (100, 200)], columns=["timestamp", "product", *COLS])
    no_bots = pd.DataFrame(
        [[ts, "X", 0, 0, 0, 0] for ts in (100, 200)],
        columns=["timestamp", "product", "bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1"],
    )

    r = run_section(trader, build_book_index(book), build_book_index(no_bots, levels=1), ["X"], [100, 200])

    # Tick 1 lifts 5@101 + 5@102 + 30@103 = 4105 and hits the 40 limit; tick 2 can't buy.
    # PnL = -4105 + 40 * 100 = -105.
    np.testing.assert_allclose(r["total_pnl"], -105.0, atol=1e-9)
    assert r["max_abs_position"] == {"X": 40}
    assert r["position_limit_breaches"] == 0
    assert r["ticks"] == [1, 2]


def test_limit_option_moves_the_clip_on_a_greedy_buyer(tmp_path):
    trader = tmp_path / "greedy.py"
    trader.write_text(GREEDY.replace("50)", "100)"))
    deep = [*BOOK_ROW[:-1], 100]  # 100 Lots at 103, so only the limit clips
    book = pd.DataFrame([[100, "X", *deep]], columns=["timestamp", "product", *COLS])
    no_bots = pd.DataFrame(
        [[100, "X", 0, 0, 0, 0]],
        columns=["timestamp", "product", "bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1"],
    )
    run = lambda **kw: run_section(  # noqa: E731
        trader, build_book_index(book), build_book_index(no_bots, levels=1), ["X"], [100], **kw
    )

    # Default 40: 5@101 + 5@102 + 30@103 = 4105, PnL 40 * 100 - 4105 = -105.
    # Limit 80: 5@101 + 5@102 + 70@103 = 8225, PnL 80 * 100 - 8225 = -225: 40 more Lots, each 3 over the Mid.
    np.testing.assert_allclose(run()["total_pnl"], -105.0, atol=1e-9)
    big = run(limit=80)
    np.testing.assert_allclose(big["total_pnl"], -225.0, atol=1e-9)
    assert big["max_abs_position"] == {"X": 80}
    assert big["position_limit_breaches"] == 0


QUOTER = """
from datamodel import Order
class Trader:
    def run(self, state):
        return [Order("X", 103, 50), Order("Y", 99, 5)]
"""


def test_pnl_split_into_spread_capture_and_inventory(tmp_path):
    trader = tmp_path / "quoter.py"
    trader.write_text(QUOTER)
    up = [109, 5, 108, 5, 107, 5, 111, 5, 112, 5, 113, 50]  # Mid 110, every level beyond both limits
    y = [98, 5, 97, 5, 96, 5, 102, 5, 103, 5, 104, 5]  # Mid 100, our bid 99 sits inside the book
    rows = [[100, "X", *BOOK_ROW], [200, "X", *up], [100, "Y", *y], [200, "Y", *up]]
    book = pd.DataFrame(rows, columns=["timestamp", "product", *COLS])
    bots = pd.DataFrame(  # tick 1: a Bot sells 5 at 98, through our better bid
        [[100, "X", 0, 0, 0, 0], [200, "X", 0, 0, 0, 0], [100, "Y", 0, 0, 98, 5], [200, "Y", 0, 0, 0, 0]],
        columns=["timestamp", "product", "bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1"],
    )

    r = run_section(
        trader, build_book_index(book), build_book_index(bots, levels=1), ["X", "Y"], [100, 200], trace=True
    )
    s = pnl_split(r["trace"])

    # X tick 1: take 5@101 + 5@102 + 30@103 = 4105 around Mid 100 -> Spread capture 40 * 100 - 4105 = -105.
    # X tick 2: no trade, Mid 100 -> 110 on 40 held -> Inventory PnL 400; total -4105 + 40 * 110 = 295.
    # Y tick 1: the Bot fills our bid 5@99 around Mid 100 -> Spread capture 5; tick 2 Mid 110 -> Inventory 50.
    np.testing.assert_allclose(s.loc["X", ["spread_capture", "inventory", "total"]], [-105, 400, 295], atol=1e-9)
    np.testing.assert_allclose(s.loc["Y", ["spread_capture", "inventory", "total"]], [5, 50, 55], atol=1e-9)
    np.testing.assert_allclose(r["total_pnl"], 350.0, atol=1e-9)


def test_limit_blocked_counts_bot_volume_beyond_the_room():
    # Position after each tick; the tick's room comes from the Position before it (0 before the first tick).
    trace = pd.DataFrame(
        [(100, "X", 35), (200, "X", 38), (300, "X", -40), (400, "X", -40), (100, "Y", 0), (200, "Y", 0)],
        columns=["timestamp", "product", "position"],
    )
    bots = pd.DataFrame(  # bid = the Bot's buy (needs our sell room), ask = the Bot's sell (needs our buy room)
        [
            [100, "X", 101, 6, 99, 9],  # P 0: rooms 40 / 40 -> not blocked
            [200, "X", 101, 6, 99, 9],  # P 35: buy room 5 < Bot sell 9 -> blocked
            [300, "X", 101, 6, 99, 2],  # P 38: buy room 2, Bot sell 2 -> not blocked
            [400, "X", 101, 1, 99, 0],  # P -40: sell room 0 < Bot buy 1 -> blocked
            [100, "Y", 101, 40, 99, 40],  # P 0: Bot 40 fits room 40 -> not blocked
            # Y tick 200: no Bot row -> not blocked
        ],
        columns=["timestamp", "product", "bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1"],
    )

    share = limit_blocked(trace, bots, limit=40)

    np.testing.assert_allclose([share["X"], share["Y"]], [2 / 4, 0.0], atol=1e-12)


FX_BUYER = """
from datamodel import Order
class Trader:
    def run(self, state):
        return [Order("EUR_USD", 11001, 1), Order("USD_JPY", 1500100, 1)]
"""
FX_MIDS = {
    "EUR_USD": 11000,
    "GBP_USD": 12500,
    "USD_JPY": 1500000,
    "EUR_GBP": 8800,
    "EUR_JPY": 1650000,
    "GBP_JPY": 1875000,
}


def fx_book() -> tuple[dict, dict]:
    """One tick (timestamp 100) of six Pairs, levels 1 tick apart (100 on JPY Pairs) around FX_MIDS; no Bots."""
    rows = []
    for pair, m in FX_MIDS.items():
        s = 100 if pair.endswith("JPY") else 1
        rows.append([100, pair, m - s, 5, m - 2 * s, 5, m - 3 * s, 5, m + s, 5, m + 2 * s, 5, m + 3 * s, 5])
    no_bots = pd.DataFrame(
        [[100, pair, 0, 0, 0, 0] for pair in FX_MIDS],
        columns=["timestamp", "product", "bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1"],
    )
    return build_book_index(pd.DataFrame(rows, columns=["timestamp", "product", *COLS])), build_book_index(
        no_bots, levels=1
    )


def test_fx_mode_keeps_currency_balances_and_scores_in_usd(tmp_path):
    trader = tmp_path / "fx_buyer.py"
    trader.write_text(FX_BUYER)
    book, bots = fx_book()

    r = run_section(trader, book, bots, list(FX_MIDS), [100], fx=True)

    # 1 Lot EUR_USD at 1.1001: EUR +100,000, USD -110,010. 1 Lot USD_JPY at 150.01: USD +100,000, JPY -15,001,000.
    # Balances EUR +100,000, USD -10,010, JPY -15,001,000, GBP 0.
    # USD PnL at Mids 1.1 and 150: 100,000 * 1.1 - 10,010 - 15,001,000 / 150 = 110,000 - 10,010 - 100,006.667 = -16.667.
    # Signs are pinned too: of the 8 sign choices for 110,000 / 10,010 / 100,006.667 only (+, -, -) gives -16.667.
    m = r["max_abs_position"]
    assert set(m) == {"USD", "EUR", "GBP", "JPY"}
    np.testing.assert_allclose([m["EUR"], m["USD"], m["JPY"], m["GBP"]], [100_000, 10_010, 15_001_000, 0], atol=1e-6)
    np.testing.assert_allclose(r["total_pnl"], -16.667, atol=5e-4)
    assert r["position_limit_breaches"] == {"USD": 0, "EUR": 0, "GBP": 0, "JPY": 0}


def test_fx_mode_refuses_per_product_trace(tmp_path):
    trader = tmp_path / "fx_buyer.py"
    trader.write_text(FX_BUYER)
    book, bots = fx_book()

    with pytest.raises(ValueError, match="per currency"):
        run_section(trader, book, bots, list(FX_MIDS), [100], trace=True, fx=True)


def test_fx_mode_reports_balances_per_tick(tmp_path):
    trader = tmp_path / "fx_buyer.py"
    trader.write_text(FX_BUYER)
    book, bots = fx_book()

    r = run_section(trader, book, bots, list(FX_MIDS), [100], fx=True, balances=True)

    # Same Fills as above, signed this time: EUR +100,000, USD -10,010, JPY -15,001,000, GBP 0 after tick 100.
    b = r["balances"]
    assert list(b.index) == [100]
    np.testing.assert_allclose(
        b.loc[100, ["EUR", "USD", "JPY", "GBP"]].to_numpy(dtype=float), [100_000, -10_010, -15_001_000, 0], atol=1e-6
    )


FX_STATE_PROBE = """
import json
class Trader:
    def run(self, state):
        with open({out!r}, "w") as f:
            json.dump([state.currency_pairs, state.price_scale, state.lot_size], f)
        return []
"""


def test_fx_mode_gives_the_trader_the_fx_state_main_py_gives(tmp_path):
    out, trader = tmp_path / "seen.json", tmp_path / "fx_probe.py"
    trader.write_text(FX_STATE_PROBE.format(out=str(out)))
    book, bots = fx_book()

    run_section(trader, book, bots, list(FX_MIDS), [100], fx=True)

    # The brief's FX facts (docs/rounds/round-2.md): Pairs as BASE_QUOTE, price scale 10,000, Lot 100,000.
    pairs, scale, lot = json.loads(out.read_text())
    assert pairs == {p: [p[:3], p[4:]] for p in FX_MIDS}
    assert (scale, lot) == (10_000, 100_000)


BOT_COLS = ["timestamp", "product", "bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1"]


def fx_ticks(mids: dict[int, dict[str, int]], bot_rows: list[list]) -> tuple[dict, dict]:
    """fx_book's level layout around given Mids per timestamp; bot_rows are BOT_COLS rows (other Pairs: no Bots)."""
    rows, quiet = [], []
    for ts, pair_mids in mids.items():
        for pair, m in pair_mids.items():
            s = 100 if pair.endswith("JPY") else 1
            rows.append([ts, pair, m - s, 5, m - 2 * s, 5, m - 3 * s, 5, m + s, 5, m + 2 * s, 5, m + 3 * s, 5])
            quiet += [] if any(r[:2] == [ts, pair] for r in bot_rows) else [[ts, pair, 0, 0, 0, 0]]
    book = build_book_index(pd.DataFrame(rows, columns=["timestamp", "product", *COLS]))
    return book, build_book_index(pd.DataFrame(bot_rows + quiet, columns=BOT_COLS), levels=1)


TAKE_AND_QUOTE = """
from datamodel import Order
class Trader:
    done = False
    def run(self, state):
        if self.done:
            return []
        self.done = True
        # Takes: sell EUR_GBP at its best bid, buy GBP_JPY at its best ask. Quote: bid USD_JPY half a pip inside.
        return [Order("EUR_GBP", 8809, -1), Order("GBP_JPY", 1876100, 1), Order("USD_JPY", 1499950, 3)]
"""


def test_fx_attribution_tags_fills_and_splits_usd_pnl(tmp_path):
    trader = tmp_path / "take_and_quote.py"
    trader.write_text(TAKE_AND_QUOTE)
    # Tick 100: EUR_GBP sits 10 ticks above its Cross rate (11000 / 12500 = 0.8800), GBP_JPY 10 pips above its
    # Cross rate (1.25 x 150 = 187.50). Tick 200: only EUR_USD moves, +10 ticks. A Bot sells 2 USD_JPY at 149.995.
    t1 = FX_MIDS | {"EUR_GBP": 8810, "GBP_JPY": 1876000}
    book, bots = fx_ticks({100: t1, 200: t1 | {"EUR_USD": 11010}}, [[100, "USD_JPY", 0, 0, 1499950, 2]])

    r = run_section(trader, book, bots, list(FX_MIDS), [100, 200], fx=True, attribution=True)

    f = r["fills"]
    assert f[["timestamp", "pair", "tactic", "side", "price", "lots"]].values.tolist() == [
        [100, "EUR_GBP", "Take", "SELL", 8809, 1],
        [100, "GBP_JPY", "Take", "BUY", 1876100, 1],
        [100, "USD_JPY", "Quote", "BUY", 1499950, 2],
    ]
    # USD per tick per Lot = 100,000 / 10,000 x USD per Quote unit: GBP 10 x 1.25 = 12.5, JPY 10 / 150 = 0.0667.
    # Edge against Fair value: EUR_GBP sold 9 ticks over its Cross rate 8800: 9 x 12.5 = 112.5.
    # GBP_JPY bought 100 ticks over its Mid 1876000: -100 / 15 = -6.6667. USD_JPY 2 Lots 50 under the Mid: +6.6667.
    # Mark term: the score values GBP_JPY at its Cross rate 1875000, 1000 ticks under the Fair value (Mid) we paid
    # against: -1000 / 15 = -66.667. Zero where Fair value is the Cross rate or a USD Pair's Mid.
    np.testing.assert_allclose(f["edge_usd"], [112.5, -6.6667, 6.6667], atol=5e-5)
    np.testing.assert_allclose(f["mark_usd"], [0, -66.6667, 0], atol=5e-5)
    # Inventory: EUR Balance -100,000 held while EUR_USD rises 0.0010: -100 USD. Nothing else moves.
    inv = r["inventory"]
    np.testing.assert_allclose([inv["EUR"], inv["GBP"], inv["JPY"], inv["USD"]], [-100, 0, 0, 0], atol=1e-6)
    # Balances worked by hand at tick 200: EUR -100,000 x 1.101, GBP 188,090 x 1.25, JPY -48,760,000 / 150,
    # USD 200,000: -110,100 + 235,112.5 - 325,066.667 + 200,000 = -54.167 USD.
    np.testing.assert_allclose(r["total_pnl"], -54.1667, atol=5e-4)
    a = r["attribution"]
    np.testing.assert_allclose(a.loc[("EUR_GBP", "Take"), ["lots", "edge_usd", "mark_usd"]], [1, 112.5, 0], atol=5e-5)
    parts = a["edge_usd"].sum() + a["mark_usd"].sum() + sum(inv.values())
    np.testing.assert_allclose(parts, r["total_pnl"], atol=1e-6)


def test_fx_attribution_is_off_by_default(tmp_path):
    trader = tmp_path / "fx_buyer.py"
    trader.write_text(FX_BUYER)
    book, bots = fx_book()

    r = run_section(trader, book, bots, list(FX_MIDS), [100], fx=True)

    assert not {"fills", "attribution", "inventory"} & set(r)


@pytest.mark.parametrize("half", ["in_sample", "held_out"])
def test_fx_attribution_parts_sum_to_usd_pnl_on_round_2(half):
    df, bot_df = pd.read_csv(SIM / "Data" / "Round_2.csv"), pd.read_csv(SIM / "Data" / "Round_2_bots.csv")
    ts = sorted(df["timestamp"].unique())
    ts = ts[: len(ts) // 2] if half == "in_sample" else ts[len(ts) // 2 :]
    book, bots = build_book_index(df), build_book_index(bot_df, levels=1)

    pairs = df["product"].unique().tolist()

    r = run_section(SIM / "examplefxalgo.py", book, bots, pairs, ts, fx=True, attribution=True)

    a = r["attribution"]
    parts = a["edge_usd"].sum() + a["mark_usd"].sum() + sum(r["inventory"].values())
    # Float sums of ~1e5 Fills against a Decimal portfolio: a cent on a total of order 1e5 USD.
    np.testing.assert_allclose(parts, r["total_pnl"], atol=0.01)
    assert set(a.index.get_level_values("tactic")) <= {"Take", "Quote"}


JPY_LIMIT_BIDDER = """
from datamodel import Order
class Trader:
    def run(self, state):
        # USD_JPY: bid 100 Lots half a pip over the best bid. EUR_USD: bid 4 Lots at the best bid, behind the book.
        return [Order("USD_JPY", 1499950, 100), Order("EUR_USD", 10999, 4)]
"""


def test_fx_attribution_reports_limit_blocked_lots_apart_from_book_priority(tmp_path):
    trader = tmp_path / "jpy_limit_bidder.py"
    trader.write_text(JPY_LIMIT_BIDDER)
    # A Bot sells 100 USD_JPY at 149.995 and 7 EUR_USD at 1.0999 (the book's best bid, 5 Lots, fills first).
    bot_rows = [[100, "USD_JPY", 0, 0, 1499950, 100], [100, "EUR_USD", 0, 0, 10999, 7]]
    book, bots = fx_ticks({100: FX_MIDS}, bot_rows)

    r = run_section(trader, book, bots, list(FX_MIDS), [100], fx=True, attribution=True)

    # USD_JPY: JPY room 1,000,000,000 / 149.995 / 100,000 = 66.67, floored to 66 Lots filled; 34 of the Bot's
    # 100 Lots that crossed our bid are clipped. Edge 50 ticks under the Mid x 100,000 / 10,000 / 150 USD per tick
    # = 3.3333 USD per Lot, so 34 x 3.3333 = 113.333 USD blocked.
    # EUR_USD: the book's 5 Lots at 1.0999 fill first, we get 2 of our 4; the other 2 that crossed went to the
    # book: book priority, not blocked. Edge 1 tick x 10 USD = 10 USD per Lot, 20 USD.
    q = r["fills"].query("tactic == 'Quote'").set_index("pair")["lots"]
    assert (q["USD_JPY"], q["EUR_USD"]) == (66, 2)
    b, p = r["limit_blocked"], r["priority"]
    np.testing.assert_allclose(b.loc[("USD_JPY", "BUY"), ["lots", "edge_usd"]], [34, 113.3333], atol=5e-4)
    np.testing.assert_allclose(p.loc[("EUR_USD", "BUY"), ["lots", "edge_usd"]], [2, 20], atol=1e-9)
    assert ("EUR_USD", "BUY") not in b.index and ("USD_JPY", "BUY") not in p.index


def test_capture_against_mm_taking_and_triangle_ceilings():
    attribution = pd.DataFrame(
        {"lots": [3, 2, 1], "edge_usd": [30.0, 50.0, 10.0], "mark_usd": [0.0, 0.0, 0.0]},
        index=pd.MultiIndex.from_tuples(
            [("USD_JPY", "Quote"), ("EUR_GBP", "Take"), ("EUR_JPY", "Take")], names=["pair", "tactic"]
        ),
    )
    # half_ceilings rows: one Pair's tick rows sum (USD_JPY MM 40 + 80), triangle cycles sum over cycles (150 + 50).
    ceilings = pd.DataFrame(
        [
            ("USD_JPY", "market making", 40.0),
            ("USD_JPY", "market making", 80.0),
            ("USD_JPY", "taking", 999.0),
            ("EUR_GBP", "taking", 200.0),
            ("EUR_JPY", "taking", 40.0),
            ("USD>EUR>GBP>USD", "triangle", 150.0),
            ("EUR>GBP>JPY>EUR", "triangle", 50.0),
        ],
        columns=["name", "tactic", "usd"],
    )

    c = capture(attribution, ceilings)

    # Quotes against MM: 30 / 120 = 25%. Takes against taking: 50 / 200 = 25%, 10 / 40 = 25%.
    # A tactic with a Ceiling but no Fills still reports 0%: USD_JPY Takes, 0 / 999.
    np.testing.assert_allclose(c.loc[("USD_JPY", "Take"), ["edge_usd", "capture"]], [0, 0], atol=1e-12)
    # Cross Takes against the triangle Ceiling: (50 + 10) / (150 + 50) = 30%.
    np.testing.assert_allclose(c.loc[("USD_JPY", "Quote"), ["ceiling_usd", "capture"]], [120, 0.25], rtol=1e-12)
    np.testing.assert_allclose(c.loc[("EUR_GBP", "Take"), ["ceiling_usd", "capture"]], [200, 0.25], rtol=1e-12)
    np.testing.assert_allclose(c.loc[("EUR_JPY", "Take"), ["ceiling_usd", "capture"]], [40, 0.25], rtol=1e-12)
    np.testing.assert_allclose(
        c.loc[("crosses", "Take vs triangle"), ["edge_usd", "ceiling_usd", "capture"]], [60, 200, 0.30], rtol=1e-12
    )


ETF_TRADER = """
from datamodel import Order
class Trader:
    def run(self, state):
        # Take TRIO's best ask (5995, below its NAV 6000) for 2; sell 3 ANT into its best bid 1999.
        return [Order("ETF_AI_TRIO", 5995, 2), Order("ANT", 1999, -3)]
"""


def test_normal_round_attribution_splits_pnl_into_edge_against_nav_and_mark(tmp_path):
    trader = tmp_path / "etf_trader.py"
    trader.write_text(ETF_TRADER)
    # One tick, all five products open, levels 1 apart from the touch, 5 a level. (Mid, half-spread):
    # ANT 2000 / 1, GOOG 3000 / 1, NVDA 1000 / 1; TRIO Mid 5990, spread 10; PLUS Mid 7000, spread 4.
    # NAV from the brief's weights: TRIO = 2000 + 3000 + 1000 = 6000, PLUS = 2000 + 3000 + 2 x 1000 = 7000.
    books = {
        "ANT": (2000, 1),
        "GOOG": (3000, 1),
        "NVDA": (1000, 1),
        "ETF_AI_TRIO": (5990, 5),
        "ETF_NVDA_PLUS": (7000, 2),
    }
    rows = [
        [100, p, m - s, 5, m - s - 1, 5, m - s - 2, 5, m + s, 5, m + s + 1, 5, m + s + 2, 5]
        for p, (m, s) in books.items()
    ]
    half = pd.DataFrame(rows, columns=["timestamp", "product", *COLS])
    no_bots = pd.DataFrame([[100, p, 0, 0, 0, 0] for p in books], columns=BOT_COLS)

    r = run_section(
        trader,
        build_book_index(half),
        build_book_index(no_bots, levels=1),
        list(books),
        [100],
        trace=True,
        attribution=True,
        fair=round3_fair(half),
    )

    # Cash: -2 x 5995 + 3 x 1999 = -11,990 + 5,997 = -5,993. Positions TRIO +2, ANT -3, at Mids:
    # PnL = -5,993 + 2 x 5,990 - 3 x 2,000 = -13.
    np.testing.assert_allclose(r["total_pnl"], -13.0, atol=1e-9)
    t = r["trace"].set_index("product")
    np.testing.assert_allclose(
        t.loc[["ETF_AI_TRIO", "ANT"], ["position", "cash"]], [[2, -11990], [-3, 5997]], atol=1e-9
    )
    assert (t.drop(["ETF_AI_TRIO", "ANT"])[["position", "cash"]] == 0).all().all()
    assert r["position_limit_breaches"] == 0
    a = r["attribution"]
    # TRIO: Edge (6000 - 5995) x 2 = +10 against NAV; mark (Mid 5990 - NAV 6000) x 2 = -20.
    # ANT: sold 3 one under Fair value (its Mid 2000): Edge -3, mark 0. Edge + mark = 7 - 20 = -13 = PnL.
    np.testing.assert_allclose(a.loc[("ETF_AI_TRIO", "Take"), ["lots", "edge", "mark"]], [2, 10, -20], atol=1e-9)
    np.testing.assert_allclose(a.loc[("ANT", "Take"), ["lots", "edge", "mark"]], [3, -3, 0], atol=1e-9)
    np.testing.assert_allclose(list(r["inventory"].values()), [0] * 5, atol=1e-12)  # one tick: nothing held into a move
    np.testing.assert_allclose(a["edge"].sum() + a["mark"].sum(), r["total_pnl"], atol=1e-9)
    assert r["limit_blocked"].empty and r["priority"].empty


def test_product_capture_against_tactic_and_feasible_ceilings():
    attribution = pd.DataFrame(
        {"lots": [4, 6], "edge": [30.0, 90.0], "mark": [0.0, -5.0]},
        index=pd.MultiIndex.from_tuples([("ANT", "Quote"), ("ETF_AI_TRIO", "Take")], names=["product", "tactic"]),
    )
    ceilings = {("ANT", "market making"): 120.0, ("ANT", "taking"): 0.0, ("ETF_AI_TRIO", "taking"): 360.0}
    feasible = {"ANT": 60.0, "ETF_AI_TRIO": 300.0, "NVDA": 50.0}

    c = product_capture(attribution, ceilings, feasible)

    # ANT Quotes: 30 / 120 MM = 25%, 30 / 60 Feasible = 50%. ANT Takes: no Fills, taking Ceiling 0: NaN, 0% Feasible.
    np.testing.assert_allclose(c.loc[("ANT", "Quote"), ["capture", "feasible_capture"]], [0.25, 0.5], rtol=1e-12)
    assert np.isnan(c.loc[("ANT", "Take"), "capture"]) and abs(c.loc[("ANT", "Take"), "feasible_capture"]) < 1e-12
    # TRIO Takes: 90 / 360 = 25%, 90 / 300 = 30%. NVDA never traded: 0% of its Feasible 50.
    np.testing.assert_allclose(c.loc[("ETF_AI_TRIO", "Take"), ["capture", "feasible_capture"]], [0.25, 0.3], rtol=1e-12)
    np.testing.assert_allclose(c.loc[("NVDA", "all"), ["edge", "feasible", "feasible_capture"]], [0, 50, 0], atol=1e-12)
    # A product's whole Edge against its Feasible Ceiling; no tactic Ceiling on that row.
    np.testing.assert_allclose(c.loc[("ANT", "all"), ["edge", "feasible_capture"]], [30, 0.5], rtol=1e-12)
    assert np.isnan(c.loc[("ANT", "all"), "ceiling"])
