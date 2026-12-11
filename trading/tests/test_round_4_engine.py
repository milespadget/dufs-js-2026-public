"""Round 4 engine facts (council §2): hand-built books through the vendor engine via bench.run_section.

Each test states the claim, then works cash, Position and PnL by hand. PnL = cash + Position x the CSV L1 Mid.
Unless a test says otherwise the book is BOOK (Mid 50, spread 4), the limit is 40, and no Bot trades.
In a Bot row, bid = the Bot's BUY (it fills our sells), ask = the Bot's SELL (it fills our buys).
"""

import numpy as np
import pandas as pd
import pytest

from trading.bench import build_book_index, run_section

P = "option_001"
COLS = [f"{side}_{kind}_{i}" for side in ("bid", "ask") for i in (1, 2, 3) for kind in ("price", "volume")]
BOT_COLS = ["bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1"]
BOOK = [48, 5, 47, 5, 46, 100, 52, 5, 53, 5, 54, 100]  # Mid 50, spread 4
NO_BOT = [0, 0, 0, 0]

PLAN = """
from datamodel import Order
class Trader:
    def __init__(self):
        self.t = 0
    def run(self, state):
        self.t += 1
        return [Order(*o) for o in {plan}[self.t - 1]]
"""


def run(tmp_path, plan, books=None, bots=None, limit=40, src=PLAN):
    """Run a Trader sending plan[t] (a list of (product, price, quantity)) on tick t; one book and Bot row a tick."""
    n = len(plan)
    books, bots = books or [BOOK] * n, bots or [NO_BOT] * n
    ts = [100 * (t + 1) for t in range(n)]
    book = pd.DataFrame([[t, P, *b] for t, b in zip(ts, books, strict=True)], columns=["timestamp", "product", *COLS])
    bot = pd.DataFrame([[t, P, *b] for t, b in zip(ts, bots, strict=True)], columns=["timestamp", "product", *BOT_COLS])
    trader = tmp_path / "trader.py"
    trader.write_text(src.replace("{plan}", repr(plan)))
    return run_section(
        trader, build_book_index(book), build_book_index(bot, levels=1), [P], ts, trace=True, limit=limit
    )


def last(r):
    """(Position, cash, PnL) after the last tick."""
    row = r["trace"].iloc[-1]
    return int(row["position"]), float(row["cash"]), r["total_pnl"]


def check(r, position, cash, pnl):
    p, c, total = last(r)
    assert p == position
    np.testing.assert_allclose([c, total], [cash, pnl], atol=1e-9)
    assert r["position_limit_breaches"] == 0


# ---- §2 engine claims ----


def test_bot_buy_is_processed_before_bot_sell(tmp_path):
    # Limit 10. We rest sell 20 @51 and buy 20 @49 (inside 48/52, so neither Takes).
    # Bot BUY 20 @51 first: sell room 10 -> sell 10 @51: Position -10, cash +510.
    # Bot SELL 20 @49 next: buy room 10 + 10 = 20 -> buy 20 @49: Position +10, cash 510 - 980 = -470.
    # PnL -470 + 10 x 50 = 30. (SELL first would end at Position -10, cash +530.)
    r = run(tmp_path, [[(P, 51, -20), (P, 49, 20)]], bots=[[51, 20, 49, 20]], limit=10)
    check(r, 10, -470, 30)


def test_market_volume_fills_before_ours_at_a_price(tmp_path):
    # We rest sell 10 @52, level with the book's 5 @52. Bot BUY 8 @52: the book's 5 first, then 3 of ours.
    # Position -3, cash 3 x 52 = 156, PnL 156 - 3 x 50 = 6.
    r = run(tmp_path, [[(P, 52, -10)]], bots=[[52, 8, 0, 0]])
    check(r, -3, 156, 6)


def test_a_fill_is_at_our_price_not_the_bots(tmp_path):
    # We rest sell 10 @51. Bot BUY 4 @54 meets 51 first (ours, no book there): 4 @51, not @54.
    # Position -4, cash 204, PnL 204 - 200 = 4. (At the Bot's price cash would be 216.)
    r = run(tmp_path, [[(P, 51, -10)]], bots=[[54, 4, 0, 0]])
    check(r, -4, 204, 4)


