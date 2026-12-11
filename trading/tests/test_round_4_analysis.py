import numpy as np
import pandas as pd

from trading.rounds.round_4.analysis import (
    burst_ceiling,
    calendar,
    causal_estimates,
    ceiling,
    describe,
    detect,
    digital,
    fair_value_frame,
    feasible_ceiling,
    find_ramps,
    fixed_rule,
    greedy_floor,
    inventory_pnl,
    level_shares,
    probe_fills,
    robust_sigma,
    split_halves,
    take,
    take_ceiling,
)


def _row(ts: int, prod: str, bid: list[float], ask: list[float], vol: int, strike=np.nan, expiry=np.nan) -> dict:
    r = {"timestamp": ts, "product": prod, "strike": strike, "expiry_timestamp": expiry}
    for k in range(3):
        r |= {f"bid_price_{k + 1}": bid[k], f"ask_price_{k + 1}": ask[k]}
        r |= {f"bid_volume_{k + 1}": vol, f"ask_volume_{k + 1}": vol}
    return r


def test_split_halves_odd_tick_count_puts_middle_tick_in_sample():
    # 5 ticks: (5 + 1) // 2 = 3 in-sample, as bench splits Round 4's 4999 ticks into 1-2500 / 2501-4999
    df = pd.DataFrame({"timestamp": [100, 200, 300, 400, 500]})
    got = split_halves(df)
    assert got["in_sample"]["timestamp"].tolist() == [100, 200, 300]
    assert got["held_out"]["timestamp"].tolist() == [400, 500]


def test_describe_and_calendar_on_one_option_life():
    # Spot Mid 100, 102, 104, 106, 108 (spread 2). Option: pre (all 0), Live at 200 and 300, expiry book at 400
    # (one price 100, volume 160), post (100, volume 0). Strike = Spot Mid on the first Live tick = 102;
    # Expiry = 200 + 499 * 100 = 50100, written into the CSV columns so the rule holds.
    spot = zip(range(100, 600, 100), range(100, 110, 2), strict=True)
    rows = [_row(t, "BTC_SPOT", [m - 1] * 3, [m + 1] * 3, 5) for t, m in spot]
    k, e = 102.0, 50100.0
    rows += [
        _row(100, "option_001", [0] * 3, [0] * 3, 0),
        _row(200, "option_001", [40, 39, 38], [53, 54, 55], 10, k, e),
        _row(300, "option_001", [44, 43, 42], [57, 58, 59], 10, k, e),
        _row(400, "option_001", [100] * 3, [100] * 3, 160, k, e),
        _row(500, "option_001", [100] * 3, [100] * 3, 0, k, e),
    ]
    h = describe(pd.DataFrame(rows))
    o = h.query("product == 'option_001'")
    assert o["state"].tolist() == ["pre", "live", "live", "expiry", "post"]
    # Mid change only between two Live ticks: 50.5 -> 50.5 + 4 at 300; NaN at listing and expiry
    np.testing.assert_allclose(o["dmid"].to_numpy(dtype=float), [np.nan, np.nan, 4.0, np.nan, np.nan], atol=0)
    c = calendar({"in_sample": h})[0]
    got = [c[k] for k in ("first", "last", "live_ticks", "expiry_tick", "settlement", "inferred_strike")]
    np.testing.assert_allclose(got, [2, 3, 2, 4, 100, 102], atol=1e-9)
    assert c["strike_ok"] and c["expiry_ok"]
    assert c["settles_as_payoff"]  # Spot Mid 106 at expiry > Strike 102 -> 100


def test_digital_matches_textbook_normal_cdf_and_pays_out_at_expiry():
    # (S - K) / (sigma sqrt(tau)) = (110 - 100) / (5 * 2) = 1; N(1) = 0.8413447461 (standard normal table)
    np.testing.assert_allclose(digital(110.0, 100.0, 5.0, 4.0), 84.13447461, atol=1e-6)
    np.testing.assert_allclose(digital(90.0, 100.0, 5.0, 4.0), 15.86552539, atol=1e-6)
    # expiry tick (tau 0): the payoff, 100 only if S is strictly above K
    np.testing.assert_allclose(digital(np.array([101.0, 100.0, 99.0]), 100.0, 5.0, 0.0), [100, 0, 0], atol=0)


