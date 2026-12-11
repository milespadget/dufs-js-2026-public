"""Round 3 Trader v1 (ticket 01): hand-built States through Trader().run(state), and the static checks."""

import ast
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from trading.bench import State, import_trader
from trading.rounds.round_3.analysis import (
    DATA,
    ONE,
    PAIRS,
    PSEUDO,
    STOCKS,
    FilterParams,
    _pivots,
    _pseudo_starts,
    closed_filter,
    describe,
    filtered_price,
    fit_filter,
    split_halves,
)

TRADER = Path(__file__).resolve().parents[1] / "rounds" / "round_3" / "trader.py"
BOOKS = {"ANT": (1998, 2002), "GOOG": (998, 1002), "NVDA": (1498, 1502)}  # Mids 2000, 1000, 1500


def book(bids, asks):
    return {"BUY": dict(bids), "SELL": dict(asks)}


def stock_books(closed=()):
    return {s: book({b: 0 if s in closed else 5}, {a: 0 if s in closed else 5}) for s, (b, a) in BOOKS.items()}


# NAV TRIO = 2000 + 1000 + 1500 = 4500; PLUS = 2000 + 1000 + 2 * 1500 = 6000.
# TRIO asks below 4500 (4497, 4499), listed out of price order; PLUS bids above 6000 (6004, 6003).
ETFS = {
    "ETF_AI_TRIO": book({4490: 5, 4489: 5}, {4499: 30, 4497: 3, 4501: 10}),
    "ETF_NVDA_PLUS": book({6004: 4, 6003: 2, 5990: 10}, {6010: 5}),
}


def variant(**switches):
    cls = import_trader(str(TRADER))
    cls.run.__globals__.update(switches)
    return cls


def run_once(orderbook, limits=None, positions=None):
    products = list(orderbook)
    state = State(orderbook, positions or {p: 0 for p in products}, products, limits or {p: 40 for p in products})
    # lambda 0: these hand-built ticks pin v1's rules at NAV; ticket 05's switches have their own tests below
    return [(o.product, o.price, o.quantity) for o in variant(LAMBDA={})().run(state)]


def test_takes_best_first_then_quotes_offset_1_with_edge_sized_to_the_room_left():
    orders = run_once(stock_books() | ETFS)
    assert orders == [
        # TRIO Fair 4500: 4497 (Edge 3) before 4499 (Edge 1), 4501 left; room 40 - 3 - 30 = 7 left
        ("ETF_AI_TRIO", 4497, 3),
        ("ETF_AI_TRIO", 4499, 30),
        # PLUS Fair 6000: 6004 before 6003, 5990 left; sell room 40 - 6 = 34 left
        ("ETF_NVDA_PLUS", 6004, -4),
        ("ETF_NVDA_PLUS", 6003, -2),
        # Stocks: Mid ± 1, full room
        ("ANT", 1999, 40),
        ("ANT", 2001, -40),
        ("GOOG", 999, 40),
        ("GOOG", 1001, -40),
        ("NVDA", 1499, 40),
        ("NVDA", 1501, -40),
        # TRIO Mid (4490 + 4497) / 2 = 4493.5: bid 4492 < 4500 kept at 7; ask 4495 < 4500 has no Edge, dropped
        ("ETF_AI_TRIO", 4492, 7),
        # PLUS Mid (6004 + 6010) / 2 = 6007: bid 6006 > 6000 dropped; ask 6008 > 6000 kept at 34
        ("ETF_NVDA_PLUS", 6008, -34),
    ]


def test_a_limit_from_state_other_than_40_clips_takes_and_quotes():
    orders = run_once(stock_books() | ETFS, limits={p: 20 for p in [*BOOKS, *ETFS]})
    trio = [o for o in orders if o[0] == "ETF_AI_TRIO"]
    assert trio == [("ETF_AI_TRIO", 4497, 3), ("ETF_AI_TRIO", 4499, 17)]  # room 20 used up: no bid Quote
    assert ("ANT", 1999, 20) in orders and ("ETF_NVDA_PLUS", 6008, -14) in orders


def test_room_starts_from_the_position():
    positions = {p: 0 for p in [*BOOKS, *ETFS]} | {"ETF_AI_TRIO": 35, "ANT": -10}
    orders = run_once(stock_books() | ETFS, positions=positions)
    assert [o for o in orders if o[0] == "ETF_AI_TRIO"] == [("ETF_AI_TRIO", 4497, 3), ("ETF_AI_TRIO", 4499, 2)]
    assert [o for o in orders if o[0] == "ANT"] == [("ANT", 1999, 50), ("ANT", 2001, -30)]


