"""Round 4 bench attribution (ticket 07): Edge against Option Fair value, the Settlement mark, capture against the
Feasible Ceiling per Option, pooled and per book side. Hand-built books; expected values worked by hand."""

import numpy as np
import pandas as pd
import pytest

from trading.bench import build_book_index, feasible_by_side, round4_capture, run_section
from trading.tests.test_round_4_analysis import _ticks
from trading.tests.test_round_4_engine import BOOK, BOT_COLS, COLS, NO_BOT, PLAN, P

EXPIRY = [100, 160] * 6  # the Settlement tick: every level at 100
POST = [100, 0] * 6  # after Expiry: the Settlement price, no volume


def test_position_held_through_expiry_marks_at_settlement_and_edge_is_against_fair_value(tmp_path):
    # Tick 1: book Mid 50, Fair value 55; Take the ask, 2 @ 52 (cash -104). Tick 2 is the expiry book (all 100),
    # tick 3 after it (100, no volume); no Fair value on either, so they fall back to the Mid.
    ts = [100, 200, 300]
    books = [BOOK, EXPIRY, POST]
    book = pd.DataFrame([[t, P, *b] for t, b in zip(ts, books, strict=True)], columns=["timestamp", "product", *COLS])
    bot = pd.DataFrame([[t, P, *NO_BOT] for t in ts], columns=["timestamp", "product", *BOT_COLS])
    trader = tmp_path / "trader.py"
    trader.write_text(PLAN.replace("{plan}", repr([[(P, 52, 2)], [], []])))
    fair = pd.DataFrame({P: [55.0, np.nan, np.nan]}, index=ts)

    r = run_section(trader, build_book_index(book), build_book_index(bot, levels=1), [P], ts, attribution=True,
                    fair=fair, limit=80)  # fmt: skip

    # PnL: -104 + 2 x Settlement 100 = 96. Edge (55 - 52) x 2 = 6; mark (Mid 50 - 55) x 2 = -10; Inventory PnL:
    # 2 held from Mid 50 into the Settlement 100 = +100, then 0 into tick 3. 6 - 10 + 100 = 96.
    np.testing.assert_allclose(r["total_pnl"], 96.0, atol=1e-9)
    np.testing.assert_allclose(r["attribution"].loc[(P, "Take"), ["lots", "edge", "mark"]], [2, 6, -10], atol=1e-9)
    np.testing.assert_allclose(r["inventory"][P], 100.0, atol=1e-9)


