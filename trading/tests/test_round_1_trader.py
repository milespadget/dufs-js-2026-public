"""Round 1 Trader: hand-made books, edge cases, static checks and shift tests on in-sample ticks."""

import ast
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from trading.bench import SIM, State, build_book_index, import_trader, pnl_split, run_section

TRADER = Path(__file__).resolve().parents[1] / "rounds" / "round_1" / "trader.py"
PRODUCTS = ["ANCHOR", "WALK"]


def side(*prices):
    return tuple((p, 5) for p in prices)


# --- Seam 1: hand-made books through the section runner ---------------------------------------


@pytest.mark.parametrize(
    "product, bids, asks, quote_bid, quote_ask",
    [
        # Wall mid (90 + 117) / 2 = 103.5, Mid 105: bid floor(102.5) = 102, ask ceil(104.5) = 105
        ("ANCHOR", (100, 99, 90), (110, 111, 117), 102, 105),
        # WALK k = 3, Wall mid (90 + 127) / 2 = 108.5: bid floor(105.5) = 105, ask ceil(111.5) = 112
        ("WALK", (100, 99, 90), (120, 121, 127), 105, 112),
        # two levels a side: Mid 105, bid 104, ask 106
        ("ANCHOR", (100, 99), (110, 111), 104, 106),
        # three bids but two asks: still the Mid
        ("ANCHOR", (100, 99, 90), (110, 111), 104, 106),
    ],
)
def test_quotes_at_fair_value_plus_minus_k(product, bids, asks, quote_bid, quote_ask):
    book = {(ts, product): (side(*bids), side(*asks)) for ts in (100, 200)}
    # tick 1: a Bot buys 1 at the best ask, lifting our (lower) ask first; tick 2: a Bot sells 1 at the best bid
    bots = {(100, product): (((asks[0], 1),), ((0, 0),)), (200, product): (((0, 0),), ((bids[0], 1),))}

    r = run_section(TRADER, book, bots, [product], [100, 200], trace=True)

    np.testing.assert_allclose(r["trace"]["cash"], [quote_ask, quote_ask - quote_bid], atol=1e-9)
    assert r["trace"]["position"].tolist() == [-1, 0]


def test_a_bot_selling_every_tick_is_slowed_by_the_skew():
    ts = [100 * i for i in range(1, 7)]
    book = {(t, "WALK"): (side(100, 99, 90), side(120, 121, 127)) for t in ts}
    bots = {(t, "WALK"): (((0, 0),), ((1, 100),)) for t in ts}  # sells 100 at 1 each tick

    r = run_section(TRADER, book, bots, ["WALK"], ts, trace=True)

    # bid round(20 - 0.5 * Position), half to even: 20, 10, 5, round(2.5) = 2, round(1.5) = 2, round(0.5) = 0
    assert r["trace"]["position"].tolist() == [20, 30, 35, 37, 39, 39]
    assert r["position_limit_breaches"] == 0


@pytest.mark.parametrize(
    "product, bids, asks, position, cash",
    [
        # Wall mid (90 + 117) / 2 = 103.5: the ask at 103 is below it, Take all 5
        ("ANCHOR", (100, 99, 90), (103, 111, 117), 5, -515),
        # Wall mid (90 + 116) / 2 = 103: the ask at 103 is at Fair value, no Take
        ("ANCHOR", (100, 99, 90), (103, 111, 116), 0, 0),
        # Wall mid (90 + 117) / 2 = 103.5: the bid at 104 is above it, Take all 5
        ("ANCHOR", (104, 99, 90), (110, 111, 117), -5, 520),
        # Wall mid (90 + 116) / 2 = 103: the bid at 103 is at Fair value, no Take
        ("ANCHOR", (103, 99, 90), (110, 111, 116), 0, 0),
        # same book as the first case, but WALK never Takes; its Quotes 100 / 107 do not cross either
        ("WALK", (100, 99, 90), (103, 111, 117), 0, 0),
    ],
)
def test_takes_only_strictly_better_than_fair_value(product, bids, asks, position, cash):
    book = {(100, product): (side(*bids), side(*asks))}
    bots = {(100, product): (((0, 0),), ((0, 0),))}

    r = run_section(TRADER, book, bots, [product], [100], trace=True)

    assert r["trace"]["position"].tolist() == [position]
    np.testing.assert_allclose(r["trace"]["cash"], [cash], atol=1e-9)


# --- Seam 2: run on a hand-built state ---------------------------------------------------------