def test_robust_sigma_uses_only_past_changes_and_shrugs_off_one_jump():
    # Half's first change is NaN. After 6 changes -2, -1, 0, 1, 2, +100 (the jump): linear-interpolated
    # p25 = -0.75, p75 = 1.75, IQR 2.5; a normal's IQR is 1.3489795 sd, so sigma = 2.5 / 1.3489795 = 1.85327
    x = np.array([np.nan, -2, -1, 0, 1, 2, 100, 0])
    got = robust_sigma(x, min_n=6)
    assert np.isnan(got[:6]).all()  # fewer than 6 changes seen so far
    np.testing.assert_allclose(got[6], 2.5 / 1.3489795, rtol=1e-6)
    # adding a 0: sorted -2, -1, 0, 0, 1, 2, 100 -> p25 -0.5, p75 1.5, IQR 2.0
    np.testing.assert_allclose(got[7], 2.0 / 1.3489795, rtol=1e-6)


def test_fair_value_frame_infers_strike_and_expiry_and_handles_last_live_and_expiry_ticks():
    # Spot Mids 100, 104, 102, 106, 103, 105 at ticks 1-6: changes -, +4, -2, +4, -3, +2.
    # Option pre on ticks 1-2, Live on 3-4, expiry book on 5, post on 6. Strike = Spot Mid on tick 3 = 102;
    # with a life of 2 ticks, Expiry = tick 3 + 2 = tick 5, so tau = 2, 1 (last Live tick), 0 (expiry tick).
    spot = zip(range(100, 700, 100), (100, 104, 102, 106, 103, 105), strict=True)
    rows = [_row(t, "BTC_SPOT", [m - 2] * 3, [m + 2] * 3, 5) for t, m in spot]
    rows += [
        _row(100, "option_001", [0] * 3, [0] * 3, 0),
        _row(200, "option_001", [0] * 3, [0] * 3, 0),
        _row(300, "option_001", [44, 43, 42], [57, 58, 59], 10),
        _row(400, "option_001", [90, 89, 88], [97, 98, 99], 10),
        _row(500, "option_001", [100] * 3, [100] * 3, 160),
        _row(600, "option_001", [100] * 3, [100] * 3, 0),
    ]
    f = fair_value_frame(describe(pd.DataFrame(rows)), life=2, min_n=2)
    assert f["timestamp"].tolist() == [300, 400, 500]
    np.testing.assert_allclose(f["strike"], 102, atol=0)
    np.testing.assert_allclose(f["tau"], [2, 1, 0], atol=0)
    # sigma at tick 3 from changes +4, -2: p25 -0.5, p75 2.5, IQR 3 -> 3 / 1.3489795 = 2.2239;
    # at tick 4 from +4, -2, +4: p25 1, p75 4, IQR 3 again.
    # tick 3: S = K -> 50. tick 4: (106 - 102) / 2.2239 = 1.7986, N = 0.96396 (table: N(1.80) = 0.96407, slope
    # phi(1.80) = 0.0790). tick 5 (expiry): Spot 103 > 102 -> 100.
    np.testing.assert_allclose(f["fv"], [50, 96.396, 100], atol=0.01)
    # Fair value on Spot at t - 1: tick 3 has sigma at tick 2 from one change only (< min_n) -> NaN;
    # tick 4 uses Spot 102 at tau 2 -> 50
    assert np.isnan(f["fv_lag"].iloc[0])
    np.testing.assert_allclose(f["fv_lag"].iloc[1], 50, atol=1e-9)


def test_causal_estimates_see_only_past_quantities():
    # quantities 70, 50, 90, 60: previous = -, 70, 50, 90; running mean of past = -, 70, (70+50)/2 = 60, 210/3 = 70
    prev, mean = causal_estimates(np.array([70.0, 50, 90, 60]))
    np.testing.assert_allclose(prev, [np.nan, 70, 50, 90], atol=0)
    np.testing.assert_allclose(mean, [np.nan, 70, 60, 70], atol=1e-12)


def test_level_shares_counts_each_opposite_level_and_none():
    # four Bot orders against opposite levels 10 / 11 / 12: prices 12, 12, 10, 13 -> L1 1/4, L2 0, L3 2/4, none 1/4
    b = pd.DataFrame({"price": [12, 12, 10, 13], "opp_1": [10] * 4, "opp_2": [11] * 4, "opp_3": [12] * 4})
    np.testing.assert_allclose(level_shares(b), [0.25, 0, 0.5, 0.25], atol=1e-12)


