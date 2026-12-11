"""Round 4 Trader (strategy tickets 01, 03-06, 08): Penny baseline, crash guards, oversized kill switch, Level choice,
Reach gate, Spot Burst, Burst Option Take, risk controls. Tests before ticket 04 run a copy with the gate fully open
(no Probes).

Hand-built multi-tick books through the vendor engine via bench.run_section (seam 1), and static checks (seam 2).
PnL = cash + Position x the CSV L1 Mid. In a Bot row, bid = the Bot's BUY (it fills our sells), ask = its SELL.
"""

import ast
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from trading.bench import State, build_book_index, import_trader, run_section
from trading.rounds.round_4.variant_report import variant

TRADER = Path(__file__).resolve().parents[1] / "rounds" / "round_4" / "trader.py"


def with_all(path, **values):
    """A copy of path with each constant set (Python literals as strings)."""
    for name, value in values.items():
        path = variant(path, name, value, Path(tempfile.mkdtemp()))
    return path


# The uncontrolled Trader: the submitted file with the Spot Shade off, the base every test before ticket 09 uses.
UNCONTROLLED = with_all(TRADER, SPOT_SHADE="0", SPOT_SHADE_40="0")
# Tests before ticket 05 also switch the Spot Burst off: their Spot Bots trade 1,000 a side, which reads as a Burst.
GATE_OPEN = with_all(UNCONTROLLED, REACH_GATE="False", SPOT_BURST="False")
OPT, SPOT, OPT2 = "option_001", "BTC_SPOT", "option_002"
PRE = [0, 0] * 6  # before listing; also the settled-0 book
COLS = [f"{side}_{kind}_{i}" for side in ("bid", "ask") for i in (1, 2, 3) for kind in ("price", "volume")]
BOT_COLS = ["bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1"]
# Mid 50, spread 4: Penny 49 / 51. L1 volume 200 leaves a Bot of 68 nothing past Penny, and no Clear fits 2L, so
# Level choice picks Penny on both sides from any Position.
OPT_BOOK = [48, 200, 47, 5, 46, 100, 52, 200, 53, 5, 54, 100]
SPOT_BOOK = [59998, 21, 59996, 25, 59994, 144, 60002, 20, 60004, 29, 60006, 156]  # Mid 60,000: Penny 59,999 / 60,001
OPT_BOTS = [54, 1000, 46, 1000]  # at the opposite L3, more than any order of ours
SPOT_BOTS = [60006, 1000, 59994, 1000]
ANY_BOTS = [100, 1000, 0, 1000]  # Bot BUY @100 meets any sell <= 100, Bot SELL @0 any buy >= 0
NO_BOT = [0, 0, 0, 0]


def run(opt, spot=None, opt_bots=None, spot_bots=None, limit=40, opt2=None, opt2_bots=None, trader=GATE_OPEN):
    """Run the Trader over len(opt) ticks: a book and Bot row per product per tick for option_001, Spot and
    option_002 (pre-listing and no Bots unless given)."""
    n = len(opt)
    rows = {
        OPT: (opt, opt_bots or [OPT_BOTS] * n),
        SPOT: (spot or [SPOT_BOOK] * n, spot_bots or [SPOT_BOTS] * n),
        OPT2: (opt2 or [PRE] * n, opt2_bots or [NO_BOT] * n),
    }
    ts = [100 * (t + 1) for t in range(n)]
    book = pd.DataFrame(
        [[t, p, *b[i]] for i, t in enumerate(ts) for p, (b, _) in rows.items()], columns=["timestamp", "product", *COLS]
    )
    bot = pd.DataFrame(
        [[t, p, *b[i]] for i, t in enumerate(ts) for p, (_, b) in rows.items()],
        columns=["timestamp", "product", *BOT_COLS],
    )
    return run_section(
        trader, build_book_index(book), build_book_index(bot, levels=1), list(rows), ts, trace=True, limit=limit
    )


def ticks(r, product):
    """Per tick (Position, cash) of one product."""
    t = r["trace"][r["trace"]["product"] == product]
    return list(zip(t["position"].astype(int), t["cash"].astype(float), strict=True))


def check(got, want):
    """(Position, cash) pairs: Positions exact, cash to atol 1e-9."""
    assert [p for p, _ in got] == [p for p, _ in want]
    np.testing.assert_allclose([c for _, c in got], [c for _, c in want], rtol=0, atol=1e-9)


