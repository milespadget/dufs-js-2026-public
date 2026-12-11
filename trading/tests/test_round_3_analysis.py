import numpy as np
import pandas as pd

from trading.rounds.round_3.analysis import (
    FilterParams,
    _acf,
    _lead,
    _premiums,
    _shift_scan,
    _windows,
    ar_fit,
    ar_forecast,
    closed_filter,
    fair_value,
    feasible_ceiling,
    filtered_fair,
    filtered_price,
    fit_weights,
    implied_stocks,
    tick_ceiling,
    tick_chances,
)

# Seam 2: fair_value. Stock Mids ANT 2000, GOOG 1000, NVDA 3000, each 2 either side of its Mid with volume 10.
# TRIO = ANT + GOOG + NVDA = 6000; PLUS = ANT + GOOG + 2 NVDA = 9000. ETF Mids set off NAV: TRIO 6002, PLUS 8997.
MIDS = {"ANT": 2000, "GOOG": 1000, "NVDA": 3000, "ETF_AI_TRIO": 6002, "ETF_NVDA_PLUS": 8997}


def _books(closed: tuple[str, ...] = (), **mids: float) -> dict:
    """A Closed Stock keeps its prices at volume 0 on every level of both sides."""
    m = {**MIDS, **mids}
    return {
        p: {
            "BUY": {x - 2 - k: 0 if p in closed else 10 for k in range(3)},
            "SELL": {x + 2 + k: 0 if p in closed else 10 for k in range(3)},
        }
        for p, x in m.items()
    }


def test_fair_value_all_open_nav_is_weighted_sum_of_mids():
    # Stale and rebuilt NAV agree when nothing is Closed: TRIO 6000 (Premium +2), PLUS 9000 (Premium -3).
    # First tick of a Half: the smoothed Mid is the ETF's own Mid, so its Premium is 0.
    got = fair_value(_books())
    assert got["closed"] == {"ANT": False, "GOOG": False, "NVDA": False}
    for etf, nav, prem in (("ETF_AI_TRIO", 6000, 2), ("ETF_NVDA_PLUS", 9000, -3)):
        np.testing.assert_allclose([got["nav"][etf]["stale"], got["nav"][etf]["rebuilt"]], [nav, nav], atol=1e-9)
        np.testing.assert_allclose([got["premium"][etf]["stale"], got["premium"][etf]["rebuilt"]], [prem] * 2)
        np.testing.assert_allclose(got["premium"][etf]["smoothed"], 0, atol=1e-9)


def _check(got: dict, etf: str, candidate: str, nav: float, premium: float) -> None:
    np.testing.assert_allclose(got["nav"][etf][candidate], nav, atol=1e-9)
    np.testing.assert_allclose(got["premium"][etf][candidate], premium, atol=1e-9)


def test_fair_value_nvda_closed_rebuilt_from_plus_minus_trio():
    # NVDA Closed, frozen at 3000. TRIO Mid 6012, PLUS Mid 9020 -> rebuilt NVDA = 9020 - 6012 = 3008.
    # stale: TRIO 2000 + 1000 + 3000 = 6000 (Premium +12); PLUS 2000 + 1000 + 6000 = 9000 (Premium +20).
    # rebuilt: TRIO 2000 + 1000 + 3008 = 6008 (Premium +4); PLUS 2000 + 1000 + 6016 = 9016 (Premium +4).
    # smoothed with ALPHA 0.1: TRIO 0.1 x 6012 + 0.9 x 6000 = 6001.2 (Premium 10.8);
    # PLUS 0.1 x 9020 + 0.9 x 9010 = 9011 (Premium 9).
    books = _books(("NVDA",), ETF_AI_TRIO=6012, ETF_NVDA_PLUS=9020)
    got = fair_value(books, {"ETF_AI_TRIO": 6000, "ETF_NVDA_PLUS": 9010})
    assert got["closed"] == {"ANT": False, "GOOG": False, "NVDA": True}
    _check(got, "ETF_AI_TRIO", "stale", 6000, 12)
    _check(got, "ETF_NVDA_PLUS", "stale", 9000, 20)
    _check(got, "ETF_AI_TRIO", "rebuilt", 6008, 4)
    _check(got, "ETF_NVDA_PLUS", "rebuilt", 9016, 4)
    _check(got, "ETF_AI_TRIO", "smoothed", 6001.2, 10.8)
    _check(got, "ETF_NVDA_PLUS", "smoothed", 9011, 9)