def test_a_closed_stock_gets_no_orders_and_the_etfs_keep_trading():
    # First tick, GOOG Closed: its Filtered price starts at its frozen book's Mid 1000, so NAV is unchanged.
    orders = run_once(stock_books(closed={"GOOG"}) | ETFS)
    assert not [o for o in orders if o[0] == "GOOG"]
    assert [o for o in orders if o[0] != "GOOG"] == [o for o in run_once(stock_books() | ETFS) if o[0] != "GOOG"]


def run_ticks(*orderbooks, cls=None):
    """One Trader over the ticks in order (all five products listed every tick); the last tick's orders."""
    trader, orders = (cls or variant(LAMBDA={}))(), []  # lambda 0, as run_once
    for ob in orderbooks:
        products = [*BOOKS, *ETFS]
        state = State(ob, dict.fromkeys(products, 0), products, dict.fromkeys(products, 40))
        orders = [(o.product, o.price, o.quantity) for o in trader.run(state)]
    return orders


@pytest.mark.parametrize("dead", ["missing", "empty", "no sides"])
def test_a_missing_or_empty_stock_book_is_closed_like_zero_volume(dead):
    # The live engine may send a dead feed as no depth at all; the CSV sends zero-volume levels. Same orders either
    # way: GOOG gets none and the ETFs trade at NAV with GOOG at its Filtered price, started from tick 1.
    open_tick = stock_books() | ETFS
    zero = run_ticks(open_tick, stock_books(closed={"GOOG"}) | ETFS)
    gone = {k: v for k, v in open_tick.items() if k != "GOOG"} | {
        "empty": {"GOOG": book({}, {})},
        "no sides": {"GOOG": {}},
        "missing": {},
    }[dead]
    got = run_ticks(open_tick, gone)
    assert not [o for o in got if o[0] == "GOOG"]
    assert [o for o in zero if o[0] in ETFS]  # the ETFs do trade on the Closed tick
    assert got == zero


def test_a_missing_etf_gets_no_orders_and_the_rest_trade_as_before():
    full = run_once(stock_books() | ETFS)
    orders = run_ticks(stock_books() | {"ETF_AI_TRIO": ETFS["ETF_AI_TRIO"]})
    assert orders == [o for o in full if o[0] != "ETF_NVDA_PLUS"]


def test_a_malformed_book_costs_only_its_own_product():
    bad = stock_books() | ETFS | {"ETF_NVDA_PLUS": book({6004: 4}, {"6010": 5})}  # price not a number
    orders = run_ticks(bad)
    full = run_once(stock_books() | ETFS)
    assert orders == [o for o in full if o[0] != "ETF_NVDA_PLUS"]


def test_a_filter_fault_stands_down_only_the_etfs(monkeypatch):
    def boom(*_):
        raise ZeroDivisionError

    trader = import_trader(str(TRADER))
    monkeypatch.setitem(trader.run.__globals__, "_kalman", boom)
    orders = run_ticks(stock_books() | ETFS, stock_books(closed={"GOOG"}) | ETFS, cls=trader)  # tick 2 faults
    assert orders == [("ANT", 1999, 40), ("ANT", 2001, -40), ("NVDA", 1499, 40), ("NVDA", 1501, -40)]


def test_an_unreadable_stock_book_is_closed():
    open_tick = stock_books() | ETFS
    assert run_ticks(open_tick, open_tick | {"GOOG": "no book"}) == run_ticks(open_tick, {**open_tick, "GOOG": {}})


def test_trader_has_no_price_levels_or_limit_and_only_allowed_imports():
    tree = ast.parse(TRADER.read_text())
    numbers = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, int | float)]
    assert all(abs(v) < 40 for v in numbers), numbers  # weights and Offsets only: no level, tick or limit of 40
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name.split(".")[0] in sys.stdlib_module_names for a in node.names)
        if isinstance(node, ast.ImportFrom):
            if node.module == "datamodel":
                assert [a.name for a in node.names] == ["Order"]
            else:
                assert node.module in sys.stdlib_module_names
    assert [n.name for n in tree.body if isinstance(n, ast.ClassDef)] == ["Trader"]