@pytest.mark.parametrize("limit", [40, 80])
def test_penny_both_sides_sells_the_room_and_buys_twice_the_limit(limit):
    # From flat: sell L @51 (Bot BUY first), then buy 2L @49 (room 2L after the sell): Position +L.
    # Option cash L x 51 - 2L x 49 = -47L; Spot L x 60,001 - 2L x 59,999 = -59,997L. Each PnL 3L (Edge 1 a Lot).
    r = run([OPT_BOOK], limit=limit)
    check(ticks(r, OPT), [(limit, -47 * limit)])
    check(ticks(r, SPOT), [(limit, -59_997 * limit)])
    np.testing.assert_allclose(r["total_pnl"], 6 * limit, atol=1e-9)
    assert r["position_limit_breaches"] == 0


EXPIRY = [100, 160] * 6  # the expiry tick: one price, volume 160 on every level
SETTLED_100 = [100, 0] * 6
SPREAD_2 = [49, 5, 48, 5, 47, 5, 51, 5, 52, 5, 53, 5]
NO_VOLUME = [v if i % 2 == 0 else 0 for i, v in enumerate(OPT_BOOK)]  # spread 4 but nothing on it: Live rule alone


@pytest.mark.parametrize(
    "shape",
    [PRE, EXPIRY, SETTLED_100, NO_VOLUME, SPREAD_2],
    ids=["pre-listing and settled-0", "expiry", "settled-100", "no volume", "spread 2"],
)
def test_a_non_live_or_narrow_option_book_gets_no_orders_and_spot_keeps_trading(shape):
    # Bots on the Option would fill any order of ours at any price; none fills. Spot Pennies as usual.
    r = run([OPT_BOOK, shape, shape], opt_bots=[OPT_BOTS, ANY_BOTS, ANY_BOTS])
    check(ticks(r, OPT), [(40, -47 * 40)] * 3)
    assert [p for p, _ in ticks(r, SPOT)] == [40, 40, 40]
    assert r["position_limit_breaches"] == 0


def test_kill_switch_stays_off_at_plus_l_while_oversized_quotes_fill():
    # Every tick fills both sides. Oversized: each tick from +L sells 2L and buys 2L back, ending at +L, cash +2L x 2.
    # Fallback (buy L - q = 0 at +L) would end tick 2 at -L. Seven ticks, so past the 5-tick window.
    r = run([OPT_BOOK] * 7)
    check(ticks(r, OPT), [(40, -1880 + 160 * k) for k in range(7)])
    assert r["position_limit_breaches"] == 0


def test_kill_switch_falls_back_to_sizes_within_the_room_after_5_unfilled_live_ticks():
    # Ticks 1-5 Live with no Bot on the Option: oversized Quotes, no Fills. Tick 6: buy L - q = 40 only, so
    # sell 40 @51 then buy 40 @49: Position 0, cash 80 (oversized would end at +40, cash -1880).
    r = run([OPT_BOOK] * 6, opt_bots=[NO_BOT] * 5 + [OPT_BOTS])
    check(ticks(r, OPT)[-1:], [(0, 80)])
    assert r["position_limit_breaches"] == 0
    # One product tripping caps only itself: Spot, filling at +L every tick, stays oversized (sell 80, buy 80).
    check(ticks(r, SPOT)[-1:], [(40, -59_997 * 40 + 160 * 5)])


def test_two_products_tripping_cap_every_product():
    # Ticks 1-5: option_001 and Spot both Live with no Bots, so both trip. Tick 6: option_002 lists with Bots and
    # gets sizes within the room from its first tick: sell 40 @51, buy 40 @49, q 0, cash 80 (oversized: 40, -1,880).
    r = run(
        [OPT_BOOK] * 6,
        opt_bots=[NO_BOT] * 6,
        spot_bots=[NO_BOT] * 6,
        opt2=[PRE] * 5 + [OPT_BOOK],
        opt2_bots=[NO_BOT] * 5 + [OPT_BOTS],
    )
    check(ticks(r, OPT2)[-1:], [(0, 80)])
    assert r["position_limit_breaches"] == 0


def test_non_live_ticks_do_not_count_towards_the_kill_switch():
    # Five non-Live ticks before listing, then four unfilled Live ticks: still oversized on the tenth.
    r = run([PRE] * 5 + [OPT_BOOK] * 5, opt_bots=[NO_BOT] * 9 + [OPT_BOTS])
    check(ticks(r, OPT)[-1:], [(40, -1880)])


