"""Round 2 Trader: hand-built FX States through Trader().run(state), and the static checks."""

import ast
import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

import numpy as np
import pytest

from trading.bench import State, import_trader

TRADER = Path(__file__).resolve().parents[1] / "rounds" / "round_2" / "trader.py"
PAIRS = {
    "EUR_USD": ("EUR", "USD"),
    "GBP_USD": ("GBP", "USD"),
    "USD_JPY": ("USD", "JPY"),
    "EUR_GBP": ("EUR", "GBP"),
    "EUR_JPY": ("EUR", "JPY"),
    "GBP_JPY": ("GBP", "JPY"),
}
LOT_SIZE = 100_000  # units of Base currency per Lot
LIMIT = 1_000_000_000  # 10,000 Lots of 100,000 (docs/rounds/round-2.md)

# Spreads as in the data: 5 ticks on EUR_USD and GBP_USD, 453 on USD_JPY (Round 2 notes, book levels).
BOOK = {
    "EUR_USD": {"BUY": {10998: 5}, "SELL": {11003: 5}},
    "GBP_USD": {"BUY": {12498: 5}, "SELL": {12503: 5}},
    "USD_JPY": {"BUY": {1499800: 5}, "SELL": {1500253: 5}},
    "EUR_GBP": {"BUY": {8798: 5}, "SELL": {8803: 5}},
    "EUR_JPY": {"BUY": {1649700: 5}, "SELL": {1650350: 5}},
    "GBP_JPY": {"BUY": {1874800: 5}, "SELL": {1875258: 5}},
}

USD_BOOK = {p: v for p, v in BOOK.items() if p not in ("EUR_GBP", "EUR_JPY")}  # ticket 03's tests: no crosses

# Sizes are the most Lots any Balance limit allows: a Fill could take a Balance from -limit to +limit.
# EUR_USD buy at 1.0999: EUR 2e9 / 1e5 = 20,000 Lots, USD 2e9 / 1.0999 / 1e5 = 18,183.47 -> 18,183.
# EUR_USD sell at 1.1002: USD 2e9 / 1.1002 / 1e5 = 18,178.51 -> 18,178.
# GBP_USD buy at 1.2499: 2e9 / 1.2499 / 1e5 = 16,001.28 -> 16,001; sell at 1.2502: 15,997.44 -> 15,997.
# USD_JPY Mid (1499800 + 1500253) / 2 = 1500026.5, Offset 1 pip = 100 ticks, rounded away from the Mid:
# bid floor(1499926.5) = 1499926, ask ceil(1500126.5) = 1500127.
# JPY room: buy 2e9 / 149.9926 / 1e5 = 133.34 -> 133; sell 2e9 / 150.0127 / 1e5 = 133.32 -> 133.
EXPECTED = [
    ("EUR_USD", 10999, 18183),
    ("EUR_USD", 11002, -18178),
    ("GBP_USD", 12499, 16001),
    ("GBP_USD", 12502, -15997),
    ("USD_JPY", 1499926, 133),
    ("USD_JPY", 1500127, -133),
]


