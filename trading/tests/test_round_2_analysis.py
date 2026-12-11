import numpy as np
import pandas as pd

from trading.rounds.round_2.analysis import cross_rates, inside_quote, tick_ceiling, usd_per_tick_lot


def test_cross_rates_from_usd_pairs():
    # EUR_USD 1.1, GBP_USD 1.25, USD_JPY 150 (prices x 10,000):
    # EUR_GBP 1.1 / 1.25 = 0.88, EUR_JPY 1.1 * 150 = 165, GBP_JPY 1.25 * 150 = 187.5
    mid = pd.DataFrame({"EUR_USD": [11000.0], "GBP_USD": [12500.0], "USD_JPY": [1500000.0]})
    got = cross_rates(mid)
    np.testing.assert_allclose(got[["EUR_GBP", "EUR_JPY", "GBP_JPY"]].iloc[0], [8800, 1650000, 1875000], rtol=1e-12)


def test_usd_per_tick_lot():
    # 1 tick per Lot = 1/10,000 Quote x 100,000 Base = 10 Quote, at EUR_USD 1.1, GBP_USD 1.25, USD_JPY 150:
    # USD Quote 10 USD; GBP Quote 10 x 1.25 = 12.5 USD; JPY Quote 10 / 150 = 0.0666... USD
    mid = pd.DataFrame({"EUR_USD": [11000.0], "GBP_USD": [12500.0], "USD_JPY": [1500000.0]})
    got = [usd_per_tick_lot(p, mid).iloc[0] for p in ("EUR_USD", "EUR_GBP", "USD_JPY", "GBP_JPY")]
    np.testing.assert_allclose(got, [10, 12.5, 1 / 15, 1 / 15], rtol=1e-12)


# Seam 2: tick_ceiling. Six books priced consistently (EUR_USD 1.1, GBP_USD 1.25, USD_JPY 150, crosses at their
# Cross rates), 10 ticks (1000 on JPY Pairs) either side of the Mid, so nothing is mispriced until a test edits it.
MIDS = {"EUR_USD": 11000, "GBP_USD": 12500, "USD_JPY": 1500000, "EUR_GBP": 8800, "EUR_JPY": 1650000, "GBP_JPY": 1875000}


def _books() -> dict:
    half = {p: 1000 if p.endswith("JPY") else 10 for p in MIDS}
    return {p: {"BUY": {m - half[p]: 20}, "SELL": {m + half[p]: 20}} for p, m in MIDS.items()}


def _no_bots() -> dict:
    return {p: {"BUY": {}, "SELL": {}} for p in MIDS}


def _cell(got: pd.DataFrame, name: str, tactic: str, col: str) -> float:
    return float(got.set_index(["name", "tactic"]).at[(name, tactic), col])


def test_tick_ceiling_bot_buy_above_fair_value_is_market_making():
    # Bot buys 2 Lots at 11003, Fair value 11000: we sell to it at its price, 3 ticks x 2 Lots = 6 Lot-ticks,
    # 1 tick on 1 Lot of EUR_USD = 10 USD -> 60 USD. A Bot sell at 11001 is above Fair value: no Edge.
    bots = _no_bots()
    bots["EUR_USD"] = {"BUY": {11003: 2}, "SELL": {11001: 4}}
    got = tick_ceiling(_books(), bots, dict(MIDS))
    np.testing.assert_allclose(_cell(got, "EUR_USD", "market making", "ticks"), 6, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "EUR_USD", "market making", "usd"), 60, rtol=1e-12)
    np.testing.assert_allclose(_cell(got, "GBP_USD", "market making", "usd"), 0, atol=1e-9)


def test_tick_ceiling_ask_below_fair_value_is_taking():
    # Book offers 5 Lots at 10998 with Fair value 11000: buy them, 2 ticks x 5 Lots = 10 Lot-ticks = 100 USD.
    # The 20 Lots at 11010 are above Fair value: no Edge. A bid at 11001 above Fair value: sell 3, 1 x 3 = 3 more.
    books = _books()
    books["EUR_USD"] = {"BUY": {11001: 3, 10990: 20}, "SELL": {10998: 5, 11010: 20}}
    got = tick_ceiling(books, _no_bots(), dict(MIDS))
    np.testing.assert_allclose(_cell(got, "EUR_USD", "taking", "ticks"), 13, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "EUR_USD", "taking", "usd"), 130, rtol=1e-12)
    np.testing.assert_allclose(_cell(got, "EUR_USD", "taking", "lots"), 8, atol=1e-9)


def test_tick_ceiling_jpy_pair_converts_to_usd():
    # Bot buys 1 Lot of USD_JPY at 1500300 (150.03), Fair value 150.00: selling 100,000 USD to it earns
    # 0.03 JPY x 100,000 = 3,000 JPY = 300 Lot-ticks; at USD_JPY Mid 150, 3,000 / 150 = 20 USD.
    bots = _no_bots()
    bots["USD_JPY"] = {"BUY": {1500300: 1}, "SELL": {}}
    got = tick_ceiling(_books(), bots, dict(MIDS))
    np.testing.assert_allclose(_cell(got, "USD_JPY", "market making", "ticks"), 300, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "USD_JPY", "market making", "usd"), 20, rtol=1e-12)