def test_a_fill_inside_the_limit_restarts_the_kill_switch_count():
    # Ticks 1-4 unfilled; tick 5 a Bot SELL of 5 fills our buy 5 @49 (q 5, cash -245); ticks 6-9 unfilled (count 4).
    # Tick 10, still oversized: sell L + 5 = 45 @51 (+2,295), buy 80 @49 (room 85, -3,920): q 40, cash -1,870.
    # (Without the restart, buy L - q = 35 would end at q -5.)
    bots = [NO_BOT] * 4 + [[0, 0, 46, 5]] + [NO_BOT] * 4 + [OPT_BOTS]
    r = run([OPT_BOOK] * 10, opt_bots=bots)
    check(ticks(r, OPT)[-1:], [(40, -1870)])


def test_option_prices_are_clamped_to_99():
    # A Live book 95 / 105 (outside the real range): Penny 96 / 104, the ask clamped to 99.
    # Bots fill both: sell 40 @99 (+3,960), buy 80 @96 (-7,680): q 40, cash -3,720 (unclamped: -3,520).
    wide = [95, 200, 94, 5, 93, 5, 105, 200, 106, 5, 107, 5]
    r = run([wide], opt_bots=[[107, 1000, 93, 1000]])
    check(ticks(r, OPT), [(40, -3720)])


def test_trader_is_one_standalone_class_with_only_allowed_imports():
    tree = ast.parse(TRADER.read_text(), feature_version=(3, 11))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name.split(".")[0] in sys.stdlib_module_names for a in node.names)
        if isinstance(node, ast.ImportFrom):
            if node.module == "datamodel":
                assert [a.name for a in node.names] == ["Order"]
            else:
                assert node.module in sys.stdlib_module_names
    assert [n.name for n in tree.body if isinstance(n, ast.ClassDef)] == ["Trader"]
    numbers = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, int | float)]
    assert 40 not in numbers and 80 not in numbers  # the limit comes from the state


def book(row):
    """A State book from a CSV row of prices and volumes."""
    return {"BUY": dict(zip(row[0:6:2], row[1:6:2], strict=True)), "SELL": dict(zip(row[6::2], row[7::2], strict=True))}


def test_a_malformed_book_costs_only_its_own_product():
    ob = {OPT: {"BUY": {"48": 5}, "SELL": {52: 5}}, SPOT: book(SPOT_BOOK)}  # Option price not a number
    orders = import_trader(str(UNCONTROLLED))().run(State(ob, {OPT: 0, SPOT: 0}, [OPT, SPOT], {OPT: 40, SPOT: 40}))
    assert [(o.product, o.price, o.quantity) for o in orders] == [(SPOT, 59999, 80), (SPOT, 60001, -40)]


# Level choice (ticket 03). Each book's Mid is 50, limit 40, and the Trader assumes a Bot of 68 at the opposite L3; the
# Bots below trade 68 there too. Edge per Lot: a sell at s earns s - 50, a buy at b earns 50 - b, a Take pays the
# distance to Mid. Bids 48/100, 47/100, 46/100 make the buy side Penny @49 (Skip has 100 ahead, a Clear of 100 never
# fits 40), unless a book says otherwise.
PENNY_BIDS = [48, 100, 47, 100, 46, 100]
BOTS_68 = [57, 68, 46, 68]  # Bot BUY 68 @ ask L3 57, Bot SELL 68 @ bid L3 46


def test_level_choice_clears_level_1_when_it_earns_the_most():
    # Asks 52/5, 56/100, 57/100. Sell side from flat (y = buy Lots, room 40 - (Position after the sell)):
    #   Penny @51: x 40 x 1 = 40, y 68: 108.   Skip-1 @55: 5 ahead, x 40 x 5 = 200, y 68: 268.
    #   Skip-2 @56: 105 ahead, x 0; y 40: 40.  Clear-2: Takes 105, don't fit.
    #   Clear-1: buy 5 @52 (-10), Position 5, sell @55 nothing ahead, x 45 x 5 = 225, y 68: 283. Clear-1 wins.
    # Engine: buy 5 @52 (-260), sell 45 @55 (+2,475): Position -40; buy 68 @49 (-3,332): Position 28,
    # cash -1,117 (PnL 283).
    r = run([PENNY_BIDS + [52, 5, 56, 100, 57, 100]], opt_bots=[BOTS_68])
    check(ticks(r, OPT), [(28, -1117)])
    assert r["position_limit_breaches"] == 0