def load():
    """The Trader file as a module, for its plain functions (bench's import has already put datamodel on the path)."""
    spec = importlib.util.spec_from_file_location("round_2_trader", TRADER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cross_rate_fair_value_from_the_usd_pair_mids():
    # Mids: EUR_USD 11000.5, GBP_USD 12500.5, USD_JPY 1500026.5 (ticks of 1/10,000)
    # EUR_GBP = 1.10005 / 1.25005 = 0.880004800 -> 8800.04800 ticks
    # EUR_JPY = 1.10005 * 150.00265 = 165.0104151325 -> 1650104.151325 ticks
    fair = load().fair_values(BOOK, 10_000)
    np.testing.assert_allclose(
        [fair["EUR_USD"], fair["EUR_GBP"], fair["EUR_JPY"]], [11000.5, 8800.04800, 1650104.151325], rtol=0, atol=1e-4
    )


@pytest.mark.parametrize(
    ("usd_pair", "cross"), [("GBP_USD", "EUR_GBP"), ("USD_JPY", "EUR_JPY"), ("EUR_USD", "EUR_GBP")]
)
def test_a_cross_has_no_fair_value_when_a_usd_pair_it_needs_is_empty(usd_pair, cross):
    fair = load().fair_values({**BOOK, usd_pair: {**BOOK[usd_pair], "SELL": {}}}, 10_000)
    assert cross not in fair


def test_takes_every_level_strictly_better_than_fair_value_at_its_full_size():
    # Fair value 8800 exactly: the 8800 levels are not better, so they are left
    take = load().take_orders
    below = {"BUY": {8797: 5}, "SELL": {8799: 3, 8800: 4, 8801: 2}}
    above = {"BUY": {8802: 1, 8801: 2, 8800: 6}, "SELL": {8803: 5}}
    assert triples(take("EUR_GBP", below, 8800.0)) == [("EUR_GBP", 8799, 3)]
    assert triples(take("EUR_GBP", above, 8800.0)) == [("EUR_GBP", 8802, -1), ("EUR_GBP", 8801, -2)]


def test_takes_go_best_level_first_whatever_the_book_order():
    # The simulator sweeps every level up to an order's price: a worse level sent first would eat the better one,
    # and the rest of the worse level would never be taken.
    book = {"BUY": {8797: 1, 8801: 2, 8802: 1}, "SELL": {8799: 4, 8798: 3}}
    assert triples(load().take_orders("EUR_GBP", book, 8800.0)) == [
        ("EUR_GBP", 8798, 3),
        ("EUR_GBP", 8799, 4),
        ("EUR_GBP", 8802, -1),
        ("EUR_GBP", 8801, -2),
    ]


@pytest.mark.parametrize(
    ("bid", "ask", "fair", "expected"),
    [
        (8798, 8803, 8800.048, (8799, 8802)),  # one tick inside the book
        (8798, 8803, 8799.0, (8798, 8802)),  # 8799 would buy at Fair value: the bid drops a tick
        (8798, 8803, 8802.7, (8799, 8803)),  # 8802 would sell below Fair value: the ask stays at 8803
        (8798, 8803, 8796.5, (8796, 8802)),  # Fair value below the book bid: the bid goes under it
        (8800, 8801, 8805.0, (None, 8806)),  # a one-tick spread: bid 8801 would lift the ask, a Take
    ],
)
def test_cross_quotes_sit_one_tick_inside_but_never_at_or_through_fair_value(bid, ask, fair, expected):
    assert load().cross_quote_prices(bid, ask, fair) == expected


# Fair values for the sort: GBP_JPY 187.5000 and USD_JPY 150.0000.
SORT_FAIR = {"GBP_JPY": 1875000.0, "USD_JPY": 1500000.0, "EUR_GBP": 8800.0, "EUR_JPY": 1650000.0}


def test_takes_using_jpy_room_sort_by_edge_per_jpy_not_per_lot():
    # GBP_JPY buy at 187.4890: Edge 110 ticks = 0.0110 JPY per unit, uses 187.4890 JPY -> 5.87e-5 per JPY of room
    # USD_JPY buy at 149.9900: Edge 100 ticks = 0.0100 JPY per unit, uses 149.9900 JPY -> 6.67e-5 per JPY of room
    # Per Lot GBP_JPY earns more (both Edges are in JPY), per unit of JPY room USD_JPY does.
    trader = load()
    gbp_jpy, usd_jpy = trader.Order("GBP_JPY", 1874890, 3), trader.Order("USD_JPY", 1499900, 3)
    assert trader.sort_takes([gbp_jpy, usd_jpy], SORT_FAIR, Decimal(0)) == [usd_jpy, gbp_jpy]


def test_takes_using_no_jpy_room_come_first():
    trader = load()
    eur_gbp = trader.Order("EUR_GBP", 8799, 2)  # no JPY in the Pair
    jpy_buy = trader.Order("EUR_JPY", 1649000, 1)  # Edge 1,000 ticks, but pays JPY
    jpy_sell = trader.Order("EUR_JPY", 1651000, -1)  # Edge 1,000 ticks, receives JPY
    sort = trader.sort_takes
    assert sort([jpy_buy, eur_gbp], SORT_FAIR, Decimal(0)) == [eur_gbp, jpy_buy]  # at JPY 0 every JPY Take uses room
    # JPY long: the buy brings |JPY| toward zero, so it goes before the larger-ratio sell (1000/1651000 vs 1000/1649000)
    assert sort([jpy_sell, jpy_buy, eur_gbp], SORT_FAIR, Decimal(5e8)) == [jpy_buy, eur_gbp, jpy_sell]
    assert sort([jpy_buy, jpy_sell], SORT_FAIR, Decimal(-5e8)) == [jpy_sell, jpy_buy]  # JPY short: the sell is free


def run_once(orderbook, trader=None, limits=None, positions=None):
    trader = trader or import_trader(str(TRADER))()  # fresh: this is its first call
    state = State(
        orderbook,
        {c: Decimal(0) for c in ("USD", "EUR", "JPY", "GBP")} | (positions or {}),
        list(orderbook),
        limits or {c: LIMIT for c in ("USD", "EUR", "JPY", "GBP")},
        currency_pairs=PAIRS,
        price_scale=10_000,
        lot_size=LOT_SIZE,
    )
    return trader.run(state)


def triples(orders):
    return [(o.product, o.price, o.quantity) for o in orders]


def test_quotes_usd_pairs_one_tick_inside_and_usd_jpy_at_offset_1_pip():
    orders = run_once(USD_BOOK)
    assert triples(orders) == EXPECTED
    assert all(o.is_valid() for o in orders)  # positive integer price, nonzero integer Lots


def test_usd_jpy_offset_2_pips_from_the_class_constant():
    trader = import_trader(str(TRADER))()
    trader.OFFSET_PIPS = 2
    # Mid 1500026.5: bid floor(1499826.5) = 1499826, ask ceil(1500226.5) = 1500227
    usd_jpy = [(p, q) for pair, p, q in triples(run_once(USD_BOOK, trader)) if pair == "USD_JPY"]
    assert [p for p, _ in usd_jpy] == [1499826, 1500227]


def test_size_reads_each_currencys_limit_from_state():
    # EUR limit 100M: EUR_USD is capped by its base, 2e8 / 1e5 = 2,000 Lots both sides (USD allows 18,183 / 18,178)
    limits = {"USD": LIMIT, "EUR": 100_000_000, "JPY": LIMIT, "GBP": LIMIT}
    sizes = [q for pair, _, q in triples(run_once(USD_BOOK, limits=limits)) if pair == "EUR_USD"]
    assert sizes == [2000, -2000]


@pytest.mark.parametrize("pair", ["EUR_USD", "USD_JPY"])
@pytest.mark.parametrize("empty", ["BUY", "SELL"])
def test_an_empty_book_side_skips_that_pair_only(pair, empty):
    book = {**USD_BOOK, pair: {**USD_BOOK[pair], empty: {}}}
    assert triples(run_once(book)) == [o for o in EXPECTED if o[0] != pair]


def test_a_one_tick_spread_is_not_quoted_inside():
    # bid + 1 would lift the ask: that is a Take, not a Quote
    book = {**USD_BOOK, "EUR_USD": {"BUY": {11000: 5}, "SELL": {11001: 5}}}
    assert triples(run_once(book)) == [o for o in EXPECTED if o[0] != "EUR_USD"]


def test_no_orders_on_gbp_jpy():
    assert {o.product for o in run_once(BOOK)} == {"EUR_USD", "GBP_USD", "USD_JPY", "EUR_GBP", "EUR_JPY"}


# Cross Quotes on BOOK: Cross rates 8800.048 (EUR_GBP) and 1650104.15 (EUR_JPY) sit inside both books, so no Takes
# and each Quote is one tick inside. EUR_GBP: the EUR limit binds, 2e9 / 1e5 = 20,000 Lots both sides.
# EUR_JPY: JPY binds, buy at 164.9701: 2e9 / 164.9701 / 1e5 = 121.23 -> 121; sell at 165.0349: 121.19 -> 121.
CROSS_QUOTES = [
    ("EUR_GBP", 8799, 20000),
    ("EUR_GBP", 8802, -20000),
    ("EUR_JPY", 1649701, 121),
    ("EUR_JPY", 1650349, -121),
]


def test_crosses_quoted_one_tick_inside_after_the_usd_pairs():
    orders = run_once(BOOK)
    assert triples(orders) == EXPECTED + CROSS_QUOTES
    assert all(o.is_valid() for o in orders)


def test_a_cross_level_better_than_the_cross_rate_is_taken_before_every_quote():
    # EUR_JPY ask 1650000 < Cross rate 1650104.15: bought at full size (2). The book ask is now 1650000, and
    # 1649999 would sell below the Cross rate, so the ask Quote goes to floor(1650104.15) + 1 = 1650105:
    # JPY room 2e9 / 165.0105 / 1e5 = 121.20 -> 121.
    book = {**BOOK, "EUR_JPY": {"BUY": {1649700: 5}, "SELL": {1650000: 2, 1650350: 5}}}
    expected = CROSS_QUOTES[:2] + [("EUR_JPY", 1649701, 121), ("EUR_JPY", 1650105, -121)]
    assert triples(run_once(book)) == [("EUR_JPY", 1650000, 2)] + EXPECTED + expected


@pytest.mark.parametrize(
    ("usd_pair", "skipped"), [("EUR_USD", {"EUR_USD", "EUR_GBP", "EUR_JPY"}), ("USD_JPY", {"USD_JPY", "EUR_JPY"})]
)
def test_a_cross_is_skipped_when_a_usd_pair_it_needs_is_empty(usd_pair, skipped):
    book = {**BOOK, usd_pair: {**BOOK[usd_pair], "BUY": {}}}
    assert triples(run_once(book)) == [o for o in EXPECTED + CROSS_QUOTES if o[0] not in skipped]


def test_a_long_eur_balance_over_one_step_shades_only_the_eur_usd_bid():
    # EUR +150 Lots, Shade 1 tick per 100 Lots: floor(150 / 100) = 1 tick. A bid Fill would grow EUR, so the bid
    # moves 10999 -> 10998; Lots stay at the unshaded 10999's 18,183 (at 10998 USD room is 18,185.12 -> 18,185).
    orders = triples(run_once(USD_BOOK, positions={"EUR": Decimal(150 * LOT_SIZE)}))
    assert orders == [("EUR_USD", 10998, 18183)] + EXPECTED[1:]


def test_a_short_gbp_balance_shades_only_the_gbp_usd_ask():
    # GBP -120 Lots: floor(120 / 100) = 1 tick. An ask Fill would grow |GBP|, so the ask moves 12502 -> 12503;
    # Lots stay at the unshaded 12502's 15,997 (at 12503 USD room is 15,996.16 -> 15,996).
    orders = triples(run_once(USD_BOOK, positions={"GBP": Decimal(-120 * LOT_SIZE)}))
    assert orders == EXPECTED[:3] + [("GBP_USD", 12503, -15997)] + EXPECTED[4:]


def test_a_balance_under_one_step_changes_nothing():
    # 99 Lots each way: floor(99 / 100) = 0 ticks
    positions = {"EUR": Decimal(99 * LOT_SIZE), "GBP": Decimal(-99 * LOT_SIZE)}
    assert triples(run_once(USD_BOOK, positions=positions)) == EXPECTED


def test_the_step_count_floors():
    # EUR +250 Lots: floor(250 / 100) = 2 ticks, bid 10999 -> 10997, Lots 18,183 (at 10997: 18,186.77 -> 18,186)
    orders = triples(run_once(USD_BOOK, positions={"EUR": Decimal(250 * LOT_SIZE)}))
    assert orders == [("EUR_USD", 10997, 18183)] + EXPECTED[1:]


# EUR +5,000 Lots and GBP -5,000 Lots: 50 ticks each, EUR_USD bid 10999 -> 10949, GBP_USD ask 12502 -> 12552.
LARGE = {"EUR": Decimal(5_000 * LOT_SIZE), "GBP": Decimal(-5_000 * LOT_SIZE), "JPY": Decimal(-5e8)}


def test_crosses_and_usd_jpy_are_unchanged_under_a_large_balance():
    shaded = [("EUR_USD", 10949, 18183), EXPECTED[1], EXPECTED[2], ("GBP_USD", 12552, -15997)]
    assert triples(run_once(BOOK, positions=LARGE)) == shaded + EXPECTED[4:] + CROSS_QUOTES


def test_the_shade_at_0_gives_v1s_orders():
    trader = import_trader(str(TRADER))()
    trader.SHADE_LOTS = 0
    assert triples(run_once(BOOK, trader, positions=LARGE)) == EXPECTED + CROSS_QUOTES


def test_trader_has_only_allowed_imports():
    tree = ast.parse(TRADER.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name.split(".")[0] in sys.stdlib_module_names for a in node.names)
        if isinstance(node, ast.ImportFrom):
            if node.module == "datamodel":
                assert [a.name for a in node.names] == ["Order"]
            else:
                assert node.module in sys.stdlib_module_names
    assert [n.name for n in tree.body if isinstance(n, ast.ClassDef)] == ["Trader"]