def test_capture_per_option_pooled_and_book_side():
    # Fills on tick 200, which has a Fair value (product, tactic, side, Edge): option_001 Quote SELL 12 and Take BUY 3
    # are the ask side (a Clear on the ask Takes the ask, then Quotes a sell); Quote BUY 5 the bid side. option_006
    # Quote SELL -2. BTC_SPOT Quote BUY 4 on tick 100 (Spot is always against its Mid). option_001 Quote SELL 7 on
    # tick 100, before σ: no Fair value, so its own no_fair row, outside capture.
    fills = pd.DataFrame(
        [
            (200, "option_001", "Quote", "SELL", 2, 12.0, -1.0),
            (200, "option_001", "Take", "BUY", 1, 3.0, 0.5),
            (200, "option_001", "Quote", "BUY", 1, 5.0, 0.0),
            (200, "option_006", "Quote", "SELL", 1, -2.0, 0.0),
            (100, "BTC_SPOT", "Quote", "BUY", 3, 4.0, 2.0),
            (100, "option_001", "Quote", "SELL", 1, 7.0, 0.0),
        ],
        columns=["timestamp", "product", "tactic", "side", "lots", "edge", "mark"],
    )
    fair = pd.DataFrame({"option_001": [np.nan, 50.0], "option_006": [np.nan, 50.0]}, index=[100, 200])
    # Feasible Ceiling per (Option, book side); option_009 never traded.
    feasible = {("option_001", "ask"): 30.0, ("option_001", "bid"): 20.0, ("option_006", "ask"): 10.0,
                ("option_006", "bid"): 0.0, ("option_009", "ask"): 5.0, ("option_009", "bid"): 5.0}  # fmt: skip

    c = round4_capture(fills, feasible, fair, ["BTC_SPOT", "option_010"])

    # option_001 ask: 12 + 3 = 15 of 30 = 50%; bid 5 of 20 = 25%; all 20 of 50 = 40%, lots 4, mark -0.5.
    np.testing.assert_allclose(
        c.loc[("option_001", "ask"), ["edge", "feasible", "feasible_capture"]], [15, 30, 0.5], atol=1e-12
    )
    np.testing.assert_allclose(c.loc[("option_001", "bid"), ["edge", "feasible_capture"]], [5, 0.25], atol=1e-12)
    np.testing.assert_allclose(c.loc[("option_001", "all"), ["lots", "edge", "mark", "feasible_capture"]],
                               [4, 20, -0.5, 0.4], atol=1e-12)  # fmt: skip
    # Per tactic, as in Round 3: option_001 Quote 12 + 5 = 17, Take 3.
    np.testing.assert_allclose(c.loc[("option_001", "Quote"), ["lots", "edge"]], [3, 17], atol=1e-12)
    np.testing.assert_allclose(c.loc[("option_001", "Take"), ["lots", "edge"]], [1, 3], atol=1e-12)
    # option_006 bid has no Ceiling: NaN capture. option_009: 0 of 10.
    assert np.isnan(c.loc[("option_006", "bid"), "feasible_capture"])
    np.testing.assert_allclose(c.loc[("option_009", "all"), ["edge", "feasible_capture"]], [0, 0], atol=1e-12)
    # Pooled Options: Edge 20 - 2 = 18 of 30 + 20 + 10 + 0 + 5 + 5 = 70; ask 13 of 45, bid 5 of 25.
    np.testing.assert_allclose(c.loc[("options", "all"), ["edge", "feasible"]], [18, 70], atol=1e-12)
    np.testing.assert_allclose(c.loc[("options", "ask"), ["edge", "feasible"]], [13, 45], atol=1e-12)
    np.testing.assert_allclose(c.loc[("options", "bid"), ["edge", "feasible"]], [5, 25], atol=1e-12)
    # Spot: no Feasible Ceiling yet (ticket 08), so Edge 4 with NaN capture; not pooled with the Options.
    np.testing.assert_allclose(c.loc[("BTC_SPOT", "all"), ["lots", "edge", "mark"]], [3, 4, 2], atol=1e-12)
    assert np.isnan(c.loc[("BTC_SPOT", "all"), "feasible_capture"])
    # A product listed but never traded and with no FC (option_010 here) still reports 0 Edge, NaN capture.
    np.testing.assert_allclose(c.loc[("option_010", "all"), ["lots", "edge"]], [0, 0], atol=1e-12)
    assert np.isnan(c.loc[("option_010", "all"), "feasible_capture"])
    # The tick-100 option_001 Fill: 1 Lot, Edge 7, in no_fair (also pooled), in none of the rows above.
    np.testing.assert_allclose(c.loc[("option_001", "no_fair"), ["lots", "edge"]], [1, 7], atol=1e-12)
    np.testing.assert_allclose(c.loc[("options", "no_fair"), ["lots", "edge"]], [1, 7], atol=1e-12)
    assert np.isnan(c.loc[("option_001", "no_fair"), "feasible_capture"])


def test_feasible_ceiling_ask_side_is_our_sells_and_the_asks_we_take():
    # One tick, Bot BUY 40 (it fills our sells), no Bot SELL, Fair value 45; asks 50 / 52 / 55 (10 / 10 / 300), bids
    # 40 / 38 / 35. Best on the ask: Clear-2 buys 10 at 50 and 10 at 52 (-50 - 70), then sells 40 at 54 (40 x 9 =
    # 360): 240, all of it on the ask side. The bid side has no Bot to fill it and Taking the bids loses: 0.
    t = _ticks([(40, 0, 45, np.nan)]).assign(product="option_001", fv=45.0).drop(columns="ref")
    got = feasible_by_side(t, limit=80)
    np.testing.assert_allclose([got["option_001", "ask"], got["option_001", "bid"]], [240, 0], atol=1e-9)


def test_no_option_is_live_across_the_half_boundary():
    # Story 8: each Option's Live ticks and its Expiry fall in one Half, so no Position needs carrying across.
    from trading.rounds.round_4.analysis import DATA, describe, split_halves

    halves = {k: describe(v) for k, v in split_halves(pd.read_csv(DATA)).items()}
    seen = {
        k: set(h.query("state in ('live', 'expiry') and product != 'BTC_SPOT'")["product"]) for k, h in halves.items()
    }
    assert seen == {"in_sample": {f"option_00{i}" for i in range(1, 6)},
                    "held_out": {f"option_00{i}" for i in range(6, 10)} | {"option_010"}}  # fmt: skip
    for k, h in halves.items():  # every Option Live in a Half also expires in it (option_010 on the last tick)
        assert set(h.query("state == 'expiry'")["product"]) == seen[k]


# ---- ticket 02 (strategy): per-Option risk figures, keep rules, variants ----

UNLISTED = [0, 0] * 6  # pre-listing book: every level 0