# Seam 2: the Trader's Fair value step fed the Round 3 file tick by tick, against the analysis's numpy filter.
FAIR_STEP = import_trader(str(TRADER)).run.__globals__["fair_step"]
G = FAIR_STEP.__globals__
FROZEN = FilterParams(phi=G["PHI"], mu=G["MU"], sd=G["SD"], corr=G["CORR"], step=G["STEP"])  # same numbers, numpy path
LEVELS = (1, 2, 3)


@cache
def round3():
    """Per tick (by timestamp): five books; plus the Mid frame and each Stock's Closed flag."""
    df = pd.read_csv(DATA).sort_values("timestamp")
    books: dict[int, dict] = {}
    for r in df.to_dict("records"):
        books.setdefault(r["timestamp"], {})[r["product"]] = {
            "BUY": {r[f"bid_price_{k}"]: r[f"bid_volume_{k}"] for k in LEVELS},
            "SELL": {r[f"ask_price_{k}"]: r[f"ask_volume_{k}"] for k in LEVELS},
        }
    mid, shut = _pivots({"all": describe(df)})["all"]
    return books, mid, shut.astype(bool)


def masked(book, stocks):
    return {p: {side: dict.fromkeys(lv, 0) for side, lv in b.items()} if p in stocks else b for p, b in book.items()}


def feed(ticks, books, mask=()):
    """fair_step over ticks in order from a fresh carry; mask zeroes those Stocks' volumes after the first tick."""
    out, carry = {}, None
    for i, ts in enumerate(ticks):
        out[ts] = FAIR_STEP(masked(books[ts], mask) if i else books[ts], carry)
        carry = out[ts][2]
    return out


def test_frozen_parameters_are_the_in_sample_fit():
    _, mid, shut = round3()
    ins = split_halves(mid.reset_index())["in_sample"]["timestamp"]
    fit = fit_filter(mid.loc[ins], shut.loc[ins])
    for got, want in ((G["PHI"], fit.phi), (G["MU"], fit.mu), (G["SD"], fit.sd), (G["STEP"], fit.step)):
        assert got.keys() == want.keys()
        np.testing.assert_allclose(list(got.values()), list(want.values()), rtol=1e-12, atol=0)
    np.testing.assert_allclose(G["CORR"], fit.corr, rtol=1e-12, atol=0)


def test_fair_step_matches_the_numpy_closed_filter_on_the_real_windows():
    books, mid, shut = round3()
    got = feed(mid.index, books)
    want = closed_filter(mid, shut, FROZEN)
    for s in STOCKS:
        ticks = shut.index[shut[s].to_numpy()]
        assert len(ticks) > 0
        est = np.array([got[t][1][s] for t in ticks])
        np.testing.assert_allclose(est, want.loc[ticks, [s, f"{s} sd"]].to_numpy(float), rtol=0, atol=1e-9)


@pytest.mark.parametrize("closed", [*ONE, *PAIRS, ("ANT", "GOOG", "NVDA")], ids="+".join)
def test_fair_step_matches_the_numpy_filtered_price_on_pseudo_windows(closed):
    books, mid, shut = round3()
    for a in _pseudo_starts(shut)[:3]:
        w = mid.iloc[a : a + PSEUDO]
        got = feed(w.index, books, mask=closed)
        want = filtered_price(w, closed, FROZEN).iloc[1:]
        for g in (c for c in want.columns if not c.endswith(" sd")):
            est = np.array([got[t][1][g] for t in want.index])
            np.testing.assert_allclose(est, want[[g, f"{g} sd"]].to_numpy(float), rtol=0, atol=1e-9)
        # ETF NAV on Closed ticks: each Closed group at its Filtered price, Open Stocks at their Mids
        t = want.index[-1]
        nav = sum(want.loc[t, g] for g in want.columns if not g.endswith(" sd") and g != "NVDA")
        nav += mid.loc[t, [s for s in ("ANT", "GOOG") if s not in closed]].sum()
        nvda = want.loc[t, "NVDA"] if "NVDA" in closed else mid.loc[t, "NVDA"]
        np.testing.assert_allclose(got[t][0]["ETF_AI_TRIO"], nav + nvda, rtol=0, atol=1e-9)
        np.testing.assert_allclose(got[t][0]["ETF_NVDA_PLUS"], nav + 2 * nvda, rtol=0, atol=1e-9)


