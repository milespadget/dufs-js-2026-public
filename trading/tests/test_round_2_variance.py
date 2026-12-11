import numpy as np
import pandas as pd

from trading.bench import SIM, build_book_index, import_trader
from trading.rounds.round_2.variance_report import (
    BLOCK,
    DRAWS,
    TRADER,
    block_indices,
    bootstrap_inventory,
    control_quote,
    controlled,
    run_half,
    shade_off,
)

from datamodel import Order  # isort: skip

PAIRS = {"EUR_USD": ("EUR", "USD"), "EUR_GBP": ("EUR", "GBP")}
BOOK = {"BUY": {10998: 5}, "SELL": {11003: 5}}
LOT, SCALE = 100_000, 10_000


def test_block_indices_runs_of_block_length_and_draw_count():
    idx = block_indices(25, BLOCK, DRAWS, np.random.default_rng(0))
    assert (BLOCK, DRAWS) == (10, 1_000)
    assert idx.shape == (1_000, 25)
    assert idx.min() >= 0 and idx.max() <= 24
    for a, b in ((0, 10), (10, 20), (20, 25)):  # two full blocks, then the third cut to 5
        np.testing.assert_array_equal(np.diff(idx[:, a:b], axis=1), 1)


def test_bootstrap_keeps_currencies_on_the_same_ticks():
    # GBP moves exactly half of EUR every tick; holding +1 EUR and -2 GBP nets 0 on every tick, so every draw is 0
    # only if both currencies are redrawn on the same tick indices
    rng = np.random.default_rng(1)
    eur = rng.normal(size=50)
    du = np.column_stack([eur, eur / 2])
    held = np.tile([1.0, -2.0], (50, 1))
    inv = bootstrap_inventory(held, du, block_indices(50, BLOCK, DRAWS, rng))
    np.testing.assert_allclose(inv, 0.0, atol=1e-12)


def test_bootstrap_hand_worked():
    # held 1 then 2 into moves 3, 5: indices [1, 1] give 1*5 + 2*5 = 15, [0, 1] give 1*3 + 2*5 = 13
    inv = bootstrap_inventory(np.array([[1.0], [2.0]]), np.array([[3.0], [5.0]]), np.array([[1, 1], [0, 1]]))
    np.testing.assert_allclose(inv, [15.0, 13.0], rtol=1e-12)


def call(order, balance, **kw):
    return control_quote(order, BOOK, balance, PAIRS, LOT, SCALE, **kw)


def test_cap_cuts_quote_lots_to_the_room_under_the_cap():
    bal = {"EUR": 4_000_000, "GBP": 0, "USD": 0}
    cap = {"EUR": 5_000_000, "GBP": 1_000_000}
    # buy EUR from +4M toward a 5M cap: 1M / 100k = 10 Lots; sell EUR toward -5M: 9M / 100k = 90 Lots
    assert vars(call(Order("EUR_USD", 10999, 18183), bal, cap=cap)) == vars(Order("EUR_USD", 10999, 10))
    assert vars(call(Order("EUR_USD", 11002, -18178), bal, cap=cap)) == vars(Order("EUR_USD", 11002, -90))
    # selling EUR_GBP at 0.8802 buys 88,020 GBP per Lot: 1M / 88,020 = 11.36 -> 11 Lots
    eur_gbp = {"BUY": {8798: 5}, "SELL": {8803: 5}}
    out = control_quote(Order("EUR_GBP", 8802, -500), eur_gbp, bal, PAIRS, LOT, SCALE, cap=cap)
    assert vars(out) == vars(Order("EUR_GBP", 8802, -11))
    # at the cap the growing side is dropped
    assert call(Order("EUR_USD", 10999, 18183), {"EUR": 5_000_000, "USD": 0}, cap=cap) is None


def test_shade_moves_only_the_growing_side_and_takes_pass():
    bal = {"EUR": 6_000_000, "USD": 0}  # 60 Lots / 25 per tick = 2.4 -> 2 ticks
    assert vars(call(Order("EUR_USD", 10999, 7), bal, shade=25)) == vars(Order("EUR_USD", 10997, 7))
    assert vars(call(Order("EUR_USD", 11002, -7), bal, shade=25)) == vars(Order("EUR_USD", 11002, -7))
    take = Order("EUR_USD", 11003, 5)  # at the best ask: a Take, unchanged even under a cap
    assert call(take, bal, shade=25, cap={"EUR": 0}) is take


def test_shade_fills_differ_from_off_on_round_2():
    df = pd.read_csv(SIM / "Data" / "Round_2.csv")
    bots = build_book_index(pd.read_csv(SIM / "Data" / "Round_2_bots.csv"), levels=1)
    book, products = build_book_index(df), df["product"].unique().tolist()
    ts = sorted(df["timestamp"].unique())
    # the whole in-sample Half (~0.7s): Fills first differ on the 129th tick, so this leaves a wide margin
    ts = ts[: len(ts) // 2]

    def fills(cls):
        return run_half(cls, book, bots, products, ts)["fills"]

    shipped = import_trader(str(TRADER))
    off = shade_off(shipped)
    off_fills = fills(off)
    assert not fills(shipped).equals(off_fills), "trader.py's SHADE_LOTS no longer changes a Fill"
    assert not fills(controlled(off, shade=100)).equals(off_fills), "the report's shade 1/100 runs as off"