def _ticks(rows: list[tuple], vol: int = 10) -> pd.DataFrame:
    """Option ticks on one book: asks 50 / 52 / 55, bids 40 / 38 / 35; levels 1 and 2 hold `vol` Lots, level 3 300.
    rows: (Bot buy Lots, Bot sell Lots, reference price, causal estimate of both Bot quantities)."""
    book = {"ask_price_1": 50, "ask_price_2": 52, "ask_price_3": 55, "bid_price_1": 40, "bid_price_2": 38,
            "bid_price_3": 35, "ask_volume_1": vol, "ask_volume_2": vol, "ask_volume_3": 300,
            "bid_volume_1": vol, "bid_volume_2": vol, "bid_volume_3": 300}  # fmt: skip
    return pd.DataFrame([book | dict(q_buy=b, q_sell=s, ref=r, qhat_buy=e, qhat_sell=e) for b, s, r, e in rows])


def test_penny_skip_and_clear_each_earn_their_hand_computed_edge_on_one_tick():
    # Bot BUY 40 at a3 = 55, Bot SELL 40 at b3 = 35, reference 45, limit 80, flat start.
    # Sell side: Penny at 49 fills 40 x (49 - 45) = 160. Skip-1 at 51 sits behind the book's 10 at 50: 30 x 6 = 180.
    # Clear-1 takes the 10 at 50 (10 x (45 - 50) = -50), then rests at 51 with nothing ahead: 40 x 6 = 240 -> 190.
    # The buy side mirrors it (41 / 39), so each rule doubles: 320, 360, 380.
    t = _ticks([(40, 40, 45, np.nan)])
    got = [fixed_rule(t, rule, limit=80) for rule in ("Penny", "Skip-1", "Clear-1")]
    np.testing.assert_allclose(got, [320, 360, 380], atol=1e-9)
    # Clear-2 per side: take 10 at 50 and 10 at 52 (-50 - 70), rest at 54: 40 x 9 = 360 -> 240 a side.
    np.testing.assert_allclose(fixed_rule(t, "Clear-2", limit=80), 480, atol=1e-9)
    # Ceiling: every Bot Lot at its own price, no limit or priority: 40 x (55 - 45) + 40 x (45 - 35) = 800
    np.testing.assert_allclose(ceiling(t), 800, atol=1e-9)
    # Feasible Ceiling: the best pair is Clear-2 on both sides, 240 + 240, each side booked under Clear-2
    fc = feasible_ceiling(t, limit=80)
    np.testing.assert_allclose(fc["edge"], 480, atol=1e-9)
    np.testing.assert_allclose(fc["by_level"][:, 4], [240, 240], atol=1e-9)


def test_a_bot_reaching_only_l1_or_l2_fills_no_quote_priced_beyond_it():
    # The one-tick book above, reference 45, but each Bot's price is the opposite L1 (ask 50 / bid 40).
    # Penny at 49 / 41 still fills 40 x 4 a side = 320. Skip-1 at 51 / 39 is beyond the Bot: 0. Clear-1 takes the
    # 10 at 50 / 40 (-50 a side) and its Quote at 51 / 39 never fills: -100. Ceiling 40 x 5 + 40 x 5 = 400.
    t = _ticks([(40, 40, 45, np.nan)]).assign(reach_buy=1, reach_sell=1)
    got = [fixed_rule(t, rule, limit=80) for rule in ("Penny", "Skip-1", "Clear-1")]
    np.testing.assert_allclose(got, [320, 0, -100], atol=1e-9)
    np.testing.assert_allclose(ceiling(t), 400, atol=1e-9)
    np.testing.assert_allclose(feasible_ceiling(t, limit=80)["edge"], 320, atol=1e-9)
    # At the opposite L2 (52 / 38): Skip-1 and Clear-1 earn as against L3 (360, 380); Clear-2 rests at 54 / 36,
    # beyond the Bot, so it keeps only its Takes: (-50 - 70) x 2 = -240. Ceiling 40 x 7 x 2 = 560.
    t = t.assign(reach_buy=2, reach_sell=2)
    got = [fixed_rule(t, rule, limit=80) for rule in ("Skip-1", "Clear-1", "Clear-2")]
    np.testing.assert_allclose(got, [360, 380, -240], atol=1e-9)
    np.testing.assert_allclose(ceiling(t), 560, atol=1e-9)