def test_fair_value_goog_closed_rebuilt_from_trio_ant_nvda():
    # GOOG Closed, frozen at 1000. TRIO Mid 6010, PLUS Mid 9013: rebuilt GOOG = 6010 - 2000 - 3000 = 1010.
    # stale: TRIO 6000 (Premium +10); PLUS 9000 (Premium +13).
    # rebuilt: TRIO 2000 + 1010 + 3000 = 6010 (Premium 0: TRIO solved GOOG); PLUS 2000 + 1010 + 6000 = 9010 (+3).
    got = fair_value(_books(("GOOG",), ETF_AI_TRIO=6010, ETF_NVDA_PLUS=9013))
    assert got["closed"] == {"ANT": False, "GOOG": True, "NVDA": False}
    _check(got, "ETF_AI_TRIO", "stale", 6000, 10)
    _check(got, "ETF_NVDA_PLUS", "stale", 9000, 13)
    _check(got, "ETF_AI_TRIO", "rebuilt", 6010, 0)
    _check(got, "ETF_NVDA_PLUS", "rebuilt", 9010, 3)


def test_fair_value_goog_and_nvda_closed_both_rebuilt():
    # TRIO 6010, PLUS 9018: NVDA = 9018 - 6010 = 3008, then GOOG = 6010 - 2000 - 3008 = 1002.
    # rebuilt: TRIO 2000 + 1002 + 3008 = 6010; PLUS 2000 + 1002 + 6016 = 9018; both Premiums 0 (both ETFs used).
    got = fair_value(_books(("GOOG", "NVDA"), ETF_AI_TRIO=6010, ETF_NVDA_PLUS=9018))
    _check(got, "ETF_AI_TRIO", "rebuilt", 6010, 0)
    _check(got, "ETF_NVDA_PLUS", "rebuilt", 9018, 0)


def test_fair_value_ant_and_goog_closed_together_is_unknown():
    # Equal weights in both ETFs: TRIO and PLUS fix only ANT + GOOG, so the rebuilt NAV is unknown (NaN).
    # stale still reads the frozen Mids: TRIO 6000 (Premium +10), PLUS 9000 (Premium +13).
    got = fair_value(_books(("ANT", "GOOG"), ETF_AI_TRIO=6010, ETF_NVDA_PLUS=9013))
    assert got["closed"] == {"ANT": True, "GOOG": True, "NVDA": False}
    for etf in ("ETF_AI_TRIO", "ETF_NVDA_PLUS"):
        assert np.isnan(got["nav"][etf]["rebuilt"]) and np.isnan(got["premium"][etf]["rebuilt"])
    _check(got, "ETF_AI_TRIO", "stale", 6000, 10)
    _check(got, "ETF_NVDA_PLUS", "stale", 9000, 13)


def test_fair_value_reopening_tick_uses_new_mid():
    # GOOG reopens at Mid 1010 (volume back): open again, so stale = rebuilt = 2000 + 1010 + 3000 = 6010 for TRIO
    # (Premium +2 at TRIO Mid 6012) and 2000 + 1010 + 6000 = 9010 for PLUS (Premium +5 at 9015).
    # Smoothing carries across the reopening: TRIO 0.1 x 6012 + 0.9 x 6002 = 6003 (Premium +9).
    got = fair_value(_books(GOOG=1010, ETF_AI_TRIO=6012, ETF_NVDA_PLUS=9015), {"ETF_AI_TRIO": 6002, "ETF_NVDA_PLUS": 0})
    assert not got["closed"]["GOOG"]
    for candidate in ("stale", "rebuilt"):
        _check(got, "ETF_AI_TRIO", candidate, 6010, 2)
        _check(got, "ETF_NVDA_PLUS", candidate, 9010, 5)
    _check(got, "ETF_AI_TRIO", "smoothed", 6003, 9)


# Seam 3: tick_ceiling. Books priced at NAV: ANT 2000, GOOG 1000, NVDA 3000, TRIO 6000, PLUS 9000, each Mid with
# levels 2, 3, 4 either side holding 10 units, so nothing is mispriced until a test edits it. Fair value = Mid.
FAIR = {"ANT": 2000, "GOOG": 1000, "NVDA": 3000, "ETF_AI_TRIO": 6000, "ETF_NVDA_PLUS": 9000}


def _fair_books() -> dict:
    return {
        p: {"BUY": {m - 2 - k: 10 for k in range(3)}, "SELL": {m + 2 + k: 10 for k in range(3)}}
        for p, m in FAIR.items()
    }


def _no_bots() -> dict:
    return {p: {"BUY": {}, "SELL": {}} for p in FAIR}


def _cell(got: pd.DataFrame, name: str, tactic: str, col: str) -> float:
    return float(got.set_index(["name", "tactic"]).at[(name, tactic), col])