def test_level_choice_stays_at_penny_when_the_book_ahead_eats_the_bot():
    # Asks 52/60, 54/100, 56/100. Penny @51: x 40, y 68: 108. Skip-1 @53: 60 ahead, x 8 x 3 = 24, y 48: 72.
    # Skip-2 @55: 160 ahead, x 0, y 40: 40. Clears don't fit. Penny: sell 40 @51 (+2,040), buy 68 @49 (-3,332).
    r = run([PENNY_BIDS + [52, 60, 54, 100, 56, 100]], opt_bots=[[56, 68, 46, 68]])
    check(ticks(r, OPT), [(28, -1292)])


def test_level_choice_scores_both_sides_in_engine_order():
    # Bids 47/100, 46/100, 45/100, asks 53/50, 56/100, 58/100: Penny 48 / 52, Edge 2 a Lot each.
    # Each side alone from flat: sell Penny 40 x 2 = 80 < Skip-1 @55, 50 ahead, 18 x 5 = 90, so Skip-1.
    # In engine order the sell frees buy room: Penny/Penny 80 + 68 x 2 = 216 > Skip-1/Penny 90 + 58 x 2 = 206.
    # Engine: sell 40 @52 (+2,080), buy 68 @48 (-3,264): Position 28, cash -1,184 (Skip-1 would end 40, -1,794).
    r = run([[47, 100, 46, 100, 45, 100, 53, 50, 56, 100, 58, 100]], opt_bots=[[58, 68, 45, 68]])
    check(ticks(r, OPT), [(28, -1184)])


CLEAR_BOTH = [48, 5, 44, 100, 43, 100, 52, 5, 56, 100, 57, 100]  # Clear-1 on both sides: Takes 5 a side


def test_level_choice_lists_the_reducing_take_first():
    # Tick 1 (OPT_BOOK, only a Bot SELL): Penny buys 40 @49: Position 40, cash -1,960.
    # Tick 2 at +40: Clear-1 both sides fits only with the sells first (5 more bought first would be 45). Scores:
    #   Clear/Clear: Takes -20, Position 40, sell 68 @55 (+340) to -28, buy 68 @45 (+340): 660.
    #   Skip-1/Skip-1 (5 ahead each): 63 x 5 + 63 x 5 = 630. Skip-1 / Clear-1: -10 + 315 + 340 = 645.
    # Engine: sell 5 @48 (+240), buy 5 @52 (-260), sell 68 @55 (+3,740), buy 68 @45 (-3,060): Position 40, cash -1,300.
    r = run([OPT_BOOK, CLEAR_BOTH], opt_bots=[[0, 0, 46, 1000], [57, 68, 43, 68]])
    check(ticks(r, OPT), [(40, -1960), (40, -1300)])
    assert r["position_limit_breaches"] == 0


def run_once(row, position, trader=GATE_OPEN):
    """The orders a fresh Trader sends for option_001 alone, at a Position, limit 40."""
    orders = import_trader(str(trader))().run(State({OPT: book(row)}, {OPT: position}, [OPT], {OPT: 40}))
    return [(o.product, o.price, o.quantity) for o in orders]


def test_takes_are_listed_before_quotes():
    # The tick-2 orders above: Takes (sells first at +40), then the buy and sell Quotes (buy 2L, sell L + 40).
    assert run_once(CLEAR_BOTH, 40) == [(OPT, 48, -5), (OPT, 52, 5), (OPT, 45, 80), (OPT, 55, -80)]


def test_no_clear_whose_takes_would_be_clipped():
    # The Clear-1 book from flat, now at +40: buying 5 @52 would be clipped, so no Clear. Skip-1 @55 (x 63 x 5 = 315,
    # y 63) beats Penny (68 + 68): buy 80 @49, sell 80 @55, no Take.
    assert run_once(PENNY_BIDS + [52, 5, 56, 100, 57, 100], 40) == [(OPT, 49, 80), (OPT, 55, -80)]


@pytest.mark.parametrize("limit", [40, 80])
def test_level_choice_never_breaches_over_many_ticks(limit):
    # Alternating Clear-friendly books with Bots of 1000 on both sides, so the Position swings to the limit.
    r = run([CLEAR_BOTH, OPT_BOOK] * 10, opt_bots=[[57, 1000, 43, 1000], [54, 1000, 46, 1000]] * 10, limit=limit)
    assert r["position_limit_breaches"] == 0