def test_limit_clips_the_bot_sell_after_the_bot_buy_freed_room():
    # Limit 10, flat, Penny 49 / 41 against reference 45 (4 a Lot each side). Bot BUY 4 fills our sell first:
    # Position -4. Bot SELL 40: the room is now 10 - (-4) = 14, so an oversized buy fills 14 (clipped from 40):
    # 4 x 4 + 14 x 4 = 72. A buy sized to the room at submission (10 - 0) fills 10: 4 x 4 + 10 x 4 = 56.
    t = _ticks([(4, 40, 45, np.nan)])
    np.testing.assert_allclose(fixed_rule(t, "Penny", limit=10), 72, atol=1e-9)
    np.testing.assert_allclose(fixed_rule(t, "Penny", limit=10, oversized=False), 56, atol=1e-9)
    pos: list[int] = []
    fixed_rule(t, "Penny", limit=10, positions=pos)
    assert pos == [-4 + 14]  # end-of-tick Position


def test_feasible_ceiling_saves_room_that_the_greedy_floor_spends_early():
    # Limit 10; levels 1-2 hold 100 Lots, so Clear's Takes don't fit and Skip Quotes sit behind 100: only Penny
    # (49 / 41) fills. Tick 1: Bot SELL 10, reference 45 -> buy Edge 4. Tick 2: Bot SELL 10, reference 60 -> buy
    # Edge 19. Tick 3: no Bot flow. No Bot BUY ever, so we can buy 10 Lots in all.
    # Feasible Ceiling: buy all 10 on tick 2: 10 x 19 = 190.
    # Greedy floor: no estimate on tick 1, so Penny: buys 10 x 4 = 40 and is at the limit on tick 2: 40.
    t = _ticks([(0, 10, 45, np.nan), (0, 10, 60, 10), (0, 0, 45, 10)], vol=100)
    np.testing.assert_allclose(feasible_ceiling(t, limit=10)["edge"], 190, atol=1e-9)
    np.testing.assert_allclose(greedy_floor(t, limit=10), 40, atol=1e-9)


def test_no_positive_edge_gives_zero():
    # Reference 40.5, levels 1-2 hold 100 Lots, Bot SELL 5 Lots, no Bot BUY. Our buy Quotes: Penny 41 earns
    # 40.5 - 41 = -0.5; Skip-1 (39) and Skip-2 (36) sit behind 100 and 200 Lots, so 5 never reach them; Clear's
    # Takes (100 Lots) don't fit the limit 80. Takes at L1 lose too (ask 50 > 40.5, bid 40 < 40.5).
    t = _ticks([(0, 5, 40.5, np.nan), (0, 5, 40.5, 5)], vol=100)
    np.testing.assert_allclose(feasible_ceiling(t, limit=80)["edge"], 0, atol=1e-9)
    np.testing.assert_allclose(greedy_floor(t, limit=80), 0, atol=1e-9)


def _spot(rows: list[tuple[int, int, int]]) -> pd.DataFrame:
    """Spot ticks 1..n on a book bid 99 / 97 / 95, ask 101 / 103 / 105, L1 volume 10, L3 50. rows: (Bot buy Lots,
    Bot sell Lots, ask L2 volume)."""
    book = {"bid_price_1": 99, "bid_price_2": 97, "bid_price_3": 95, "ask_price_1": 101, "ask_price_2": 103,
            "ask_price_3": 105, "bid_volume_1": 10, "bid_volume_2": 10, "bid_volume_3": 50, "ask_volume_1": 10,
            "ask_volume_3": 50}  # fmt: skip
    return pd.DataFrame(
        [book | dict(timestamp=100 * (i + 1), ask_volume_2=v2, q_buy=b, q_sell=s) for i, (b, s, v2) in enumerate(rows)]
    )


def test_probe_at_ask_plus_3_finds_the_burst_late_and_one_isolated_order_falsely():
    # Our sell at ask + 3 = 104 sits behind ask L1 + L2 (101, 103). The Bot BUY at a3 = 105 reaches it.
    # Tick 2: an isolated Bot BUY of 40 (> 30, but one tick is no Burst) passes the 20 ahead: a false trigger.
    # Ticks 5-7: the Burst, 35 / 50 / 60. On tick 5 L2 holds 30, so 40 are ahead and 35 don't reach us; tick 6
    # leaves 50 - 20 = 30 Lots at 104, tick 7 leaves 40. First fill tick 6: detection delay 1 tick.
    # Bot SELLs are 5 every tick, never past the 20 ahead of bid - 3: no buy-side trigger.
    t = _spot([(5, 5, 10), (40, 5, 10), (5, 5, 10), (15, 5, 10), (35, 5, 30), (50, 5, 10), (60, 5, 10), (5, 5, 10)])
    found, false = detect(t)
    assert len(found) == 1
    b = found[0]
    assert (b["side"], b["start"], b["end"], b["first_fill"], b["delay"]) == ("buy", 5, 7, 6, 1)
    assert b["lots"] == [35, 50, 60]
    np.testing.assert_allclose(b["fill_lots"], 30 + 40, atol=0)
    assert false == [("buy", 2)]