def test_limit_is_checked_fill_by_fill_and_an_oversized_order_is_clipped_not_rejected(tmp_path):
    # Limit 7, buy 1,000,000 @54: 5 @52 fill, then room 2 -> 2 @53, then room 0.
    # Cash -(260 + 106) = -366, Position 7, PnL -366 + 350 = -16.
    r = run(tmp_path, [[(P, 54, 1_000_000)]], limit=7)
    check(r, 7, -366, -16)


def test_book_is_reloaded_each_tick_so_takes_do_not_persist(tmp_path):
    # Buy 5 @52 on each of two ticks: the L1 ask is back to 5 on tick 2, so both fill.
    # Position 10, cash -520, PnL -520 + 500 = -20.
    r = run(tmp_path, [[(P, 52, 5)], [(P, 52, 5)]])
    check(r, 10, -520, -20)


def test_mark_is_the_csv_l1_mid_whatever_our_takes_drained(tmp_path):
    # Buy 5 @52 drains the L1 ask; the mark stays (48 + 52) / 2 = 50, not (48 + 53) / 2.
    # Cash -260, Position 5, PnL -260 + 250 = -10 (it would be -7.5 at 50.5).
    r = run(tmp_path, [[(P, 52, 5)]])
    check(r, 5, -260, -10)


def test_a_level_we_drained_gives_the_market_no_priority(tmp_path):
    # Buy 5 @52 takes the book's 5 @52 (the key stays at 0); then we rest sell 3 @52.
    # Bot BUY 3 @52: the book has 0 there, so ours fills 3. Position 5 - 3 = 2, cash -260 + 156 = -104,
    # PnL -104 + 100 = -4. (Were the level refilled, the book's 5 would take the Bot: Position 5, PnL -10.)
    r = run(tmp_path, [[(P, 52, 5), (P, 52, -3)]], bots=[[52, 3, 0, 0]])
    check(r, 2, -104, -4)


EXPIRY = [100, 160] * 6  # the expiry tick: the Settlement on all three levels a side, volume 160 each

LEVELS = """
from datamodel import Order
class Trader:
    def __init__(self):
        self.t = 0
    def run(self, state):
        self.t += 1
        if self.t == 2:
            ob = state.orderbook["option_001"]
            assert (len(ob["BUY"]), len(ob["SELL"])) == (1, 1), ob
        return [Order(*o) for o in {plan}[self.t - 1]]
"""


def test_expiry_tick_book_has_one_level_and_marks_at_the_settlement(tmp_path):
    # Tick 1 buy 2 @52 (cash -104). Tick 2 is the expiry book: three equal levels collapse to one dict key a side
    # (the Trader asserts it), and the Position marks at 100. PnL -104 + 2 x 100 = 96.
    r = run(tmp_path, [[(P, 52, 2)], []], books=[BOOK, EXPIRY], src=LEVELS)
    check(r, 2, -104, 96)


def test_an_order_for_an_unknown_product_raises(tmp_path):
    with pytest.raises(KeyError):
        run(tmp_path, [[("option_002", 50, 1)]])


# ---- §2.1 limit arithmetic ----


@pytest.mark.parametrize(("buy", "position", "cash", "pnl"), [(70, 30, -1390, 110), (40, 0, 80, 80)])
def test_limit_40_from_flat_sells_40_then_buys_70(tmp_path, buy, position, cash, pnl):
    # Rest sell 70 @51 and buy `buy` @49; Bots BUY 70 @51 then SELL 70 @49.
    # Sell room 40 -> 40 @51: Position -40, cash 2,040. Buy room 80:
    #   buy 70 -> 70 @49: Position 30, cash 2,040 - 3,430 = -1,390, PnL -1,390 + 1,500 = 110;
    #   buy sized to L - q = 40 at submission -> 40 @49: Position 0, cash 2,040 - 1,960 = 80, PnL 80.
    r = run(tmp_path, [[(P, 51, -70), (P, 49, buy)]], bots=[[51, 70, 49, 70]])
    check(r, position, cash, pnl)