# Reach gate (ticket 04), the submitted file. Book REACH, Mid 50: bids 48/5, 46/5, 43/100, asks 52/5, 54/5, 57/100.
# Probes from flat at limit 40: tick 1 sells Skip-1 @53, tick 2 buys Skip-1 @47, tick 3 sells Skip-2 @56, tick 4 buys
# Skip-2 @44, each sized to the room. A Bot fills a Probe after the book volume at the Probe's price or better. A
# level-2 Probe waits until its side's level 1 is open.
REACH = [48, 5, 46, 5, 43, 100, 52, 5, 54, 5, 57, 100]


def test_bot_at_l3_opens_both_levels_on_both_sides_after_the_probes():
    # Bot BUY 68 @57, Bot SELL 68 @43. Tick 1: 5 @52 ahead, sell 40 @53: q -40, cash 2,120. Tick 2: buy 63 @47
    # (5 @48 ahead): q 23, cash -841. Tick 3: 10 ahead, sell 58 @56: q -35, cash 2,407. Tick 4: buy 58 @44: q 23,
    # cash -145. Tick 5, all levels open: Clear-2 asks (buy 5 @52, 5 @54: -530), sell 68 @56 (+3,808), Skip-2 bid
    # (10 ahead, buy 58 @44: -2,552): q 23, cash 581, Edge -30 + 408 + 348 = 726, then the same each tick.
    r = run([REACH] * 6, opt_bots=[[57, 68, 43, 68]] * 6, trader=UNCONTROLLED)
    check(ticks(r, OPT), [(-40, 2120), (23, -841), (-35, 2407), (23, -145), (23, 581), (23, 1307)])
    assert r["position_limit_breaches"] == 0


def test_bot_at_l2_opens_level_1_only():
    # Bot BUY 68 @54, Bot SELL 68 @46. Skip-1 Probes fill as above (q -40, cash 2,120; q 23, cash -841); the Skip-2
    # Probes @56 and @44 are out of reach. Tick 5, level 1 on both sides: Clear-1 asks (buy 5 @52: -260), sell 68
    # @53 (+3,604), Skip-1 bid (5 ahead, buy 63 @47: -2,961): q 23, cash -458 (+383 a tick; level 2 would earn 726).
    r = run([REACH] * 6, opt_bots=[[54, 68, 46, 68]] * 6, trader=UNCONTROLLED)
    check(ticks(r, OPT), [(-40, 2120), (23, -841), (23, -841), (23, -841), (23, -458), (23, -75)])


def test_bot_at_l1_keeps_the_gate_shut_and_the_trader_pennies():
    # Bot BUY 68 @52, Bot SELL 68 @48: neither Skip-1 Probe fills, so the Skip-2 Probes wait. Tick 3, Penny: sell 40
    # @51 (+2,040), buy 68 @49 (-3,332): q 28, cash -1,292. Each tick after from 28: sell 68 @51, buy 68 @49: +136.
    r = run([REACH] * 6, opt_bots=[[52, 68, 48, 68]] * 6, trader=UNCONTROLLED)
    check(ticks(r, OPT), [(0, 0)] * 2 + [(28, -1292), (28, -1156), (28, -1020), (28, -884)])


def drive(positions, row=REACH, limit=40, trader=UNCONTROLLED):
    """A fresh Trader on option_001 alone, one tick per Position given (standing in for the engine's Fills):
    the orders of each tick as (price, signed quantity)."""
    trader = import_trader(str(trader))()
    return [
        [(o.price, o.quantity) for o in trader.run(State({OPT: book(row)}, {OPT: q}, [OPT], {OPT: limit}))]
        for q in positions
    ]


def test_the_two_sides_gates_differ_when_only_bot_buys_reach_l3():
    # Both ask Probes hit (q falls after ticks 1 and 3); the bid Skip-1 Probe misses (q unchanged after tick 2), so
    # the bid Skip-2 Probe waits.
    out = drive([0, -10, -10, -20])
    assert out[:3] == [[(53, -40)], [(47, 50)], [(56, -30)]]
    # Tick 4 at -20: the ask Clears level 2 (buy 10 through 54, sell @56); the bid stays at Penny @49.
    assert out[3] == [(54, 10), (49, 80), (56, -30)]


