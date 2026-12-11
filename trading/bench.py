"""Backtest a Trader on the DUFS simulator and print one JSON object.

Each round's ticks are split in half: the first half is in-sample (tune only on
it), the second half is held out. Each half runs with a fresh Trader and an
empty portfolio. Unlike vendor main.py (ticks 1-1499), this uses every tick.
"""

import argparse
import copy
import json
import sys
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

SIM = Path(__file__).resolve().parents[1] / "vendor" / "dufs-sim"
sys.path.insert(0, str(SIM))  # the simulator's modules (and the datamodel algos import) live here

import main as sim_main  # noqa: E402
from dataimport import bot_orders_from_index, build_book_index, orders_from_index  # noqa: E402
from main import FX_POSITION_LIMIT, State, import_trader, initialise_portfolio, process_tick  # noqa: E402

POSITION_LIMIT = 40  # normal-round default (launch deck); vendor main.py says 80 since r4, so bench sets its own


def run_section(
    trader: Path,
    book: dict,
    bots: dict,
    products: list[str],
    timestamps: list,
    trace: bool = False,
    fx: bool = False,
    balances: bool = False,
    attribution: bool = False,
    fair: pd.DataFrame | None = None,
    limit: int = POSITION_LIMIT,
) -> dict:
    """Run a fresh Trader and portfolio over timestamps, at limit per product (FX rounds use the FX limit).
    trace=True adds "trace": per tick and product,
    position, cash and the Mid the vendor marks at (matched levels drop to 0 but stay, so it is the tick's Mid).

    fx=True uses the simulator's FX portfolio: PnL in USD, positions (Balances) and limits keyed by currency,
    and breaches reported per currency. Tracing splits cash per product, which FX Balances don't have, so it raises.
    balances=True adds "balances": per tick (index timestamp), each limit key's position or Balance after the tick.

    attribution=True (FX only) adds the USD split PnL = Edge + mark term + Inventory PnL:
    "fills": every Fill (timestamp, pair, tactic Take or Quote, side, price, Lots, Fair value, edge_usd, mark_usd);
    "attribution": lots, edge_usd and mark_usd summed per (pair, tactic); "inventory": Inventory PnL per currency;
    "limit_blocked" and "priority": lots and edge_usd per (pair, our side) of Bot Lots that crossed our resting
    order's price but went unfilled, because the limit clipped the Fill (Limit-blocked Edge) or because the book
    ahead of us took them (book priority). Edge is what those Lots would have earned against Fair value.
    The score values each currency at the USD-Pair Mids, so a Fill is worth (mark rate - price) there, the mark
    rate being the Mid on USD Pairs and the Cross rate on crosses. Edge is against Fair value (the analysis's choice:
    Cross rate on EUR_GBP and EUR_JPY, the Mid elsewhere) and the mark term is (mark rate - Fair value), nonzero
    only on GBP_JPY. Inventory PnL per currency sums Balance before each tick x that tick's change in USD value.

    In a normal round attribution has the same parts in price units per product (columns product, edge, mark):
    Edge = (Fair value - price) x signed Lots, mark term = (Mid - Fair value) x signed Lots, Inventory PnL per product
    = Position before each tick x that tick's Mid change. fair: Fair value per tick (index timestamp, a column per
    product, e.g. round3_fair); a missing product or NaN falls back to the Mid, so its mark term is 0."""
    if fx and trace:
        raise ValueError("trace splits cash per product; FX Balances are per currency, so there is no such split")
    algo = import_trader(str(trader))()
    portfolio = initialise_portfolio(products, fx=fx)
    limit_keys, limit = list(portfolio.quantity), FX_POSITION_LIMIT if fx else limit
    rows, cash, balance_rows = [], dict.fromkeys(products, 0.0), []
    if trace:  # also keep cash per product, so PnL can be split per product
        vendor_fill = portfolio.apply_fill

        def apply_fill(product, price, signed_quantity) -> None:
            vendor_fill(product, price, signed_quantity)
            cash[product] -= signed_quantity * price

        portfolio.apply_fill = apply_fill
    fills, tactic, inventory, tag_phases = [], [""], dict.fromkeys(limit_keys, 0.0), ExitStack()
    blocked, priority, resting = [], [], [{}]
    if attribution:  # our orders are matched first (Take), then Bots meet our resting orders (Quote)
        vendor_fx_fill = portfolio.apply_fill

        def log_fill(product, price, signed_quantity) -> None:
            if not tactic[0]:
                raise RuntimeError("a Fill outside the simulator's two matching phases has no tactic")
            vendor_fx_fill(product, price, signed_quantity)
            fills.append((ts, product, tactic[0], price, signed_quantity))

        def tagged(vendor, name):
            def phase(*args):
                tactic[0] = name
                try:
                    return vendor(*args)
                finally:
                    tactic[0] = ""

            return phase

        portfolio.apply_fill = log_fill
        vendor_capacity = portfolio.fill_capacity

        def clip_log(product, price, side, pos_limit):
            room = vendor_capacity(product, price, side, pos_limit)
            # the Bot phase's Lots on offer are add_bot_orders locals, read from its frame. shortcut: a clip leaves the
            # Bot's Lots unspent, so Quotes at two prices on one side count them twice; cap per Bot order if we do that
            if tactic[0] == "Quote":
                seen = sys._getframe(1).f_locals
                lost = min(seen["bot_quantity"], seen["available_algo"]) - room
                if lost > 0:
                    blocked.append((ts, product, "Quote", price, side * lost))
            return room

        def keep_resting(*args):
            resting[0] = take(*args)
            return copy.deepcopy(resting[0])  # add_bot_orders consumes the vendor's copy

        portfolio.fill_capacity = clip_log
        for fn, name in (("match_order", "Take"), ("add_bot_orders", "Quote")):  # process_tick looks them up in main
            tag_phases.enter_context(patch.object(sim_main, fn, tagged(getattr(sim_main, fn), name)))
        take = sim_main.match_order
        tag_phases.enter_context(patch.object(sim_main, "match_order", keep_resting))
    marks, fairs, usd_prev, held = {}, {}, dict.fromkeys(limit_keys, 0.0), dict.fromkeys(limit_keys, 0.0)
    limits = dict.fromkeys(limit_keys, limit)
    max_pos: dict[str, float] = dict.fromkeys(limit_keys, 0)
    breaches = dict.fromkeys(limit_keys, 0)
    with tag_phases:  # undo the patches on main even if the Trader raises
        for ts in timestamps:
            orderbook = {p: orders_from_index(book, ts, p) for p in products}
            # vendor annotates book prices as float in dataimport but int in State; same call as main.py
            state = State(orderbook, portfolio.quantity, products, limits)  # pyright: ignore[reportArgumentType]
            mids = {p: (next(iter(ob["BUY"])) + next(iter(ob["SELL"]))) / 2 for p, ob in orderbook.items()}
            if attribution:
                if fx:
                    scale = portfolio.price_scale  # same marks as FXPortfolio.mark_to_market
                    usd = {"USD": 1.0, "EUR": mids["EUR_USD"] / scale, "GBP": mids["GBP_USD"] / scale}
                    usd["JPY"] = scale / mids["USD_JPY"]
                    marks[ts] = (usd, mids)
                else:  # a normal round marks each product at its Mid
                    f = fair.loc[ts].to_dict() if fair is not None and ts in fair.index else {}
                    marks[ts] = usd = mids
                    fairs[ts] = {p: mids[p] if pd.isna(f.get(p, np.nan)) else float(f[p]) for p in products}
                for c in limit_keys:  # Position held into this tick times its value's move; the first tick starts empty
                    inventory[c] += held[c] * (usd[c] - usd_prev[c])
                usd_prev = usd
            bot_orders = {p: bot_orders_from_index(bots, ts, p) for p in products}
            resting[0], n_fills, n_blocked = {}, len(fills), len(blocked)
            process_tick(state, bot_orders, algo, portfolio)
            if attribution:
                held = {c: float(portfolio.quantity[c]) for c in limit_keys}
                priority += book_priority(ts, bot_orders, resting[0], fills[n_fills:], blocked[n_blocked:])
            if balances:
                balance_rows.append({p: float(portfolio.quantity[p]) for p in limit_keys})
            for p in limit_keys:
                if trace:
                    rows.append((ts, p, int(portfolio.quantity[p]), cash[p], mids[p]))
                q = abs(portfolio.quantity[p])  # FX Balances are Decimal and can be fractional (JPY)
                max_pos[p] = max(max_pos[p], float(q) if fx else int(q))
                breaches[p] += int(q > limit)  # plain int: numpy bools sum to int64, which JSON refuses
    report = {
        "ticks": [int(timestamps[0]) // 100, int(timestamps[-1]) // 100],
        "total_pnl": float(portfolio.pnl),
        "max_abs_position": max_pos,
        "position_limit_breaches": breaches if fx else sum(breaches.values()),
    }
    if balances:
        report["balances"] = pd.DataFrame(balance_rows, index=pd.Index(timestamps, name="timestamp"))
    if attribution and fx:
        report |= fx_attribution(fills, blocked, priority, marks, portfolio) | {"inventory": inventory}
    elif attribution:
        report |= normal_attribution(fills, blocked, priority, marks, fairs) | {"inventory": inventory}
    if trace:
        report["trace"] = pd.DataFrame(rows, columns=["timestamp", "product", "position", "cash", "mid"])
    return report


CROSS_FAIR = {"EUR_GBP", "EUR_JPY"}  # Fair value is the Cross rate here, the Pair's own Mid elsewhere


def book_priority(ts, bot_orders: dict, resting: dict, fills: list, blocked: list) -> list:
    """One tick's Bot Lots that crossed our resting orders but went to the book: per Pair and our side, the Lots
    crossed (Bot Lots up to ours at prices the Bot reaches) less our Quote Fills and Limit-blocked Lots, as raw
    (ts, pair, "Quote", price, signed Lots) rows.
    shortcut: valued at our most aggressive crossed price; exact if we rest one price per side, split per price if not.
    """
    out = []
    for pair, ours in resting.items():
        for side, bot_side, sign in (("BUY", "SELL", 1), ("SELL", "BUY", -1)):
            bot = bot_orders[pair].get(bot_side, {})
            if not bot or not ours[side]:
                continue
            bot_price, bot_lots = next(iter(bot.items()))
            crossed = {px: v for px, v in ours[side].items() if sign * (px - bot_price) >= 0}
            if not crossed or not bot_lots:
                continue
            reach = min(bot_lots, sum(crossed.values()))
            got = sum(abs(r[4]) for r in fills + blocked if r[1] == pair and r[2] == "Quote" and r[4] * sign > 0)
            if reach > got:
                out.append((ts, pair, "Quote", max(crossed, key=lambda px: sign * px), sign * (reach - got)))
    return out


def fx_attribution(fills: list, blocked: list, priority: list, marks: dict, portfolio) -> dict:
    """Fill log and per (pair, tactic) sums from raw Fills (ts, pair, tactic, price, signed Lots) and per-tick
    (USD per currency, Mids); Limit-blocked and book-priority Lots (same raw rows) valued the same way per
    (pair, side). See run_section(attribution=True)."""
    return _attribute(lambda raw: _usd_rows(raw, marks, portfolio), fills, blocked, priority)


def normal_attribution(fills: list, blocked: list, priority: list, mids: dict, fairs: dict) -> dict:
    """fx_attribution for a normal round: per product, in price units, Edge against Fair value and mark term
    against the Mid. mids / fairs: timestamp -> product -> value."""

    def rows(raw: list) -> pd.DataFrame:
        out = []
        for ts, prod, tactic, price, q in raw:
            m, f = mids[ts][prod], fairs[ts][prod]
            out.append((ts, prod, tactic, "BUY" if q > 0 else "SELL", price, abs(q), f, (f - price) * q, (m - f) * q))
        cols = ["timestamp", "product", "tactic", "side", "price", "lots", "fair", "edge", "mark"]
        return pd.DataFrame(out, columns=cols)

    return _attribute(rows, fills, blocked, priority)


def _attribute(rows, fills: list, blocked: list, priority: list) -> dict:
    """rows: raw rows -> frame whose second column is the product key and last two Edge and mark term."""
    log = rows(fills)
    key, edge, mark = log.columns[1], log.columns[-2], log.columns[-1]
    lost = {
        k: rows(v).groupby([key, "side"])[["lots", edge]].sum()
        for k, v in (("limit_blocked", blocked), ("priority", priority))
    }
    return {"fills": log, "attribution": log.groupby([key, "tactic"])[["lots", edge, mark]].sum()} | lost


def _usd_rows(fills: list, marks: dict, portfolio) -> pd.DataFrame:
    """Raw (ts, pair, tactic, price, signed Lots) rows with side, Fair value and USD Edge and mark term."""
    rows = []
    for ts, pair, tactic, price, q in fills:
        usd, mids = marks[ts]
        base, quote = portfolio.currency_pairs[pair]
        mark = usd[base] / usd[quote] * portfolio.price_scale
        fair = mark if pair in CROSS_FAIR else mids[pair]
        per_tick = (
            q * portfolio.lot_size / portfolio.price_scale * usd[quote]
        )  # USD per tick of price on this signed Fill
        side = "BUY" if q > 0 else "SELL"
        rows.append((ts, pair, tactic, side, price, abs(q), fair, (fair - price) * per_tick, (mark - fair) * per_tick))
    cols = ["timestamp", "pair", "tactic", "side", "price", "lots", "fair", "edge_usd", "mark_usd"]
    return pd.DataFrame(rows, columns=cols)


CEILING = {"Quote": "market making", "Take": "taking"}


def capture(attribution: pd.DataFrame, ceilings: pd.DataFrame) -> pd.DataFrame:
    """Edge per (pair, tactic) as a share of the analysis's Ceiling (half_ceilings rows: name, tactic, usd): Quotes
    against market making, Takes against taking; plus a ("crosses", "Take vs triangle") row, cross Takes against the
    triangle Ceiling summed over cycles."""
    ceil = ceilings.pivot_table(index=["name", "tactic"], values="usd", aggfunc="sum")["usd"].to_dict()
    edge: dict = attribution["edge_usd"].to_dict()
    pairs = {p for p, t in ceil if t in CEILING.values()} | {p for p, _ in edge}  # a tactic with no Fills reports 0%
    rows = {(p, t): (edge.get((p, t), 0.0), ceil.get((p, c), 0.0)) for p in sorted(pairs) for t, c in CEILING.items()}
    cross = sum(e for (p, t), e in edge.items() if t == "Take" and "USD" not in p)
    rows["crosses", "Take vs triangle"] = (cross, ceilings.loc[ceilings["tactic"] == "triangle", "usd"].sum())
    out = pd.DataFrame(list(rows.values()), columns=["edge_usd", "ceiling_usd"])
    out.index = pd.MultiIndex.from_tuples(list(rows), names=["pair", "tactic"])
    out["capture"] = out["edge_usd"] / out["ceiling_usd"].where(out["ceiling_usd"] > 0)  # no Ceiling: NaN
    return out


def pnl_split(trace: pd.DataFrame) -> pd.DataFrame:
    """Per product: total PnL, Spread capture (sum of Mid * dposition + dcash) and Inventory PnL (the rest)."""
    t = trace.sort_values(["product", "timestamp"])
    g = t.groupby("product")
    # first tick's change is measured from the empty starting portfolio
    capture = t["mid"] * g["position"].diff().fillna(t["position"]) + g["cash"].diff().fillna(t["cash"])
    last = g.last()
    out = pd.DataFrame({"total": last["cash"] + last["position"] * last["mid"]})
    out["spread_capture"] = capture.groupby(t["product"]).sum()
    out["inventory"] = out["total"] - out["spread_capture"]
    return out


def limit_blocked(trace: pd.DataFrame, bots: pd.DataFrame, limit: int = POSITION_LIMIT) -> dict[str, float]:
    """Per product: share of ticks on which the room under the limit, from the Position before the tick, was
    smaller than a Bot order on that side (a Bot sell needs buy room limit - P, a Bot buy needs sell room limit + P).

    Our Quotes sit at the Bots' prices (k from the Bot price table), so every Bot order reaches them; this is an
    upper bound on ticks where the limit, not our size choice, turned Bot volume away. bots: a `_bots.csv` table.
    """
    t = trace.sort_values(["product", "timestamp"])
    before = t.groupby("product")["position"].shift(fill_value=0)
    b = t[["timestamp", "product"]].merge(bots, on=["timestamp", "product"], how="left").fillna(0)
    blocked = (b["ask_volume_1"].to_numpy() > limit - before.to_numpy()) | (
        b["bid_volume_1"].to_numpy() > limit + before.to_numpy()
    )
    products = t["product"].to_numpy()
    return {p: float(blocked[products == p].mean()) for p in sorted(set(products))}


def round3_fair(df: pd.DataFrame) -> pd.DataFrame:
    """Round 3's Fair value per tick (index timestamp, a column per product) over the whole round file: Mid for
    Stocks; ETF NAV with each Closed Stock at its Filtered price (filtered-price ticket 07), the filter fitted on the
    in-sample Half's Open ticks and run causally over both Halves. With no Closed tick it is NAV at the Mids.
    shortcut: Round 3's Fair value and Ceilings only; a later normal round needs its own route here and in main"""
    from trading.rounds.round_3.analysis import (
        STOCKS,
        describe,
        fair_frame,
        fair_value_frame,
        filtered_fairs,
        split_halves,
    )

    h = describe(df)
    if not h.loc[h["product"].isin(STOCKS), "closed"].any():  # nothing to filter (and maybe no in-sample to fit on)
        return fair_frame(h, fair_value_frame(df))
    return pd.concat(filtered_fairs({k: describe(v) for k, v in split_halves(df).items()}).values())


def round3_ceilings(half: pd.DataFrame, bot_half: pd.DataFrame, fair: pd.DataFrame) -> tuple[dict, dict[str, float]]:
    """One Half's Ceilings per (product, tactic) in ticks (ticket 05, Open ticks, rebuilt NAV) and Feasible Ceiling
    per product: the new maximum, every tick, against fair (round3_fair's slice for this Half: NAV at the Filtered
    price on Closed ticks), Takes and Quotes after book priority (filtered-price ticket 07's ceiling under the
    estimator, which Edge is measured against too)."""
    from trading.rounds.round_3.analysis import (
        describe,
        fair_value_frame,
        feasible_ceiling,
        half_ceilings,
        half_chances,
    )

    h, fv = describe(half), fair_value_frame(half)
    ceil = half_ceilings(h, bot_half, fv).query("candidate == 'rebuilt' and not closed")
    ch = half_chances(h, bot_half, fair, fv)
    feas = {str(p): feasible_ceiling(g.query("kind != 'Quote'"))[0] for p, g in ch.groupby("name")}
    return ceil.pivot_table(index=["name", "tactic"], values="ticks", aggfunc="sum")["ticks"].to_dict(), feas


def product_capture(attribution: pd.DataFrame, ceilings: dict, feasible: dict[str, float]) -> pd.DataFrame:
    """Edge per (product, tactic) against its tactic's Ceiling (Quotes: market making, Takes: taking; ceilings:
    (product, tactic) -> ticks) and against the product's Feasible Ceiling, plus a (product, "all")
    row: the product's whole Edge against its Feasible Ceiling (no tactic Ceiling: they double count)."""
    ceil, edge = ceilings, attribution["edge"].to_dict()
    rows = {}
    for p in sorted(set(feasible) | {p for p, _ in edge}):  # a tactic with no Fills reports 0%
        for t, c in CEILING.items():
            rows[p, t] = (edge.get((p, t), 0.0), ceil.get((p, c), 0.0), feasible.get(p, 0.0))
        rows[p, "all"] = (sum(e for (q, _), e in edge.items() if q == p), np.nan, feasible.get(p, 0.0))
    out = pd.DataFrame(list(rows.values()), columns=["edge", "ceiling", "feasible"])
    out.index = pd.MultiIndex.from_tuples(list(rows), names=["product", "tactic"])
    out["capture"] = out["edge"] / out["ceiling"].where(out["ceiling"] > 0)  # no Ceiling: NaN
    out["feasible_capture"] = out["edge"] / out["feasible"].where(out["feasible"] > 0)
    return out


ASK_SIDE = {("Quote", "SELL"), ("Take", "BUY")}  # the FC's sell side: a Clear on the ask Takes it, then Quotes a sell


def round4_fair(half: pd.DataFrame) -> pd.DataFrame:
    """One Half's Option Fair value per tick (index timestamp, a column per Option): the Bachelier digital on Spot's
    Mid at t (ticket 04), from this Half's ticks only. Spot and ticks without one (pre-σ, pre-listing, post-Expiry)
    are absent, so they fall back to the Mid."""
    from trading.rounds.round_4.analysis import describe, fair_value_frame

    return fair_value_frame(describe(half)).pivot(index="timestamp", columns="product", values="fv")


def round4_feasible(half: pd.DataFrame, bot_half: pd.DataFrame, limit: int) -> dict:
    """One Half's Feasible Ceiling against Fair value per (Option, book side "ask" / "bid") at limit (ticket 06:
    Live ticks with a Fair value, from flat at listing). shortcut: no Spot FC until ticket 08 builds one."""
    from trading.rounds.round_4.analysis import describe, level_ticks

    return feasible_by_side(level_ticks(describe(half), bot_half), limit)


def feasible_by_side(t: pd.DataFrame, limit: int) -> dict:
    """Feasible Ceiling against Fair value (column fv) per (Option, book side) on level_ticks rows. by_level's first
    row is the sell side (our sell Quotes and the asks a Clear takes first): "ask"; the second "bid"."""
    from trading.rounds.round_4.analysis import feasible_ceiling

    out = {}
    for p, g in t.groupby("product"):
        ask, bid = feasible_ceiling(g.assign(ref=g["fv"]), limit)["by_level"].sum(axis=1)
        out[str(p), "ask"], out[str(p), "bid"] = float(ask), float(bid)
    return out


def round4_capture(fills: pd.DataFrame, feasible: dict, fair: pd.DataFrame, products=()) -> pd.DataFrame:
    """Lots, Edge and mark term per product (Options also pooled as "options") and tactic (Take, Quote), book side
    and "all" (every product in products, fills or feasible), with Edge against the Feasible Ceiling (feasible:
    (Option, "ask" / "bid") -> FC). The ask side is our Quote sells and Take buys, as the FC counts it; NaN capture
    where there is no FC (Spot) or it is 0. An Option Fill on a tick with no Fair value in fair (round4_fair: before
    σ exists) was measured against the Mid and the FC has no such tick, so it goes to its own "no_fair" row only."""
    cols = ["lots", "edge", "mark"]
    book = ["ask" if k in ASK_SIDE else "bid" for k in zip(fills["tactic"], fills["side"], strict=True)]
    known = set(fair.stack().dropna().index)
    opt = fills["product"].str.startswith("option").to_numpy(dtype=bool)
    no_fair = opt & np.array([k not in known for k in zip(fills["timestamp"], fills["product"], strict=True)], bool)
    f = fills.assign(book=book, all=np.where(no_fair, "no_fair", "all"))
    f = pd.concat([f, f[opt].assign(product="options")])
    feas = dict(feasible)
    for side in ("ask", "bid"):
        feas["options", side] = sum(v for (_, s), v in feasible.items() if s == side)
    for p in {p for p, _ in feas}:
        feas[p, "all"] = feas[p, "ask"] + feas[p, "bid"]
    fv = f[f["all"] == "all"]
    parts = [pd.DataFrame(fv.groupby(["product", k])[cols].sum()) for k in ("tactic", "book")]
    parts.append(pd.DataFrame(f.groupby(["product", "all"])[cols].sum()))
    products = sorted({p for p, _ in feas} | set(f["product"]) | set(products))
    index = pd.MultiIndex.from_product([products, [*CEILING, "ask", "bid", "all", "no_fair"]], names=["product", "row"])
    out = pd.concat([x.set_axis(x.index.set_names(["product", "row"])) for x in parts]).reindex(index, fill_value=0.0)
    out["feasible"] = pd.Series([feas.get(i, np.nan) for i in out.index], index=out.index)
    out["feasible_capture"] = out["edge"] / out["feasible"].where(out["feasible"] > 0)
    return out


BLOCK = 50  # ticks per Inventory PnL block: about 50 blocks a Half, against 5 Options


def option_metrics(trace: pd.DataFrame, block: int = BLOCK) -> dict:
    """One Half's risk figures from a traced run. The Half's Options are those with a Mid strictly between 0 and 100
    on some tick (Live: not pre-listing 0, not settled 0 or 100). Description only (5 or so samples): PnL per Option,
    its sd (ddof 1) and the worst Option, which also covers Settlement swings (one block each, at Expiry).
    The measures, per group ("options": every Option product; "spot": the rest), over whole blocks of ticks: the sd
    (ddof 1) of Inventory PnL (Position before each tick x that tick's Mid change, as run_section's) and the 5th
    percentile of PnL (each tick's change in cash + Position x Mid); with the group's PnL. Also mean |Position|."""
    opt = trace["product"].str.startswith("option")
    live = sorted(trace.loc[opt & (trace["mid"] > 0) & (trace["mid"] < 100), "product"].unique())
    total = pnl_split(trace)["total"].to_dict()
    pnl = {str(p): float(total[p]) for p in live}
    worst = min(pnl, key=lambda p: pnl[p])
    t = trace.sort_values(["product", "timestamp"])
    g = t.groupby("product")
    inv = (g["position"].shift(fill_value=0) * g["mid"].diff().fillna(0)).to_numpy()
    value = t["cash"] + t["position"] * t["mid"]
    step = value.groupby(t["product"]).diff().fillna(value).to_numpy()  # the first tick's change is from empty
    tick = pd.factorize(t["timestamp"], sort=True)[0]
    n = len(set(tick)) // block
    whole = tick < n * block  # a part block at the end is left out
    o = t["product"].str.startswith("option").to_numpy()
    groups = {}
    for k, m in (("options", o), ("spot", ~o)):
        sums = {x: np.bincount(tick[whole & m] // block, v[whole & m], n) for x, v in (("inv", inv), ("pnl", step))}
        groups[k] = {
            "pnl": float(step[m].sum()),
            "inventory_block_sd": float(np.std(sums["inv"], ddof=1)),
            "block_pnl_p5": float(np.percentile(sums["pnl"], 5)),
        }
    absq, prods = trace["position"].abs().to_numpy(), trace["product"].to_numpy()
    return {
        "option_pnl": {p: round(v, 2) for p, v in pnl.items()},
        "option_pnl_sd": float(np.std(list(pnl.values()), ddof=1)),
        "worst_option": [worst, pnl[worst]],
        **groups,
        "mean_abs_position": {str(p): round(float(absq[prods == p].mean()), 2) for p in sorted(set(prods))},
    }


EDGE_CAP = 0.01  # CLAUDE.md rule: Option Edge given up under 1% of the base's (Miles: 1-2%; Round 2 used 4%)
PNL_GIVE = 0.01  # Miles's rule: under 1% of the Options' held-out PnL given up, for a block sd lower in both Halves


def keep_rules(base: dict, variant: dict) -> dict:
    """Both keep-rule verdicts for a risk-control variant against its base, per group and overall. Each: Half
    ("in_sample", "held_out") -> option_edge and per group ("options", "spot") pnl, inventory_block_sd and
    block_pnl_p5 (option_metrics). A group whose figures are unchanged in both Halves is "unchanged" and not judged;
    a rule keeps the variant if every changed group passes it (and one changed).
    claude_md: in each Half the cost is within the cap (Options: Option Edge given up under EDGE_CAP; Spot: its PnL
    does not fall) and the block PnL 5th percentile rises; held-out the block sd is also lower.
    miles: the group's held-out PnL rises, or its block sd is lower in both Halves ("clearly lower": consistent, not
    a threshold) for a held-out PnL fall under PNL_GIVE (Options) or no fall (Spot)."""

    def verdicts(k: str) -> dict:
        def sd_down(h: str) -> bool:
            return variant[h][k]["inventory_block_sd"] < base[h][k]["inventory_block_sd"]

        def picks(h: str) -> bool:
            b, v = base[h], variant[h]
            if k == "options":
                cost_ok = b["option_edge"] - v["option_edge"] < EDGE_CAP * abs(b["option_edge"])
            else:
                cost_ok = v[k]["pnl"] >= b[k]["pnl"]
            return cost_ok and v[k]["block_pnl_p5"] > b[k]["block_pnl_p5"]

        b, v = base["held_out"][k]["pnl"], variant["held_out"][k]["pnl"]
        give = PNL_GIVE * abs(b) if k == "options" else 0.0
        claude = picks("in_sample") and picks("held_out") and sd_down("held_out")
        miles = v > b or (b - v <= give and sd_down("in_sample") and sd_down("held_out"))
        return {"claude_md": bool(claude), "miles": bool(miles)}

    by_group = {
        k: verdicts(k) if any(base[h][k] != variant[h][k] for h in base) else "unchanged" for k in ("options", "spot")
    }
    judged = [v for v in by_group.values() if isinstance(v, dict)]
    return {r: bool(judged) and all(v[r] for v in judged) for r in ("claude_md", "miles")} | {"by_group": by_group}


def attribution_json(
    r: dict,
    half: pd.DataFrame,
    bot_half: pd.DataFrame,
    fair: pd.DataFrame | None = None,
    round4_limit: int | None = None,
) -> dict:
    """One Half's attribution as JSON: Edge, mark term and capture % per Pair (or product) and tactic, Inventory PnL
    per currency (or product), Limit-blocked and book-priority Lots and Edge per Pair (or product) and side.
    FX rounds use Round 2's Ceilings; normal rounds Round 3's Ceilings and Feasible Ceiling against fair; Round 4
    (round4_limit set) the Option Feasible Ceiling at that limit, per tactic, book side and all, Options pooled."""
    if round4_limit is not None:
        assert fair is not None, "Round 4 attribution needs round4_fair"
        feasible = round4_feasible(half, bot_half, round4_limit)
        cap = round4_capture(r["fills"], feasible, fair, half["product"].unique())
    elif "edge" in r["attribution"]:
        assert fair is not None, "Round 3 attribution needs round3_fair"
        cap = product_capture(r["attribution"], *round3_ceilings(half, bot_half, fair))
        cap = cap.join(r["attribution"][["lots", "mark"]])
    else:
        # shortcut: Round 2's analysis builds the Ceilings; a later FX round with other Pairs needs its own
        from trading.rounds.round_2.analysis import describe, half_ceilings

        pairs = sorted(half["product"].unique())
        chosen = {p: "Cross rate" if p in CROSS_FAIR else "Mid" for p in pairs}  # the attribution's Fair value
        cap = capture(r["attribution"], half_ceilings(describe(half), bot_half, pairs, chosen))
        cap = cap.join(r["attribution"][["lots", "mark_usd"]])

    def rows(df: pd.DataFrame) -> dict:
        recs = df.to_dict("records")
        return {
            "/".join(i): {c: round(float(x), 4) for c, x in v.items() if pd.notna(x)}
            for i, v in zip(df.index.tolist(), recs, strict=True)
        }

    unfilled = {k: r[k] for k in ("limit_blocked", "priority")}
    if round4_limit is not None:  # Options also pooled per side
        for k, v in unfilled.items():
            pooled = v[v.index.get_level_values(0).str.startswith("option")].groupby(level="side").sum()
            unfilled[k] = pd.concat([v, pd.concat({"options": pooled})])
    return {
        "edge_and_capture": rows(cap),
        "inventory": {c: round(v, 2) for c, v in r["inventory"].items()},
        "limit_blocked": rows(unfilled["limit_blocked"]),
        "priority": rows(unfilled["priority"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--round", type=int, required=True, help="N in vendor/dufs-sim/Data/Round_N.csv")
    parser.add_argument("--algo", type=Path, required=True, help="file defining class Trader")
    parser.add_argument("--fx", action="store_true", help="FX round: currency Balances, USD PnL, FX limits")
    parser.add_argument("--limit", type=int, default=POSITION_LIMIT, help="normal-round position limit per product")
    parser.add_argument("--attribution", action="store_true", help="add each Half's attribution (FX, Round 3 or 4)")
    args = parser.parse_args()
    if args.fx and args.limit != POSITION_LIMIT:
        parser.error("--limit is for normal rounds; FX rounds use the simulator's FX limit")
    if args.attribution and not args.fx and args.round not in (3, 4):
        parser.error("normal-round attribution has Fair value and Ceilings for Rounds 3 and 4 only")

    name = f"Round_{args.round}"
    df = pd.read_csv(SIM / "Data" / f"{name}.csv")
    bots = build_book_index(pd.read_csv(SIM / "Data" / f"{name}_bots.csv"), levels=1)
    book, products = build_book_index(df), df["product"].unique().tolist()
    ts = sorted(df["timestamp"].unique())
    mid = (len(ts) + 1) // 2  # Round 4 has 4999 ticks: in-sample 1-2500 ends with option_005's Expiry
    halves = {"in_sample": ts[:mid], "held_out": ts[mid:]}
    bot_df = pd.read_csv(SIM / "Data" / f"{name}_bots.csv")
    route = args.attribution and not args.fx  # Rounds 3 and 4: Edge against their Fair value
    if route and args.round == 4:  # each Half's own Fair value: no statistic crosses the boundary
        fair = {k: round4_fair(df.query(f"{v[0]} <= timestamp <= {v[-1]}")) for k, v in halves.items()}
    else:
        whole = round3_fair(df) if route else None  # one causal filter over both Halves, fitted on in-sample
        fair = {k: whole.loc[v[0] : v[-1]] if whole is not None else None for k, v in halves.items()}
    runs = {
        k: run_section(
            args.algo, book, bots, products, v, fx=args.fx, attribution=args.attribution, fair=fair[k], limit=args.limit
        )
        for k, v in halves.items()
    }
    if args.attribution:
        for k, v in halves.items():
            r = runs[k]
            parts = {x: r.pop(x) for x in ("fills", "attribution", "inventory", "limit_blocked", "priority")}
            r["attribution"] = attribution_json(
                parts,
                df.query(f"{v[0]} <= timestamp <= {v[-1]}"),
                bot_df.query(f"{v[0]} <= timestamp <= {v[-1]}"),
                fair[k],
                args.limit if args.round == 4 and not args.fx else None,
            )
    report = {"round": args.round} | runs
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