@pytest.mark.parametrize(
    ("start", "d_position", "d_cash"),
    [
        (-11, 1, 89),  # sell room 80 - 11 = 69 -> 69 @51; buy room 160 -> 70 @49: 3,519 - 3,430 = 89
        (-10, 0, 140),  # sell 70, buy 70: 70 x (51 - 49) = 140
        (0, 0, 140),
        (80, 0, 140),  # sell room 160 -> 70 (Position 10); buy room 80 - 10 = 70 -> 70
    ],
)
def test_limit_80_keeps_full_70_lot_capture_both_sides_from_minus_10_to_80(tmp_path, start, d_position, d_cash):
    # Tick 1 Takes to the start Position (no Bots).
    # Tick 2 rests sell 70 @51 and buy 70 @49; Bots BUY 70 @51, SELL 70 @49.
    take = (P, 54, start) if start > 0 else (P, 46, start)
    r = run(
        tmp_path,
        [[take], [(P, 51, -70), (P, 49, 70)]],
        bots=[NO_BOT, [51, 70, 49, 70]],
        limit=80,
    )
    t1, t2 = r["trace"].iloc[0], r["trace"].iloc[1]
    assert t1["position"] == start
    assert t2["position"] - t1["position"] == d_position
    np.testing.assert_allclose(t2["cash"] - t1["cash"], d_cash, atol=1e-9)
    assert r["position_limit_breaches"] == 0


# ---- §2 hazards ----

SPREAD_2 = [49, 5, 48, 5, 47, 5, 51, 5, 52, 5, 53, 5]  # Mid 50
SPREAD_1 = [49, 5, 48, 5, 47, 5, 50, 5, 51, 5, 52, 5]  # Mid 49.5


@pytest.mark.parametrize("bots", [NO_BOT, [50, 5, 50, 5]])
def test_no_self_cross_at_spread_2(tmp_path, bots):
    # Buy 5 @50 (bid + 1) and sell 5 @50 (ask - 1). Each is matched against the CSV book only, never against
    # our own resting orders, so both rest. No Bots: nothing fills. Bots BUY 5 @50 and SELL 5 @50: the BUY fills
    # our sell (-5, cash +250), the SELL fills our buy (0, cash 0): a round trip at zero Edge, not a self-trade.
    # Either way Position 0, cash 0, PnL 0.
    r = run(tmp_path, [[(P, 50, 5), (P, 50, -5)]], books=[SPREAD_2], bots=[bots])
    check(r, 0, 0, 0)


def test_inside_sell_at_spread_1_fills_as_a_take(tmp_path):
    # Spread 1 (49/50): sell 5 @49 (ask - 1) Takes the book's bid 5 @49.
    # Position -5, cash 245, PnL 245 - 5 x 49.5 = -2.5.
    r = run(tmp_path, [[(P, 49, -5)]], books=[SPREAD_1])
    check(r, -5, 245, -2.5)


# ---- rule-risk inputs: does the engine accept them? ----

SETTLED_0 = [0, 0] * 6  # after a 0 Settlement: every price 0, every volume 0


def test_non_integer_price_is_accepted(tmp_path):
    # Rest buy 5 @50.5. Bot SELL 5 @50 meets 50.5 first: 5 @50.5. Position 5, cash -252.5, PnL -252.5 + 250 = -2.5.
    r = run(tmp_path, [[(P, 50.5, 5)]], bots=[[0, 0, 50, 5]])
    check(r, 5, -252.5, -2.5)


def test_zero_price_is_accepted(tmp_path):
    # Settled-0 book (0/0, volume 0). Rest buy 5 @0; Bot SELL 5 @0 fills it. Position 5, cash 0, PnL 0.
    r = run(tmp_path, [[(P, 0, 5)]], books=[SETTLED_0], bots=[[0, 0, 0, 5]])
    check(r, 5, 0, 0)


def test_negative_price_is_accepted_and_pays_to_sell(tmp_path):
    # Settled-0 book. A naive ask - 1 sell: 5 @-1 rests; Bot BUY 5 @0 meets -1 first: 5 @-1.
    # Cash -= (-5) x (-1) -> -5. Position -5 marks at 0. PnL -5.
    r = run(tmp_path, [[(P, -1, -5)]], books=[SETTLED_0], bots=[[0, 5, 0, 0]])
    check(r, -5, -5, -5)


def test_fractional_quantity_is_accepted(tmp_path):
    # Buy 2.5 @52: 2.5 @52, cash -130, PnL -130 + 2.5 x 50 = -5 (2 Lots would give -4).
    # Trace Positions are int, so check PnL only.
    r = run(tmp_path, [[(P, 52, 2.5)]])
    np.testing.assert_allclose(r["total_pnl"], -5.0, atol=1e-9)
    assert r["position_limit_breaches"] == 0