def test_burst_ceiling_takes_every_leg_with_perfect_foresight_within_the_limit():
    # Ticks 1-4 ask 101, 100, 121, 111 / bid 99, 98, 119, 109, limit 10. Best path: buy 10 at 100 (tick 2), sell 20
    # at 119 (tick 3: to -10), buy 10 back at 111 (tick 4): -1000 + 2380 - 1110 = 270. One round trip alone gets 190.
    t = _spot([(0, 0, 10)] * 4)
    t["ask_price_1"], t["bid_price_1"] = [101, 100, 121, 111], [99, 98, 119, 109]
    np.testing.assert_allclose(burst_ceiling(t, limit=10), 270, atol=0)
    # A flat market (every tick 99 / 101) gives nothing: crossing only costs
    np.testing.assert_allclose(burst_ceiling(_spot([(0, 0, 10)] * 3), limit=10), 0, atol=0)


def test_probe_at_bid_minus_3_fills_from_a_bot_sell_past_l2():
    # Our buy at bid - 3 = 96 sits behind bid L1 + L2 (99, 97: 20 Lots); the Bot SELL at b3 = 95 reaches it.
    # Bot SELL 30 leaves 10 Lots at 96, 20 leaves none.
    got = probe_fills(_spot([(0, 30, 10), (0, 20, 10)]))
    np.testing.assert_allclose(got["sell"], [10, 0], atol=0)
    np.testing.assert_allclose(got["buy"], [0, 0], atol=0)


def test_ramps_join_short_dips_and_split_on_longer_gaps():
    # option_001 Bot buys above 100 Lots on ticks 2, 4, 5, 9: 2 -> 4 is a 2-tick gap (one dip, joined), 5 -> 9 is
    # 4 (split). A 200-Lot option_002 sell on tick 3 is its own ramp.
    q = [70, 120, 90, 130, 150, 70, 70, 70, 110, 70]
    b = pd.DataFrame(
        [dict(product="option_001", side="buy", timestamp=100 * (i + 1), volume=v) for i, v in enumerate(q)]
        + [dict(product="option_002", side="sell", timestamp=300, volume=200)]
    )
    got = [(r["product"], r["side"], r["start"], r["end"], r["peak"]) for r in find_ramps(b)]
    assert got == [
        ("option_001", "buy", 2, 5, 150),
        ("option_002", "sell", 3, 3, 200),
        ("option_001", "buy", 9, 9, 110),
    ]


def test_take_walks_the_levels_and_stops_at_their_total():
    # 8 Lots from asks 10 / 11 / 12 holding 5 / 5 / 100: 5 x 10 + 3 x 11 = 83. 20 from 5 / 5 / 3 gets only 13 Lots:
    # 50 + 55 + 36 = 141.
    np.testing.assert_allclose(take([10, 11, 12], [5, 5, 100], 8), (8, 83), atol=0)
    np.testing.assert_allclose(take([10, 11, 12], [5, 5, 3], 20), (13, 141), atol=0)


def test_take_ceiling_takes_every_mispriced_lot_and_within_the_limit_saves_room_for_the_better_tick():
    # Tick 1, reference 60: asks 50 / 52 / 55 (10 / 10 / 300 Lots) all sit below it: 10 x 10 + 10 x 8 + 300 x 5 = 1,680.
    # Tick 2, reference 30: bids 40 / 38 / 35 all sit above it, the mirror: 1,680. No limit: 3,360.
    # Limit 15 from flat: buy 15 on tick 1 (10 x 10 + 5 x 8 = 140), sell 30 on tick 2 down to -15
    # (10 x 10 + 10 x 8 + 10 x 5 = 230): 370. Buying only 10 first gives 100 + 205 = 305.
    t = _ticks([(0, 0, 60, np.nan), (0, 0, 30, np.nan)])
    np.testing.assert_allclose(take_ceiling(t), 3360, atol=1e-9)
    np.testing.assert_allclose(take_ceiling(t, limit=15), 370, atol=1e-9)
    # Valued at 45 instead, the same path (chosen by the reference, not by the value): buy 10 at 50 and 5 at 52 is
    # 15 x 45 - 760 = -85; sell 10 at 40, 38 and 35 is 1,130 - 30 x 45 = -220: -305 (hindsight would take nothing: 0)
    np.testing.assert_allclose(take_ceiling(t.assign(v=45), limit=15, value="v"), -305, atol=1e-9)
    # Reference 45 sits inside the spread (40 / 50): nothing is mispriced
    np.testing.assert_allclose(take_ceiling(_ticks([(0, 0, 45, np.nan)]), limit=15), 0, atol=1e-9)