def test_tick_ceiling_bot_buy_above_fair_value_is_market_making():
    # Bot buys 5 at 6003 on TRIO, Fair value 6000: we sell to it at its price, 3 x 5 = 15 ticks.
    # Its sell at 6001 is above Fair value: no Edge. GOOG's Bots are absent: 0.
    bots = _no_bots()
    bots["ETF_AI_TRIO"] = {"BUY": {6003: 5}, "SELL": {6001: 4}}
    got = tick_ceiling(_fair_books(), bots, FAIR)
    np.testing.assert_allclose(_cell(got, "ETF_AI_TRIO", "market making", "ticks"), 15, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "ETF_AI_TRIO", "market making", "units"), 5, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "GOOG", "market making", "ticks"), 0, atol=1e-9)


def test_tick_ceiling_asks_below_fair_value_over_three_levels_is_taking_within_the_limit():
    # TRIO Fair value 6000. Asks 5996 x 10, 5997 x 20, 5999 x 15: Edge 4, 3, 1 -> 40 + 60 + 15 = 115 ticks, 45 units.
    # Limit 40, best first: 10 at 4 + 20 at 3 + 10 at 1 = 110 ticks. A bid at 6001 x 3 sells 3 at 1 more (other side,
    # its own 40): 113 ticks at the limit, 43 units, 118 with no limit.
    books = _fair_books()
    books["ETF_AI_TRIO"] = {"BUY": {6001: 3, 5990: 10, 5989: 10}, "SELL": {5996: 10, 5997: 20, 5999: 15}}
    got = tick_ceiling(books, _no_bots(), FAIR)
    np.testing.assert_allclose(_cell(got, "ETF_AI_TRIO", "taking", "ticks"), 113, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "ETF_AI_TRIO", "taking", "units"), 43, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "ETF_AI_TRIO", "taking", "uncapped"), 118, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "ETF_NVDA_PLUS", "taking", "ticks"), 0, atol=1e-9)


def test_tick_ceiling_marks_the_taken_units_at_a_second_price():
    # The overlay picks units with one Fair value and values them at another (next tick's Mid). Same TRIO book as
    # above, limit 40: bought 10 at 5996, 20 at 5997, 10 at 5999; sold 3 at 6001. Marked at 5998: buys earn
    # 10 x 2 + 20 x 1 + 10 x -1 = 30, the sells 3 x (6001 - 5998) = 9, so 39. PLUS marked at its Fair value: 0.
    books = _fair_books()
    books["ETF_AI_TRIO"] = {"BUY": {6001: 3, 5990: 10, 5989: 10}, "SELL": {5996: 10, 5997: 20, 5999: 15}}
    got = tick_ceiling(books, _no_bots(), FAIR, mark=FAIR | {"ETF_AI_TRIO": 5998})
    np.testing.assert_allclose(_cell(got, "ETF_AI_TRIO", "taking", "marked"), 39, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "ETF_NVDA_PLUS", "taking", "marked"), 0, atol=1e-9)


def test_tick_ceiling_plus_basket_arbitrage_capped_at_20_by_nvda():
    # PLUS bid 9030 x 30. Its basket at asks: ANT 2002 + GOOG 1002 + 2 x NVDA 3002 = 9008, so each PLUS sold against
    # a bought basket earns 22. Volume allows 25 units (ANT 25, GOOG 25, NVDA 50 / 2); the NVDA limit 40 / 2 = 20.
    # At the limit 20 x 22 = 440; no limit 25 x 22 = 550. The other way (buy PLUS at 9002, sell the basket at bids
    # 1998 + 998 + 2 x 2998 = 8992) loses, and TRIO's basket (6002 vs 5994, 5998 vs 6006) loses both ways.
    books = _fair_books()
    books["ETF_NVDA_PLUS"]["BUY"] = {9030: 30, 8990: 10, 8989: 10}
    books["ANT"]["SELL"], books["GOOG"]["SELL"], books["NVDA"]["SELL"] = {2002: 25}, {1002: 25}, {3002: 50}
    got = tick_ceiling(books, _no_bots(), FAIR)
    np.testing.assert_allclose(_cell(got, "ETF_NVDA_PLUS", "basket arbitrage", "ticks"), 440, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "ETF_NVDA_PLUS", "basket arbitrage", "units"), 20, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "ETF_NVDA_PLUS", "basket arbitrage", "uncapped"), 550, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "ETF_AI_TRIO", "basket arbitrage", "ticks"), 0, atol=1e-9)