def test_onset_starts_at_the_last_open_mid_and_reopen_uses_the_live_mid():
    books, mid, _ = round3()
    got = feed(mid.index, books)
    filt = {t: got[t][2]["filter"] for t in mid.index}
    # onset: the prior on the first Closed tick is last tick's Mid exactly, or a Stock still Closed at its estimate
    # (atol 0: the prior is copied, never computed)
    for t, base in (
        (75100, {"GOOG": mid.loc[75000, "GOOG"]}),
        (150100, {"GOOG": got[150000][1]["GOOG"][0], "NVDA": mid.loc[150000, "NVDA"]}),
        (157600, {"GOOG": got[157500][1]["GOOG"][0]}),
        (250100, {"ANT": mid.loc[250000, "ANT"]}),
    ):
        assert filt[t]["base"].keys() == base.keys()
        np.testing.assert_allclose(list(filt[t]["base"].values()), list(base.values()), rtol=0, atol=0)
    # reopen: NAV at the live Mids, filter dropped; NVDA back live inside GOOG's window
    for t in (200100, 375100):
        assert filt[t] is None
        np.testing.assert_allclose(got[t][0]["ETF_AI_TRIO"], mid.loc[t, ["ANT", "GOOG", "NVDA"]].sum(), rtol=0, atol=0)
    goog = got[157600][1]["GOOG"][0]
    nav = mid.loc[157600, "ANT"] + goog + 2 * mid.loc[157600, "NVDA"]
    np.testing.assert_allclose(got[157600][0]["ETF_NVDA_PLUS"], nav, rtol=0, atol=0)


@pytest.mark.parametrize("half", ["in_sample", "held_out"])
@pytest.mark.parametrize("etf", ["ETF_AI_TRIO", "ETF_NVDA_PLUS"])
def test_premium_model_on_open_ticks_has_unit_white_innovations(half, etf):
    books, mid, shut = round3()
    ticks = split_halves(mid.reset_index())[half]["timestamp"]
    got = feed(ticks, books)
    prem = pd.Series({t: mid.loc[t, etf] - got[t][0][etf] for t in ticks}).where(~shut.loc[ticks].any(axis=1))
    u = ((prem - G["MU"][etf]) - G["PHI"][etf] * (prem.shift(1) - G["MU"][etf])).dropna() / G["SD"][etf]
    assert len(u) > 1000
    np.testing.assert_allclose(u.std(ddof=1), 1.0, atol=0.1)
    np.testing.assert_allclose(u.autocorr(1), 0.0, atol=0.1)


@pytest.mark.parametrize("half", ["in_sample", "held_out"])
@pytest.mark.parametrize(("stock", "rmse"), [("ANT", 2.0), ("GOOG", 2.0), ("NVDA", 1.5)])
def test_masked_open_stock_error_and_z_score(half, stock, rmse):
    # Notes F-02/F-03: error sd 2.10 / 2.10 ANT, 2.09 / 2.16 GOOG, 1.48 / 1.55 NVDA; z sd 0.98-1.03.
    books, mid, shut = round3()
    ticks = split_halves(mid.reset_index())[half]["timestamp"].to_numpy()
    err, z = [], []
    for a in _pseudo_starts(shut.loc[ticks]):
        w = ticks[a : a + PSEUDO]
        got = feed(w, books, mask=(stock,))
        for t in w[1:]:
            est, sd = got[t][1][stock]
            err.append(est - mid.loc[t, stock])
            z.append(err[-1] / sd)
    assert len(err) > 500
    np.testing.assert_allclose(np.sqrt(np.mean(np.square(err))), rmse, atol=0.25)
    np.testing.assert_allclose(np.std(z, ddof=1), 1.0, atol=0.1)


def test_carry_keeps_the_still_closed_variance_at_a_restart_and_changes_nothing_before():
    # Ticket 04's carry arm, off in v1: at the real NVDA onset (1501) inside GOOG's window, reset starts GOOG's sd
    # from 0, carry from its steady state, so carry's GOOG sd is larger there; before 1501 the arms are identical.
    books, mid, _ = round3()
    ticks = [t for t in mid.index if 75000 <= t <= 150100]
    reset = feed(ticks, books)
    g = import_trader(str(TRADER)).run.__globals__
    g["CARRY"] = True
    carry, c = {}, None
    for t in ticks:
        carry[t] = g["fair_step"](books[t], c)
        c = carry[t][2]
    assert G["CARRY"] is False
    np.testing.assert_allclose(carry[150000][1]["GOOG"], reset[150000][1]["GOOG"], rtol=0, atol=0)
    assert carry[150100][1]["GOOG"][1] > reset[150100][1]["GOOG"][1] + 0.5