def test_option_metrics_on_a_two_option_run(tmp_path):
    from trading.bench import option_metrics

    # option_001 and option_002 on BOOK (Mid 50), BTC_SPOT likewise; option_003 is never listed (Mid 0), so it is not
    # an Option of the Half. Tick 1: Take option_001's ask, 2 @ 52 (cash -104); Take option_002's bid, 3 @ 48 (cash
    # +144); Take Spot's ask, 1 @ 52 (cash -52). Then no orders. option_001's Mid: 50, 55, 50, 50; option_002's: 50
    # throughout; Spot's: 50, 45, 45, 45.
    up = [53, 5, 52, 5, 51, 100, 57, 5, 58, 5, 59, 100]  # Mid 55
    down = [43, 5, 42, 5, 41, 100, 47, 5, 48, 5, 49, 100]  # Mid 45
    products, ts = ["option_001", "option_002", "option_003", "BTC_SPOT"], [100, 200, 300, 400]
    books = {100: [BOOK, BOOK, UNLISTED, BOOK], 200: [up, BOOK, UNLISTED, down]}
    books |= {t: [BOOK, BOOK, UNLISTED, down] for t in (300, 400)}
    book = pd.DataFrame([[t, p, *b] for t in ts for p, b in zip(products, books[t], strict=True)],
                        columns=["timestamp", "product", *COLS])  # fmt: skip
    bot = pd.DataFrame([[t, p, *NO_BOT] for t in ts for p in products], columns=["timestamp", "product", *BOT_COLS])
    trader = tmp_path / "trader.py"
    plan = [[("option_001", 52, 2), ("option_002", 48, -3), ("BTC_SPOT", 52, 1)], [], [], []]
    trader.write_text(PLAN.replace("{plan}", repr(plan)))

    r = run_section(trader, build_book_index(book), build_book_index(bot, levels=1), products, ts, trace=True,
                    limit=80)  # fmt: skip
    m = option_metrics(r["trace"], block=2)

    # PnL at the last Mids: option_001 -104 + 2 x 50 = -4; option_002 144 - 3 x 50 = -6; Spot -52 + 45 = -7.
    # Across the two Options: sd (ddof 1) sqrt((1^2 + 1^2) / 1) = sqrt 2; worst option_002 -6.
    assert set(m["option_pnl"]) == {"option_001", "option_002"}
    np.testing.assert_allclose([m["option_pnl"]["option_001"], m["option_pnl"]["option_002"]], [-4, -6], atol=1e-9)
    np.testing.assert_allclose(m["option_pnl_sd"], np.sqrt(2), atol=1e-9)
    assert m["worst_option"][0] == "option_002"
    np.testing.assert_allclose(m["worst_option"][1], -6, atol=1e-9)
    # Inventory PnL per tick, Options: 0, 2 x 5 = 10, 2 x -5 = -10, 0; in blocks of 2: 10, -10, sd sqrt(200) = 10
    # sqrt 2. Spot: 0, -5, 0, 0; blocks -5, 0, sd 5 / sqrt 2. In blocks of 1 the Options' sd is sqrt(200 / 3).
    np.testing.assert_allclose([m["options"]["inventory_block_sd"], m["spot"]["inventory_block_sd"]],
                               [10 * np.sqrt(2), 5 / np.sqrt(2)], atol=1e-9)  # fmt: skip
    np.testing.assert_allclose(option_metrics(r["trace"], block=1)["options"]["inventory_block_sd"],
                               np.sqrt(200 / 3), atol=1e-9)  # fmt: skip
    # PnL per tick (change in cash + Position x Mid, from empty). option_001: -104 + 100 = -4, then +10, -10, 0;
    # option_002: -6, then 0s. Options: -10, 10, -10, 0; blocks 0, -10; 5th percentile -10 + 0.05 x 10 = -9.5; PnL
    # -10. Spot: -52 + 50 = -2, then -5, 0, 0; blocks -7, 0; 5th percentile -7 + 0.05 x 7 = -6.65; PnL -7.
    np.testing.assert_allclose([m["options"]["block_pnl_p5"], m["options"]["pnl"]], [-9.5, -10], atol=1e-9)
    np.testing.assert_allclose([m["spot"]["block_pnl_p5"], m["spot"]["pnl"]], [-6.65, -7], atol=1e-9)
    # mean |Position| over the 4 ticks, every product: 2, 3, 0, 1.
    np.testing.assert_allclose([m["mean_abs_position"][p] for p in products], [2, 3, 0, 1], atol=1e-12)


def _half(pnl, option_edge, sd, p5, spot=(100.0, 50.0, -10.0)):
    """One Half's keep-rule inputs: the Options' PnL, Option Edge, block sd and block PnL 5th percentile; Spot's
    (PnL, block sd, block PnL 5th percentile)."""
    return {"option_edge": option_edge,
            "options": {"pnl": pnl, "inventory_block_sd": sd, "block_pnl_p5": p5},
            "spot": dict(zip(["pnl", "inventory_block_sd", "block_pnl_p5"], spot, strict=True))}  # fmt: skip