def test_tick_ceiling_triangle_profit_at_bid_ask():
    # USD -> EUR -> GBP -> USD: buy 10 Lots EUR_USD at 1.1002 (1,000,000 EUR for 1,100,200 USD), sell them on
    # EUR_GBP at 0.8850 (885,000 GBP), sell the GBP on GBP_USD at 1.2500 (1,106,250 USD): profit 6,050 USD.
    # EUR_USD ask and EUR_GBP bid hold 10 Lots each; GBP_USD's bid holds 20, of which 8.85 are used.
    # Lot rounding: 8.85 -> 9 leaves 0.15 Lots = 15,000 GBP open, at GBP_USD Mid 1.2505 = 18,757.5 USD.
    books = _books()
    books["EUR_USD"] = {"BUY": {10990: 20}, "SELL": {11002: 10}}
    books["EUR_GBP"] = {"BUY": {8850: 10}, "SELL": {8860: 20}}
    books["GBP_USD"] = {"BUY": {12500: 20}, "SELL": {12510: 20}}
    got = tick_ceiling(books, _no_bots(), dict(MIDS))
    np.testing.assert_allclose(_cell(got, "USD>EUR>GBP>USD", "triangle", "usd"), 6050, rtol=1e-9)
    np.testing.assert_allclose(_cell(got, "USD>EUR>GBP>USD", "triangle", "lots"), 10, rtol=1e-9)
    np.testing.assert_allclose(_cell(got, "USD>EUR>GBP>USD", "triangle", "residual_usd"), 18757.5, rtol=1e-9)
    # the reverse way round loses: 1 / 1.2510 / 0.8860 * 1.0990 = 0.9916 USD per USD
    np.testing.assert_allclose(_cell(got, "USD>GBP>EUR>USD", "triangle", "usd"), 0, atol=1e-9)


def test_tick_ceiling_triangle_profitable_at_mids_only():
    # EUR_GBP Mid 0.8810 vs Cross rate 1.1000 / 1.2500 = 0.8800: at Mids selling EUR_GBP earns 10 ticks.
    # At bid/ask: USD -> EUR at 1.1005, EUR -> GBP at 0.8805, GBP -> USD at 1.2495: 0.8805 x 1.2495 / 1.1005 = 0.99971;
    # the other way: 1.0995 / (1.2505 x 0.8815) = 0.99745. Both lose, so no triangle Ceiling.
    books = _books()
    books["EUR_USD"] = {"BUY": {10995: 20}, "SELL": {11005: 20}}
    books["EUR_GBP"] = {"BUY": {8805: 20}, "SELL": {8815: 20}}
    books["GBP_USD"] = {"BUY": {12495: 20}, "SELL": {12505: 20}}
    got = tick_ceiling(books, _no_bots(), dict(MIDS))
    for cycle in ("USD>EUR>GBP>USD", "USD>GBP>EUR>USD"):
        np.testing.assert_allclose(_cell(got, cycle, "triangle", "usd"), 0, atol=1e-9)


def test_tick_ceiling_directional_at_the_limit():
    # Limit 1,000,000,000 per currency. EUR_USD at 1.1: Base allows 10,000 Lots, Quote USD 1e9 / 110,000 = 9,090 Lots;
    # Fair value up 10 ticks -> 90,900 Lot-ticks = 909,000 USD. USD_JPY at 150: Quote JPY 1e9 / 15,000,000 = 66 Lots;
    # down 1,000 ticks -> 66,000 Lot-ticks = 66,000 / 15 = 4,400 USD. Without a next tick there is no move.
    nxt = dict(MIDS) | {"EUR_USD": 11010, "USD_JPY": 1499000}
    got = tick_ceiling(_books(), _no_bots(), dict(MIDS), nxt)
    np.testing.assert_allclose(_cell(got, "EUR_USD", "directional", "ticks"), 90900, rtol=1e-12)
    np.testing.assert_allclose(_cell(got, "EUR_USD", "directional", "usd"), 909000, rtol=1e-12)
    np.testing.assert_allclose(_cell(got, "USD_JPY", "directional", "usd"), 4400, rtol=1e-12)
    np.testing.assert_allclose(_cell(got, "GBP_USD", "directional", "usd"), 0, atol=1e-9)
    last = tick_ceiling(_books(), _no_bots(), dict(MIDS))
    np.testing.assert_allclose(_cell(last, "EUR_USD", "directional", "usd"), 0, atol=1e-9)


def test_inside_quote_reaches_bots_only_strictly_inside_the_book():
    # book 100 / 105 (last row 100 / 101, spread 1: no price inside).
    # Bot buy 103: our ask at 103. Bot buy 110: ask one tick inside, 104. Bot buy 100: an ask at 100 crosses the bid.
    # Bot sell 102: our bid at 102. Bot sell 106: a bid at 106 crosses the ask. Bot buy 105 on 100 / 101: nothing.
    is_buy = np.array([True, True, True, False, False, True])
    price = np.array([103, 110, 100, 102, 106, 105])
    bid = np.array([100, 100, 100, 100, 100, 100])
    ask = np.array([105, 105, 105, 105, 105, 101])
    q, ok = inside_quote(is_buy, price, bid, ask)
    np.testing.assert_array_equal(ok, [True, True, False, True, False, False])
    np.testing.assert_allclose(q[ok], [103, 104, 102], atol=0)