def run_once(orderbook, positions):
    trader = import_trader(str(TRADER))()  # fresh: this is its first call
    return trader.run(State(orderbook, positions, list(orderbook), dict.fromkeys(orderbook, 40)))


def test_empty_side_skips_the_product_and_thin_books_still_quote():
    orders = run_once(
        {
            "ANCHOR": {"BUY": {}, "SELL": {110: 5}},
            "WALK": {"BUY": {100: 5}, "SELL": {120: 5}},  # one level a side: Mid 110, bid 107, ask 113
        },
        {},
    )
    assert [(o.product, o.price, o.quantity) for o in orders] == [("WALK", 107, 20), ("WALK", 113, -20)]


def test_take_is_sized_to_the_room_left():
    # Position 37: room 3 to buy, so Take 3 of the 5 at 103 (Fair value 103.5); Position after 40 leaves bid
    # round(20 - 20) = 0, not sent, and ask round(20 + 20) = 40
    orders = run_once({"ANCHOR": {"BUY": {100: 5, 99: 5, 90: 5}, "SELL": {103: 5, 111: 5, 117: 5}}}, {"ANCHOR": 37})
    assert [(o.price, o.quantity) for o in orders] == [(103, 3), (105, -40)]


WALK_BOOK = {"BUY": {100: 5, 99: 5, 98: 5}, "SELL": {110: 5, 111: 5, 112: 5}}  # Wall mid 105: bid 102, ask 108


@pytest.mark.parametrize(
    "position, orders",
    [
        # S = 20, g = 0.5: bid round(20 - 0.5 * Position), ask round(20 + 0.5 * Position), Python's round half to even
        (0, [(102, 20), (108, -20)]),
        (10, [(102, 15), (108, -25)]),
        (-36, [(102, 38), (108, -2)]),
        (39, [(108, -40)]),  # bid round(0.5) = 0 is not sent; ask round(39.5) = 40
        (-39, [(102, 40)]),
        (40, [(108, -40)]),
    ],
)
def test_skew_sizes(position, orders):
    got = run_once({"WALK": WALK_BOOK}, {"WALK": position})
    assert [(o.price, o.quantity) for o in got] == orders


@pytest.mark.parametrize(
    "position, orders",
    [
        # Fair value 103.5, Quotes 102 / 105. Position 20: buy 20 at 101 (room 20), sell 30 at 104; Position after 10.
        # Skew wants bid 15, ask 25; the bid is clipped to the 0 room the Takes left, so it is not sent.
        (20, [(101, 20), (104, -30), (105, -25)]),
        # Position -10: buy 30 at 101 and 20 at 102 (room 50), sell 30 at 104 (room 30); both Quotes clipped to 0.
        (-10, [(101, 30), (102, 20), (104, -30)]),
    ],
)
def test_skew_is_clipped_to_the_room_takes_leave(position, orders):
    book = {"BUY": {104: 30, 103: 30, 90: 5}, "SELL": {101: 30, 102: 30, 117: 5}}
    got = run_once({"ANCHOR": book}, {"ANCHOR": position})
    assert [(o.price, o.quantity) for o in got] == orders


BOOKS = [
    {"BUY": {100: 5, 99: 5, 98: 5}, "SELL": {110: 5, 111: 5, 112: 5}},  # no Takes
    {"BUY": {104: 30, 103: 30, 90: 5}, "SELL": {101: 30, 102: 30, 117: 5}},  # crossed: Takes on both sides, 2 levels
]


@pytest.mark.parametrize("product", PRODUCTS)
@pytest.mark.parametrize("book", BOOKS)
@pytest.mark.parametrize("position", range(-40, 41))
def test_orders_cannot_move_position_past_the_limit(product, book, position):
    orders = run_once({product: book}, {product: position})
    bought = sum(o.quantity for o in orders if o.quantity > 0)
    sold = -sum(o.quantity for o in orders if o.quantity < 0)
    assert position + bought <= 40
    assert position - sold >= -40
    assert all(o.is_valid() for o in orders)


# --- Static checks -----------------------------------------------------------------------------


def test_trader_has_no_price_levels_and_only_allowed_imports():
    tree = ast.parse(TRADER.read_text())
    numbers = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, int | float)]
    assert all(abs(v) < 100 for v in numbers), numbers  # sizes and distances only, never a level like 1000
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name.split(".")[0] in sys.stdlib_module_names for a in node.names)
        if isinstance(node, ast.ImportFrom):
            if node.module == "datamodel":
                assert [a.name for a in node.names] == ["Order"]
            else:
                assert node.module in sys.stdlib_module_names
    assert [n.name for n in tree.body if isinstance(n, ast.ClassDef)] == ["Trader"]