def test_tick_ceiling_plus_against_trio_and_nvda_pays_at_mids_not_at_bid_ask():
    # Mids PLUS 9010, TRIO 6000, NVDA 3000: at Mids PLUS sits 10 above TRIO + NVDA. Spreads 8 wide: selling PLUS at
    # 9006 and buying TRIO at 6004 and NVDA at 3004 loses 2; the reverse (TRIO 5996 + NVDA 2996 - PLUS 9014) loses 22.
    def wide(m: int) -> dict:
        return {"BUY": {m - 4 - k: 10 for k in range(3)}, "SELL": {m + 4 + k: 10 for k in range(3)}}

    books = _fair_books() | {"ETF_NVDA_PLUS": wide(9010), "ETF_AI_TRIO": wide(6000), "NVDA": wide(3000)}
    got = tick_ceiling(books, _no_bots(), FAIR)
    np.testing.assert_allclose(_cell(got, "ETF_NVDA_PLUS", "PLUS vs TRIO + NVDA", "ticks"), 0, atol=1e-9)

    # It pays: PLUS bid 9030 x 30 against TRIO asks 6002 / 6003 / 6004 x 10 and NVDA ask 3002 x 50: 10 units each
    # at 26, 25, 24 = 750 over 30 units (PLUS's next bid, 8990, loses), every leg within 40.
    books = _fair_books()
    books["ETF_NVDA_PLUS"]["BUY"] = {9030: 30, 8990: 10, 8989: 10}
    books["NVDA"]["SELL"] = {3002: 50}
    got = tick_ceiling(books, _no_bots(), FAIR)
    np.testing.assert_allclose(_cell(got, "ETF_NVDA_PLUS", "PLUS vs TRIO + NVDA", "ticks"), 750, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "ETF_NVDA_PLUS", "PLUS vs TRIO + NVDA", "units"), 30, atol=1e-9)


def test_tick_ceiling_directional_at_the_limit():
    # TRIO Fair value 6000 -> 6010 next tick: 10 x 40 = 400 ticks. NVDA 3000 -> 2997: 3 x 40 = 120. No next tick: 0.
    got = tick_ceiling(_fair_books(), _no_bots(), FAIR, FAIR | {"ETF_AI_TRIO": 6010, "NVDA": 2997})
    np.testing.assert_allclose(_cell(got, "ETF_AI_TRIO", "directional", "ticks"), 400, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "NVDA", "directional", "ticks"), 120, atol=1e-9)
    np.testing.assert_allclose(_cell(got, "GOOG", "directional", "ticks"), 0, atol=1e-9)
    last = tick_ceiling(_fair_books(), _no_bots(), FAIR)
    np.testing.assert_allclose(_cell(last, "ETF_AI_TRIO", "directional", "ticks"), 0, atol=1e-9)