def test_misses_step_a_side_down_and_a_reprobe_hit_reopens_it():
    # All four Probes hit. Tick 5 at 10 and tick 6 at 20: Clear-2 ask (buy 10 through 54) / Skip-2 bid, expected
    # Fills 60 sold / 58 bought, then 68 / 58. Each next Position equals the one after the Takes: a Miss on each side
    # twice, so both step down to level 1.
    q = [0, -10, 10, -10, 10, 20, 30] + [30] * 93 + [20]
    out = drive(q)
    assert out[4:6] == [[(54, 10), (44, 80), (56, -60)], [(54, 10), (44, 80), (56, -70)]]
    # Tick 7 at 30, level 1 both sides: Clear-1 (sell 5 @48, buy 5 @52), buy @47, sell @53. It expects 68 sold and
    # 68 bought, so the unchanged Position after it is no Miss and the gate stays at 1 (the kill switch caps the buy).
    assert out[6:9] == [[(48, -5), (52, 5), (47, 80), (53, -70)]] * 3
    # Live tick 100: the first re-probe, ask side at level 1 + 1, alone. Its hit (q 30 -> 20) reopens level 2 on the
    # ask only: tick 101 sells @56 and buys at level 1 @47.
    assert out[99] == [(56, -70)]
    assert out[100] == [(47, 20), (56, -60)]


def test_no_miss_when_the_expected_fills_cancel():
    # From tick 6 at +40 after the four hits: Clear-2 both sides (sell 10 through 46, buy 10 through 54), then 68
    # expected sold @56 and 68 bought back @44 to the limit. The unchanged Position says nothing, so six such ticks
    # leave the gate at 2 (counted as Misses, they would step it down after two).
    out = drive([0, -10, 10, -10, 10] + [40] * 7)
    assert out[5:] == [[(46, -10), (54, 10), (44, 80), (56, -80)]] * 7


def test_a_probe_with_no_room_is_not_sent_or_counted():
    # At -40 the ask Probes have no room, so the bid Skip-1 Probe goes first, sized to the room (80). It misses,
    # the bid Skip-2 waits for level 1, and tick 2 is a normal Penny tick (the sell has no room). Once the Position
    # is -30, the ask Skip-1 Probe goes out for the 10 Lots of room.
    assert drive([-40, -40, -30]) == [[(47, 80)], [(49, 80)], [(53, -10)]]


def test_no_probe_one_tick_past_the_level_below():
    # Levels one tick apart (bids 48, 47; asks 52, 53): Skip-1 would sit at L1 itself, where a Bot that reaches
    # only L1 fills it, so no Probe goes out and the Trader Pennies (sell 40 @51, buy 80 @49).
    adjacent = [48, 5, 47, 5, 43, 100, 52, 5, 53, 5, 57, 100]
    assert drive([0, 0, 0], row=adjacent) == [[(49, 80), (51, -40)]] * 3


def test_a_reprobe_due_on_a_narrow_tick_goes_out_on_the_next_one():
    # Flat with Bots at L1: the Skip-1 Probes miss (ticks 1-2), then Penny. Live tick 100 has a spread of 2 (no
    # orders); the ask re-probe due then goes out on tick 101 instead, Skip-1 @53 for the room of 40.
    trader = import_trader(str(UNCONTROLLED))()
    rows = [REACH] * 99 + [SPREAD_2, REACH]
    out = [[(o.price, o.quantity) for o in trader.run(State({OPT: book(r)}, {OPT: 0}, [OPT], {OPT: 40}))] for r in rows]
    assert out[99] == [] and out[100] == [(53, -40)]


# Spot Burst (ticket 05). Spot alone (the Option not listed), limit 40, a copy with a hold cap of 5 ticks. SPOT_BOOK:
# bids 59,998/21, 59,996/25, 59,994/144, asks 60,002/20, 60,004/29, 60,006/156. UP is the same book 500 higher.
BURST = variant(UNCONTROLLED, "SPOT_HOLD", "5", Path(tempfile.mkdtemp()))
UP = [v + 500 if i % 2 == 0 else v for i, v in enumerate(SPOT_BOOK)]


def spot_run(spot, spot_bots, limit=40, trader=BURST):
    n = len(spot_bots)
    return run([PRE] * n, spot=spot, spot_bots=spot_bots, opt_bots=[NO_BOT] * n, limit=limit, trader=trader)