# --- Shift tests on Round 1 in-sample ticks ----------------------------------------------------


@pytest.fixture(scope="module")
def round_1():
    book = pd.read_csv(SIM / "Data" / "Round_1.csv")
    bots = pd.read_csv(SIM / "Data" / "Round_1_bots.csv")
    ts = sorted(book["timestamp"].unique())
    return book, bots, ts[: len(ts) // 2]  # in-sample only


def run(book, bots, timestamps):
    r = run_section(TRADER, build_book_index(book), build_book_index(bots, levels=1), PRODUCTS, timestamps, trace=True)
    assert r["position_limit_breaches"] == 0
    return r


def shift(df, product, by, from_ts=0):
    df = df.copy()
    rows = (df["product"] == product) & (df["timestamp"] >= from_ts)
    df.loc[rows, [c for c in df.columns if "_price_" in c]] += by
    return df


def positions(r, product):
    t = r["trace"]
    return t.loc[t["product"] == product, "position"].to_numpy()


@pytest.fixture(scope="module")
def unshifted(round_1):
    return run(*round_1)


@pytest.mark.parametrize("product, by", [("ANCHOR", 50), ("WALK", 500)])  # shift tests a and d
def test_level_shift_changes_nothing(round_1, unshifted, product, by):
    book, bots, ts = round_1
    r = run(shift(book, product, by), shift(bots, product, by), ts)
    np.testing.assert_allclose(r["total_pnl"], unshifted["total_pnl"], atol=1e-9)
    for p in PRODUCTS:
        np.testing.assert_allclose(positions(r, p), positions(unshifted, p), atol=1e-9)


def mirror(df, product, about, levels):
    df = df.copy()
    rows = df["product"] == product
    for i in range(1, levels + 1):
        bp, bv, ap, av = f"bid_price_{i}", f"bid_volume_{i}", f"ask_price_{i}", f"ask_volume_{i}"
        b, a = df.loc[rows, [bp, bv]].to_numpy(), df.loc[rows, [ap, av]].to_numpy()
        df.loc[rows, [bp, bv]] = np.column_stack([2 * about - a[:, 0], a[:, 1]])
        df.loc[rows, [ap, av]] = np.column_stack([2 * about - b[:, 0], b[:, 1]])
    return df


def test_walk_mirrored_gives_equal_pnl_and_negated_position(round_1, unshifted):  # shift test c
    book, bots, ts = round_1
    r = run(mirror(book, "WALK", 1000, 3), mirror(bots, "WALK", 1000, 1), ts)
    np.testing.assert_allclose(
        pnl_split(r["trace"]).loc["WALK", "total"], pnl_split(unshifted["trace"]).loc["WALK", "total"], atol=1e-9
    )
    np.testing.assert_allclose(positions(r, "WALK"), -positions(unshifted, "WALK"), atol=1e-9)


def test_anchor_jump_mid_run(round_1, unshifted):  # shift test b
    book, bots, ts = round_1
    jump = 125000  # tick 1250
    book, bots = shift(book, "ANCHOR", 50, jump), shift(bots, "ANCHOR", 50, jump)

    # Round notes: ANCHOR's Wall mid is 10000 on every tick, so 10050 after the jump
    row = book[(book["timestamp"] == jump)]
    orderbook = {
        p: {
            s: {r[f"{c}_price_{i}"]: r[f"{c}_volume_{i}"] for i in (1, 2, 3)}
            for s, c in (("BUY", "bid"), ("SELL", "ask"))
        }
        for p, r in row.set_index("product").iterrows()
    }
    quotes = [o.price for o in run_once(orderbook, {}) if o.product == "ANCHOR"]
    np.testing.assert_allclose(sum(quotes) / 2, 10050, atol=1e-9)

    r = run(book, bots, ts)
    assert r["total_pnl"] >= 0.8 * unshifted["total_pnl"]
    t = r["trace"]
    a = t[t["product"] == "ANCHOR"].set_index("timestamp")
    pnl = a["cash"] + a["position"] * a["mid"]
    print(f"ANCHOR PnL over the 20 ticks after the jump: {pnl[jump + 1900] - pnl[jump - 100]}")