# Seam 4: feasible_ceiling. Chances: tick, signed volume (+ we buy, - we sell), Edge per unit against Fair value.
def _chances(rows: list[tuple[int, int, float]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["tick", "volume", "edge"])


def test_feasible_ceiling_greedy_fills_the_limit_early_and_misses_a_larger_edge():
    # Limit 2. Tick 1: buy 2 at Edge 1; tick 2: buy 2 at Edge 5; tick 3: sell 2 at Edge 1.
    # Greedy buys 2 at tick 1 (2), is full at tick 2 (0), sells 2 at tick 3 (2): 4.
    # The optimum skips tick 1, buys 2 at tick 2 (10), sells 2 at tick 3 (2): 12. Look-ahead is worth 8.
    got = feasible_ceiling(_chances([(1, 2, 1.0), (2, 2, 5.0), (3, -2, 1.0)]), limit=2)
    np.testing.assert_allclose(got, (12, 4), atol=1e-9)


def test_feasible_ceiling_limit_binding_on_one_side():
    # Limit 40. Three ticks, each: buy 30 at Edge 2, sell 5 at Edge 1. Selling all 15 leaves room for 40 + 15 = 55
    # buys of the 90: 55 x 2 + 15 x 1 = 125. Greedy: tick 1 nets +25 (65), tick 2 only 20 buys to reach 40 (45),
    # tick 3 buys 5 against its 5 sells (15): 125 too, so both end at the limit.
    rows = [(t, v, e) for t in (1, 2, 3) for v, e in ((30, 2.0), (-5, 1.0))]
    np.testing.assert_allclose(feasible_ceiling(_chances(rows), limit=40), (125, 125), atol=1e-9)


def test_feasible_ceiling_no_positive_edge_is_zero():
    got = feasible_ceiling(_chances([(1, 10, 0.0), (1, -10, -1.0), (2, 5, -3.0)]), limit=40)
    np.testing.assert_allclose(got, (0, 0), atol=1e-9)


def test_tick_chances_quote_after_book_priority_rests_at_one_price_per_bot_order():
    # TRIO Fair value 6000, book asks 6002/6003/6004 x 10, bids 5998/5997/5996 x 10. A Bot buy at 6003 x 25 sweeps
    # asks upward, the market's volume before ours at each price. Our sell at 6003 is behind 20: 5 at Edge 3.
    # At 6002 it is behind 10: 15 at Edge 2. At 6001 nothing is ahead: 25 at Edge 1. (Splitting units over prices
    # never beats one price.) A Bot sell at 5999 x 8 meets no bid at or above 5999: one alternative, 8 at Edge 1.
    bots = {"BUY": {6003: 25}, "SELL": {5999: 8}}
    got = tick_chances(_fair_books()["ETF_AI_TRIO"], bots, 6000)
    alt = got.query("kind == 'Quote after priority'").sort_values(by=["edge", "volume"])
    np.testing.assert_allclose(alt[["volume", "edge"]], [[-25, 1], [8, 1], [-15, 2], [-5, 3]], atol=1e-9)
    assert sorted(alt["order"].value_counts().tolist()) == [1, 3]
    plain = got.query("kind == 'Quote'").sort_values("edge")  # at the Bot's own price, before book priority
    np.testing.assert_allclose(plain[["volume", "edge"]], [[8, 1], [-25, 3]], atol=1e-9)


def test_feasible_ceiling_picks_one_alternative_per_bot_order():
    # The Bot buy above as alternatives (order 0): 5 x 3 = 15, 15 x 2 = 30, 25 x 1 = 25: best 30. Order 1 buys 8
    # at Edge 1. Limit 40: 38. Counted as independent units it would be 15 + 30 + 25 + 8 = 78.
    rows = [(1, -5, 3.0, 0), (1, -15, 2.0, 0), (1, -25, 1.0, 0), (1, 8, 1.0, 1)]
    got = feasible_ceiling(pd.DataFrame(rows, columns=["tick", "volume", "edge", "order"]), limit=40)
    np.testing.assert_allclose(got, (38, 38), atol=1e-9)


def test_feasible_ceiling_chooses_on_edge_and_scores_the_chosen_path():
    # Limit 2. Edge from a wrong Fair value, score from the true one. Tick 1: buy 2 at Edge 1, score -3; tick 2: buy
    # 2 at Edge 5, score -1 (the wrong Fair value makes a losing buy look best); tick 3: sell 2 at Edge 1, score 2.
    # The optimum on Edge skips tick 1, buys at tick 2, sells at tick 3: scored 2 x -1 + 2 x 2 = 2.
    # Greedy buys at tick 1, is full at tick 2, sells at tick 3: scored 2 x -3 + 2 x 2 = -2.
    rows = [(1, 2, 1.0, -3.0), (2, 2, 5.0, -1.0), (3, -2, 1.0, 2.0)]
    got = feasible_ceiling(pd.DataFrame(rows, columns=["tick", "volume", "edge", "score"]), limit=2)
    np.testing.assert_allclose(got, (2, -2), atol=1e-9)


def test_feasible_ceiling_scores_the_chosen_alternative():
    # The Bot order alternatives above, scored: 5 at Edge 3 (score 0), 15 at Edge 2 (score 1), 25 at Edge 1 (score
    # 9); order 1 buys 8 at Edge 1 (score -1). Edge picks 15 at 2 and the 8: scored 15 x 1 + 8 x -1 = 7, both totals.
    rows = [(1, -5, 3.0, 0, 0.0), (1, -15, 2.0, 0, 1.0), (1, -25, 1.0, 0, 9.0), (1, 8, 1.0, 1, -1.0)]
    got = feasible_ceiling(pd.DataFrame(rows, columns=["tick", "volume", "edge", "order", "score"]), limit=40)
    np.testing.assert_allclose(got, (7, 7), atol=1e-9)


def test_feasible_ceiling_score_equal_to_edge_gives_the_edge_totals():
    # The worked cases above (12, 4), (125, 125), (38, 38), with score = edge.
    cases = [
        ([(1, 2, 1.0, -1), (2, 2, 5.0, -1), (3, -2, 1.0, -1)], 2, (12, 4)),
        ([(t, v, e, -1) for t in (1, 2, 3) for v, e in ((30, 2.0), (-5, 1.0))], 40, (125, 125)),
        ([(1, -5, 3.0, 0), (1, -15, 2.0, 0), (1, -25, 1.0, 0), (1, 8, 1.0, 1)], 40, (38, 38)),
    ]
    for rows, limit, want in cases:
        ch = pd.DataFrame(rows, columns=["tick", "volume", "edge", "order"])
        np.testing.assert_allclose(feasible_ceiling(ch.assign(score=ch["edge"]), limit=limit), want, atol=1e-9)


def test_ar_fit_recovers_the_process_and_skips_rows_across_a_gap():
    # x(t+1) = 2 - 0.5 x(t), no noise: 10 -> -3 -> 3.5 -> 0.25; a masked tick; 8 -> -2 -> 3 -> 0.5.
    # Joining across the gap (0.25 -> 8) would break the fit; dropping it recovers intercept 2, slope -0.5 exactly.
    # Forecast of the next tick: 2 - 0.5 x(t); NaN where x(t) is masked. After 0.5: 2 - 0.25 = 1.75.
    x = pd.Series([10, -3, 3.5, 0.25, np.nan, 8, -2, 3, 0.5])
    coef = ar_fit(x, 1)
    np.testing.assert_allclose(coef, [2, -0.5], atol=1e-9)
    f = ar_forecast(x, coef).to_numpy()
    np.testing.assert_allclose(f[[0, 3, 8]], [-3, 1.875, 1.75], atol=1e-9)
    assert np.isnan(f[4])


def test_premiums_mask_every_etf_when_any_stock_is_closed():
    # Tick 2 has GOOG Closed: both ETFs' Premiums are masked there; ticks 1 and 3 pass through.
    fv = pd.DataFrame(
        {"ANT closed": [False] * 3, "GOOG closed": [False, True, False], "NVDA closed": [False] * 3,
         "ETF_AI_TRIO rebuilt": [3.0, 0.0, -2.0], "ETF_NVDA_PLUS rebuilt": [1.0, 5.0, 4.0]},
        index=[100, 200, 300],
    )  # fmt: skip
    got = _premiums(fv)
    np.testing.assert_allclose(got["ETF_AI_TRIO"].to_numpy(), [3, np.nan, -2])
    np.testing.assert_allclose(got["ETF_NVDA_PLUS"].to_numpy(), [1, np.nan, 4])


def test_acf_counts_only_pairs_on_both_sides_of_a_gap():
    # 1, -1, 1, -1, gap, 1, -1, 1, -1: lag-1 pairs that skip the gap are 3 + 3 = 6, every one a sign flip: r = -1.
    # Lag 2 keeps a pair whose ends are both present even across the gap: (x0, x2), (x1, x3), (x3, x5), (x5, x7),
    # (x6, x8) = (1, 1), (-1, -1), (-1, 1), (1, 1), (-1, -1). Means -0.2 and +0.2; cross sum 3.2, each sum of
    # squares 4.8: r = 3.2 / 4.8 = 2/3, n = 5.
    x = pd.Series([1, -1, 1, -1, np.nan, 1, -1, 1, -1])
    r1, n1 = _acf(x, 1)
    r2, n2 = _acf(x, 2)
    np.testing.assert_allclose([r1, r2], [-1, 2 / 3], atol=1e-9)
    assert (n1, n2) == (6, 5)


def test_shift_scan_finds_a_path_repeated_at_a_known_shift():
    # b is a delayed 7 ticks: b(t + 7) = a(t) for t < 393, so shift 7 matches every pair exactly (share 1, corr 1).
    # a(t) = 37 t mod 101 repeats only every 101 ticks, so shifts 1-50 hold no other exact repeat.
    a = (np.arange(400) * 37 % 101).astype(float)
    b = np.r_[np.full(7, np.nan), a[:-7]]
    match, match_at, corr, corr_at = _shift_scan(a, b, range(1, 51))
    np.testing.assert_allclose([match, corr], [1, 1], atol=1e-9)
    assert (match_at, corr_at) == (7, 7)


def test_shift_scan_ignores_shifts_with_under_200_pairs():
    # 250 ticks; b repeats a at shift 60, which leaves 190 pairs: skipped, so nothing near a full match is found.
    a = (np.arange(250) * 37 % 101).astype(float)
    b = np.r_[np.full(60, np.nan), a[:-60]]
    match, _, _, _ = _shift_scan(a, b, [60])
    np.testing.assert_allclose(match, 0, atol=1e-9)


def test_implied_stocks_never_use_the_stocks_own_mid():
    # Mids ANT 2000, GOOG 1000, NVDA 3000, TRIO 6002, PLUS 8997 on all three ticks.
    # All open: NVDA = 8997 - 6002 = 2995; ANT = 6002 - 3000 - 1000 = 2002; GOOG = 6002 - 3000 - 2000 = 1002.
    # NVDA Closed: NVDA still 2995; ANT = 6002 - 2995 - 1000 = 2007; GOOG = 6002 - 2995 - 2000 = 1007.
    # GOOG Closed: ANT unknown (only ANT + GOOG enters the ETFs); GOOG = 6002 - 3000 - 2000 = 1002; NVDA 2995.
    mid = pd.DataFrame([MIDS] * 3, index=[100, 200, 300], dtype=float)
    closed = pd.DataFrame(
        {"ANT": [False] * 3, "GOOG": [False, False, True], "NVDA": [False, True, False]}, index=mid.index
    )
    got = implied_stocks(mid, closed)
    assert list(got.columns) == ["ANT", "GOOG", "NVDA"]
    np.testing.assert_allclose(
        got.to_numpy(), [[2002, 1002, 2995], [2007, 1007, 2995], [np.nan, 1002, 2995]], atol=1e-9
    )


def test_windows_are_closed_runs_including_one_at_each_edge():
    # Closed at 0-1, 4, 7-8 (the last tick): runs (0, 1), (4, 4), (7, 8) as first and last index.
    closed = np.array([1, 1, 0, 0, 1, 0, 0, 1, 1], dtype=bool)
    assert _windows(closed) == [(0, 1), (4, 4), (7, 8)]
    assert _windows(np.zeros(3, dtype=bool)) == []


def test_fit_weights_recovers_published_weights_exactly():
    # PLUS = 5 + ANT + GOOG + 2 NVDA with no noise: weights (1, 1, 2), se 0.
    x = np.array([[2000, 1000, 1500], [2003, 998, 1501], [1999, 1004, 1497], [2006, 1001, 1502], [2001, 995, 1499.0]])
    w, se = fit_weights(5 + x @ np.array([1, 1, 2.0]), x)
    np.testing.assert_allclose(w, [1, 1, 2], atol=1e-9)
    np.testing.assert_allclose(se, [0, 0, 0], atol=1e-6)


def test_fit_weights_one_stock_worked_by_hand():
    # x 0..3, y 1, 3, 2, 4: Sxy 4, Sxx 5, slope 0.8; residuals -0.3, 0.9, -0.9, 0.3, SSE 1.8, s^2 0.9,
    # se sqrt(0.9 / 5) = 0.424264.
    w, se = fit_weights(np.array([1, 3, 2, 4.0]), np.array([[0], [1], [2], [3.0]]))
    np.testing.assert_allclose(w, [0.8], rtol=1e-12)
    np.testing.assert_allclose(se, [0.424264], rtol=1e-6)


def test_lead_pairs_x_now_with_y_next_and_drops_missing_pairs():
    # Pairs (x_t, y_t+1): (1, 2), (2, 1), (3, 4), (4, 3); (NaN, 8) dropped. Deviations from 2.5: x -1.5, -0.5,
    # 0.5, 1.5; y -0.5, -1.5, 1.5, 0.5; cross sum 3, each sum of squares 5: r 0.6.
    # n 4: t = 0.6 sqrt(2 / 0.64) = 1.06066.
    x = pd.Series([1, 2, 3, 4, np.nan, 7.0])
    y = pd.Series([0, 2, 1, 4, 3, 8.0])
    np.testing.assert_allclose(_lead(x, y), (0.6, 1.06066), rtol=1e-5)


# Seam 2: filtered_price. Unit-variance Stock steps and Premium innovations, no innovation correlation, mean 0.
UNIT = FilterParams(
    phi={"ETF_AI_TRIO": -0.5, "ETF_NVDA_PLUS": -0.5},
    mu={"ETF_AI_TRIO": 0.0, "ETF_NVDA_PLUS": 0.0},
    sd={"ETF_AI_TRIO": 1.0, "ETF_NVDA_PLUS": 1.0},
    corr=0.0,
    step={"ANT": 1.0, "GOOG": 1.0, "NVDA": 1.0},
)


def _mids(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=[*MIDS])


def test_filtered_price_starts_at_the_last_open_mid_with_sd_zero():
    got = filtered_price(_mids([MIDS]), ("GOOG",), UNIT)
    np.testing.assert_allclose(got.loc[0, ["GOOG", "GOOG sd"]].to_numpy(dtype=float), [1000, 0], atol=1e-12)


def test_filtered_price_two_tick_closure_worked_by_hand():
    # GOOG Closed after row 0 (its column NaN after: never read). ANT 2000, NVDA 3000 fixed; start Premiums 0.
    # y = ETF Mid - Open Stocks = GOOG + Premium. True path GOOG 1001, 1001; TRIO Premium 2, -1; PLUS -1, +1.
    # Tick 1: prior cov diag(1, 1, 1), H = [[1, 1, 0], [1, 0, 1]], HPH' = [[2, 1], [1, 2]], gain on GOOG (1/3, 1/3);
    # innovation (3, 0) -> GOOG 1000 + 1 = 1001, variance 1 - 2/3 = 1/3; Premiums (2, -1).
    # Tick 2: predict (1001, -1, 0.5), HPH' = [[11/4, 7/4], [7/4, 11/4]], gain on GOOG (1/3, 1/3), variance 1/3;
    # y (1000, 1002), innovation (0, 0.5) -> GOOG 1001 + 1/6.
    rows = [
        {**MIDS, "ETF_AI_TRIO": 6000, "ETF_NVDA_PLUS": 9000},
        {**MIDS, "GOOG": np.nan, "ETF_AI_TRIO": 6003, "ETF_NVDA_PLUS": 9000},
        {**MIDS, "GOOG": np.nan, "ETF_AI_TRIO": 6000, "ETF_NVDA_PLUS": 9002},
    ]
    got = filtered_price(_mids(rows), ("GOOG",), UNIT)
    np.testing.assert_allclose(got["GOOG"], [1000, 1001, 1001 + 1 / 6], atol=1e-9)
    np.testing.assert_allclose(got["GOOG sd"], [0, np.sqrt(1 / 3), np.sqrt(1 / 3)], atol=1e-9)


def test_filtered_price_all_three_closed_noiseless_recovers_nvda_and_ant_plus_goog():
    # Premium innovation sd 0 and start Premiums 0: TRIO = ANT + GOOG + NVDA and PLUS = ANT + GOOG + 2 NVDA exactly.
    # ANT 2003, 2001; GOOG 998, 1004; NVDA 3002, 2999 -> ANT+GOOG 3001, 3005. Stock columns NaN after row 0.
    quiet = FilterParams(phi=UNIT.phi, mu=UNIT.mu, sd={e: 0.0 for e in UNIT.sd}, corr=0.0, step=UNIT.step)
    gone = {"ANT": np.nan, "GOOG": np.nan, "NVDA": np.nan}
    rows = [
        {**MIDS, "ETF_AI_TRIO": 6000, "ETF_NVDA_PLUS": 9000},
        {**MIDS, **gone, "ETF_AI_TRIO": 6003, "ETF_NVDA_PLUS": 9005},
        {**MIDS, **gone, "ETF_AI_TRIO": 6004, "ETF_NVDA_PLUS": 9003},
    ]
    got = filtered_price(_mids(rows), ("ANT", "GOOG", "NVDA"), quiet)
    np.testing.assert_allclose(got["NVDA"], [3000, 3002, 2999], atol=1e-9)
    np.testing.assert_allclose(got["ANT+GOOG"], [3000, 3001, 3005], atol=1e-9)
    np.testing.assert_allclose(got[["NVDA sd", "ANT+GOOG sd"]], 0, atol=1e-6)


def test_closed_filter_chains_windows_on_its_own_estimate_never_the_frozen_book():
    # GOOG Closed rows 1-3, NVDA also rows 2; GOOG's frozen Mid 999 differs from its last Open Mid 1000.
    # GOOG step sd 0: its filter state never moves from where it starts, so the estimate is 1000 with sd 0 on every
    # Closed row, also after the Closed set changes (rows 2, 3), if each new window starts from the estimate.
    still = FilterParams(phi=UNIT.phi, mu=UNIT.mu, sd=UNIT.sd, corr=0.0, step={**UNIT.step, "GOOG": 0.0})
    rows = [MIDS, {**MIDS, "GOOG": 999}, {**MIDS, "GOOG": 999, "NVDA": 2990}, {**MIDS, "GOOG": 999}, MIDS]
    shut = pd.DataFrame(
        [[False, g, n] for g, n in ((False, False), (True, False), (True, True), (True, False), (False, False))],
        columns=["ANT", "GOOG", "NVDA"],
    )
    got = closed_filter(_mids(rows), shut, still)
    np.testing.assert_allclose(got["GOOG"], [np.nan, 1000, 1000, 1000, np.nan], atol=1e-9)
    np.testing.assert_allclose(got["GOOG sd"], [np.nan, 0, 0, 0, np.nan], atol=1e-9)
    assert got["NVDA"].notna().tolist() == [False, False, True, False, False]


def test_filtered_fair_prices_etf_nav_at_the_filtered_price_on_closed_ticks_only():
    # GOOG Closed on row 1 with its frozen book at 999; step sd 0 keeps its Filtered price at the last Open Mid 1000.
    # Open rows: NAV at the Mids, TRIO 2000 + 1000 + 3000 = 6000, PLUS 2000 + 1000 + 2 x 3000 = 9000; row 2 GOOG
    # reopened at 1004: TRIO 6004, PLUS 9004. Closed row 1: NAV at GOOG 1000, not 999: TRIO 6000, PLUS 9000.
    # Stock columns stay their Mids (a Closed Stock has no volume to trade).
    still = FilterParams(phi=UNIT.phi, mu=UNIT.mu, sd=UNIT.sd, corr=0.0, step={**UNIT.step, "GOOG": 0.0})
    mid = _mids([MIDS, {**MIDS, "GOOG": 999}, {**MIDS, "GOOG": 1004}])
    shut = pd.DataFrame([[False, g, False] for g in (False, True, False)], columns=["ANT", "GOOG", "NVDA"])
    got = filtered_fair(mid, shut, still)
    np.testing.assert_allclose(
        got[["ETF_AI_TRIO", "ETF_NVDA_PLUS"]], [[6000, 9000], [6000, 9000], [6004, 9004]], atol=1e-9
    )
    np.testing.assert_allclose(got["GOOG"], [1000, 999, 1004], atol=1e-9)