# Ticket 05's variant switches, each set on a fresh copy of the Trader (v1 defaults stay in the file).
LAM = {"ETF_AI_TRIO": -0.3, "ETF_NVDA_PLUS": -0.1}
V1_OPEN = run_once(stock_books() | ETFS)


def test_the_chosen_combination_is_lambda_on_open_takes_only():
    assert (G["LAMBDA"], G["LAMBDA_CLOSED"], G["LAMBDA_QUOTES"], G["OFFSET"], G["CLAMP"]) == (
        LAM,
        False,
        False,
        {},
        False,
    )


def trio(orders):
    return [o for o in orders if o[0] == "ETF_AI_TRIO"]


def test_lambda_on_open_takes_moves_the_take_fair_away_from_the_mid():
    # TRIO Mid 4493.5, NAV 4500: Fair 4500 + 0.3 * 6.5 = 4501.95, so the 4501 ask has Edge; 7 of room left for it.
    # PLUS Fair 6000 - 0.1 * 7 = 5999.3: same Takes. Quotes still against NAV: TRIO ask 4495 dropped, no bid room.
    orders = run_ticks(stock_books() | ETFS, cls=variant(LAMBDA=LAM))
    assert trio(orders) == [("ETF_AI_TRIO", 4497, 3), ("ETF_AI_TRIO", 4499, 30), ("ETF_AI_TRIO", 4501, 7)]
    assert [o for o in orders if o[0] != "ETF_AI_TRIO"] == [o for o in V1_OPEN if o[0] != "ETF_AI_TRIO"]


def test_lambda_skips_closed_ticks_unless_switched_on():
    closed = stock_books(closed={"GOOG"}) | ETFS  # first tick: NAV unchanged at 4500, as in the Open test
    assert trio(run_ticks(closed, cls=variant(LAMBDA=LAM))) == trio(V1_OPEN)
    assert ("ETF_AI_TRIO", 4501, 7) in run_ticks(closed, cls=variant(LAMBDA=LAM, LAMBDA_CLOSED=True))


def test_lambda_on_quotes_prices_the_quote_side_against_the_lambda_fair():
    # TRIO Mid 4499.5, NAV 4500; lambda -2 (test-only, to land the ask between NAV and Fair): Fair 4501.
    # Ask Quote 4501 has Edge against NAV (v1 keeps it) but none against 4501.
    ob = stock_books() | ETFS | {"ETF_AI_TRIO": book({4494: 1}, {4505: 1})}
    lam = LAM | {"ETF_AI_TRIO": -2.0}
    assert trio(run_ticks(ob, cls=variant(LAMBDA=lam))) == [("ETF_AI_TRIO", 4498, 40), ("ETF_AI_TRIO", 4501, -40)]
    assert trio(run_ticks(ob, cls=variant(LAMBDA=lam, LAMBDA_QUOTES=True))) == [("ETF_AI_TRIO", 4498, 40)]


def test_trio_offset_2_moves_only_trio_quotes():
    orders = run_ticks(stock_books() | ETFS, cls=variant(LAMBDA={}, OFFSET={"ETF_AI_TRIO": 2}))
    # TRIO Mid 4493.5: bid 4491 at the 7 left; ask 4496 still under NAV 4500, dropped
    assert trio(orders) == [("ETF_AI_TRIO", 4497, 3), ("ETF_AI_TRIO", 4499, 30), ("ETF_AI_TRIO", 4491, 7)]
    assert [o for o in orders if o[0] != "ETF_AI_TRIO"] == [o for o in V1_OPEN if o[0] != "ETF_AI_TRIO"]


def test_clamp_moves_a_side_without_edge_to_one_tick_through_fair_instead_of_dropping_it():
    orders = run_ticks(stock_books() | ETFS, cls=variant(LAMBDA={}, CLAMP=True))
    assert ("ETF_AI_TRIO", 4501, -40) in orders  # ask 4495 < NAV 4500: clamped to floor(4500) + 1
    assert ("ETF_NVDA_PLUS", 5999, 40) in orders  # bid 6006 > NAV 6000: clamped to ceil(6000) - 1
    assert [o for o in orders if o[0] in BOOKS] == [o for o in V1_OPEN if o[0] in BOOKS]  # Stocks: Mid ± 1 has Edge