def test_keep_rules_disagree_when_held_out_pnl_rises_with_the_variance():
    from trading.bench import keep_rules

    # An Option control (Spot unchanged, so not judged). Held-out Option PnL 1,000 -> 1,050 (Miles: keep), but the
    # block sd rises 100 -> 120 (CLAUDE.md: drop). In-sample it gives up 5 of 1,000 Option Edge (0.5%, within the 1%
    # cap) and lifts the block PnL 5th percentile -50 -> -40.
    base = {"in_sample": _half(900, 1000, 100, -50), "held_out": _half(1000, 1000, 100, -50)}
    var = {"in_sample": _half(890, 995, 90, -40), "held_out": _half(1050, 1010, 120, -40)}
    got = keep_rules(base, var)
    assert (got["claude_md"], got["miles"], got["by_group"]["spot"]) == (False, True, "unchanged")


def test_keep_rules_disagree_when_variance_falls_for_more_than_one_percent():
    from trading.bench import keep_rules

    # Option Edge given up 5 of 1,000 (0.5%) in both Halves, within the 1% cap; the block sd falls 100 -> 60 and the
    # 5th percentile rises -50 -> -20 in both (CLAUDE.md: keep). Held-out PnL 1,000 -> 970 falls 3%, over Miles's 1%.
    base = {"in_sample": _half(1000, 1000, 100, -50), "held_out": _half(1000, 1000, 100, -50)}
    var = {"in_sample": _half(970, 995, 60, -20), "held_out": _half(970, 995, 60, -20)}
    assert keep_rules(base, var)["by_group"]["options"] == {"claude_md": True, "miles": False}
    # The same for 0.5% of PnL (1,000 -> 995) passes Miles's rule too: the sd is lower in both Halves.
    var["held_out"] = _half(995, 995, 60, -20)
    assert keep_rules(base, var)["miles"] is True
    # Miles's rule wants the sd lower in both Halves: in-sample 100 -> 110 fails it.
    var["in_sample"] = _half(970, 995, 110, -20)
    assert keep_rules(base, var)["miles"] is False
    # CLAUDE.md's: 2% of Option Edge given up is over the cap.
    var = {"in_sample": _half(970, 980, 60, -20), "held_out": _half(995, 995, 60, -20)}
    assert keep_rules(base, var)["claude_md"] is False


def test_spot_control_is_judged_on_spot_alone():
    from trading.bench import keep_rules

    # A Spot control (Options unchanged). Spot (PnL, block sd, 5th percentile) 100, 50, -10 in both base Halves.
    base = {"in_sample": _half(1000, 1000, 100, -50), "held_out": _half(1000, 1000, 100, -50)}
    # Spot PnL up to 120, sd down to 30, 5th percentile up to -5 in both Halves: both rules keep.
    var = {h: _half(1000, 1000, 100, -50, spot=(120, 30, -5)) for h in base}
    got = keep_rules(base, var)
    assert got == {"claude_md": True, "miles": True,
                   "by_group": {"options": "unchanged", "spot": {"claude_md": True, "miles": True}}}  # fmt: skip
    # Spot PnL 100 -> 99 in-sample: CLAUDE.md drops (its PnL is Spot's cost); Miles's rule looks at held-out only.
    var["in_sample"] = _half(1000, 1000, 100, -50, spot=(99, 30, -5))
    assert keep_rules(base, var)["by_group"]["spot"] == {"claude_md": False, "miles": True}
    # A held-out Spot PnL fall of 1 with the sd lower in both Halves: Miles's rule allows no Spot fall.
    var["held_out"] = _half(1000, 1000, 100, -50, spot=(99, 30, -5))
    assert keep_rules(base, var)["miles"] is False
    # Nothing changed: nothing to keep.
    assert keep_rules(base, base) == {"claude_md": False, "miles": False,
                                      "by_group": {"options": "unchanged", "spot": "unchanged"}}  # fmt: skip


def test_variant_rewrites_one_constant_and_fails_loudly_otherwise(tmp_path):
    from trading.rounds.round_4.variant_report import variant

    src = tmp_path / "trader.py"
    src.write_text("PENNY = True  # Quote inside L1\nKILL_TICKS = 5\nX = 1\nX = 2\n")
    out = variant(src, "PENNY", "False", tmp_path / "out")
    assert out.read_text() == "PENNY = False  # Quote inside L1\nKILL_TICKS = 5\nX = 1\nX = 2\n"
    assert variant(src, "KILL_TICKS", "7", tmp_path / "out").read_text().splitlines()[1] == "KILL_TICKS = 7"
    with pytest.raises(ValueError, match="MISSING"):
        variant(src, "MISSING", "1", tmp_path / "out")
    with pytest.raises(ValueError, match="X"):
        variant(src, "X", "3", tmp_path / "out")