def test_fair_value_guard_blocks_only_quotes_more_than_the_margin_through_fair_value():
    # Reference 52, Bot BUY 40 and SELL 40, Penny 49 / 41: the sell earns 49 - 52 = -3 a Lot, the buy 52 - 41 = 11.
    # No guard: 40 x -3 + 40 x 11 = 320. Guard margin 2 blocks the sell (-3 < -2): 440. Margin 6 lets it through: 320.
    t = _ticks([(40, 40, 52, np.nan)])
    np.testing.assert_allclose(fixed_rule(t, "Penny", limit=80), 320, atol=1e-9)
    np.testing.assert_allclose(fixed_rule(t.assign(guard=2), "Penny", limit=80), 440, atol=1e-9)
    np.testing.assert_allclose(fixed_rule(t.assign(guard=6), "Penny", limit=80), 320, atol=1e-9)


def test_cap_and_flatten_constrain_the_feasible_ceiling_end_positions():
    # Limit 20; levels 1-2 hold 100 Lots, so only Penny fills: buy at 41 against reference 45, 4 a Lot. Bot SELL 10 on
    # both ticks, no Bot BUY. Free: buy 10 and 10: 80, ending +10 then +20.
    t = _ticks([(0, 10, 45, np.nan), (0, 10, 45, np.nan)], vol=100)
    fc = feasible_ceiling(t, limit=20)
    np.testing.assert_allclose(fc["edge"], 80, atol=1e-9)
    assert fc["end"] == [10, 20]
    # Cap 15 on tick 2's end Position: buy only 5 there: 60
    fc = feasible_ceiling(t.assign(cap=[np.inf, 15]), limit=20)
    np.testing.assert_allclose(fc["edge"], 60, atol=1e-9)
    assert fc["end"][1] == 15  # 10 then 5, or 5 then 10: a tie
    # Cap 5 on tick 2: no Bot BUY can bring a Position down, so 5 Lots in all: 20
    fc = feasible_ceiling(t.assign(cap=[np.inf, 5]), limit=20)
    np.testing.assert_allclose(fc["edge"], 20, atol=1e-9)
    assert fc["end"][1] == 5  # 5 then 0 more, or 0 then 5: a tie
    # Flatten on tick 2 (end Position between 0 and the start Position): no buying there: 40
    fc = feasible_ceiling(t.assign(flat=[False, True]), limit=20)
    np.testing.assert_allclose(fc["edge"], 40, atol=1e-9)
    assert fc["end"] == [10, 10]


def test_inventory_pnl_marks_each_end_position_to_the_next_fair_value_and_the_last_to_settlement():
    # End Positions +10, +20; Fair value 45 then 50; Settlement 100: 10 x 5 + 20 x 50 = 1,050.
    # Realised variance: 50^2 + 1,000^2 = 1,002,500.
    pnl, var = inventory_pnl(np.array([10, 20]), np.array([45.0, 50.0]), 100)
    np.testing.assert_allclose([pnl, var], [1050, 1_002_500], atol=1e-9)


def test_greedy_floor_deciding_on_mid_quotes_where_fair_value_says_no():
    # Reference (Fair value) 30, Mid 45, Bot SELL 10, levels 1-2 hold 100 Lots so only Penny fills. Deciding on Fair
    # value, the buy at 41 earns 30 - 41 = -11: no Quote, 0. Deciding on Mid it earns +4, so it buys 10: 10 x -11.
    t = _ticks([(0, 10, 30, 10)], vol=100).assign(mid=45)
    np.testing.assert_allclose(greedy_floor(t, limit=80), 0, atol=1e-9)
    np.testing.assert_allclose(greedy_floor(t, limit=80, decide="mid"), -110, atol=1e-9)