def test_a_bot_buy_burst_is_bought_exited_into_after_the_jump_and_flattened_at_the_cap():
    # Tick 1: Bot BUY 150 fills our Penny sell of 40 @60,001: q -40, cash 2,400,040. Tick 2: residual -40 reads a
    # buy Burst: no sell Quote (the Burst's 150 fills nothing of ours), buy 80 through the asks (20 @60,002,
    # 29 @60,004, 31 @60,006: -4,800,342): q +40, cash -2,400,302. Tick 3: held, no orders. Tick 4: Mid +500, the
    # jump: exit sell of 40 rests @60,505 (a3 - 1); the Bot BUY of 69 takes 49 at 60,502-60,504 first, then 20 of
    # ours: q 20, cash -1,190,202. Ticks 5-6: the exit rests unfilled; no buy Quote (Bot SELLs fill nothing).
    # Tick 7, 5 ticks after detection: sell 20 through the bids (all @60,498): q 0, cash 19,758. Tick 8, Penny:
    # sell 40 @60,501 meets a Bot BUY of 10: q -10, cash 624,768.
    up_calm = [60506, 0, 60494, 10]
    r = spot_run(
        [SPOT_BOOK] * 3 + [UP] * 5,
        [[60006, 150, 59994, 0]] * 3 + [[60506, 69, 60494, 0]] + [up_calm] * 3 + [[60506, 10, 60494, 0]],
    )
    check(
        ticks(r, SPOT),
        [(-40, 2_400_040), (40, -2_400_302), (40, -2_400_302), (20, -1_190_202)]
        + [(20, -1_190_202)] * 2
        + [(0, 19_758), (-10, 624_768)],
    )
    assert r["position_limit_breaches"] == 0


def test_a_calm_bot_order_of_22_never_triggers():
    # Bot BUY 22 a tick: Penny sells 22, then the rest of the room (18), then nothing: never a Take to +40.
    r = spot_run([SPOT_BOOK] * 4, [[60006, 22, 59994, 0]] * 4)
    assert [q for q, _ in ticks(r, SPOT)] == [-22, -40, -40, -40]


def test_a_bot_sell_burst_is_sold_to_minus_l_and_bought_back_at_the_cap():
    # Tick 1: Bot SELL 150 fills our buy to the room, 40 @59,999: q 40, cash -2,399,960. Tick 2: residual +40, a sell
    # Burst: sell 80 through the bids (21 @59,998, 25 @59,996, 34 @59,994: +4,799,654): q -40, cash 2,399,694. No
    # jump; ticks 3-6 held with no Quotes. Tick 7: buy 40 through the asks (20 @60,002, 20 @60,004): q 0, cash -426.
    r = spot_run([SPOT_BOOK] * 7, [[60006, 0, 59994, 150]] * 2 + [[60006, 10, 59994, 10]] * 5)
    check(ticks(r, SPOT), [(40, -2_399_960)] + [(-40, 2_399_694)] * 5 + [(0, -426)])


# Spot Shade (ticket 08), the one risk control in the submitted file: a copy of the gate-open Trader, limit 40.
def with_(name, value):
    return variant(GATE_OPEN, name, value, Path(tempfile.mkdtemp()))


def test_spot_shade_moves_spot_prices_and_leaves_sizes_oversized():
    # SPOT_SHADE_40 2 at +40 (limit 40): Spot Pennies 59,999 / 60,001 move to 59,997 / 59,999; sizes buy 2L, sell L + q.
    orders = import_trader(str(with_("SPOT_SHADE_40", "2")))().run(
        State({SPOT: book(SPOT_BOOK)}, {SPOT: 40}, [SPOT], {SPOT: 40})
    )
    assert [(o.price, o.quantity) for o in orders] == [(59997, 80), (59999, -80)]


@pytest.mark.parametrize(("limit", "prices"), [(80, [59995, 59999]), (40, [59997, 59999])])
def test_the_submitted_trader_shades_spot_by_the_limit(limit, prices):
    # Ticket 09: SPOT_SHADE 8 at 80, SPOT_SHADE_40 2 at 40. At +40 the Shade is 8 x 40 / 80 = 4 ticks at 80 and
    # 2 x 40 / 40 = 2 at 40, from Pennies 59,999 / 60,001; the ask stays above the bid 59,998 (59,999 at most).
    orders = import_trader(str(TRADER))().run(State({SPOT: book(SPOT_BOOK)}, {SPOT: 40}, [SPOT], {SPOT: limit}))
    assert [o.price for o in orders] == prices
