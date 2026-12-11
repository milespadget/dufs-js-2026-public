"""Round 3 (ETF) analysis: split into Halves first, then describe each product per Half.

Copied from Round 2's analysis and edited for ETFs (spec decision: copy, don't refactor): USD conversion,
Cross rates, triangles and pip binning are gone; prices are plain ticks.
Run: just analyse 3. Prints tables, saves figures/ beside this file, rewrites the generated block in notes.md.
Closed Stock ticks (frozen prices, volume 0) are shaded on plots and masked out of the distributions, book levels
and dynamics; the Fair value section (ticket 03) reports them.
"""

from dataclasses import dataclass, replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import norm

from trading.bench import bot_orders_from_index, build_book_index, import_trader, orders_from_index
from trading.common.bots import bot_sides
from trading.common.fills import markouts, quote_fills
from trading.common.findings import Findings, holds
from trading.common.stats import adf, autocorr, fisher_g, hurst, ols, step_counts, variance_ratio

HERE = Path(__file__).parent
DATA = HERE.parents[2] / "vendor" / "dufs-sim" / "Data" / "Round_3.csv"
BOTS = DATA.with_name("Round_3_bots.csv")


STOCKS = ("ANT", "GOOG", "NVDA")
WEIGHTS = {"ETF_AI_TRIO": {"ANT": 1, "GOOG": 1, "NVDA": 1}, "ETF_NVDA_PLUS": {"ANT": 1, "GOOG": 1, "NVDA": 2}}
ALPHA = 0.1  # smoothed-Mid candidate: exponential weight on the current Mid (a candidate, not tuned)


def _mid(book: dict) -> float:
    return (max(book["BUY"]) + min(book["SELL"])) / 2


def fair_value(books: dict, last: dict | None = None) -> dict:
    """One tick's five books -> Closed flag per Stock; per ETF the NAV under each Fair value candidate and the Premium.

    stale: Closed Stocks at their frozen Mid. rebuilt: Closed Stocks solved from the ETFs and open Stocks
    (NaN when ANT and GOOG are both Closed: equal weights in both ETFs, so they can't be separated).
    smoothed: the ETF's own Mid, exponentially smoothed over past ticks; `last` is the previous tick's
    smoothed Mids in this Half (None on the Half's first tick).
    """
    mid = {p: _mid(b) for p, b in books.items()}
    closed = {s: all(v == 0 for side in ("BUY", "SELL") for v in books[s][side].values()) for s in STOCKS}
    value = dict(mid)
    if closed["NVDA"]:
        value["NVDA"] = mid["ETF_NVDA_PLUS"] - mid["ETF_AI_TRIO"]  # PLUS - TRIO = 1 NVDA
    for s, other in (("ANT", "GOOG"), ("GOOG", "ANT")):
        if closed[s]:
            value[s] = mid["ETF_AI_TRIO"] - value["NVDA"] - mid[other] if not closed[other] else np.nan
    nav = {etf: {"stale": sum(w * mid[s] for s, w in ws.items())} for etf, ws in WEIGHTS.items()}
    for etf, ws in WEIGHTS.items():
        nav[etf]["rebuilt"] = sum(w * value[s] for s, w in ws.items())
        prev = mid[etf] if last is None else last[etf]
        nav[etf]["smoothed"] = ALPHA * mid[etf] + (1 - ALPHA) * prev
    premium = {etf: {k: mid[etf] - v for k, v in n.items()} for etf, n in nav.items()}
    return {"closed": closed, "nav": nav, "premium": premium, "stock": {s: value[s] for s in STOCKS}}


def fair_value_frame(half: pd.DataFrame) -> pd.DataFrame:
    """fair_value on every tick of one Half, smoothing restarted at the Half's first tick; one row per timestamp."""
    rows, last = {}, None
    for ts, g in half.groupby("timestamp"):
        books = {
            r["product"]: {
                side: {r[f"{pre}_price_{k}"]: r[f"{pre}_volume_{k}"] for k in (1, 2, 3)}
                for side, pre in (("BUY", "bid"), ("SELL", "ask"))
            }
            for r in g.to_dict("records")
        }
        got = fair_value(books, last)
        last = {etf: n["smoothed"] for etf, n in got["nav"].items()}
        row = {f"{s} closed": got["closed"][s] for s in STOCKS}
        row |= {f"{s} mid": _mid(books[s]) for s in STOCKS} | {f"{s} rebuilt": v for s, v in got["stock"].items()}
        row |= {f"{etf} {c}": v for etf, p in got["premium"].items() for c, v in p.items()}
        rows[ts] = row
    return pd.DataFrame.from_dict(rows, orient="index")


CANDIDATES = ("stale", "rebuilt", "smoothed", "filtered")  # filtered: main adds it to fv from filtered_fairs
LIMIT = 40  # per product, all five (round doc)
REL = "PLUS vs TRIO + NVDA"


def _edges(side: dict, f: float) -> tuple[np.ndarray, np.ndarray]:
    """Per-unit Edge against Fair value f of trading into a side's resting orders, best first: (BUY, SELL) sides.

    Selling into a resting buy at p earns p - f; buying from a resting sell earns f - p.
    """
    out = []
    for name, sign in (("BUY", 1), ("SELL", -1)):
        p = np.array(list(side[name]), dtype=float)
        v = np.array(list(side[name].values()), dtype=int)
        out.append(np.sort(np.repeat(sign * (p - f), v))[::-1])
    return out[0], out[1]


def _capped(edges: np.ndarray, limit: float) -> tuple[float, float, float]:
    """Positive-Edge units, best first, within limit: (ticks at the limit, units at the limit, ticks with no limit)."""
    pos = edges[edges > 0]
    return float(pos[: int(min(limit, len(pos)))].sum()), float(min(limit, len(pos))), float(pos.sum())


def _hedged(books: dict, legs: dict, limit: int) -> tuple[float, float, float]:
    """Hedged Takes at displayed prices, one unit at a time while a unit still profits: (ticks, units, uncapped).

    legs: product -> units per unit traded, + bought at the asks, - sold into the bids. Units stop at the first
    one that does not profit, at the thinnest leg's volume, and (at the limit) where any leg would pass `limit`.
    """
    cash = []  # per leg, the cash of each successive unit of the whole trade, best first
    for p, w in legs.items():
        side = books[p]["SELL" if w > 0 else "BUY"]
        px = np.sort(np.repeat(np.array(list(side), dtype=float), np.array(list(side.values()), dtype=int)))
        px = px if w > 0 else px[::-1]
        n = len(px) // abs(w)
        cash.append(-np.sign(w) * px[: n * abs(w)].reshape(n, abs(w)).sum(axis=1))
    n = min(len(c) for c in cash)
    profit = np.sum([c[:n] for c in cash], axis=0)
    k = int(np.argmin(profit > 0)) if (profit <= 0).any() else n  # profit per unit falls as levels deepen
    cap = min(k, min(limit // abs(w) for w in legs.values()))
    return float(profit[:cap].sum()), float(cap), float(profit[:k].sum())


def tick_ceiling(
    books: dict, bots: dict, fair: dict, fair_next: dict | None = None, limit: int = LIMIT, mark: dict | None = None
) -> pd.DataFrame:
    """One tick's Ceiling per product and tactic, in ticks of Edge (columns name, tactic, ticks, units, uncapped).

    books / bots: product -> {"BUY": {price: volume}, "SELL": {...}} as the simulator builds them (a Closed Stock's
    volume is 0, so it adds nothing); fair: product -> Fair value. uncapped = ticks with no limit.
    Market making: each Bot order filled at its own price; taking: every displayed level better than Fair value.
    Both count positive Edge only, best first, at most `limit` units per side.
    Directional: |fair_next - fair| x limit, 0 without fair_next (a Half's last tick); scale only.
    Basket arbitrage (per ETF) and PLUS vs TRIO + NVDA: hedged Takes at displayed prices (_hedged), no Fair value;
    the crossed Stock spreads are the Hedge cost, already netted. Each leg within the limit (NVDA caps PLUS at 20).
    shortcut: the limit applies within the tick from a flat Position; Positions carried across ticks are the
    Feasible Ceiling's job (ticket 06).
    mark: product -> price; taking rows add `marked`, the same units valued at that price instead of Fair value.
    """
    rows = []
    for prod, f in fair.items():
        for tactic, side in (("market making", bots[prod]), ("taking", books[prod])):
            got = [_capped(e, limit) for e in _edges(side, f)]
            ticks, units, uncapped = (sum(x) for x in zip(*got, strict=True))
            rows.append(dict(name=prod, tactic=tactic, ticks=ticks, units=units, uncapped=uncapped))
            if mark and tactic == "taking":  # per unit p - m = (p - f) + (f - m) on bids we sell into; on asks m - p
                sides = zip(got, (1, -1), strict=True)  # = (f - p) - (f - m)
                rows[-1]["marked"] = sum(t + u * sign * (f - mark[prod]) for (t, u, _), sign in sides)
        move = abs(fair_next[prod] - f) * limit if fair_next else 0.0  # no limit is unbounded: uncapped NaN
        rows.append(dict(name=prod, tactic="directional", ticks=move, units=limit, uncapped=np.nan))
    for etf, ws in WEIGHTS.items():  # sell the ETF and buy its basket, or the reverse; units = ETF units
        got = [_hedged(books, {etf: sign} | {s: -sign * w for s, w in ws.items()}, limit) for sign in (1, -1)]
        ticks, units, uncapped = (sum(x) for x in zip(*got, strict=True))
        rows.append(dict(name=etf, tactic="basket arbitrage", ticks=ticks, units=units, uncapped=uncapped))
    rel = {"ETF_NVDA_PLUS": 1, "ETF_AI_TRIO": -1, "NVDA": -1}  # PLUS = TRIO + NVDA
    got = [_hedged(books, {p: sign * w for p, w in rel.items()}, limit) for sign in (1, -1)]
    ticks, units, uncapped = (sum(x) for x in zip(*got, strict=True))
    rows.append(dict(name="ETF_NVDA_PLUS", tactic=REL, ticks=ticks, units=units, uncapped=uncapped))
    return pd.DataFrame(rows)


def tick_chances(book: dict, bots: dict, f: float) -> pd.DataFrame:
    """One product's chances in one tick: columns kind, volume (+ we buy, - we sell), edge (per unit, against Fair
    value f) and order (rows sharing an order >= 0 are alternatives: one is taken; -1: independent).

    Take: every displayed level. Quote: each Bot order at its own price, all its volume (before book priority).
    Quote after priority: the simulator's Bot sweeps prices from its best, the market's volume before ours at each
    price, so a Quote at q keeps the Bot's volume less the market's at q or better. Candidates: the Bot's price and
    one tick inside each market level it reaches, never crossing the book. Splitting units over two prices never
    beats one, so each candidate holds all its volume and one candidate per Bot order is taken.
    shortcut: book priority uses the displayed book before our Takes, which would clear some of it first; fine
    while Bots rarely reach the touch (ticket 04).
    """
    rows, order = [], 0
    for side, sign in (("SELL", 1), ("BUY", -1)):  # a resting sell we buy from, a resting buy we sell into
        own = {x: v for x, v in book[side].items() if v > 0}
        rows += [("Take", sign * v, sign * (f - x), -1) for x, v in own.items()]
        opp = {x: v for x, v in book["BUY" if side == "SELL" else "SELL"].items() if v > 0}  # ahead of our Quote
        for p, v in bots[side].items():
            rows.append(("Quote", sign * v, sign * (f - p), -1))
            for q in {p} | {x + sign for x in opp if sign * (x - p) >= 0}:
                left = v - sum(u for x, u in opp.items() if sign * (x - q) >= 0)
                if left > 0 and all(sign * (q - x) < 0 for x in own):  # a Quote that crosses the book is a Take
                    rows.append(("Quote after priority", sign * left, sign * (f - q), order))
            order += 1
    return pd.DataFrame(rows, columns=["kind", "volume", "edge", "order"])


def _group_max(key: np.ndarray, val: np.ndarray, score: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    """Per key 0..n-1: the max of val (-inf where none) and the score of the row that attains it."""
    out, sc = np.full(n, -np.inf), np.zeros(n)
    i = np.lexsort((val, key))
    last = np.r_[key[i][1:] != key[i][:-1], True]  # the largest val of each key
    out[key[i][last]], sc[key[i][last]] = val[i][last], score[i][last]
    return out, sc


def _maxplus(a: tuple[np.ndarray, np.ndarray], b: tuple[np.ndarray, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """c[k] = max over i + j = k of a[i] + b[j]: the best of two sets of chances together, by units; with its score."""
    k = np.add.outer(np.arange(len(a[0])), np.arange(len(b[0]))).ravel()
    return _group_max(k, np.add.outer(a[0], b[0]).ravel(), np.add.outer(a[1], b[1]).ravel(), len(a[0]) + len(b[0]) - 1)


def _side_gain(
    vol: np.ndarray, edge: np.ndarray, order: np.ndarray, score: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Best Edge from k units on one side, k = 0.. : independent units best first, then one alternative per order;
    with the score of the units that give it."""
    free = order < 0
    units = np.repeat(edge[free], vol[free])
    by = np.argsort(-units, kind="stable")
    best = (np.r_[0.0, np.cumsum(units[by])], np.r_[0.0, np.cumsum(np.repeat(score[free], vol[free])[by])])
    for o in np.unique(order[~free]):
        alt, alt_sc = np.zeros(vol[order == o].max() + 1), np.zeros(vol[order == o].max() + 1)
        for v, e, sc in zip(vol[order == o], edge[order == o], score[order == o], strict=True):
            gain = np.arange(v + 1) * e
            better = gain > alt[: v + 1]
            alt[: v + 1] = np.where(better, gain, alt[: v + 1])
            alt_sc[: v + 1] = np.where(better, np.arange(v + 1) * sc, alt_sc[: v + 1])
        best = _maxplus(best, (alt, alt_sc))
    return best


def _tick_gain(
    vol: np.ndarray, edge: np.ndarray, order: np.ndarray, score: np.ndarray, limit: int
) -> tuple[np.ndarray, np.ndarray]:
    """Best Edge from one tick's positive-Edge chances for each net Position change d = -2 limit..2 limit (-inf where
    no mix nets to d), with that mix's score. Buys and sells may interleave within the tick, so only the end Position
    is bound."""
    cum = [_side_gain(np.abs(vol[s]), edge[s], order[s], score[s]) for s in (vol > 0, vol < 0)]
    d = np.subtract.outer(np.arange(len(cum[0][0])), np.arange(len(cum[1][0]))).ravel()
    keep = np.abs(d) <= 2 * limit
    gain, sc = (np.add.outer(cum[0][i], cum[1][i]).ravel()[keep] for i in (0, 1))
    return _group_max(d[keep] + 2 * limit, gain, sc, 4 * limit + 1)


def feasible_ceiling(chances: pd.DataFrame, limit: int = LIMIT) -> tuple[float, float]:
    """(Dynamic-programming optimum, greedy floor) of Edge over a sequence of chances on one product.

    chances: columns tick, volume (+ we buy, - we sell), edge (per unit, against Fair value), optional order (rows
    of one tick sharing an order >= 0 are alternatives: at most one is used), optional score (per unit, against
    another Fair value). Position stays an integer in -limit..+limit, carried tick to tick from 0. The optimum knows
    every tick's chances in advance; the greedy floor takes the best of each tick as it comes (every positive-Edge
    unit while there is room): no look-ahead across ticks, but it sees the whole tick, so it is causal only where a
    tick's chances are known before trading (Takes on the displayed book; not Quotes priced at a Bot's own price).
    Both always choose on edge; with a score column the totals of their chosen paths are reported in score instead
    (trade on one Fair value, score on another). Ties in edge go to an arbitrary one.
    """
    edged = chances.query("edge > 0 and volume != 0")
    order = edged["order"] if "order" in edged else pd.Series(-1, index=edged.index)
    score = edged["score"] if "score" in edged else edged["edge"]
    xs = np.arange(-limit, limit + 1)
    step = xs[None, :] - xs[:, None] + 2 * limit  # [from, to] -> index of d in _tick_gain
    value = np.where(xs == 0, 0.0, -np.inf)
    x, floor = limit, 0.0  # greedy Position as an index into xs
    path: list[tuple[np.ndarray, np.ndarray]] = []  # per tick: argmax from-state per to-state, and its score
    for _, g in edged.assign(order=order, score=score).groupby("tick", sort=True):
        vol, edge = g["volume"].to_numpy(dtype=int), g["edge"].to_numpy(dtype=float)
        gain, sc = _tick_gain(vol, edge, g["order"].to_numpy(dtype=int), g["score"].to_numpy(dtype=float), limit)
        total = value[:, None] + gain[step]
        frm = total.argmax(axis=0)
        path.append((frm, sc[step[frm, np.arange(len(xs))]]))
        value = total[frm, np.arange(len(xs))]
        j = int(np.argmax(gain[step[x]]))
        floor, x = floor + float(sc[step[x, j]]), j
    best, to = float(value.max()), int(np.argmax(value))
    if "score" not in chances:
        return best, floor
    scored = 0.0
    for frm, sc in reversed(path):
        scored, to = scored + float(sc[to]), int(frm[to])
    return scored, floor


def _lags(x: pd.Series, first: int, p: int) -> np.ndarray:
    return pd.concat([x.shift(k) for k in range(first, first + p)], axis=1).to_numpy(dtype=float)


def ar_fit(x: pd.Series, p: int) -> np.ndarray:
    """OLS AR(p) with an intercept on a masked series: [c, phi_1..phi_p]; rows with any NaN (a gap) dropped."""
    X, y = _lags(x, 1, p), x.to_numpy(dtype=float)
    ok = ~np.isnan(X).any(axis=1) & ~np.isnan(y)
    return np.linalg.lstsq(np.c_[np.ones(ok.sum()), X[ok]], y[ok], rcond=None)[0]


def ar_forecast(x: pd.Series, coef: np.ndarray) -> pd.Series:
    """Forecast of x one tick ahead, made at each tick from it and the p - 1 before; NaN where any is masked."""
    return pd.Series(coef[0] + _lags(x, 0, len(coef) - 1) @ coef[1:], index=x.index)


def _windows(closed: np.ndarray) -> list[tuple[int, int]]:
    """Runs of True as (first, last) index."""
    edges = np.flatnonzero(np.diff(np.r_[0, closed.astype(int), 0]))
    return [(int(i), int(j)) for i, j in zip(edges[::2], edges[1::2] - 1, strict=True)]


def closed_section(fvs: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], findings: Findings) -> list[str]:
    """Closed windows, Bots on Closed Stocks, reopening vs the ETF-implied value, and the Fair value candidates."""
    lines = [
        "### Closed Stocks",
        "",
        "Closed = zero volume at every level on both sides (the rule, never tick ranges). Windows end at the Half's",
        "edge. last open Mid = the Mid on the tick before the window (blank at a Half's first tick); reopen Mid = the",
        "first tick after it. implied = the rebuilt Stock value (from the ETFs and open Stocks) on the window's last",
        "tick. jump = reopen - last open (or frozen when blank); miss = reopen - implied.",
        "",
        "| Stock | Half | start | end | length | last open Mid | frozen Mid | reopen Mid | implied | jump | miss |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in STOCKS:
        for name, fv in fvs.items():
            c = fv[f"{s} closed"].to_numpy()
            ts, mid, imp = fv.index.to_numpy(), fv[f"{s} mid"].to_numpy(), fv[f"{s} rebuilt"].to_numpy()
            for i, j in _windows(c):
                after = mid[j + 1] if j + 1 < len(c) else np.nan
                base = mid[i - 1] if i > 0 else mid[i]
                before = f"{base:g}" if i > 0 else ""
                lines.append(
                    f"| {s} | {name} | {ts[i] // 100} | {ts[j] // 100} | {j - i + 1} | {before} | {mid[i]:g} | "
                    f"{after:g} | {imp[j]:g} | {after - base:+g} | {after - imp[j]:+g} |"
                )
    both = {name: int(np.sum(fv["ANT closed"].to_numpy() & fv["GOOG closed"].to_numpy())) for name, fv in fvs.items()}
    lines += ["", "ANT and GOOG Closed together (rebuilt NAV unknown): "]
    lines[-1] += ", ".join(f"{n} {k} ticks of {len(fvs[n])}" for n, k in both.items()) + "."

    lines += [
        "",
        "Bots on Closed Stocks (Bot rows on a Closed tick with size > 0 on either side; prices and sizes of those):",
        "",
        "| Stock | Half | Closed ticks | Bot rows with size > 0 | bid prices | ask prices | sizes |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in STOCKS:
        for name, fv in fvs.items():
            b = bots[name].query("product == @s").set_index("timestamp")
            b = b.loc[fv[f"{s} closed"].reindex(b.index, fill_value=False).to_numpy(dtype=bool)]
            t = b.loc[((b["bid_volume_1"] > 0) | (b["ask_volume_1"] > 0)).to_numpy()]
            rng = lambda x: f"{np.min(x):g}-{np.max(x):g}" if len(x) else "-"  # noqa: E731
            sizes = t[["bid_volume_1", "ask_volume_1"]].to_numpy().ravel()
            lines.append(
                f"| {s} | {name} | {len(b)} | {len(t)} | {rng(t['bid_price_1'])} | {rng(t['ask_price_1'])} | "
                f"{rng(sizes)} |"
            )

    lines += [
        "",
        "### Fair value candidates",
        "",
        "Premium = ETF Mid - NAV, per candidate: stale (Closed Stock at its frozen Mid), rebuilt (Closed Stock solved",
        f"from the ETFs and open Stocks), smoothed (the ETF's own Mid, exponential weight {ALPHA} on the current tick,",
        "restarted each Half), filtered (Closed Stock at its Filtered price: in-sample fit, frozen; ticket 07).",
        "Open = every Stock open; Closed = any Stock Closed. On Open ticks stale = rebuilt = filtered.",
        "When TRIO solves the Closed Stock its rebuilt Premium is 0 by construction. mean = constant offset;",
        "integer = share of Premiums that are whole ticks; unknown = ticks where rebuilt is NaN.",
        "",
        "| ETF | Half | ticks | candidate | n | unknown | mean | sd | integer | p1 | p50 | p99 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    offset: dict[str, dict[str, tuple[float, float]]] = {etf: {} for etf in WEIGHTS}
    for etf in WEIGHTS:
        for name, fv in fvs.items():
            any_closed = fv[[f"{s} closed" for s in STOCKS]].any(axis=1)
            for label, mask in (("Open", ~any_closed), ("Closed", any_closed), ("all", any_closed | True)):
                for cand in CANDIDATES:
                    x = fv.loc[mask, f"{etf} {cand}"].to_numpy(dtype=float)
                    ok = x[~np.isnan(x)]
                    if not len(ok):
                        continue
                    q = np.percentile(ok, (1, 50, 99))
                    sd = ok.std(ddof=1) if len(ok) > 1 else np.nan
                    lines.append(
                        f"| {etf} | {name} | {label} | {cand} | {len(ok)} | {len(x) - len(ok)} | {ok.mean():+.3f} | "
                        f"{sd:.3f} | {np.mean(ok % 1 == 0):.3f} | {q[0]:+.1f} | {q[1]:+.1f} | {q[2]:+.1f} |"
                    )
                    if label == "Open" and cand == "stale":
                        offset[etf][name] = (float(ok.mean()), float(ok.mean() / (sd / np.sqrt(len(ok)))))
        # t assumes independent ticks; the Premium's autocorrelation (ticket 05) would shrink it
        findings.record(f"{etf} constant offset Mid - NAV (Open ticks)", offset[etf]["in_sample"],
                        offset[etf]["held_out"])  # fmt: skip
    return lines + [""]


def split_halves(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Bench's definition: first half of the round's timestamps is in-sample, the rest held-out."""
    ts = sorted(df["timestamp"].unique())
    cut = ts[len(ts) // 2]
    return {"in_sample": df.query(f"timestamp < {cut}"), "held_out": df.query(f"timestamp >= {cut}")}


def describe(half: pd.DataFrame) -> pd.DataFrame:
    """Per-product Mid, spread and Mid change, computed within this Half only (first change is NaN)."""
    half = half.sort_values(["product", "timestamp"])
    half["mid"] = (half["bid_price_1"] + half["ask_price_1"]) / 2
    half["spread"] = half["ask_price_1"] - half["bid_price_1"]
    vol = [f"{side}_volume_{k}" for side in ("bid", "ask") for k in (1, 2, 3)]
    half["closed"] = (half[vol] == 0).all(axis=1)
    # a change touching a Closed tick is NaN: frozen prices and the reopening jump are not Mid changes
    half["dmid"] = half["mid"].where(~half["closed"]).groupby(half["product"]).diff()
    return half


def book_levels_table(halves: dict[str, pd.DataFrame], products: list[str]) -> list[str]:
    """Level gaps, distance of the best level from Mid, and volume per level; departures from the usual (modal) gap."""
    lines = [
        "### Book levels",
        "",
        "Gap k = |price at level k - price at level k+1| in ticks, per side; usual gap = the most common gap 1 and",
        "gap 2 over the product's Half. Departure = gap 1 or gap 2 differs from the usual gap on that tick.",
        "Distance = |best level - Mid| (not an Offset: no Quote). Closed Stock ticks are left out.",
        "",
        "| product | Half | side | usual gap | departure share | gap 1 range | gap 2 range | usual distance "
        "| distance share | distance range | vol L1 | vol L2 | vol L3 | depth (3 levels) |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    worst_dep, worst_off = 0.0, 1.0
    for prod in products:
        for name, half in halves.items():
            p = half.query("product == @prod and not closed")
            for side in ("bid", "ask"):
                px = [p[f"{side}_price_{k}"].to_numpy(dtype=float) for k in (1, 2, 3)]
                g1, g2 = np.abs(px[0] - px[1]), np.abs(px[1] - px[2])
                usual = pd.Series(np.r_[g1, g2]).mode()[0]
                dep = (g1 != usual) | (g2 != usual)
                off = np.abs(px[0] - p["mid"].to_numpy(dtype=float))
                usual_off = pd.Series(off).mode()[0]
                worst_dep, worst_off = max(worst_dep, dep.mean()), min(worst_off, np.mean(off == usual_off))
                vol = [p[f"{side}_volume_{k}"].to_numpy(dtype=float) for k in (1, 2, 3)]
                lines.append(
                    f"| {prod} | {name} | {side} | {usual:g} | {dep.mean():.3f} | {g1.min():g}-{g1.max():g} | "
                    f"{g2.min():g}-{g2.max():g} | {usual_off:g} | {np.mean(off == usual_off):.3f} | "
                    f"{off.min():g}-{off.max():g} | {vol[0].mean():.1f} | {vol[1].mean():.1f} | "
                    f"{vol[2].mean():.1f} | {np.sum(vol, axis=0).mean():.1f} |"
                )
    fixed = worst_dep == 0 and worst_off == 1
    return lines + [
        "",
        f"Council claim (fixed-offset ladder: levels 1 apart, best level a fixed distance from Mid): "
        f"{'holds' if fixed else 'fails'}; largest departure share {worst_dep:.3f}, smallest distance share "
        f"{worst_off:.3f} over every product, side and Half.",
        "",
    ]


def _band(ax, band: float) -> None:
    ax.axhline(band, ls="--", c="k", lw=0.7)
    ax.axhline(-band, ls="--", c="k", lw=0.7)


def dynamics(halves: dict[str, pd.DataFrame], products: list[str], findings: Findings, out: Path) -> list[str]:
    """Per product and Half: ACF, VR, ADF, Hurst, steps; Mid-change correlations across products."""
    L, HORIZONS = 20, [2, 5, 10, 20]
    res: dict[str, dict] = {}
    fig, axes = plt.subplots(len(products), 2, figsize=(14, 3 * len(products)))
    for col, (name, half) in enumerate(halves.items()):
        # Closed ticks masked to NaN; per-product dropna also keeps each Half blind (its first change is NaN).
        # Shortcut: dropping a Closed window joins the Mids either side of it, one false neighbour per window.
        lvl = half.assign(mid=half["mid"].where(~half["closed"])).pivot(
            index="timestamp", columns="product", values="mid"
        )
        d = lvl.diff()
        r = res[name] = {"d": d, "corr": d.corr()}
        for row, prod in enumerate(products):
            x = d[prod].dropna().to_numpy(dtype=float)
            level = lvl[prod].dropna().to_numpy(dtype=float)
            acf, band = autocorr(x, L)
            vr, z = variance_ratio(x, HORIZONS)
            up, down = int(np.sum(x > 0)), int(np.sum(x < 0))
            r[prod] = dict(
                updown=((up - down) / (up + down), (up - down) / np.sqrt(up + down)),
                acf=acf, vr=vr, z=z, adf=adf(level), hurst=hurst(level), steps=step_counts(x), n=len(x),
                mean=level.mean(), sd=level.std(ddof=1),
            )  # fmt: skip
            ax = axes[row, col]
            ax.bar(range(1, L + 1), acf)
            _band(ax, band)
            ax.set_title(f"{prod} {name}: autocorrelation of Mid changes")
        axes[-1, col].set_xlabel("lag k")
    fig.tight_layout()
    fig.savefig(out / "dynamics.png", dpi=110)
    plt.close(fig)

    ins, out_ = res["in_sample"], res["held_out"]
    lines = [
        "### Price dynamics",
        "",
        "| product | Half | mean Mid | sd Mid | VR(2,5,10,20) | z* | ADF coef | ADF t | ADF p | Hurst | lag-1 ACF |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for prod in products:
        for name, r in res.items():
            s = r[prod]
            g, t, p = s["adf"]
            vr = ", ".join(f"{v:.3f}" for v in s["vr"])
            zz = ", ".join(f"{v:.1f}" for v in s["z"])
            lines.append(f"| {prod} | {name} | {s['mean']:.1f} | {s['sd']:.1f} | {vr} | {zz} | ")
            lines[-1] += f"{g:.4f} | {t:.2f} | {p:.3g} | {s['hurst']:.3f} | {s['acf'][0]:+.3f} |"
        a, b = ins[prod], out_[prod]
        for k in range(L):
            findings.record(
                f"{prod} autocorrelation lag {k + 1}",
                (a["acf"][k], a["acf"][k] * np.sqrt(a["n"])),
                (b["acf"][k], b["acf"][k] * np.sqrt(b["n"])),
            )
        for i, q in enumerate(HORIZONS):
            findings.record(f"{prod} VR({q}) - 1", (a["vr"][i] - 1, a["z"][i]), (b["vr"][i] - 1, b["z"][i]))
        # ADF t is Dickey-Fuller, not normal: one-sided p as a normal quantile (p >= 0.5 -> 0)
        findings.record(
            f"{prod} ADF level coefficient (t = normal quantile of ADF p)",
            *((s["adf"][0], float(norm.ppf(min(s["adf"][2], 0.5)))) for s in (a, b)),
        )
        findings.record(f"{prod} all steps up/down symmetry", a["updown"], b["updown"])
        sa, sb = (s["steps"].set_index("size") for s in (a, b))
        for size in sorted(set(sa.index) | set(sb.index)):
            ea, eb = (
                (float(t.at[size, "effect"]), float(t.at[size, "z"])) if size in t.index else (np.nan, np.nan)
                for t in (sa, sb)
            )
            findings.record(f"{prod} step {size:g} up/down symmetry", ea, eb)

    lines += ["", "Correlation of Mid changes across products (t = r sqrt(n-2) / sqrt(1-r^2)):", ""]
    for name, r in res.items():
        lines += [f"{name}:", "", "| | " + " | ".join(products) + " |", "|---" * (len(products) + 1) + "|"]
        lines += [f"| {p} | " + " | ".join(f"{r['corr'].at[p, q]:+.3f}" for q in products) + " |" for p in products]
        lines.append("")
    for i, p in enumerate(products):
        for q in products[i + 1 :]:
            ra, rb = (float(r["corr"].at[p, q]) for r in (ins, out_))
            na, nb = (len(r["d"][[p, q]].dropna()) for r in (ins, out_))  # pairs where both changes exist
            findings.record(
                f"{p}/{q} Mid change correlation",
                *((rr, rr * np.sqrt((n - 2) / (1 - rr**2))) for rr, n in ((ra, na), (rb, nb))),
            )

    lines += ["Step sizes in ticks (up/down counts):", ""]
    for prod in products:
        for name, r in res.items():
            st = r[prod]["steps"]
            lines.append(f"- {prod} {name}: " + ", ".join(f"{t.size:g}: {t.up}/{t.down}" for t in st.itertuples()))
    lines += [
        "",
        "Figure: `figures/dynamics.png` (bands are +-1.96/sqrt(n)). Closed ticks masked; correlations pairwise.",
        "Hurst has no valid t (its lagged differences overlap), so it is shown but not counted as a test.",
        "",
    ]
    return lines


def plot(halves: dict[str, pd.DataFrame], prod: str, out: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14, 7), sharex="col", sharey="row")
    for col, (name, half) in enumerate(halves.items()):
        p = half.query("product == @prod")
        t = p["timestamp"] // 100
        # shade the Stock's own Closed ticks; on an ETF, ticks where any Stock is Closed
        shade = p["closed"] if prod in STOCKS else half.groupby("timestamp")["closed"].any().loc[p["timestamp"]]
        for ax in axes[:, col]:
            ax.fill_between(t, 0, 1, where=shade.to_numpy(), transform=ax.get_xaxis_transform(), color="0.85", lw=0)
        ax = axes[0, col]
        ax.plot(t, p["ask_price_1"], lw=0.5, label="best ask")
        ax.plot(t, p["bid_price_1"], lw=0.5, label="best bid")
        ax.plot(t, p["mid"], lw=0.5, color="k", label="Mid")
        ax.set_title(f"{prod} {name}")
        ax.legend(loc="upper right")
        axes[1, col].plot(t, p["spread"], lw=0.5)
        axes[1, col].set_xlabel("tick")
    axes[0, 0].set_ylabel("price (ticks)")
    axes[1, 0].set_ylabel("spread (ticks)")
    fig.tight_layout()
    fig.savefig(out / f"{prod}.png", dpi=110)
    plt.close(fig)


def _dist(shares: pd.Series, x: np.ndarray) -> str:
    """Share per value, or percentiles and the no-change share when there are too many values to list."""
    if len(shares) <= 20:
        return ", ".join(f"{k:+g}: {v:.3f}" for k, v in shares.items())
    q = (1, 5, 25, 50, 75, 95, 99)
    return ", ".join(f"p{k}: {v:+g}" for k, v in zip(q, np.percentile(x, q), strict=True)) + (
        f"; share 0: {np.mean(x == 0):.3f}"
    )


OFFSETS = range(1, 6)  # ticks from Mid: inside TRIO's 10-wide book up to its touch; past the 4-wide books' touch
HORIZONS = (1, 5, 10)


def fair_frame(half: pd.DataFrame, fv: pd.DataFrame) -> pd.DataFrame:
    """Fair value per tick (index timestamp, one column per product): Mid for Stocks, rebuilt NAV for ETFs."""
    mid = half.pivot(index="timestamp", columns="product", values="mid").sort_index()
    for etf in WEIGHTS:
        mid[etf] = mid[etf] - fv[f"{etf} rebuilt"].reindex(mid.index)  # NAV = Mid - Premium
    return mid


def _lookup(frame: pd.DataFrame, ts, prod) -> np.ndarray:
    return frame.to_numpy(dtype=float)[frame.index.get_indexer(ts), frame.columns.get_indexer(prod)]


def _mean_t(x: np.ndarray) -> tuple[float, float]:
    x = x[~np.isnan(x)]
    m = float(x.mean())
    with np.errstate(divide="ignore", invalid="ignore"):
        return m, float(np.float64(m) / (x.std(ddof=1) / np.sqrt(len(x))))


def bot_section(
    halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fairs: dict, findings: Findings
) -> list[str]:
    """Bot prices, sizes and sides per product and Half against Fair value and Mid; does a Bot cross the touch."""
    lines = [
        "### Bots against Fair value",
        "",
        "Fair value: Mid for Stocks, rebuilt NAV for ETFs. Of ticket 03's candidates, stale drifts on Closed ticks",
        "(Premium mean +19 in-sample, -12 held-out) and smoothed is the ETF's own past Mid. On Open ticks rebuilt =",
        "stale; on Closed ticks TRIO's rebuilt NAV is its own Mid (TRIO solves the Closed Stock), so TRIO's Edge FV",
        "there is Edge against its Mid. Edge FV = side x (Bot price - Fair value): the Edge a Quote at the Bot's own",
        "price would earn, positive when the Bot buys above or sells below Fair value. vs Mid = side x (Bot price -",
        "Mid). crosses = the Bot's price reaches the opposite best level (buy >= best ask, sell <= best bid). Sizes",
        "per order; zero-volume sides dropped.",
        "",
        "| product | side | Half | orders | size mean | size range | vs Mid mean | vs Mid range | Edge FV mean "
        "| Edge FV sd | Edge FV p1 | Edge FV p99 | share Edge FV > 0 | crosses share |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    frames = {}
    for name, half in halves.items():
        cols = ["product", "timestamp", "mid", "bid_price_1", "ask_price_1"]
        b = bot_sides(bots[name]).dropna(subset=["volume"]).merge(half[cols], on=["product", "timestamp"])
        s = np.where(b["side"] == "buy", 1, -1)
        b["fair"] = _lookup(fairs[name], b["timestamp"].to_numpy(), b["product"].to_numpy())
        b["vs_mid"] = s * (b["price"] - b["mid"])
        b["edge_fv"] = s * (b["price"] - b["fair"])
        b["crosses"] = np.where(s > 0, b["price"] >= b["ask_price_1"], b["price"] <= b["bid_price_1"])
        b["all_open"] = ~half.groupby("timestamp")["closed"].any().reindex(b["timestamp"]).to_numpy()
        frames[name] = b
    products = sorted(frames["in_sample"]["product"].unique())
    crosses = []
    for prod in products:
        for side in ("buy", "sell"):
            res = {}
            for name, b in frames.items():
                g = b.query("product == @prod and side == @side")
                e, v, vm = (g[c].to_numpy(dtype=float) for c in ("edge_fv", "volume", "vs_mid"))
                res[name] = _mean_t(e)
                crosses.append(g["crosses"].mean())
                q = np.percentile(e, (1, 99))
                lines.append(
                    f"| {prod} | {side} | {name} | {len(g)} | {v.mean():.2f} | {v.min():g}-{v.max():g} | "
                    f"{vm.mean():+.2f} | {vm.min():+g} to {vm.max():+g} | {e.mean():+.2f} | {e.std(ddof=1):.2f} | "
                    f"{q[0]:+.1f} | {q[1]:+.1f} | {np.mean(e > 0):.3f} | {g['crosses'].mean():.3f} |"
                )
            findings.record(f"{prod} Bot {side} Edge vs Fair value at its own price (mean per order)", *res.values())

    lo, hi = min(b["vs_mid"].min() for b in frames.values()), max(b["vs_mid"].max() for b in frames.values())
    lines += [
        "",
        f"Tolerance: Bot price - Mid (side-signed) stays within {lo:+g} to {hi:+g} over every product, side and Half;",
        f"crosses share per row {min(crosses):.3f} to {max(crosses):.3f}. Pooled over products, share per value:",
        "",
    ]
    for name, b in frames.items():
        d = b["vs_mid"].value_counts(normalize=True).sort_index()
        lines.append(f"- {name} vs Mid: " + ", ".join(f"{k:+g}: {v:.3f}" for k, v in d.items()))
    lines += [
        "",
        "Do ETF Bots price off NAV or off Mid? OLS of (Bot price - Mid) on (NAV - Mid) per ETF and side: slope 0 = the",
        "Bots ignore NAV, 1 = they move one for one with it. Open ticks only (on Closed ticks TRIO's NAV - Mid is 0).",
        "",
        "| ETF | side | Half | slope | t | n |",
        "|---|---|---|---|---|---|",
    ]
    for etf in WEIGHTS:
        for side in ("buy", "sell"):
            res = {}
            for name, b in frames.items():
                g = b.query("product == @etf and side == @side and all_open")
                x, y = (g["fair"] - g["mid"]).to_numpy(dtype=float), (g["price"] - g["mid"]).to_numpy(dtype=float)
                xc = x - x.mean()
                slope = float(xc @ (y - y.mean()) / (xc @ xc))
                resid = y - y.mean() - slope * xc
                se = float(np.sqrt(resid @ resid / (len(x) - 2) / (xc @ xc)))
                res[name] = (slope, slope / se)
                lines.append(f"| {etf} | {side} | {name} | {slope:+.4f} | {slope / se:.2f} | {len(x)} |")
            findings.record(f"{etf} Bot {side} price - Mid on NAV - Mid (OLS slope)", *res.values())
    return lines + [""]


def all_fills(halves: dict[str, pd.DataFrame], bot_halves: dict[str, pd.DataFrame], products: list[str]) -> dict:
    """(Half, Offset) -> Quote Fills of every product at that Offset; each product alone, no limit (shared helper)."""
    out = {}
    for name, half in halves.items():
        book, bots = build_book_index(half), build_book_index(bot_halves[name], levels=1)
        ts = sorted(half["timestamp"].unique())
        for k in OFFSETS:
            out[name, k] = pd.concat([quote_fills(book, bots, [p], ts, k) for p in products], ignore_index=True)
    return out


def _wmean_t(x: np.ndarray, w: np.ndarray, h: int) -> tuple[float, float]:
    """Size-weighted mean of per-unit values and its t, NaNs dropped.

    shortcut: t is divided by sqrt(h) because h-tick Markouts of consecutive Fills overlap (an upper bound for
    positively correlated overlap); use Newey-West if a verdict sits near |t| = 2.
    """
    ok = ~np.isnan(x)
    x, w = x[ok], w[ok]
    m = float((w * x).sum() / w.sum())
    if len(x) < 2:
        return m, np.nan  # one Fill has no spread: never a verdict
    se = float(np.sqrt((w**2 * (x - m) ** 2).sum()) / w.sum())
    with np.errstate(divide="ignore", invalid="ignore"):
        return m, float(np.float64(m) / se / np.sqrt(h))


def quote_section(
    halves: dict[str, pd.DataFrame], fills: dict, fairs: dict, products: list[str], findings: Findings, out: Path
) -> list[str]:
    """Quote Fills at Offsets 1-5 and their Markouts at t+1, t+5, t+10 per product, side, Offset and Half."""
    last = HORIZONS[-1]
    res: dict[tuple, tuple] = {}  # (product, side, k, Half) -> (fill prob, size, Edge, Edge vs Fair, [M (m, t)], keep)
    per_tick: dict[tuple, tuple] = {}  # (product, k, Half) -> (Edge FV, keep) summed over Fills, per Open tick
    for name, half in halves.items():
        n_open = half.query("not closed").groupby("product")["timestamp"].nunique()
        # Closed Mids are frozen, not prices: a Markout reaching into a Closed window is dropped
        mids = half.assign(mid=half["mid"].where(~half["closed"]))
        mids = mids.pivot(index="timestamp", columns="product", values="mid").sort_index()
        for k in OFFSETS:
            mo = markouts(fills[name, k], mids, HORIZONS)
            mo["fair"] = _lookup(fairs[name], mo["timestamp"].to_numpy(), mo["product"].to_numpy())
            for (prod, side), g in mo.groupby(["product", "side"]):  # pyright: ignore[reportGeneralTypeIssues]
                a = {c: g[c].to_numpy(dtype=float) for c in ["edge", "size", "price", "fair"]}
                s = 1 if side == "buy" else -1
                size = a["size"]
                mk = [_wmean_t(g[f"markout_{h}"].to_numpy(dtype=float), size, h) for h in HORIZONS]
                keep = _wmean_t(a["edge"] - g[f"markout_{last}"].to_numpy(dtype=float), size, last)
                efv = s * (a["fair"] - a["price"])
                kp = a["edge"] - g[f"markout_{last}"].to_numpy(dtype=float)
                e0, k0 = per_tick.get((prod, k, name), (0.0, 0.0))
                n = n_open[prod]
                per_tick[prod, k, name] = (e0 + (size * efv).sum() / n, k0 + np.nansum(size * kp) / n)
                res[prod, side, k, name] = (
                    g["timestamp"].nunique() / n, size.mean(), _wmean_t(a["edge"], size, 1)[0],
                    _wmean_t(efv, size, 1), mk, keep,
                )  # fmt: skip

    hz = ", ".join(map(str, HORIZONS))
    lines = [
        "### Quote Fills and Markouts at Offsets 1-5",
        "",
        "Offset k: bid floor(Mid - k), ask ceil(Mid + k), size above any Bot, no limit, each product alone through",
        "vendor process_tick (Bots reach our Quote after the book's volume at the same price). fill prob = share of",
        "the product's Open ticks in the Half with a Fill on that side. Edge per unit against the Mid; Edge FV against",
        "Fair value (rebuilt NAV; ETFs only, a Stock's is its Mid). Markout_h = side x (Mid at Fill - Mid at t+h),",
        f"h in ({hz}): positive = the Mid moved against us. keep = Edge - Markout({last}) = side x (Mid at t+{last} -",
        "price). Size-weighted; t divided by sqrt(h) for overlapping windows; Markouts past the Half's last tick or",
        "into a Closed window dropped. No Fill: row absent.",
        "",
        "| product | side | Offset | Half | fill prob | size | Edge | Edge FV (t) | "
        + " | ".join(f"M{h} (t)" for h in HORIZONS) + " | keep (t) |",
        "|---|---|---|---|---|---|---|---|" + "---|" * (len(HORIZONS) + 1),
    ]  # fmt: skip
    for (prod, side, k, name), (fp, sz, e, efv, mk, keep) in sorted(res.items()):
        fv = f"{efv[0]:+.2f} ({efv[1]:.1f})" if prod in WEIGHTS else "-"
        cells = " | ".join(f"{v:+.2f} ({t:.1f})" for v, t in [*mk, keep])
        lines.append(f"| {prod} | {side} | {k} | {name} | {fp:.3f} | {sz:.2f} | {e:+.2f} | {fv} | {cells} |")

    adverse, favour, kept, lost = [], [], [], []
    for prod in products:
        for side in ("buy", "sell"):
            for k in OFFSETS:
                a, b = (res.get((prod, side, k, n)) for n in halves)
                if a is None or b is None:
                    continue  # this Offset never filled in a Half: nothing to test
                if prod in WEIGHTS:  # a Stock's Fair value is its Mid: Edge vs Fair value is the Edge itself
                    findings.record(f"{prod} {side} Offset {k} Edge vs Fair value", a[3], b[3])
                for i, h in enumerate(HORIZONS):
                    if findings.record(f"{prod} {side} Offset {k} Markout({h}) vs Mid", a[4][i], b[4][i]):
                        row = f"{prod} {side} Offset {k} h={h} ({a[4][i][0]:+.2f} / {b[4][i][0]:+.2f})"
                        (adverse if a[4][i][0] > 0 else favour).append(row)
                if findings.record(f"{prod} {side} Offset {k} Edge - Markout({last})", a[5], b[5]):
                    row = f"{prod} {side} Offset {k} ({a[5][0]:+.2f} / {b[5][0]:+.2f} per unit, fill prob "
                    row += f"{a[0]:.3f} / {b[0]:.3f})"
                    (kept if a[5][0] > 0 else lost).append(row)
    lines += [
        "",
        f"- Adverse selection (positive Markout holding in both Halves): {'; '.join(adverse) or 'none'}.",
        f"- Markouts in our favour that hold: {'; '.join(favour) or 'none'}.",
        f"- Positive keep that holds in both Halves: {'; '.join(kept) or 'none'}.",
        f"- Negative keep that holds in both Halves: {'; '.join(lost) or 'none'}.",
        "",
        "Does Quoting pay? Both sides together, per Open tick, no limit (so an upper bound on what one Position can",
        f"take): Edge FV per tick = sum of size x Edge FV / Open ticks; keep per tick = sum of size x keep({last}) /",
        "Open ticks. Offsets inside the book: TRIO (10 wide) 1-4, the 4-wide books 1; at the touch: TRIO 5, others 2.",
        "",
        "| product | Offset | in-sample Edge FV / tick | keep / tick | held-out Edge FV / tick | keep / tick |",
        "|---|---|---|---|---|---|",
        *(
            f"| {prod} | {k} | "
            + " | ".join(f"{e:+.2f} | {kp:+.2f}" for e, kp in (per_tick.get((prod, k, n), (0.0, 0.0)) for n in halves))
            + " |"
            for prod in products
            for k in OFFSETS
        ),
        "",
        "Figure: `figures/markouts.png` (against the Mid; solid in-sample, dashed held-out).",
        "",
    ]

    fig, axes = plt.subplots(len(products), 2, figsize=(14, 3 * len(products)), sharex=True)
    x = [0, *HORIZONS]
    for row, prod in enumerate(products):
        for col, side in enumerate(("buy", "sell")):
            ax = axes[row, col]
            for k in OFFSETS:
                for name, ls in zip(halves, ("-", "--"), strict=True):
                    r = res.get((prod, side, k, name))
                    if r:
                        ax.plot(x, [0, *(m for m, _ in r[4])], ls=ls, c=f"C{k - 1}", label=f"Offset {k} {name}")
            ax.axhline(0, c="k", lw=0.7)
            ax.set_title(f"{prod} {side} Fills: Markout vs Mid (ticks)")
    for ax in axes[-1]:
        ax.set_xlabel("ticks after Fill")
    axes[0, 0].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(out / "markouts.png", dpi=110)
    plt.close(fig)
    return lines


def half_ceilings(half: pd.DataFrame, bots: pd.DataFrame, fv: pd.DataFrame) -> pd.DataFrame:
    """tick_ceiling on every tick of a Half: rebuilt NAV on every tick, plus the other candidates in fv on Closed ticks.

    Fair value per candidate: Mid for Stocks, ETF Mid - that candidate's Premium for ETFs. Adds timestamp, closed
    (any Stock Closed) and candidate columns.
    """
    book, bot = build_book_index(half), build_book_index(bots, levels=1)
    mid = half.pivot(index="timestamp", columns="product", values="mid").sort_index()
    cands = [c for c in CANDIDATES if f"ETF_AI_TRIO {c}" in fv]  # bench's fv has no filtered column
    fair = {c: mid.assign(**{e: mid[e] - fv[f"{e} {c}"].reindex(mid.index) for e in WEIGHTS}) for c in cands}
    closed = dict(zip(fv.index, fv[[f"{s} closed" for s in STOCKS]].to_numpy(dtype=bool).any(axis=1), strict=True))
    ts, out = list(mid.index), []
    for i, t in enumerate(ts):
        books = {p: orders_from_index(book, t, p) for p in mid.columns}
        bt = {p: bot_orders_from_index(bot, t, p) for p in mid.columns}
        for c in cands if closed[t] else ("rebuilt",):  # on Open ticks stale = rebuilt; smoothed is for Closed
            nxt = fair[c].loc[ts[i + 1]].to_dict() if i + 1 < len(ts) else None
            got = tick_ceiling(books, bt, fair[c].loc[t].to_dict(), nxt)
            out.append(got.assign(timestamp=t, closed=closed[t], candidate=c))
    return pd.concat(out, ignore_index=True)


TACTICS = ("market making", "taking", "basket arbitrage", REL, "directional")


def ceiling_section(per_half: dict[str, pd.DataFrame]) -> list[str]:
    """Ceiling per product, tactic and Half at limit 40, Open and Closed rows, Closed per Fair value candidate.

    per_half: half_ceilings per Half."""
    lines = [
        "### Ceilings per tactic",
        "",
        f"Edge in ticks summed over the Half, limit {LIMIT} per product. Market making: every Bot order at its own",
        "price; taking: every displayed level (3 a side) better than Fair value; both positive Edge only, best first,",
        f"at most {LIMIT} units per side per tick from a flat Position (carried Positions: the Feasible Ceiling).",
        "Basket arbitrage: the ETF Take hedged with Stock Takes at displayed prices, unit by unit while a unit",
        f"profits, every leg within {LIMIT} (NVDA caps PLUS at 20); the crossed Stock spreads are the Hedge cost,",
        "already netted; no Fair value. PLUS vs TRIO + NVDA: the same at tradeable prices. Directional: |Fair value",
        f"change| x {LIMIT}, perfect foresight, scale only; on Closed ticks TRIO's rebuilt NAV is its own noisy",
        "Mid, so its directional row there tracks the Mid's noise, not NAV. Fair value: Mid for Stocks, NAV for",
        "ETFs. Open = every Stock open; Closed = any Stock Closed, with each Fair value candidate for the ETFs'",
        "Fair-value tactics (stale, rebuilt, smoothed, filtered = NAV at the Filtered price, filtered-price ticket 07;",
        "rebuilt unknown when ANT and GOOG are Closed together adds 0).",
        "lost to limit = 1 - Edge at the limit / Edge with no limit, within a tick from flat: a lower bound, since",
        "carried Positions bind more (ticket 06). On Closed ticks TRIO's rebuilt NAV is TRIO's own Mid, so its rebuilt",
        "taking is 0 by construction and market making is Edge against the Mid: not like for like with stale or",
        "smoothed. PLUS rebuilt there is TRIO + NVDA, so it overlaps PLUS vs TRIO + NVDA. Each tactic on its own line.",
        "",
        "| product | tactic | Half | Open / Closed | Fair value | n ticks | Edge at limit | units | Edge no limit "
        "| lost to limit |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for prod in sorted(per_half["in_sample"]["name"].unique()):
        for tactic in TACTICS:
            by_fair = prod in WEIGHTS and tactic not in ("basket arbitrage", REL)  # changes with the candidate
            for name, df in per_half.items():
                for state, c in [(False, "rebuilt"), *((True, c) for c in CANDIDATES if by_fair or c == "rebuilt")]:
                    g = df.query("name == @prod and tactic == @tactic and closed == @state and candidate == @c")
                    if g.empty:
                        continue  # this product has no such tactic, or the Half has no Closed ticks
                    e, u, raw = np.nansum(g[["ticks", "units", "uncapped"]].to_numpy(dtype=float), axis=0)
                    lost = "-" if tactic == "directional" or raw == 0 else f"{1 - e / raw:.3f}"
                    raw_s, u_s = ("-", "-") if tactic == "directional" else (f"{raw:.0f}", f"{u:.0f}")
                    lines.append(
                        f"| {prod} | {tactic} | {name} | {'Closed' if state else 'Open'} | {c if by_fair else '-'} | "
                        f"{len(g)} | {e:.0f} | {u_s} | {raw_s} | {lost} |"
                    )
    return lines + [""]


def half_chances(half: pd.DataFrame, bots: pd.DataFrame, fair: pd.DataFrame, fv: pd.DataFrame) -> pd.DataFrame:
    """tick_chances for every product and tick of a Half against fair_frame's Fair value (rebuilt NAV for ETFs).

    Adds name, tick and closed: a Stock's own Closed flag; for an ETF, any Stock Closed (its NAV is rebuilt).
    """
    book, bot = build_book_index(half), build_book_index(bots, levels=1)
    shut = fv.reindex(fair.index)[[f"{s} closed" for s in STOCKS]].to_numpy(dtype=bool)
    shut = {p: shut[:, STOCKS.index(p)] if p in STOCKS else shut.any(axis=1) for p in map(str, fair.columns)}
    out, values = [], fair.to_numpy(dtype=float)
    for i, t in enumerate(fair.index):
        for p, v in zip(shut, values[i], strict=True):
            got = tick_chances(orders_from_index(book, t, p), bot_orders_from_index(bot, t, p), float(v))
            out.append(got.assign(name=p, tick=t, closed=bool(shut[p][i])))
    return pd.concat(out, ignore_index=True)


def _waterfall(ch: pd.DataFrame) -> dict[str, float]:
    """One product and Half: the raw Ceilings down to the Feasible Ceiling, each deduction named, and the greedy floor.

    Order: Closed ticks, the limit on each tactic alone, the shared limit (each tactic's own limit double counts
    the one Position's room), book priority. Volume beyond the data's 3 levels and Bot volume is never seen: 0.
    """

    def raw(c: pd.DataFrame) -> float:
        e, v = c["edge"].to_numpy(dtype=float), c["volume"].to_numpy(dtype=float)
        return float(np.nansum(np.clip(e, 0, None) * np.abs(v)))  # NaN Edge: rebuilt NAV unknown

    seen = ch.query("kind != 'Quote after priority'")  # Takes and Quotes at the Bot's price, before priority
    op = seen.query("not closed")
    alone = sum(feasible_ceiling(op.query("kind == @k"))[0] for k in ("Take", "Quote"))
    shared = feasible_ceiling(op)[0]
    feasible, floor = feasible_ceiling(ch.query("not closed and kind != 'Quote'"))
    return {
        "raw": raw(seen),
        "beyond levels": 0.0,
        "Closed": raw(seen.query("closed")),
        "limit per tactic": raw(op) - alone,
        "shared limit (double counted room)": alone - shared,
        "book priority": shared - feasible,
        "Feasible": feasible,
        "greedy": floor,
    }


def feasible_section(
    halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fvs: dict, fairs: dict, per_half: dict
) -> list[str]:
    """Feasible Ceiling waterfall per product and Half, the greedy floor, the round total, basket arbitrage apart.

    fvs: fair_value_frame per Half; fairs: fair_frame per Half; per_half: half_ceilings per Half."""
    cols = ["raw", "beyond levels", "Closed", "limit per tactic", "shared limit (double counted room)"]
    cols += ["book priority", "Feasible", "greedy"]
    lines = [
        "### Feasible Ceiling",
        "",
        f"Edge in ticks against Fair value (Mid for Stocks, rebuilt NAV for ETFs), summed per Half, limit {LIMIT}.",
        "Chances per tick: Takes at every displayed level, Quotes on each Bot order; Takes and Quotes share one",
        "Position, carried tick to tick, and each unit counts once. raw = every positive-Edge unit with no limit,",
        "Quotes at the Bot's own price (the Ceilings' taking + market making, no limit). Deductions, in order:",
        "volume beyond the 3 displayed levels or Bot volume (never seen in the data: 0); Closed ticks (a Stock's",
        f"own; any Stock's for an ETF, whose NAV is then rebuilt); the limit of {LIMIT} on each tactic alone; the",
        "shared limit (Takes and Quotes each given the room under the one limit: room counted twice); book priority",
        "(the Bot fills the market's levels at each price before ours, so a Quote rests at the Bot's price behind",
        "them or inside them for more units at less Edge; one price per Bot order, the best one chosen).",
        "Feasible = the dynamic-programming optimum, which knows the order of chances but not price",
        "direction. greedy = no look-ahead across ticks: each tick's best as it comes, but knowing that tick's Bot",
        "orders (Quotes at the Bot's own price), so only its Takes are causal. look-ahead = Feasible - greedy.",
        "Within a tick buys and sells may interleave, so only the end Position is bound: an upper bound. On Closed",
        "ticks PLUS's rebuilt NAV is TRIO + NVDA, so its Closed raw carries TRIO's Mid noise: large, and deducted.",
        "",
        "| product | Half | " + " | ".join(cols) + " | look-ahead |",
        "|---|---|" + "---|" * (len(cols) + 1),
    ]
    total: dict[str, dict[str, float]] = {}
    for name, half in halves.items():
        ch = half_chances(half, bots[name], fairs[name], fvs[name])
        for prod, g in ch.groupby("name"):
            w = _waterfall(g)
            total[name] = {c: total.get(name, {}).get(c, 0.0) + w[c] for c in cols}
            row = " | ".join(f"{w[c]:.0f}" for c in cols)
            lines.append(f"| {prod} | {name} | {row} | {w['Feasible'] - w['greedy']:.0f} |")
    for name, t in total.items():
        row = " | ".join(f"**{t[c]:.0f}**" for c in cols)
        lines.append(f"| **all five** | {name} | {row} | **{t['Feasible'] - t['greedy']:.0f}** |")
    lines += ["", "Basket arbitrage, apart (hedged at displayed prices, not added into the Feasible Ceiling):", ""]
    for name, df in per_half.items():
        b = df.query("tactic == 'basket arbitrage' and candidate == 'rebuilt'").groupby("name")
        lines.append(f"- {name}: " + ", ".join(f"{k} {g['ticks'].to_numpy(dtype=float).sum():.0f}" for k, g in b))
    return lines + [""]


NOISE_LAGS, AR_ORDERS, BLOCK = 10, range(1, 11), 500
TAKE_HORIZONS = range(1, 21)


def _premiums(fv: pd.DataFrame, candidate: str = "rebuilt") -> dict[str, pd.Series]:
    """Per ETF, the Premium per tick of one Half, Closed ticks (any Stock Closed) masked to NaN."""
    shut = fv[[f"{s} closed" for s in STOCKS]].any(axis=1)
    return {etf: pd.Series(fv[f"{etf} {candidate}"].where(~shut), dtype=float) for etf in WEIGHTS}


def _acf(x: pd.Series, k: int) -> tuple[float, int]:
    """Lag-k autocorrelation over the pairs where both ticks are present, and the pair count."""
    n = int((x.notna() & x.shift(k).notna()).sum())
    return (float(x.autocorr(k)) if n > 2 else np.nan), n


def _r_t(r: float, n: int) -> tuple[float, float]:
    return r, r * np.sqrt((n - 2) / (1 - r**2))


def _lead(x: pd.Series, y: pd.Series, k: int = 1) -> tuple[float, float]:
    """Correlation of x at t with y at t + k over the ticks where both are present, and its t."""
    nxt = pd.Series(y.shift(-k), dtype=float)
    return _r_t(float(x.corr(nxt)), int((x.notna() & nxt.notna()).sum()))


def _r2(y: np.ndarray, f: np.ndarray) -> float:
    ok = ~np.isnan(y) & ~np.isnan(f)
    y, f = y[ok], f[ok]
    return float(1 - ((y - f) ** 2).sum() / ((y - y.mean()) ** 2).sum())


def _shift_scan(a: np.ndarray, b: np.ndarray, shifts) -> tuple[float, int, float, int]:
    """Over shifts L (a at t against b at t + L, at least 200 pairs): best exact-match share and its L, largest |corr|
    and its L."""
    match, match_at, corr, corr_at = 0.0, 0, 0.0, 0
    for L in shifts:
        x, y = (a[: len(a) - L], b[L:]) if L >= 0 else (a[-L:], b[: len(b) + L])
        ok = ~np.isnan(x) & ~np.isnan(y)
        if ok.sum() < 200:
            continue
        m, r = float(np.mean(x[ok] == y[ok])), abs(float(np.corrcoef(x[ok], y[ok])[0, 1]))
        if m > match:
            match, match_at = m, L
        if r > corr:
            corr, corr_at = r, L
    return match, match_at, corr, corr_at


def _overlay(half: pd.DataFrame, bots: pd.DataFrame, prem: dict, coef: dict) -> pd.DataFrame:
    """Taking Ceiling per ETF and tick under three Fair values, each marked at the next tick's Mid.

    current: NAV (Mid - Premium); forecast: NAV + the AR forecast of next tick's Premium; foresight: next tick's Mid.
    Only ticks where the tick, the next one and the forecast's lags are Open, so the three see the same ticks.
    shortcut: limit within a tick from flat, exit at the next tick's half spread with its displayed volume ignored;
    model carried Positions and exit volume when a strategy builds on the overlay.
    """
    book, bot = build_book_index(half), build_book_index(bots, levels=1)
    mid = half.pivot(index="timestamp", columns="product", values="mid").sort_index()
    spread = half.pivot(index="timestamp", columns="product", values="spread").sort_index()
    nxt, half_sp = mid.shift(-1), spread.shift(-1) / 2
    fc = {e: ar_forecast(prem[e], coef[e]) for e in WEIGHTS}
    rules = {
        "current": {e: mid[e] - prem[e] for e in WEIGHTS},
        "forecast": {e: mid[e] - prem[e] + fc[e] for e in WEIGHTS},
        "foresight": {e: nxt[e] for e in WEIGHTS},
    }
    ok = np.logical_and.reduce([(fc[e].notna() & prem[e].shift(-1).notna()).to_numpy() for e in WEIGHTS])
    out = []
    for t in mid.index[ok]:
        books = {p: orders_from_index(book, t, p) for p in mid.columns}
        bt = {p: bot_orders_from_index(bot, t, p) for p in mid.columns}
        mark = {e: float(nxt.at[t, e]) for e in WEIGHTS}
        for rule, f in rules.items():
            got = tick_ceiling(books, bt, {e: float(f[e].at[t]) for e in WEIGHTS}, mark=mark)
            got = got.query("tactic == 'taking'")
            cost = got["units"].to_numpy(dtype=float) * half_sp.loc[t, got["name"]].to_numpy(dtype=float)
            out.append(got.assign(timestamp=t, rule=rule, net=got["marked"].to_numpy(dtype=float) - cost))
    return pd.concat(out, ignore_index=True)


def noise_section(
    halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fvs: dict, findings: Findings, out: Path
) -> list[str]:
    """The Premium's noise process per ETF and Half (Closed ticks masked) and the noise-timing overlay's Ceiling."""
    prem = {name: _premiums(fv) for name, fv in fvs.items()}
    lines = [
        "### Premium noise structure",
        "",
        "Premium = ETF Mid - rebuilt NAV, Open ticks only (any Stock Closed: masked; pairs across a gap dropped).",
        f"Autocorrelation at lags 1-{NOISE_LAGS}; AR(1) with phi = lag-1 ACF would give phi^k at lag k.",
        "",
        "| ETF | Half | n | sd | " + " | ".join(f"lag {k}" for k in range(1, NOISE_LAGS + 1)) + " |",
        "|---|---|---|---|" + "---|" * NOISE_LAGS,
    ]
    for etf in WEIGHTS:
        acfs = {name: [_acf(p[etf], k) for k in range(1, NOISE_LAGS + 1)] for name, p in prem.items()}
        for name, p in prem.items():
            x = p[etf].dropna()
            cells = " | ".join(f"{r:+.3f}" for r, _ in acfs[name])
            lines.append(f"| {etf} | {name} | {len(x)} | {x.std(ddof=1):.2f} | {cells} |")
        for k in range(NOISE_LAGS):
            a, b = ((r, r * np.sqrt(n)) for r, n in (acfs["in_sample"][k], acfs["held_out"][k]))
            findings.record(f"{etf} Premium autocorrelation lag {k + 1}", a, b)

    lines += ["", "TRIO-PLUS Premium correlation (pairwise Open ticks; t = r sqrt(n-2) / sqrt(1-r^2)):", ""]
    lines += ["| Half | levels r | levels n | changes r | changes n |", "|---|---|---|---|---|"]
    corr: dict[str, dict[str, tuple[float, float]]] = {"levels": {}, "changes": {}}
    for name, p in prem.items():
        cells = []
        for kind, (a, b) in (("levels", p.values()), ("changes", (x.diff() for x in p.values()))):
            n = int((a.notna() & b.notna()).sum())
            corr[kind][name] = _r_t(float(a.corr(b)), n)
            cells += [f"{corr[kind][name][0]:+.3f}", str(n)]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    for kind, res in corr.items():
        # levels t assumes independent ticks; the Premium's lag-1 ACF near -0.8 makes it only roughly right
        findings.record(f"TRIO/PLUS Premium correlation in {kind}", res["in_sample"], res["held_out"])

    # AR(p) fitted on in-sample only; held-out R^2 of the next tick's Premium and of its change
    lines += [
        "",
        "AR(p) with an intercept, fitted on in-sample Open ticks only; R^2 of the next tick's Premium (level) and of",
        "its change (forecast - current against actual - current), in-sample and on held-out with in-sample",
        "coefficients. BIC on in-sample picks p for the overlay.",
        "",
        "| ETF | p | phi_1..phi_p | BIC | in-sample R^2 level | held-out R^2 level | in-sample R^2 change "
        "| held-out R^2 change |",
        "|---|---|---|---|---|---|---|---|",
    ]
    coef = {}
    for etf in WEIGHTS:
        x_in, bic = prem["in_sample"][etf], {}
        # BIC on one sample for every p: the rows the largest order can forecast (more lags lose rows at gaps)
        common = ar_forecast(x_in, ar_fit(x_in, max(AR_ORDERS))).shift(1).notna().to_numpy()
        for p in AR_ORDERS:
            c = ar_fit(x_in, p)
            r2 = {}
            for name, ps in prem.items():
                x = ps[etf]
                f, y = ar_forecast(x, c).shift(1).to_numpy(), x.to_numpy()  # forecast made at t-1 for t
                r2[name] = (_r2(y, f), _r2(y - x.shift(1).to_numpy(), f - x.shift(1).to_numpy()))
            y, f = x_in.to_numpy(), ar_forecast(x_in, c).shift(1).to_numpy()
            ok = common & ~np.isnan(y)
            bic[p] = ok.sum() * np.log(np.mean((y[ok] - f[ok]) ** 2)) + (p + 1) * np.log(ok.sum())
            phis = ", ".join(f"{v:+.3f}" for v in c[1:])
            lines.append(
                f"| {etf} | {p} | {phis} | {bic[p]:.0f} | {r2['in_sample'][0]:.3f} | {r2['held_out'][0]:.3f} | "
                f"{r2['in_sample'][1]:.3f} | {r2['held_out'][1]:.3f} |"
            )
        best = min(bic, key=lambda k: bic[k])
        coef[etf] = ar_fit(x_in, best)
        lines.append(f"| {etf} | **BIC picks {best}** | | | | | | |")

    lines += [
        "",
        "Mean reversion: AR(1) fitted on each Half alone (stats.ols of Premium on the last tick's). Half-life =",
        "ln 0.5 / ln |phi| ticks of the Premium's size; a negative phi flips its sign every tick. first |ACF| < 0.5",
        "= the first lag where the measured ACF falls under half.",
        "",
        "| ETF | Half | phi | t | half-life (ticks) | first lag with \\|ACF\\| < 0.5 |",
        "|---|---|---|---|---|---|",
    ]
    for etf in WEIGHTS:
        res = {}
        for name, p in prem.items():
            x = p[etf]
            y, lag = x.to_numpy(dtype=float), x.shift(1).to_numpy(dtype=float)
            ok = ~np.isnan(y) & ~np.isnan(lag)
            phi, t, _ = ols(y[ok], lag[ok])
            res[name] = (phi, t)
            first = next((k for k in range(1, 50) if abs(_acf(x, k)[0]) < 0.5), np.nan)
            lines.append(f"| {etf} | {name} | {phi:+.3f} | {t:.1f} | {np.log(0.5) / np.log(abs(phi)):.2f} | {first} |")
        findings.record(f"{etf} Premium AR(1) phi (each Half fitted alone)", res["in_sample"], res["held_out"])

    # blocks of 500 ticks: the council's sign flip around ticks 2000-3500
    lines += [
        "",
        f"Autocorrelation by block of {BLOCK} ticks (the council's sign flip around ticks 2000-3500). Open: rebuilt",
        "Premium, Open ticks; blank when the block has under 50 Open pairs. stale all: stale NAV on every tick,",
        "Closed ones included (a frozen Stock leaves its drift in the Premium), the unmasked view.",
        "",
        "| ETF | ticks | Open n | Open lag 1 | Open lag 2 | stale all lag 1 | stale all lag 2 |",
        "|---|---|---|---|---|---|---|",
    ]
    stale = {name: _premiums(fv.assign(**{f"{s} closed": False for s in STOCKS}), "stale") for name, fv in fvs.items()}
    lag1: list[float] = []
    for etf in WEIGHTS:
        offset = 0
        for name, p in prem.items():
            for b in range(0, len(p[etf]), BLOCK):
                x, y = p[etf].iloc[b : b + BLOCK], stale[name][etf].iloc[b : b + BLOCK]
                (r1, n1), (r2_, _) = _acf(x, 1), _acf(x, 2)
                show = n1 >= 50
                lag1 += [r1] if show else []
                o = f"{r1:+.3f} | {r2_:+.3f}" if show else " | "
                lines.append(
                    f"| {etf} | {offset + b + 1}-{offset + b + len(x)} | {n1} | {o} | {_acf(y, 1)[0]:+.3f} | "
                    f"{_acf(y, 2)[0]:+.3f} |"
                )
            offset += len(p[etf])
    lines += ["", f"Open lag-1 ACF over every block with Open ticks: {min(lag1):+.3f} to {max(lag1):+.3f}.", ""]

    # repetition and generator structure
    lines += [
        "Repetition: does the Premium path repeat? Within an ETF: Premium at t against t + L, L = 1 to the Half's",
        "length (at least 200 Open pairs); between ETFs: TRIO at t against PLUS at t + L, L of either sign. best match",
        "= the largest share of exactly equal pairs; chance = sum over values of share^2 (two independent draws",
        "equal). largest |corr| beyond lag 10 = past the AR's reach. A repeating path shows a match share or |corr|",
        "near 1.",
        "",
        "| series | Half | best match share | at L | chance | largest \\|corr\\| beyond lag 10 | at L | verdict |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, p in prem.items():
        n = len(p["ETF_AI_TRIO"])
        pairs = [(etf, p[etf], p[etf], range(1, n)) for etf in WEIGHTS]
        pairs.append(("TRIO vs PLUS", p["ETF_AI_TRIO"], p["ETF_NVDA_PLUS"], range(-n + 1, n)))
        for label, a, b, shifts in pairs:
            av, bv = a.to_numpy(dtype=float), b.to_numpy(dtype=float)
            m, lm, _, _ = _shift_scan(av, bv, shifts)
            _, _, r, lr = _shift_scan(av, bv, [L for L in shifts if abs(L) > 10])
            share = pd.concat([a, b]).dropna().value_counts(normalize=True)
            found = "found" if max(m, r) > 0.9 else "absent"
            lines.append(f"| {label} | {name} | {m:.3f} | {lm} | {(share**2).sum():.3f} | {r:.3f} | {lr} | {found} |")

    lines += [
        "",
        "Generator structure per product and Half on Open ticks (a Stock's own; any Stock's for an ETF): distinct",
        "values of the spread and of the gaps between levels (bid 1-2, 2-3, ask 1-2, 2-3); share of integer Mids and",
        "of integer Premiums.",
        "",
        "| product | Half | spreads | level gaps | integer Mid | integer Premium |",
        "|---|---|---|---|---|---|",
    ]
    for prod in sorted(halves["in_sample"]["product"].unique()):
        for name, half in halves.items():
            h = half.query("product == @prod").set_index("timestamp")
            shut = ~prem[name]["ETF_AI_TRIO"].notna() if prod in WEIGHTS else h["closed"]
            h = h.loc[~shut.reindex(h.index).to_numpy(dtype=bool)]
            gaps = [h["bid_price_1"] - h["bid_price_2"], h["bid_price_2"] - h["bid_price_3"]]
            gaps += [h["ask_price_2"] - h["ask_price_1"], h["ask_price_3"] - h["ask_price_2"]]
            g = sorted(set(pd.concat(gaps).astype(float)))
            ip = f"{np.mean(prem[name][prod].dropna() % 1 == 0):.3f}" if prod in WEIGHTS else "-"
            lines.append(
                f"| {prod} | {name} | {sorted(set(h['spread'].astype(float)))} | {g} | "
                f"{np.mean(h['mid'] % 1 == 0):.3f} | {ip} |"
            )

    # Take Markouts: a Take at the touch whenever the touch is better than NAV
    lines += [
        "",
        "Take Markouts: on every Open tick where an ETF's best ask is below NAV (buy) or best bid above it (sell),",
        "take the whole best level. keep_h = side x (Mid at t+h - price): what the Take is worth marked at the Mid h",
        "ticks later (Edge - Markout_h). Size-weighted, t divided by sqrt(h); horizons into a Closed window or past",
        "the Half dropped. Edge NAV = side x (NAV - price).",
        "",
        "| ETF | Half | Takes | units | Edge NAV | " + " | ".join(f"keep {h} (t)" for h in (1, 2, 3, 5, 10, 20)) + " |",
        "|---|---|---|---|---|" + "---|" * 6,
    ]
    keeps: dict[tuple[str, str], list[tuple[float, float]]] = {}
    for name, half in halves.items():
        mid = half.pivot(index="timestamp", columns="product", values="mid").sort_index()
        mids = mid.where(pd.DataFrame({c: prem[name]["ETF_AI_TRIO"].notna() for c in mid.columns}))
        frames = []
        for etf in WEIGHTS:
            nav = (mid[etf] - prem[name][etf]).to_numpy()
            h = half.query("product == @etf").set_index("timestamp").reindex(mid.index)
            for side, px, vol, hit in (
                ("buy", "ask_price_1", "ask_volume_1", h["ask_price_1"].to_numpy() < nav),
                ("sell", "bid_price_1", "bid_volume_1", h["bid_price_1"].to_numpy() > nav),
            ):
                frames.append(
                    pd.DataFrame(
                        dict(
                            timestamp=mid.index[hit], product=etf, side=side, price=h[px].to_numpy()[hit],
                            size=h[vol].to_numpy()[hit], mid=mid[etf].to_numpy()[hit], nav=nav[hit],
                        )
                    )
                )  # fmt: skip
        mo = markouts(pd.concat(frames, ignore_index=True), mids, TAKE_HORIZONS)
        for etf, g in mo.groupby("product"):
            s = np.where(g["side"] == "buy", 1, -1)
            w, price = g["size"].to_numpy(dtype=float), g["price"].to_numpy(dtype=float)
            k = [_wmean_t((g["edge"] - g[f"markout_{h}"]).to_numpy(dtype=float), w, h) for h in TAKE_HORIZONS]
            keeps[str(etf), name] = k
            e = _wmean_t(s * (g["nav"].to_numpy(dtype=float) - price), w, 1)[0]
            cells = " | ".join(f"{k[h - 1][0]:+.2f} ({k[h - 1][1]:.1f})" for h in (1, 2, 3, 5, 10, 20))
            lines.append(f"| {etf} | {name} | {len(g)} | {w.sum():.0f} | {e:+.2f} | {cells} |")
    for etf in WEIGHTS:
        for h in (1, 2, 5, 10, 20):
            findings.record(f"{etf} Take at touch beyond NAV keep({h})", keeps[etf, "in_sample"][h - 1],
                            keeps[etf, "held_out"][h - 1])  # fmt: skip
    fig, axes = plt.subplots(1, 2, figsize=(14, 4), sharey=True)
    for ax, etf in zip(axes, WEIGHTS, strict=True):
        for name, ls in zip(halves, ("-", "--"), strict=True):
            ax.plot(list(TAKE_HORIZONS), [m for m, _ in keeps[etf, name]], ls=ls, marker=".", label=name)
        ax.axhline(0, c="k", lw=0.7)
        ax.set_title(f"{etf} Take at touch beyond NAV: keep_h per unit (ticks)")
        ax.set_xlabel("h (ticks after the Take)")
        ax.legend()
    fig.tight_layout()
    fig.savefig(out / "take_markouts.png", dpi=110)
    plt.close(fig)

    # the overlay's Ceiling
    lines += [
        "",
        "Figure: `figures/take_markouts.png` (keep_h at h = 1-20).",
        "",
        "Noise-timing overlay, taking Ceiling (tick_ceiling's taking rule: every displayed level better than the",
        f"Fair value, at most {LIMIT} a side per tick from flat). Three Fair values pick the units: current = NAV",
        "(the current-Premium Ceiling: expects the Premium to vanish), forecast = NAV + the AR forecast of the next",
        "tick's Premium (in-sample coefficients, BIC's p, on both Halves), foresight = the next tick's Mid (an",
        "upper bound). Each is judged on one yardstick: the units marked at the next tick's Mid (marked), and net",
        "of crossing back at the next tick's half spread (net). own = Edge against the rule's own Fair value. The",
        "overlay's worth = forecast - current. Same ticks for all three: tick, next tick and the forecast's lags",
        "Open.",
        "",
        "| ETF | Half | rule | ticks | units | own | marked | net | marked / tick |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    worth: dict[tuple[str, str], dict[str, tuple[float, float]]] = {}  # (ETF, yardstick) -> Half -> (mean, t)
    for name, half in halves.items():
        ov = _overlay(half, bots[name], prem[name], coef)
        for etf in WEIGHTS:
            per = {}
            for rule in ("current", "forecast", "foresight"):
                g = ov.query("name == @etf and rule == @rule")
                per[rule] = {c: g[c].to_numpy(dtype=float) for c in ("marked", "net")}
                u, own, mk, net = (g[c].to_numpy(dtype=float).sum() for c in ("units", "ticks", "marked", "net"))
                lines.append(
                    f"| {etf} | {name} | {rule} | {len(g)} | {u:.0f} | {own:.0f} | {mk:.0f} | {net:.0f} | "
                    f"{mk / len(g):+.2f} |"
                )
            d = {c: per["forecast"][c] - per["current"][c] for c in ("marked", "net")}
            lines.append(
                f"| {etf} | {name} | **forecast - current** | | | | **{d['marked'].sum():.0f}** | "
                f"**{d['net'].sum():.0f}** | {d['marked'].mean():+.2f} |"
            )
            for c, x in d.items():
                worth.setdefault((etf, c), {})[name] = _mean_t(x)
    for (etf, c), res in worth.items():
        findings.record(f"{etf} overlay - current taking, {c} at next Mid (per tick)", res["in_sample"],
                        res["held_out"])  # fmt: skip
    return lines + [""]


def fit_weights(y: np.ndarray, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """OLS of y on the columns of x with an intercept: (weights, their standard errors), intercept dropped."""
    a = np.column_stack([np.ones(len(y)), x])
    b, *_ = np.linalg.lstsq(a, y, rcond=None)
    e = y - a @ b
    cov = e @ e / (len(y) - a.shape[1]) * np.linalg.inv(a.T @ a)
    return b[1:], np.sqrt(np.clip(np.diag(cov)[1:], 0, None))


HEDGE_HORIZONS = (1, 3, 10, 50)


def implied_stocks(mid: pd.DataFrame, closed: pd.DataFrame) -> pd.DataFrame:
    """ETF-implied value per Stock per tick, never from the Stock's own Mid.

    mid: per timestamp, every product's Mid; closed: per timestamp, each Stock's Closed flag.
    NVDA = PLUS - TRIO. ANT, GOOG = TRIO - NVDA - the other (NVDA as PLUS - TRIO when Closed); NaN when the other is
    Closed, as ANT and GOOG only enter the ETFs summed.
    """
    nvda = mid["ETF_NVDA_PLUS"] - mid["ETF_AI_TRIO"]
    nv = mid["NVDA"].where(~closed["NVDA"], nvda)
    out = {"NVDA": nvda}
    for s, other in (("ANT", "GOOG"), ("GOOG", "ANT")):
        out[s] = (mid["ETF_AI_TRIO"] - nv - mid[other]).where(~closed[other])
    return pd.DataFrame({s: out[s] for s in STOCKS})


@dataclass(frozen=True)
class FilterParams:
    """Filtered price model: per ETF the Premium's AR(1) phi, mean and innovation sd; the innovations' correlation;
    per Stock the sd of its Mid change per tick."""

    phi: dict[str, float]
    mu: dict[str, float]
    sd: dict[str, float]
    corr: float
    step: dict[str, float]


def filtered_price(mids: pd.DataFrame, closed: tuple[str, ...], p: FilterParams) -> pd.DataFrame:
    """Kalman Filtered price of the Closed Stock(s) on each row, from the last Open tick (row 0) on.

    mids: one row per tick, a column per product; a Closed Stock's column is read on row 0 only (its last Open Mid).
    State: each Closed Stock a random walk, ANT + GOOG as one when both are Closed (they enter both ETFs only
    summed, with weight 1), and each ETF's Premium an AR(1) about its mean with correlated innovations. Observed
    each tick without noise: ETF Mid - Open Stocks at their weights = the Closed Stocks' part of NAV + Premium.
    Returns per Closed Stock (or ANT+GOOG) its estimate and predicted sd (the filter's own sd of its estimate after
    the tick's update, the sd a z-score divides by); row 0 is exact (sd 0).
    """
    etfs = list(WEIGHTS)
    groups = [("ANT", "GOOG")] if {"ANT", "GOOG"} <= set(closed) else []
    groups += [(s,) for s in closed if not any(s in g for g in groups)]
    m = len(groups)
    h = np.array([[WEIGHTS[e][g[0]] for g in groups] + [float(e == f) for f in etfs] for e in etfs])
    y = np.column_stack(
        [mids[e].to_numpy(float) - sum(w * mids[s].to_numpy(float) for s, w in WEIGHTS[e].items() if s not in closed)
         for e in etfs]
    )  # fmt: skip
    first = mids.iloc[0]
    x = np.array([sum(float(first[s]) for s in g) for g in groups] + [0.0, 0.0])
    x[m:] = y[0] - h[:, :m] @ x[:m]  # Premium on the last Open tick, every Stock seen
    phi = np.array([p.phi[e] for e in etfs])
    f = np.diag(np.r_[np.ones(m), phi])
    c = np.r_[np.zeros(m), (1 - phi) * np.array([p.mu[e] for e in etfs])]
    sd = np.array([p.sd[e] for e in etfs])
    q = np.zeros((m + 2, m + 2))
    q[:m, :m] = np.diag([sum(p.step[s] ** 2 for s in g) for g in groups])
    q[m:, m:] = np.outer(sd, sd) * np.array([[1, p.corr], [p.corr, 1]])
    cov = np.zeros_like(q)
    est, var = np.empty((len(y), m)), np.empty((len(y), m))
    est[0], var[0] = x[:m], 0.0
    for t in range(1, len(y)):
        x, cov = f @ x + c, f @ cov @ f.T + q
        gain = cov @ h.T @ np.linalg.inv(h @ cov @ h.T)
        x, cov = x + gain @ (y[t] - h @ x), cov - gain @ h @ cov
        est[t], var[t] = x[:m], np.diag(cov)[:m]
    names = ["+".join(g) for g in groups]
    out = pd.DataFrame(est, index=mids.index, columns=names)
    return out.join(pd.DataFrame(np.sqrt(np.clip(var, 0, None)), index=mids.index, columns=[f"{n} sd" for n in names]))


def fit_filter(mid: pd.DataFrame, closed: pd.DataFrame) -> FilterParams:
    """FilterParams from Open ticks only (every Stock open); a change or lag counts only if both ticks are Open."""
    shut = closed.any(axis=1)
    prem = {e: pd.Series(mid[e] - sum(w * mid[s] for s, w in ws.items())).where(~shut) for e, ws in WEIGHTS.items()}
    coef = {e: ar_fit(x, 1) for e, x in prem.items()}
    res = pd.DataFrame({e: x - ar_forecast(x, coef[e]).shift(1) for e, x in prem.items()}).dropna()
    return FilterParams(
        phi={e: b[1].item() for e, b in coef.items()},
        mu={e: (b[0] / (1 - b[1])).item() for e, b in coef.items()},
        sd={e: res[e].to_numpy().std(ddof=1).item() for e in WEIGHTS},
        corr=res.corr().to_numpy()[0, 1].item(),
        step={s: np.nanstd(mid[s].where(~shut).diff().to_numpy(float), ddof=1).item() for s in STOCKS},
    )


def closed_filter(mid: pd.DataFrame, closed: pd.DataFrame, p: FilterParams) -> pd.DataFrame:
    """filtered_price over a whole run of ticks: per Stock its estimate and sd on the ticks it is Closed, else NaN.

    Each stretch with one Closed set starts a filter on the tick before it, with any Stock Closed on that tick at its
    latest estimate instead of its frozen Mid (a Trader's best value then), so a Closed Stock's book is never read.
    shortcut: a restart drops the carried sd to 0 (it is back near steady state within a few ticks); carry the
    covariance if a z-score right after a change in the Closed set matters.
    """
    shut = closed.to_numpy(bool)
    code = shut @ (1 << np.arange(len(STOCKS)))
    edge = np.flatnonzero(np.r_[True, code[1:] != code[:-1], True])
    out = pd.DataFrame(np.nan, index=mid.index, columns=[*STOCKS, *(f"{s} sd" for s in STOCKS)])
    for a, b in zip(edge[:-1], edge[1:], strict=True):
        names = tuple(s for s, k in zip(STOCKS, shut[a], strict=True) if k)
        if not names:
            continue
        assert a > 0 and not {"ANT", "GOOG"} <= set(names), "needs an Open tick before; ANT+GOOG is one state"
        w = mid.iloc[a - 1 : b].copy()
        for s in (s for s, k in zip(STOCKS, shut[a - 1], strict=True) if k):
            w.iloc[0, w.columns.get_loc(s)] = out[s].iloc[a - 1]
        got = filtered_price(w, names, p).iloc[1:]
        out.loc[got.index, got.columns] = got
    return out


def filtered_fair(mid: pd.DataFrame, closed: pd.DataFrame, p: FilterParams) -> pd.DataFrame:
    """Fair value per tick (fair_frame's shape): Mid for Stocks; ETF NAV with each Closed Stock at its Filtered price
    (closed_filter) and every other Stock at its Mid. On Open ticks this is rebuilt NAV."""
    v = mid[list(STOCKS)].where(~closed, closed_filter(mid, closed, p)[list(STOCKS)])
    return mid.assign(**{e: sum(w * v[s] for s, w in ws.items()) for e, ws in WEIGHTS.items()})


def filtered_fairs(halves: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """filtered_fair per Half: the filter fitted on in-sample Open ticks, frozen, run causally over both Halves (a
    window opening on a Half's first tick starts from the tick before)."""
    piv = _pivots(halves)
    mid = pd.concat([m for m, _ in piv.values()])
    fair = filtered_fair(mid, pd.concat([c for _, c in piv.values()]).astype(bool), fit_filter(*piv["in_sample"]))
    return {n: fair.loc[m.index] for n, (m, _) in piv.items()}


PSEUDO = 250  # pseudo-Closed window: row 0 the last Open tick, then the rest hidden
ESTIMATORS = ("raw", "2-tick", "Kalman")  # simplest first
SINCE = ((1, 1), (2, 5), (6, 20), (21, 100), (101, PSEUDO - 1))
COUNCIL_SD = {"ANT": 2.13, "GOOG": 2.17, "NVDA": 1.55}


def _pseudo_starts(closed: pd.DataFrame, length: int = PSEUDO) -> list[int]:
    """Row of each non-overlapping `length`-tick window inside the Open stretches (every Stock open), from each
    stretch's first tick."""
    return [a for i, j in _windows(~closed.any(axis=1).to_numpy()) for a in range(i, j - length + 2, length)]


def _pivots(halves: dict[str, pd.DataFrame]) -> dict[str, tuple[pd.DataFrame, pd.DataFrame]]:
    """Per Half: Mid per tick and product, and each Stock's Closed flag."""
    return {
        n: (h.pivot(index="timestamp", columns="product", values="mid").sort_index(),
            h.pivot(index="timestamp", columns="product", values="closed").sort_index().reindex(columns=list(STOCKS)))
        for n, h in halves.items()
    }  # fmt: skip


def pseudo_errors(mid: pd.DataFrame, closed: pd.DataFrame, p: FilterParams) -> pd.DataFrame:
    """Each Stock hidden in turn on non-overlapping PSEUDO-tick windows inside the Open stretches: per estimator and
    hidden tick, error = estimate - the Stock's actual Mid (and z = error / predicted sd for the Kalman)."""
    out = []
    for a in _pseudo_starts(closed):
        w = mid.iloc[a : a + PSEUDO]
        for s in STOCKS:
            hide = pd.DataFrame(False, index=w.index, columns=list(STOCKS))
            hide[s] = True
            raw = implied_stocks(w, hide)[s]
            kal = filtered_price(w, (s,), p)
            est = {"raw": raw, "2-tick": raw.rolling(2).mean(), "Kalman": kal[s]}
            for name, e in est.items():
                err = (e - w[s]).to_numpy()[1:]
                z = err / kal[f"{s} sd"].to_numpy()[1:] if name == "Kalman" else np.full(len(err), np.nan)
                out.append(pd.DataFrame(dict(stock=s, start=a, estimator=name, since=np.arange(1, PSEUDO),
                                             err=err, z=z)))  # fmt: skip
    return pd.concat(out, ignore_index=True)


def filter_section(halves: dict[str, pd.DataFrame]) -> list[str]:
    """Filtered price fitted on in-sample Open ticks, frozen, and its error on pseudo-Closed windows per Half."""
    piv = _pivots(halves)
    p = fit_filter(*piv["in_sample"])
    t, pl = "ETF_AI_TRIO", "ETF_NVDA_PLUS"
    lines = [
        "### Filtered price (filtered-price ticket 02)",
        "",
        "Parameters fitted on in-sample Open ticks only (Premium = ETF Mid - NAV at the Stock Mids; AR(1) with an",
        "intercept, mean = intercept / (1 - phi); step = Stock Mid change per tick), frozen for held-out.",
        "Council figures from `Round3_hidden_stock_filter_findings.md` §2 (fitted across both Halves).",
        "",
        "| parameter | ours | council |",
        "|---|---|---|",
        f"| phi TRIO / PLUS | {p.phi[t]:+.3f} / {p.phi[pl]:+.3f} | about -0.8 |",
        f"| mean TRIO / PLUS | {p.mu[t]:+.3f} / {p.mu[pl]:+.3f} | - |",
        f"| innovation sd TRIO / PLUS | {p.sd[t]:.2f} / {p.sd[pl]:.2f} | 7.7 / 4.5 |",
        f"| innovation correlation | {p.corr:+.3f} | +0.22 |",
        "| step sd ANT / GOOG / NVDA | " + " / ".join(f"{p.step[s]:.2f}" for s in STOCKS) + " | 2.05 |",
        "",
        f"Pseudo-Closed windows: non-overlapping {PSEUDO}-tick windows inside each Half's Open stretches (every",
        f"Stock open), from each stretch's first tick; row 0 is the last Open tick, the next {PSEUDO - 1} are scored",
        "with the Stock hidden (its book never read), each Stock in turn. raw = one tick's implied value",
        "(`implied_stocks`: ANT, GOOG from TRIO - NVDA - the other; NVDA = PLUS - TRIO); 2-tick = mean of raw on the",
        "tick and the one before (row 0's raw included); Kalman = `filtered_price`. error = estimate - the Stock's",
        "actual Mid; z = error / Kalman predicted sd. Council: Kalman error sd ANT 2.13, GOOG 2.17, NVDA 1.55",
        "(500-tick windows, both Halves).",
        "",
        "| Stock | Half | windows | estimator | n | mean | sd | z sd | council sd |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    errs = {n: pseudo_errors(*piv[n], p) for n in halves}
    by_since = ["", "Error sd by ticks since closure:", "",
                "| Stock | Half | estimator | " + " | ".join(f"{a}-{b}" if a < b else f"{a}" for a, b in SINCE) + " |",
                "|---|---|---|" + "---|" * len(SINCE)]  # fmt: skip
    for s in STOCKS:
        for n, e in errs.items():
            for est in ESTIMATORS:
                g = e.query("stock == @s and estimator == @est")
                z = f"{g['z'].std(ddof=1):.2f}" if est == "Kalman" else "-"
                council = f"{COUNCIL_SD[s]:.2f}" if est == "Kalman" else "-"
                lines.append(
                    f"| {s} | {n} | {g['start'].nunique()} | {est} | {len(g)} | {g['err'].mean():+.2f} | "
                    f"{g['err'].std(ddof=1):.2f} | {z} | {council} |"
                )
                sds = [g.query("@a <= since <= @b")["err"].std(ddof=1) for a, b in SINCE]
                by_since.append(f"| {s} | {n} | {est} | " + " | ".join(f"{x:.2f}" for x in sds) + " |")
    rms = {n: {est: float(np.sqrt(np.mean(e.query("estimator == @est")["err"] ** 2))) for est in ESTIMATORS}
           for n, e in errs.items()}  # fmt: skip
    best = min(rms["in_sample"].values())
    kept = next(est for est in ESTIMATORS if rms["in_sample"][est] <= 1.01 * best)
    lines += [
        *by_since,
        "",
        "Root mean square error over every hidden tick of all three Stocks: "
        + "; ".join(f"{n} " + ", ".join(f"{est} {v:.2f}" for est, v in r.items()) for n, r in rms.items())
        + f". Kept (the simplest within 1% of the best on in-sample): **{kept}**.",
        "",
    ]
    return lines


RETAIN_BAR, DRAWS, TAKE_K, BLOCK_LONG = 0.75, 2000, range(5), 250


def scored_case(ch: pd.DataFrame, shift: pd.Series) -> dict[str, float]:
    """One ETF on one pseudo-Closed window. ch: its chances on the hidden ticks, edge against the true NAV; shift: per
    tick, decision NAV - true NAV. DP and greedy chosen on the decision NAV, totalled in its own Edge (chosen) and
    against the true NAV (scored); the same chosen on the true NAV (true); the take rule at each k, scored and true."""
    filt = ch.assign(edge=ch["edge"] + np.sign(ch["volume"]) * shift.reindex(ch["tick"]).to_numpy(), score=ch["edge"])
    out: dict[str, float] = {}
    out["DP chosen"], out["greedy chosen"] = feasible_ceiling(filt.drop(columns="score"))
    out["DP scored"], out["greedy scored"] = feasible_ceiling(filt)
    out["DP true"], out["greedy true"] = feasible_ceiling(ch)
    for k in TAKE_K:  # take every displayed level with Edge over k, within the limit: the greedy floor on Takes > k
        out[f"take {k} scored"] = feasible_ceiling(filt.query("kind == 'Take' and edge > @k"))[1]
        out[f"take {k} true"] = feasible_ceiling(ch.query("kind == 'Take' and edge > @k"))[1]
    return out


def _ratio_interval(scored: np.ndarray, true: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    """5th-95th percentile of sum(scored) / sum(true) over DRAWS resamples of whole cases."""
    idx = rng.integers(0, len(scored), (DRAWS, len(scored)))
    lo, hi = np.percentile(scored[idx].sum(axis=1) / true[idx].sum(axis=1), [5, 95])
    return float(lo), float(hi)


def _case(
    mid: pd.DataFrame, ch: pd.DataFrame, p: FilterParams, a: int, length: int, hidden: tuple[str, ...]
) -> tuple[pd.DataFrame, dict[str, dict[str, float]]]:
    """Stocks `hidden` on rows a..a+length-1 (row a the last Open tick): the Kalman error per estimate (a Stock, or
    ANT+GOOG when both are hidden), and scored_case per ETF with shift = the estimates' errors at their weights."""
    w = mid.iloc[a : a + length]
    est = filtered_price(w, hidden, p)
    groups = [c for c in est.columns if not c.endswith(" sd")]
    err = pd.DataFrame({g: est[g] - sum(w[s] for s in g.split("+")) for g in groups})
    hid = ch[ch["tick"].isin(w.index[1:])]
    shift = {e: err.mul([ws[g.split("+")[0]] for g in groups]).sum(axis=1) for e, ws in WEIGHTS.items()}
    return err, {e: scored_case(hid.query("name == @e"), shift[e]) for e in WEIGHTS}


def retained_section(
    halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fvs: dict, fairs: dict
) -> tuple[list[str], dict[tuple[str, str], tuple[float, float, float, float]]]:
    """Pseudo-Closed retained fraction: ETF trades chosen on NAV with the Filtered price for the hidden Stock, scored
    against the true NAV, over the DP on the true NAV; bootstrap over cases, k sweep, full-length window, scaling.
    Also returns per (ETF, Half) the DP retained (point, 5th, 95th) and the greedy retained."""
    piv = _pivots(halves)
    p = fit_filter(*piv["in_sample"])
    rows: list[tuple[str, str, int, str, dict[str, float]]] = []  # Half, hidden Stock, start tick, ETF, scored_case
    per_tick: dict[tuple[str, str], tuple[float, int]] = {}
    longs: dict[tuple[str, str], list[float]] = {}  # (Stock, ETF) -> DP retained per prefix
    errs: list[tuple[str, list[float]]] = []
    span, prefixes = (0, 0), [0]
    for n, (mid, closed) in piv.items():
        ch = half_chances(halves[n], bots[n], fairs[n][list(WEIGHTS)], fvs[n]).query("kind != 'Quote'")
        shut = closed.any(axis=1)
        for e in WEIGHTS:
            open_feasible = feasible_ceiling(ch.query("name == @e and not closed"))[0]
            per_tick[n, e] = (open_feasible / int((~shut).sum()), int(shut.sum()))

        for a in _pseudo_starts(closed):
            for s in STOCKS:
                for e, r in _case(mid, ch, p, a, PSEUDO, (s,))[1].items():
                    rows.append((n, s, int(mid.index[a]) // 100, e, r))
        if n == "held_out":  # the one full-length Open stretch: evaluation only, fits nothing
            i, j = max(_windows(~shut.to_numpy()), key=lambda w: w[1] - w[0])
            span = (int(mid.index[i]) // 100, int(mid.index[j]) // 100)
            for s in STOCKS:
                err, _ = _case(mid, ch, p, i, j - i + 1, (s,))
                x = err[s].to_numpy(float)
                errs.append((s, [float(x[b : b + BLOCK_LONG].std(ddof=1)) for b in range(1, j - i + 1, BLOCK_LONG)]))
                prefixes = [*range(BLOCK_LONG, j - i, BLOCK_LONG), j - i]  # hidden ticks
                for m in prefixes:
                    for e, r in _case(mid, ch, p, i, m + 1, (s,))[1].items():
                        longs.setdefault((s, e), []).append(r["DP scored"] / r["DP true"])

    def total(e: str, n: str, s: str = "all") -> dict[str, float]:
        got = [r for h, st, _, et, r in rows if (et, h) == (e, n) and s in ("all", st)]
        return {k: sum(r[k] for r in got) for k in got[0]}

    rng = np.random.default_rng(0)
    lines = [
        "### Pseudo-Closed retained fraction (filtered-price ticket 03)",
        "",
        f"The {PSEUDO}-tick pseudo-Closed windows of ticket 02 (5 per Half, each Stock hidden in turn: 15 cases per",
        "Half). Per case and ETF, from a flat Position carried through the window's hidden ticks: Takes and Quotes",
        "after book priority (the Feasible Ceiling's chances), limit 40. chosen = the DP (or greedy floor) choosing",
        "on NAV with the hidden Stock at its Filtered price (the Kalman, parameters fitted in-sample, frozen), in",
        "that NAV's own Edge; scored = the same trades against the true NAV (every Stock at its Mid); gap = chosen -",
        "scored, what estimator error costs; true = the DP (greedy) choosing on the true NAV. DP retained = DP",
        "scored / DP true (the main measure); greedy retained = greedy scored / greedy true. Totals are summed over",
        f"cases before dividing. Interval: 5th-95th percentile over {DRAWS:,} resamples of whole cases (seed 0).",
        "The DP considers positive-Edge units only, so DP true is not a bound on every path: a filter path holding a",
        "unit at a small negative true Edge that frees room can beat it, and retained can pass 1.",
        "",
        "| ETF | Half | hidden | DP chosen | DP scored | gap | DP true | DP retained | 5-95% | greedy chosen "
        "| greedy scored | gap | greedy true | greedy retained | bar |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    retained: dict[tuple[str, str], tuple[float, float, float, float]] = {}
    for e in WEIGHTS:
        for n in halves:
            for s in ("all", *STOCKS):
                t = total(e, n, s)
                r = t["DP scored"] / t["DP true"]
                iv, bar = "", ""
                if s == "all":
                    g = [r for h, _, _, et, r in rows if (et, h) == (e, n)]
                    lo, hi = _ratio_interval(
                        np.array([c["DP scored"] for c in g]), np.array([c["DP true"] for c in g]), rng
                    )
                    retained[e, n] = (r, lo, hi, t["greedy scored"] / t["greedy true"])
                    iv, bar = f"{lo:.3f}-{hi:.3f}", "pass" if r >= RETAIN_BAR else "fail"
                lines.append(
                    f"| {e} | {n} | {s} | {t['DP chosen']:.0f} | {t['DP scored']:.0f} | "
                    f"{t['DP chosen'] - t['DP scored']:.0f} | {t['DP true']:.0f} | {r:.3f} | {iv} | "
                    f"{t['greedy chosen']:.0f} | {t['greedy scored']:.0f} | "
                    f"{t['greedy chosen'] - t['greedy scored']:.0f} | {t['greedy true']:.0f} | "
                    f"{t['greedy scored'] / t['greedy true']:.3f} | {bar} |"
                )
    ok = {e: all(retained[e, n][0] >= RETAIN_BAR for n in halves) for e in WEIGHTS}
    low = {e: all(retained[e, n][1] >= RETAIN_BAR for n in halves) for e in WEIGHTS}
    lines += [
        "",
        f"Bar: DP retained at least {RETAIN_BAR:.0%} per ETF in both Halves: "
        + ", ".join(f"{e} **{'pass' if v else 'fail'}**" for e, v in ok.items())
        + "; at the 5th percentile too: "
        + ", ".join(f"{e} **{'pass' if v else 'fail'}**" for e, v in low.items())
        + ". gap < 0 (scored above chosen): the filter's error shrank the Edge it saw rather than inflating it",
        "(no winner's curse; the mechanism is not checked). Council: TRIO 0.90-0.98, PLUS 0.75-0.91 (0.57-0.84",
        "with NVDA hidden), positions reset per window, no comparator, fitted across both Halves.",
        "",
        "Take rule: take every displayed level with Edge over k against the decision NAV, within the limit, the",
        "Position carried (the greedy floor on Takes over k). scored = filter-chosen, against the true NAV; true =",
        "the same rule on the true NAV; rule retained = scored / true (not the main measure's DP-true denominator).",
        "k chosen per ETF on in-sample scored; held-out at that k. With no cost per trade a higher k only drops",
        "positive-Edge units, so total scored favours k=0 by construction: the sweep tests k > 0, it cannot pick it.",
        "",
        "| ETF | Half | " + " | ".join(f"k={k} scored / true / rule retained" for k in TAKE_K) + " |",
        "|---|---|" + "---|" * len(TAKE_K),
    ]
    tot = {(e, n): total(e, n) for e in WEIGHTS for n in halves}
    best = {e: max(TAKE_K, key=lambda k: tot[e, "in_sample"][f"take {k} scored"]) for e in WEIGHTS}
    for e in WEIGHTS:
        for n in halves:
            r = tot[e, n]
            cells = [
                f"{'**' if k == best[e] else ''}{r[f'take {k} scored']:.0f} / {r[f'take {k} true']:.0f} / "
                f"{r[f'take {k} scored'] / r[f'take {k} true']:.3f}{'**' if k == best[e] else ''}"
                for k in TAKE_K
            ]
            lines.append(f"| {e} | {n} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "k chosen on in-sample (bold): "
        + ", ".join(f"{e} k={k}" for e, k in best.items())
        + "; held-out at that k: "
        + ", ".join(f"{e} {tot[e, 'held_out'][f'take {k} scored']:.0f}" for e, k in best.items())
        + ".",
        "",
        f"Full-length pseudo window: the held-out Open stretch {span[0]}-{span[1]}, tick {span[0]} its last Open",
        f"tick and {span[0] + 1}-{span[1]} hidden ({span[1] - span[0]} ticks), each Stock hidden. Evaluation only: the",
        f"filter is the in-sample fit. Kalman error sd per {BLOCK_LONG} ticks since closure, and DP retained on the",
        "window's first n hidden ticks (each its own DP from flat, so a later column is not the earlier plus more).",
        "",
    ]
    blocks = [f"{b}-{min(b + BLOCK_LONG - 1, span[1] - span[0])}" for b in range(1, span[1] - span[0] + 1, BLOCK_LONG)]
    lines += ["| Stock | " + " | ".join(blocks) + " |", "|---|" + "---|" * len(blocks)]
    lines += [f"| {s} | " + " | ".join(f"{x:.2f}" for x in sd) + " |" for s, sd in errs]
    lines += [
        "",
        "| Stock | ETF | " + " | ".join(f"n={m}" for m in prefixes) + " |",
        "|---|---|" + "---|" * len(prefixes),
    ]
    lines += [f"| {s} | {e} | " + " | ".join(f"{x:.3f}" for x in r) + " |" for (s, e), r in longs.items()]
    lines += [
        "",
        "Scaled Closed-tick range: DP retained (5th / point / 95th) x Open Feasible Ceiling per Open tick x the",
        "Half's Closed ticks (any Stock Closed). Assumes a Closed tick offers the Open per-tick Edge and the filter",
        "keeps the pseudo-window fraction of it; real Closed windows (two Stocks at once, 75 to 1,250 ticks) are",
        "tickets 04-05.",
        "",
        "| ETF | Half | Open Feasible per tick | Closed ticks | 5th | point | 95th |",
        "|---|---|---|---|---|---|---|",
    ]
    for e in WEIGHTS:
        for n in halves:
            f, c = per_tick[n, e]
            r, lo, hi, _ = retained[e, n]
            lines.append(f"| {e} | {n} | {f:.1f} | {c} | {lo * f * c:.0f} | {r * f * c:.0f} | {hi * f * c:.0f} |")
    lines += [
        "",
        "Per case:",
        "",
        "| Half | Stock | start | ETF | DP chosen | DP scored | gap | DP true | greedy chosen | greedy scored | gap "
        "| greedy true |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for n, s, a, e, r in rows:
        lines.append(
            f"| {n} | {s} | {a} | {e} | {r['DP chosen']:.0f} | {r['DP scored']:.0f} | "
            f"{r['DP chosen'] - r['DP scored']:.0f} | {r['DP true']:.0f} | {r['greedy chosen']:.0f} | "
            f"{r['greedy scored']:.0f} | {r['greedy chosen'] - r['greedy scored']:.0f} | {r['greedy true']:.0f} |"
        )
    return lines + [""], retained


REAL_H, REAL_K = (1, 2, 3, 4, 10), 0  # k chosen on in-sample in ticket 03's sweep
FAIRS = ("Filtered price", "PLUS rebuild", "stale NAV", "raw implied")


def _take_fills(takes: pd.DataFrame, k: float, limit: int = LIMIT) -> pd.DataFrame:
    """Take rule: every displayed level with edge over k, best first within each tick, within the limit, the Position
    carried from flat. takes: tick, volume (+ buy), edge, price. Returns the filled tick, volume, edge, price."""
    pos, out = 0, []
    for t, g in takes.query("edge > @k").sort_values("edge", ascending=False).groupby("tick", sort=True):
        for v, e, x in zip(g["volume"], g["edge"], g["price"], strict=True):
            q = int(np.sign(v)) * min(abs(int(v)), limit - pos if v > 0 else limit + pos)
            if q:
                out.append((t, q, e, x))
                pos += q
    return pd.DataFrame(out, columns=["tick", "volume", "edge", "price"])


def _decision_navs(mid: pd.DataFrame, closed: pd.DataFrame, est: pd.DataFrame, rebuilt: pd.DataFrame) -> dict:
    """Per Fair value in FAIRS, the decision NAV per ETF and tick: the Closed Stock(s) at the Filtered price (est, from
    closed_filter), the frozen Mid (stale NAV) or one tick's implied value (raw implied); PLUS rebuild = rebuilt."""
    vals = {
        "Filtered price": mid[list(STOCKS)].where(~closed, est[list(STOCKS)].reindex(mid.index)),
        "stale NAV": mid[list(STOCKS)],
        "raw implied": mid[list(STOCKS)].where(~closed, implied_stocks(mid, closed)),
    }
    nav = {f: pd.DataFrame({e: sum(w * v[s] for s, w in ws.items()) for e, ws in WEIGHTS.items()})
           for f, v in vals.items()}  # fmt: skip
    return nav | {"PLUS rebuild": rebuilt}


def _keeps(
    c: pd.DataFrame, nav: dict, mid: pd.DataFrame, e: str
) -> tuple[dict[tuple[str, int], tuple[float, float, float]], float]:
    """One ETF's chances c (edge against the PLUS rebuild NAV): per Fair value, the take rule at k=REAL_K from flat
    and its keep at the ETF Mid (mid[e]) per h as (units, mean, se); and the DP chosen on the Filtered price's NAV."""
    sign, at = np.sign(c["volume"].to_numpy()), c["tick"].to_numpy()
    reb = nav["PLUS rebuild"][e].reindex(at).to_numpy()
    c = c.assign(price=reb - sign * c["edge"].to_numpy())
    out, dp = {}, 0.0
    for f in FAIRS:
        dec = c.assign(edge=c["edge"] + sign * (nav[f][e].reindex(at).to_numpy() - reb))
        takes = dec.query("kind == 'Take'")
        fills = _take_fills(takes, REAL_K)
        floor = feasible_ceiling(takes.query("edge > @REAL_K"))[1]
        assert np.isclose(fills["edge"].mul(fills["volume"].abs()).sum(), floor), "take rule != greedy floor"
        if f == "Filtered price":
            dp = feasible_ceiling(dec)[0]
        w = fills["volume"].abs().to_numpy(float)
        for h in REAL_H:
            later = mid[e].shift(-h).reindex(fills["tick"]).to_numpy(float)
            side = np.sign(fills["volume"].to_numpy(float))
            m, t = _wmean_t(side * (later - fills["price"].to_numpy(float)), w, h) if len(w) else (0.0, 0.0)
            out[f, h] = (float(w.sum()), m, abs(m / t) if t else np.nan)
    return out, dp


def real_section(halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fvs: dict, fairs: dict) -> list[str]:
    """Real Closed windows: the take rule on each candidate Fair value, keep (Edge - Markout) at the ETF Mid, the
    Filtered price's keep minus each comparator's, the DP as a ceiling under the estimator, and the reopen check."""
    piv = _pivots(halves)
    p = fit_filter(*piv["in_sample"])
    mid_all = pd.concat([m for m, _ in piv.values()])
    closed_all = pd.concat([c for _, c in piv.values()]).astype(bool)
    est = closed_filter(mid_all, closed_all, p)  # one run over both Halves: ANT's held-out window starts at 2501
    stats: dict[tuple[str, str, str, int], tuple[float, float, float]] = {}  # (Fair, ETF, Half, h) -> units, mean, se
    dp, same = {}, {}
    for n, (mid, closed) in piv.items():
        closed = closed.astype(bool)
        nav = _decision_navs(mid, closed, est, fairs[n][list(WEIGHTS)])
        ch = half_chances(halves[n], bots[n], fairs[n][list(WEIGHTS)], fvs[n]).query("kind != 'Quote' and closed")
        for e in WEIGHTS:
            same[n, e] = float(np.nanmax(np.abs(nav["raw implied"][e] - nav["PLUS rebuild"][e])[closed.any(axis=1)]))
            got, dp[n, e] = _keeps(ch.query("name == @e"), nav, mid, e)
            stats |= {(f, e, n, h): v for (f, h), v in got.items()}
    lines = [
        "### Real Closed windows: comparators and reopen check (filtered-price ticket 04)",
        "",
        "Every tick with any Stock Closed (in-sample GOOG 751-2000 with NVDA 1501-1575 too; held-out ANT 2501-3750).",
        f"Per ETF and Half, the take rule: every displayed level with Edge over k={REAL_K} (ticket 03's in-sample",
        "choice) against the decision NAV, best first, within the limit of 40, the Position carried from flat over",
        "the Half's Closed ticks. Decision NAV per Fair value, the Closed Stock(s) at: Filtered price = the Kalman",
        "(in-sample fit, frozen; one causal run over both Halves, so ANT's held-out window starts from its in-sample",
        "Mid at tick 2500; a change in the Closed set restarts it from its own estimate); PLUS rebuild = the rebuilt",
        "NAV (`fair_frame`: TRIO's rebuilt Premium is 0, so TRIO takes nothing); stale NAV = the frozen Mid;",
        "raw implied = `implied_stocks` (one tick's value). Raw implied minus PLUS rebuild NAV, max |diff| on",
        "Closed ticks: " + ", ".join(f"{e} {n} {v:g}" for (n, e), v in same.items()) + " (0: they are one Fair value",
        "reached two ways). keep at h = Edge - Markout(h) = side x (ETF Mid h ticks later - fill price): the Fill",
        "marked at the ETF Mid, as the score marks (positive = we gained; a Markout's sign is the reverse), per",
        "unit, size-weighted; t divided by sqrt(h) for overlap (`_wmean_t`). total = units x mean, ticks.",
        "shortcut: t treats units as independent, but levels taken on one tick share one later Mid and the Fair",
        "values' Fills overlap, so t overstates; take it as a ranking, cluster by tick if a verdict sits near 2.",
        "",
        "| Fair value | ETF | Half | units | " + " | ".join(f"h={h} mean (t)" for h in REAL_H) + " | total h=1 |",
        "|---|---|---|---|" + "---|" * (len(REAL_H) + 1),
    ]
    for f in FAIRS:
        for e in WEIGHTS:
            for n in halves:
                u = stats[f, e, n, 1][0]
                cells = [f"{stats[f, e, n, h][1]:+.2f} ({stats[f, e, n, h][1] / stats[f, e, n, h][2]:.1f})"
                         if u else "-" for h in REAL_H]  # fmt: skip
                tot = f"{u * stats[f, e, n, 1][1]:.0f}" if u else "0"
                lines.append(f"| {f} | {e} | {n} | {u:.0f} | " + " | ".join(cells) + f" | {tot} |")
    lines += [
        "",
        "Filtered price minus each comparator: total (units x mean, ticks) and per-unit mean difference, t =",
        "difference / sqrt(se^2 + se^2) (se as above; no units: that Fair value's keep counts as 0).",
        "",
        "| ETF | Half | comparator | " + " | ".join(f"h={h} total / per unit (t)" for h in REAL_H) + " |",
        "|---|---|---|" + "---|" * len(REAL_H),
    ]
    diff: dict[tuple[str, str, str], float] = {}
    unit: dict[tuple[str, str, str], float] = {}
    for e in WEIGHTS:
        for n in halves:
            for f in FAIRS[1:]:
                cells = []
                for h in REAL_H:
                    (ua, ma, sa), (ub, mb, sb) = stats[FAIRS[0], e, n, h], stats[f, e, n, h]
                    ma, mb = (ma if ua else 0.0), (mb if ub else 0.0)
                    se = np.sqrt((sa if ua else 0.0) ** 2 + (sb if ub else 0.0) ** 2)
                    tot = ua * ma - ub * mb
                    if h == 1:
                        diff[e, n, f], unit[e, n, f] = tot, ma - mb
                    cells.append(f"{tot:+.0f} / {ma - mb:+.2f} ({(ma - mb) / se if se else np.nan:.1f})")
                lines.append(f"| {e} | {n} | {f} | " + " | ".join(cells) + " |")
    flags = [f"{f} {e} {n} ({stats[f, e, n, 2][1]:+.2f}, t {stats[f, e, n, 2][1] / stats[f, e, n, 2][2]:.1f})"
             for f in FAIRS for e in WEIGHTS for n in halves
             if stats[f, e, n, 2][0] and abs(stats[f, e, n, 2][1] / stats[f, e, n, 2][2]) >= 2]  # fmt: skip
    ok = {e: all(diff[e, n, f] > 0 for n in halves for f in FAIRS[1:]) for e in WEIGHTS}
    lines += [
        "",
        "h=2 check (near zero = |t| < 2): " + ("**flag**: " + "; ".join(flags) if flags else "all near zero") + ".",
        "",
        "Bar: Filtered price minus each comparator, total keep at h=1 (what the trades earn, the first odd",
        "horizon), positive in both Halves: "
        + ", ".join(f"{e} **{'pass' if v else 'fail'}**" for e, v in ok.items())
        + ". Against a comparator that takes nothing the pass is against 0: "
        + (
            ", ".join(f"{f} {e} {n}" for f in FAIRS[1:] for e in WEIGHTS for n in halves if not stats[f, e, n, 1][0])
            or "none"
        )
        + ". Passing on volume, with a lower keep per unit than the comparator: "
        + (
            ", ".join(
                f"{f} {e} {n} ({v:+.2f})"
                for (e, n, f), v in unit.items()
                if v < 0 and diff[e, n, f] > 0 and stats[f, e, n, 1][0]
            )
            or "none"
        )
        + ".",
        "",
        "Ceiling under the estimator (not measured Edge: the DP chooses and is scored on the Filtered price's own",
        "NAV, Takes and Quotes after book priority, on the Half's Closed ticks, from flat, Position carried): "
        + "; ".join(
            f"{e} {n} {v:.0f} ({v / int(piv[n][1].astype(bool).any(axis=1).sum()):.1f} per Closed tick)"
            for (n, e), v in dp.items()
        )  # fmt: skip
        + ".",
        "",
        "Reopen check: the Filtered price on each window's last Closed tick against the first reopen Mid (the next",
        "tick). error = estimate - reopen Mid; predicted sd = sqrt(filter sd^2 + step sd^2), one Stock step to the",
        "reopen tick; z = error / predicted sd. Council errors: GOOG +2.0, NVDA -0.5, ANT +0.7 (sign unstated).",
        "",
        "| Stock | last Closed tick | Filtered price | filter sd | reopen Mid | error | predicted sd | z |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in STOCKS:
        for _, j in _windows(closed_all[s].to_numpy()):
            if j + 1 >= len(mid_all):
                continue
            x, sd, reopen = est[s].iloc[j], est[f"{s} sd"].iloc[j], mid_all[s].iloc[j + 1]
            ps = np.hypot(sd, p.step[s])
            lines.append(
                f"| {s} | {int(mid_all.index[j]) // 100} | {x:.2f} | {sd:.2f} | {reopen:g} | {x - reopen:+.2f} | "
                f"{ps:.2f} | {(x - reopen) / ps:+.2f} |"
            )
    return lines + [""]


STRESS_ROWS, FIRST = (50, 250, 1250), 20  # window rows, row 0 the last Open tick: 49 / 249 / 1,249 hidden
ONE = (("ANT",), ("GOOG",), ("NVDA",))
PAIRS = (("ANT", "NVDA"), ("GOOG", "NVDA"), ("ANT", "GOOG"))


def _stress_cell(
    mid: pd.DataFrame, closed: pd.DataFrame, ch: pd.DataFrame, p: FilterParams, length: int, sets, rows: int = 0
) -> tuple[str, dict[str, float]]:
    """Every hidden set on every `length`-row pseudo window, scored on its first `rows` rows (0: all): cases, Kalman
    error sd per estimate (pooled over cases), and DP retained per ETF (scored / true, summed over cases)."""
    starts = _pseudo_starts(closed, length)
    if not starts:
        return "0 | - | - | -", {}
    errs: dict[str, list[np.ndarray]] = {}
    dp = {e: np.zeros(2) for e in WEIGHTS}
    for a in starts:
        for hidden in sets:
            err, r = _case(mid, ch, p, a, rows or length, hidden)
            for g in err:
                errs.setdefault(g, []).append(err[g].to_numpy(float)[1:])
            for e in WEIGHTS:
                dp[e] += (r[e]["DP scored"], r[e]["DP true"])
    ret = {e: float(x[0] / x[1]) for e, x in dp.items()}
    sd = ", ".join(f"{g} {np.concatenate(x).std(ddof=1):.2f}" for g, x in errs.items())
    return f"{len(starts) * len(sets)} | {sd} | " + " | ".join(f"{v:.3f}" for v in ret.values()), ret


def stress_section(halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fvs: dict, fairs: dict) -> list[str]:
    """Stress scenarios for the Filtered price: window length and onset, two Stocks Closed (real and pseudo), all
    three hidden, and wrong parameters; both Halves side by side."""
    piv = _pivots(halves)
    p = fit_filter(*piv["in_sample"])
    chs = {n: half_chances(halves[n], bots[n], fairs[n][list(WEIGHTS)], fvs[n]).query("kind != 'Quote'")
           for n in halves}  # fmt: skip
    low: list[str] = []

    def row(label: str, length: int, sets, rows: int = 0, q: FilterParams = p) -> str:
        cells = []
        for n, (mid, closed) in piv.items():
            text, ret = _stress_cell(mid, closed, chs[n], q, length, sets, rows)
            low.extend(f"{label} {e} {n} {v:.3f}" for e, v in ret.items() if v < RETAIN_BAR)
            cells.append(text)
        return f"| {label} | " + " | ".join(cells) + " |"

    head = " | ".join(f"{n} cases | {n} error sd | {n} TRIO retained | {n} PLUS retained" for n in halves)
    rule = "|---|" + "---|" * 4 * len(halves)
    lines = [
        "### Stress scenarios (filtered-price ticket 05)",
        "",
        "Every table: pseudo-Closed windows inside the Open stretches as in ticket 03 (row 0 the last Open tick,",
        "non-overlapping from each stretch's first tick, flat start, Position carried, Takes and Quotes after book",
        "priority, limit 40), the filter fitted on in-sample and frozen unless stated. error sd = Kalman estimate -",
        "true Mid (of ANT+GOOG when both are hidden) over the hidden ticks, pooled over cases; retained = DP scored /",
        "DP true per ETF, summed over cases (the ticket 03 measure, no interval). A Half with no window that long",
        "shows 0 cases.",
        "",
        "**Window length and onset.** Windows of 50, 250 and 1,250 rows (49, 249 and 1,249 hidden ticks), each",
        f"Stock hidden in turn. first {FIRST}: the 50-row windows' onsets (the most onsets per Half), scored on their",
        f"first {FIRST} hidden ticks only (each its own DP from flat).",
        "",
        f"| window | {head} |",
        rule,
        *(row(f"{m - 1} hidden", m, ONE) for m in STRESS_ROWS),
        row(f"first {FIRST} hidden", STRESS_ROWS[0], ONE, FIRST + 1),
        "",
        "**Two Stocks hidden together** on the 250-row windows (ANT+GOOG enter both ETFs summed, so the filter",
        "estimates their sum). one Stock = ticket 03's cases, for reference.",
        "",
        f"| hidden | {head} |",
        rule,
        row("one Stock", PSEUDO, ONE),
        *(row(" + ".join(h), PSEUDO, (h,)) for h in PAIRS),
        "",
        "**All three Stocks hidden** on the 250-row windows: the filter estimates NVDA (PLUS - TRIO) and ANT+GOOG.",
        "",
        f"| hidden | {head} |",
        rule,
        row("ANT + GOOG + NVDA", PSEUDO, (STOCKS,)),
        "",
        "**Wrong parameters** on the 250-row windows, each Stock hidden in turn: the fitted filter with phi moved",
        "by 0.1 (both ETFs; phi is about -0.8, so +0.1 is weaker reversion) or the Premium innovation sd scaled (both",
        "ETFs; the Stock step sd and the innovation correlation stay fitted).",
        "",
        f"| parameters | {head} |",
        rule,
        row("fitted", PSEUDO, ONE),
        *(
            row(f"phi {d:+.1f}", PSEUDO, ONE, q=replace(p, phi={e: v + d for e, v in p.phi.items()}))
            for d in (0.1, -0.1)
        ),
        *(row(f"sd x{k}", PSEUDO, ONE, q=replace(p, sd={e: v * k for e, v in p.sd.items()})) for k in (0.7, 1.5)),
    ]
    lines += _two_closed_real(halves, bots, fvs, fairs, piv, p)
    lines += [
        "",
        f"Pseudo rows under the {RETAIN_BAR:.0%} retained bar: " + ("; ".join(low) or "none") + ".",
        "",
    ]
    return lines


def _two_closed_real(
    halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fvs: dict, fairs: dict, piv: dict, p: FilterParams
) -> list[str]:
    """The real ticks with two Stocks Closed: ticket 04's take rule and keep, from flat at the window's first tick."""
    mid_all = pd.concat([m for m, _ in piv.values()])
    closed_all = pd.concat([c for _, c in piv.values()]).astype(bool)
    est = closed_filter(mid_all, closed_all, p)
    keeps: dict[tuple[str, str], tuple[dict, float, str]] = {}
    for n, (mid, closed) in piv.items():
        closed = closed.astype(bool)
        two = mid.index[closed.sum(axis=1) == 2]
        if not len(two):
            continue
        span = f"{int(two[0]) // 100}-{int(two[-1]) // 100} ({', '.join(closed.columns[closed.loc[two[0]]])})"
        nav = _decision_navs(mid, closed, est, fairs[n][list(WEIGHTS)])
        ch = half_chances(halves[n], bots[n], fairs[n][list(WEIGHTS)], fvs[n])
        ch = ch[(ch["kind"] != "Quote") & ch["tick"].isin(two)]
        for e in WEIGHTS:
            got, dp = _keeps(ch.query("name == @e"), nav, mid, e)
            keeps[e, n] = (got, dp, span)
    lines = [
        "",
        "**Two Stocks Closed, real.** Ticket 04's take rule (k=0) and keep at the ETF Mid (keep = side x (ETF Mid",
        "h ticks later - price)), on the real ticks with two Stocks Closed only, from flat at the window's first",
        "tick (ticket 04 carried the Position in from the GOOG window). The Filtered price restarts there from its",
        "own GOOG estimate. units, h=1 mean keep (t) and total h=1; ceiling under the estimator = the DP on the",
        "Filtered price's own NAV (not measured Edge). NVDA's reopen error at 1576 is in ticket 04's reopen table.",
        "PLUS rebuild and raw implied take nothing here: with two Stocks Closed and two ETFs they solve the Closed",
        "Stocks from the ETF Mids exactly, so every ETF NAV sits on its Mid and no displayed level has Edge over 0.",
        "",
        "| ETF | Fair value | " + " | ".join(f"{n} units | {n} h=1 mean (t) | {n} total h=1" for n in halves) + " |",
        "|---|---|" + "---|" * 3 * len(halves),
    ]
    for e in WEIGHTS:
        for f in FAIRS:
            cells = []
            for n in halves:
                if (e, n) not in keeps:
                    cells.append("- | - | -")
                    continue
                u, m, se = keeps[e, n][0][f, 1]
                cells.append(f"{u:.0f} | {m:+.2f} ({m / se:.1f}) | {u * m:.0f}" if u else "0 | - | 0")
            lines.append(f"| {e} | {f} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Windows and ceiling under the estimator: "
        + "; ".join(f"{e} {n} {span}: {dp:.0f}" for (e, n), (_, dp, span) in keeps.items())
        + ". A Half not listed has no tick with two Stocks Closed.",
    ]
    return lines


TRADER = HERE / "trader.py"
STAGGER = (100, 75)  # second Stock hidden from this row for this many ticks (the real NVDA window is 75 ticks)
AFTER = 10  # ticks scored after each change of the Closed set, the change tick first
Z_BAR = 1.3


def tick_books(half: pd.DataFrame) -> dict[int, dict[str, dict]]:
    """Per timestamp, each product's book as the Trader sees it: {"BUY": {price: volume}, "SELL": {...}}."""
    books: dict[int, dict[str, dict]] = {}
    for r in half.to_dict("records"):
        books.setdefault(r["timestamp"], {})[r["product"]] = {
            "BUY": {r[f"bid_price_{k}"]: r[f"bid_volume_{k}"] for k in (1, 2, 3)},
            "SELL": {r[f"ask_price_{k}"]: r[f"ask_volume_{k}"] for k in (1, 2, 3)},
        }
    return books


def _fair_steps() -> dict:
    """The Trader's own Fair value step per arm: reset (v1, the file as it stands) and carry (CARRY on)."""
    steps = {}
    for arm in ("reset", "carry"):
        g = import_trader(str(TRADER)).run.__globals__  # a fresh module per import: the arms share nothing
        g["CARRY"] = arm == "carry"
        steps[arm] = g["fair_step"]
    return steps


def covariance_section(half: pd.DataFrame, bots: pd.DataFrame, fv: pd.DataFrame, fair: pd.DataFrame) -> list[str]:
    """Truth-scored covariance check (strategy ticket 04), in-sample only: on each 250-row pseudo window one Stock
    hidden from row 1 and a second hidden on rows STAGGER (the real NVDA change inside GOOG's window, with truth).
    Over the AFTER ticks from each change: z sd of every Closed group's estimate, and DP / greedy retained."""
    books, steps = tick_books(half), _fair_steps()
    mid, closed = _pivots({"in_sample": half})["in_sample"]
    ch = half_chances(half, bots, fair.loc[:, list(WEIGHTS)], fv)
    a0, n = STAGGER
    z: dict[tuple, list[float]] = {}  # (arm, pair, change) -> z per Closed group and tick
    score: dict[tuple, np.ndarray] = {}  # (arm, pair, change) -> DP scored, DP true, greedy scored, greedy true
    for a in _pseudo_starts(closed):
        w = mid.index[a : a + PSEUDO]
        for first, second in (*PAIRS, *(p[::-1] for p in PAIRS)):
            pair = f"{first} then {second}"
            for arm, step in steps.items():
                carry, got = None, {}
                for r, t in enumerate(w):
                    hide = {first} if r else set()
                    hide |= {second} if a0 <= r < a0 + n else set()
                    b = {p: {sd: dict.fromkeys(lv, 0) for sd, lv in x.items()} if p in hide else x
                         for p, x in books[t].items()}  # fmt: skip
                    got[t] = step(b, carry)
                    carry = got[t][2]
                for change, c in (("onset", a0), ("reopen", a0 + n)):
                    ticks = w[c : c + AFTER]
                    zs = z.setdefault((arm, pair, change), [])
                    for t in ticks:
                        zs += [(e - mid.loc[t, g.split("+")].sum()) / sd for g, (e, sd) in got[t][1].items()]
                    for e, ws in WEIGHTS.items():
                        shift = pd.Series({t: got[t][0][e] - sum(v * mid.loc[t, s] for s, v in ws.items())
                                           for t in ticks})  # fmt: skip
                        res = scored_case(
                            ch.loc[(ch["kind"] != "Quote") & (ch["name"] == e) & ch["tick"].isin(list(ticks))], shift
                        )
                        key = (arm, pair, change)
                        score[key] = score.get(key, np.zeros(4)) + np.array(
                            [res["DP scored"], res["DP true"], res["greedy scored"], res["greedy true"]]
                        )

    def cells(keys: list[tuple]) -> list[float]:
        out = []
        for arm in steps:
            zz = np.concatenate([z[arm, *k] for k in keys])
            s = np.sum([score[arm, *k] for k in keys], axis=0)
            out += [float(np.std(zz, ddof=1)), s[0] / s[1], s[2] / s[3]]
        return out

    pairs = sorted({p for _, p, _ in z})
    rows = [((p, c), cells([(p, c)])) for p in pairs for c in ("onset", "reopen")]
    total = cells([(p, c) for p in pairs for c in ("onset", "reopen")])
    adopt = total[0] > Z_BAR and total[4] > total[1]
    lines = [
        "### Covariance reset check (strategy ticket 04)",
        "",
        f"In-sample only. On each of the {len(_pseudo_starts(closed))} in-sample {PSEUDO}-row pseudo windows",
        "(row 0 the last Open tick), the first Stock is hidden from row 1 to the end and the second on rows",
        f"{a0}-{a0 + n - 1} ({n} ticks, the real NVDA window inside GOOG's): two changes of the Closed set with",
        "one Stock still Closed.",
        "Both arms run the Trader's own Fair value step: reset (v1: covariance 0 at every restart) and carry (each",
        f"still-Closed group's variance kept on the diagonal). Scored on the {AFTER} ticks from each change, the",
        "change tick first: z = (estimate - true Mid, of ANT+GOOG when summed) / the filter's sd, every Closed",
        "group pooled; retained = scored / true, DP and greedy (ticket 03's measure, ETF Takes from flat over the",
        f"{AFTER} ticks, both ETFs, summed over windows). The real 1501/1576 change itself has no truth (GOOG is",
        "Closed throughout), so 'GOOG then NVDA' stands in for it.",
        "",
        "| first then second | change | reset z sd | reset DP retained | reset greedy retained | carry z sd "
        "| carry DP retained | carry greedy retained |",
        "|---|---|---|---|---|---|---|---|",
        *(f"| {p} | {c} | " + " | ".join(f"{v:.3f}" for v in v6) + " |" for (p, c), v6 in rows),
        "| all | both | " + " | ".join(f"{v:.3f}" for v in total) + " |",
        "",
        f"Rule: carry is adopted only if reset's z sd is over {Z_BAR} and carry's DP retained beats reset's. "
        f"Reset z sd {total[0]:.3f}; DP retained {total[1]:.3f} reset vs {total[4]:.3f} carry: "
        + ("**carry adopted**." if adopt else "**reset stays**."),
        "",
    ]
    return lines


LAMBDAS = (0.0, -0.1, -0.2, -0.3, -0.4, -0.5, -0.6, -0.7, -0.8)  # λ=0 first: ties keep NAV
LAMBDA_H = (1, 2, 3, 4)


def lambda_section(halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fvs: dict, fairs: dict) -> list[str]:
    """§5(i): DP and take rule choosing on NAV + λ·Premium on Open ticks, scored against NAV and by keep at the ETF
    Mid h = 1-4 (and h=1 net of the exit half spread); λ chosen per ETF on in-sample take-rule scored."""
    piv = _pivots(halves)
    res: dict[tuple[str, str, float], dict[str, float]] = {}
    for n, (mid, _) in piv.items():
        nav = fairs[n][list(WEIGHTS)]
        ch = half_chances(halves[n], bots[n], nav, fvs[n]).query("kind != 'Quote' and not closed")
        spread = halves[n].pivot(index="timestamp", columns="product", values="spread").sort_index()
        for e in WEIGHTS:
            c = ch.query("name == @e")
            sign, at = np.sign(c["volume"].to_numpy()), c["tick"].to_numpy()
            prem = (mid[e] - nav[e]).reindex(at).to_numpy(float)
            c = c.assign(price=nav[e].reindex(at).to_numpy(float) - sign * c["edge"].to_numpy(), score=c["edge"])
            for lam in LAMBDAS:
                dec = c.assign(edge=c["edge"] + sign * lam * prem)  # Fair NAV + λ·Premium: buy edge rises by λ·P
                r: dict[str, float] = dict(zip(("DP scored", "greedy scored"), feasible_ceiling(dec), strict=True))
                takes = dec.query("kind == 'Take'")
                r["take scored"] = feasible_ceiling(takes.query("edge > @REAL_K"))[1]
                fills = _take_fills(takes, REAL_K)
                floor = feasible_ceiling(takes.drop(columns="score").query("edge > @REAL_K"))[1]
                assert np.isclose(fills["edge"].mul(fills["volume"].abs()).sum(), floor), "take rule != greedy floor"
                if lam == 0:
                    assert np.isclose(r["DP scored"], feasible_ceiling(c.drop(columns="score"))[0]), "λ=0 != NAV DP"
                w, side = fills["volume"].abs().to_numpy(float), np.sign(fills["volume"].to_numpy(float))
                r["units"] = float(w.sum())
                for h in LAMBDA_H:
                    later = mid[e].shift(-h).reindex(fills["tick"]).to_numpy(float)
                    r[f"keep {h}"] = float(np.nansum(w * side * (later - fills["price"].to_numpy(float))))
                exit_half = spread[e].shift(-1).reindex(fills["tick"]).to_numpy(float) / 2
                r["net 1"] = r["keep 1"] - float(np.nansum(w * exit_half))
                res[e, n, lam] = r
    open_ticks = {n: int((~shut.astype(bool).any(axis=1)).sum()) for n, (_, shut) in piv.items()}
    best = {e: max(LAMBDAS, key=lambda lam: res[e, "in_sample", lam]["take scored"]) for e in WEIGHTS}
    adopt = {e: res[e, "held_out", lam]["take scored"] >= res[e, "held_out", 0.0]["take scored"]
             for e, lam in best.items()}  # fmt: skip
    cols = ("DP scored", "greedy scored", "take scored", "units", *(f"keep {h}" for h in LAMBDA_H), "net 1")
    lines = [
        "### §5(i): Fair = NAV + λ·Premium (filtered-price ticket 06)",
        "",
        "Open ticks only (every Stock open, so NAV is every Stock at its Mid), per ETF and Half, from flat, the",
        "Position carried, limit 40, Takes and Quotes after book priority. Premium = ETF Mid - NAV. The DP, the",
        f"greedy floor and the take rule (every displayed level with Edge over k={REAL_K}, ticket 03's choice) choose",
        "on Fair = NAV + λ·Premium; scored = the same trades' Edge against NAV (the yardstick λ does not set).",
        "keep h = side x (ETF Mid h ticks later - fill price), summed over the take rule's units (the overlay's",
        "yardstick at h=1, which λ ≈ phi aims at); net 1 = keep 1 less the half spread at h=1 (crossing back, as",
        "ticket 08's overlay). λ chosen per ETF on in-sample take scored (bold); adopted only if held-out take",
        "scored does not fall against λ=0 (the Edge keep rule). λ=0's DP scored equals the NAV DP (asserted); the",
        "DP considers positive-Edge units only, so a λ ≠ 0 path can still pass it.",
        "",
        "| ETF | Half | λ | " + " | ".join(cols) + " | take scored per Open tick |",
        "|---|---|---|" + "---|" * (len(cols) + 1),
    ]
    for e in WEIGHTS:
        for n in halves:
            for lam in LAMBDAS:
                r, b = res[e, n, lam], "**" if lam == best[e] else ""
                lines.append(
                    f"| {e} | {n} | {b}{lam:+.1f}{b} | "
                    + " | ".join(f"{r[k]:.0f}" for k in cols)
                    + f" | {r['take scored'] / open_ticks[n]:.1f} |"
                )
    deltas = ("take scored", *(f"keep {h}" for h in LAMBDA_H), "net 1")
    lines += [
        "",
        "λ chosen on in-sample, against λ=0 per Half (chosen minus λ=0, ticks): take scored / "
        + " / ".join(deltas[1:])
        + ". Adoption rests on take scored (NAV) alone; the keep columns are the Markout view.",
        "",
    ]
    for e, lam in best.items():
        held, base = res[e, "held_out", lam]["take scored"], res[e, "held_out", 0.0]["take scored"]
        diffs = "; ".join(
            f"{n} " + " / ".join(f"{res[e, n, lam][k] - res[e, n, 0.0][k]:+.0f}" for k in deltas) for n in halves
        )
        lines.append(
            f"- {e}: λ={lam:+.1f}, held-out {held:.0f} vs {base:.0f} ({held / base - 1:+.1%}): "
            f"**report λ={lam if adopt[e] else 0.0:+.1f}**. {diffs}."
        )
    far = LAMBDAS[-1]  # the grid end, nearest the fitted phi (about -0.8)
    net = {(e, n): (res[e, n, far]["net 1"] - res[e, n, 0.0]["net 1"]) / open_ticks[n] for e in WEIGHTS for n in halves}
    lines += [
        "",
        "Against ticket 08's overlay (Premium noise structure section: Fair = NAV + the AR(1) forecast, phi",
        f"fitted, gains marked at the next Mid, fails net of the exit spread): λ={far:+.1f} here is about that rule,",
        f"but a take rule with the limit and the Position carried, where 08 took within a tick from flat. λ={far:+.1f}",
        "minus λ=0, per Open tick, keep 1 / net 1 / take scored (NAV): "
        + "; ".join(
            f"{e} {n} "
            + " / ".join(
                f"{(res[e, n, far][k] - res[e, n, 0.0][k]) / open_ticks[n]:+.1f}"
                for k in ("keep 1", "net 1", "take scored")
            )
            for e in WEIGHTS
            for n in halves
        )
        + f". net 1 positive in {sum(v > 0 for v in net.values())} of {len(net)} cells: "
        + (
            "08's fail net of the exit spread holds here too."
            if all(v <= 0 for v in net.values())
            else "08's fail does not carry over cell for cell; with the Position carried a Fill need not be"
            " crossed back at h=1, so net 1 is a harsher yardstick than the score's, and take scored (NAV) is the test."
        )
        + (
            " keep 2 falls at every λ < 0 in every cell (the Premium's two-tick echo): the λ gain is a one-tick effect."
            if all(
                res[e, n, lam]["keep 2"] < res[e, n, 0.0]["keep 2"]
                for e in WEIGHTS
                for n in halves
                for lam in LAMBDAS[1:]
            )
            else " keep 2 does not fall at every λ < 0."
        ),
        "",
    ]
    return lines


def max_feasible_section(
    halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fvs: dict, ffairs: dict, retained: dict
) -> list[str]:
    """New maximum Feasible Ceiling: ticket 06's waterfall per product and Half with ETF NAV on Closed ticks at the
    Filtered price (ffairs: filtered_fairs), in three forms: under the estimator, scored against the truth by ticket
    03's retained interval, and the greedy floor. retained: (ETF, Half) -> (DP point, 5th, 95th, greedy point)."""
    cols = ["raw", "limit per tactic", "shared limit (double counted room)", "book priority"]
    heads = [*cols, "ceiling under the estimator", "of which Closed", "estimator error", "truth 5th", "truth point"]
    heads += ["truth 95th", "greedy floor", "old Feasible"]
    lines = [
        "### New maximum Feasible Ceiling (filtered-price ticket 07)",
        "",
        "Ticket 06's waterfall (Feasible Ceiling section) rerun with ETF NAV on Closed ticks at the Filtered price",
        "(in-sample fit, frozen, one causal run over both Halves; glossary: NAV is the Stocks at their Fair values),",
        f"so the ETFs' Closed ticks are no longer deducted. Limit {LIMIT}, Takes and Quotes sharing one Position from",
        "flat, Position carried. A Closed Stock has no volume, so the Stocks keep their old rows. Deductions as in",
        "ticket 06 (beyond 3 levels: 0, left out); the old '- Closed' is replaced by '- estimator error':",
        "- ceiling under the estimator = the DP choosing and scored on the Filtered price's NAV, every tick. Not",
        "  measured Edge: on Closed ticks the filter is graded on itself. of which Closed = it minus the DP on Open",
        "  ticks alone (= old Feasible).",
        "- estimator error = (1 - DP retained) x of which Closed: what choosing on the filter instead of the true NAV",
        "  costs, at ticket 03's pseudo-Closed DP retained (trades chosen on the filter, scored on the true NAV, over",
        "  the DP on the true NAV). truth 5th / point / 95th = old Feasible + DP retained (5th / point / 95th) x of",
        "  which Closed. The DP on the filter stands in for the DP on the true NAV, which Closed ticks don't show; on",
        "  pseudo windows it is 0.95-0.99 of it, so the range leans low.",
        "- greedy floor = greedy on Open ticks + greedy retained x (greedy on every tick - greedy on Open ticks).",
        "",
        "| product | Half | " + " | ".join(heads) + " |",
        "|---|---|" + "---|" * len(heads),
    ]
    total: dict[str, dict[str, float]] = {}
    for n, half in halves.items():
        ch = half_chances(half, bots[n], ffairs[n], fvs[n])
        for prod, g in ch.groupby("name"):
            etf = prod in WEIGHTS
            w = _waterfall(g.assign(closed=False) if etf else g)  # an ETF's Closed ticks now have a Fair value
            old, old_greedy = feasible_ceiling(g.query("not closed and kind != 'Quote'"))
            c, gc = w["Feasible"] - old, w["greedy"] - old_greedy
            r, lo, hi, gr = retained[prod, n] if etf else (1.0, 1.0, 1.0, 1.0)
            row = {k: w[k] for k in cols} | {
                "ceiling under the estimator": w["Feasible"],
                "of which Closed": c,
                "estimator error": (1 - r) * c,
                "truth 5th": old + lo * c,
                "truth point": old + r * c,
                "truth 95th": old + hi * c,
                "greedy floor": old_greedy + gr * gc,
                "old Feasible": old,
            }
            total[n] = {k: total.get(n, {}).get(k, 0.0) + v for k, v in row.items()}
            lines.append(f"| {prod} | {n} | " + " | ".join(f"{row[k]:.0f}" for k in heads) + " |")
    for n, t in total.items():
        lines.append(f"| **all five** | {n} | " + " | ".join(f"**{t[k]:.0f}**" for k in heads) + " |")
    lines += [
        "",
        "Round total against the old Feasible Ceiling (Open ticks only for the ETFs): "
        + "; ".join(
            f"{n} under the estimator {t['ceiling under the estimator']:,.0f} (x{t['ceiling under the estimator'] / t['old Feasible']:.2f}), "  # noqa: E501
            f"truth {t['truth 5th']:,.0f}-{t['truth 95th']:,.0f} (point {t['truth point']:,.0f}), "
            f"greedy floor {t['greedy floor']:,.0f}, old {t['old Feasible']:,.0f}"
            for n, t in total.items()
        )
        + ".",
        "",
    ]
    return lines


def _closure(half: pd.DataFrame, bots: pd.DataFrame) -> pd.DataFrame:
    """Per open Stock and tick (next tick open too): the taking rule against its ETF-implied value, marked at the
    next Mid, net of crossing back at the next half spread; signal = Mid off implied by more than half the spread.

    shortcut: limit within a tick from flat, exit volume ignored, as _overlay; carry Positions if a strategy uses it.
    """
    book, bot = build_book_index(half), build_book_index(bots, levels=1)
    mid = half.pivot(index="timestamp", columns="product", values="mid").sort_index()
    spread = half.pivot(index="timestamp", columns="product", values="spread").sort_index()
    closed = (
        half.pivot(index="timestamp", columns="product", values="closed").sort_index().reindex(columns=list(STOCKS))
    )
    imp = implied_stocks(mid, closed)
    nxt, half_sp, shut_next = mid.shift(-1), spread.shift(-1) / 2, closed.shift(-1, fill_value=True)
    out = []
    for t in mid.index:
        live = [s for s in STOCKS if not closed.at[t, s] and not shut_next.at[t, s] and pd.notna(imp.at[t, s])]
        if not live:
            continue
        books = {p: orders_from_index(book, t, p) for p in mid.columns}
        bt = {p: bot_orders_from_index(bot, t, p) for p in mid.columns}
        got = tick_ceiling(books, bt, {s: float(imp.at[t, s]) for s in live}, mark={s: nxt.at[t, s] for s in live})
        got = got.query("tactic == 'taking'").set_index("name")
        for s in live:
            u, mk = float(got.at[s, "units"]), float(got.at[s, "marked"])
            out.append(
                dict(timestamp=t, name=s, any_closed=bool(closed.loc[t].any()), units=u, ticks=got.at[s, "ticks"],
                     signal=abs(mid.at[t, s] - imp.at[t, s]) > spread.at[t, s] / 2, marked=mk,
                     net=mk - u * half_sp.at[t, s])
            )  # fmt: skip
    return pd.DataFrame(out)


def risk_section(
    halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fvs: dict, findings: Findings
) -> list[str]:
    """Hedge and stacking priced as risk controls (Edge cost against variance removed); the closure signal sized."""
    lines = [
        "### Hedge, priced",
        "",
        "One ETF unit held h ticks, Open ticks at both ends. Unhedged risk: sd of the ETF Mid change. Hedged (the",
        "ETF's Stocks sold at its weights): sd of the Premium change. Cost: crossing each Stock Take in and out,",
        "sum of weight x the Stock's mean spread on Open ticks (a full spread per Stock unit). var removed: share",
        "of the unhedged variance; p5: 5th percentile of the change. sd removed > cost is a scale check, not the",
        "CLAUDE.md keep rule, which needs a strategy's Inventory PnL. Scales linearly in units; a Closed Stock",
        f"can't be hedged. Max hedged: ETF units whose Stocks fit the Stock limit of {LIMIT} (NVDA's weight 2 caps",
        f"PLUS at {LIMIT // 2}).",
        "",
        "| ETF | Half | cost / unit | max hedged | h | n | sd unhedged | sd hedged | sd removed | var removed "
        "| p5 unhedged | p5 hedged | removed / cost | sd removed > cost |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    stack = [
        "",
        "### Stacking TRIO and PLUS, priced",
        "",
        f"Both ETFs held at {LIMIT} units each over one tick (Open ticks at both ends), per Half. Mid: unhedged",
        "(ETF Mid changes); Premium: each ETF hedged (Premium changes). Books: same sign (+40, +40), opposite",
        "(+40, -40), signal (each short 40 where its Premium > 0, long where < 0, the taking rule's side).",
        "separate = sd if the two were independent; both = sd of the pair; netting = 1 - var both / var separate",
        "(> 0: the Positions partly cancel; < 0: they stack). Holding both costs no Edge; the limit is per product.",
        "",
        "| Half | view | corr of changes | book | sd separate | sd both | netting |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, half in halves.items():
        prem = _premiums(fvs[name])
        mid = half.pivot(index="timestamp", columns="product", values="mid").sort_index()
        open_sp = {st: half.loc[(half["product"] == st) & ~half["closed"], "spread"] for st in STOCKS}
        cost_s = {st: float(np.mean(sp.to_numpy(dtype=float))) for st, sp in open_sp.items()}
        for etf, ws in WEIGHTS.items():
            cost = sum(w * cost_s[st] for st, w in ws.items())
            cap = min(LIMIT // w for w in ws.values())
            x = prem[etf]
            for h in HEDGE_HORIZONS:
                dp = x.shift(-h) - x
                dm = (mid[etf].shift(-h) - mid[etf]).where(dp.notna())
                vu, vh = (v.to_numpy(dtype=float) for v in (dm, dp))
                su, sh = (float(np.nanstd(v, ddof=1)) for v in (vu, vh))
                n = int(dp.notna().to_numpy().sum())
                lines.append(
                    f"| {etf} | {name} | {cost:.2f} | {cap} | {h} | {n} | {su:.2f} | {sh:.2f} | "
                    f"{su - sh:.2f} | {1 - sh**2 / su**2:.3f} | "
                    f"{np.nanpercentile(vu, 5):.1f} | {np.nanpercentile(vh, 5):.1f} | {(su - sh) / cost:.2f} | "
                    f"{'yes' if su - sh > cost else 'no'} |"
                )
        t_, p_ = (prem[e] for e in WEIGHTS)
        dpt, dpp = t_.shift(-1) - t_, p_.shift(-1) - p_
        ok = dpt.notna() & dpp.notna()
        one = pd.Series(1.0, index=t_.index)
        books = {"same sign": (one, one), "opposite": (one, -one), "signal": (-np.sign(t_), -np.sign(p_))}
        views = {
            "Mid": (mid["ETF_AI_TRIO"].diff().shift(-1), mid["ETF_NVDA_PLUS"].diff().shift(-1)),
            "Premium": (dpt, dpp),
        }
        for view, (a, b) in views.items():
            a, b = a[ok], b[ok]
            r = float(a.corr(b))
            for book, (xt, xp) in books.items():
                xt, xp = LIMIT * xt[ok], LIMIT * xp[ok]
                sep = float(np.sqrt((xt * a).var(ddof=1) + (xp * b).var(ddof=1)))
                both = float((xt * a + xp * b).std(ddof=1))
                stack.append(
                    f"| {name} | {view} | {r:+.3f} | {book} | {sep:.1f} | {both:.1f} | {1 - both**2 / sep**2:+.3f} |"
                )

    clos = [
        "",
        "### Closure signal (council idea 9), sized",
        "",
        "Each open Stock against its ETF-implied value (NVDA = PLUS - TRIO; ANT, GOOG = TRIO - NVDA - the other,",
        "unknown when the other is Closed), never its own Mid. Ticks: the Stock open now and next tick, implied known.",
        "signal: Mid off implied by more than half the spread. units / Edge vs implied: tick_ceiling's taking rule",
        f"against the implied value (every displayed level better than it, at most {LIMIT} a side, from flat).",
        "marked: those units valued at the Stock's next Mid; net: less crossing back at the next half spread.",
        "Rows: all Stocks open, and any Stock Closed (the closure windows idea 9 is about). With ANT or GOOG Closed",
        "the ETFs give only ANT + GOOG, so the other one has no implied value: idea 9 is measurable on NVDA only.",
        "",
        "| Stock | Half | when | ticks | signal ticks | share | units | Edge vs implied | marked | net "
        "| marked / tick |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    res: dict[str, dict[str, tuple[float, float]]] = {}
    for name, half in halves.items():
        c = _closure(half, bots[name])
        for st in STOCKS:
            for label, sel in (("all open", False), ("any Closed", True)):
                g = c.loc[(c["name"] == st) & (c["any_closed"] == sel)]
                if g.empty:
                    clos.append(f"| {st} | {name} | {label} | 0 | | | | | | | |")
                    continue
                n, sig = len(g), int(g["signal"].to_numpy().sum())
                u, ce, mk, net = (float(g[k].to_numpy(dtype=float).sum()) for k in ("units", "ticks", "marked", "net"))
                clos.append(
                    f"| {st} | {name} | {label} | {n} | {sig} | {sig / n:.3f} | {u:.0f} | {ce:.0f} | {mk:.0f} | "
                    f"{net:.0f} | {mk / n:+.2f} |"
                )
            res.setdefault(st, {})[name] = _mean_t(c.query("name == @st")["marked"].to_numpy(dtype=float))
    for st, r in res.items():
        findings.record(f"{st} closure signal: taking vs implied, marked at next Mid (per tick)", r["in_sample"],
                        r["held_out"])  # fmt: skip
    return lines + stack + clos + [""]


def _fmt(r: tuple) -> str:
    """A findings row as in-sample / held-out effect with t."""
    (a, ta), (b, tb) = r[1], r[2]
    return f"{a:+.3g} (t {ta:.1f}) / {b:+.3g} (t {tb:.1f})"


def _ceil(
    per_half: dict[str, pd.DataFrame], name: str, prod: str, tactic: str, closed: bool = False, cand: str = "rebuilt"
) -> float:
    """One tactic's Ceiling (Edge at the limit) summed over a Half's Open or Closed ticks."""
    g = per_half[name].query("name == @prod and tactic == @tactic and closed == @closed and candidate == @cand")
    return float(np.nansum(g["ticks"].to_numpy(dtype=float)))


def _frames(halves: dict[str, pd.DataFrame], fvs: dict) -> dict[str, dict]:
    """Per Half: Mid and Mid change per timestamp and product, rebuilt Premium (Open ticks), Closed flag per Stock."""
    out = {}
    for n, h in halves.items():
        mid, dmid = (h.pivot(index="timestamp", columns="product", values=c).sort_index() for c in ("mid", "dmid"))
        closed = fvs[n][[f"{s} closed" for s in STOCKS]].set_axis(list(STOCKS), axis=1).astype(bool)
        out[n] = dict(mid=mid, dmid=dmid, prem=_premiums(fvs[n]), closed=closed)
    return out


def checklist_section(
    halves: dict[str, pd.DataFrame], bots: dict[str, pd.DataFrame], fvs: dict, per_half: dict, findings: Findings
) -> list[str]:
    """Opportunity checklist: the organiser's patterns, council ideas 1-10, dead ideas re-tested, generator structure.

    Reads tests recorded by the earlier sections, so it runs after them."""
    names, products = list(halves), sorted(halves["in_sample"]["product"].unique())
    fr = _frames(halves, fvs)
    rows: dict[str, tuple] = {r[0]: r for r in findings.rows}
    both = lambda f: " / ".join(f(n) for n in names)  # noqa: E731
    etfs = list(WEIGHTS)
    items: list[tuple[str, str, str]] = []
    detail: list[str] = []

    # Stable / drifting
    drift = {p: rows[f"{p} drift (mean Mid change per tick)"] for p in products}
    found = [p for p, r in drift.items() if r[3]]
    items.append(
        (
            "Stable / drifting assets",
            f"found: {', '.join(found)}" if found else "absent: no product's drift holds in both Halves",
            "drift per tick: "
            + "; ".join(f"{p} {_fmt(r)}" for p, r in drift.items())
            + ". An ETF's Fair value is its NAV, which moves with the Stocks",
        )
    )

    # Wide fills
    empty, band = {}, {}
    for n, h in halves.items():
        o = h.loc[~h["closed"]]
        empty[n] = int((o[["bid_volume_1", "ask_volume_1"]] <= 0).to_numpy().sum())
        b = bots[n].merge(h[["timestamp", "product", "mid"]], on=["timestamp", "product"])
        dev = np.r_[
            (b["bid_price_1"] - b["mid"])[b["bid_volume_1"] > 0], (b["mid"] - b["ask_price_1"])[b["ask_volume_1"] > 0]
        ]
        band[n] = f"{dev.min():+g} to {dev.max():+g}"
    items.append(
        (
            "Wide fills",
            "absent: no book side is ever empty on Open ticks, so no wider Bot fill exists to catch",
            f"empty best levels on Open ticks {both(lambda n: str(empty[n]))}; Bot price - Mid (side-signed) "
            f"{both(lambda n: band[n])}: a fixed band around the Mid; ETF Bots ignore NAV (Bots against Fair value)",
        )
    )

    # Predictable Bots
    detail += [
        "#### Predictable Bots",
        "",
        "Per tick and product, the product's Open ticks only: activity = live Bot sides (0-2), direction = buy - sell",
        "size. Period = the largest periodogram peak, tested by Fisher's g (findings t = normal quantile of p, p >= .5",
        "-> 0; effect = the period). Across Halves: the i-th Open tick in-sample against the i-th held-out, t = r",
        "sqrt(n-2)/sqrt(1-r^2) (one number, not a findings test; |t| >= 2 counts as a repeat).",
        "",
        "| product | series | in-sample period | g | p | held-out period | g | p | across-Halves r (t) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    periodic, repeat = [], []
    for p in products:
        ser: dict[str, dict[str, np.ndarray]] = {}
        for n in names:
            b = bots[n].query("product == @p").set_index("timestamp").sort_index()
            if p in STOCKS:
                b = b.loc[~fr[n]["closed"][p].reindex(b.index).to_numpy(dtype=bool)]
            bv, av = b["bid_volume_1"].to_numpy(dtype=float), b["ask_volume_1"].to_numpy(dtype=float)
            ser[n] = {"activity": (bv > 0).astype(float) + (av > 0), "direction": bv - av}
        for k in ("activity", "direction"):
            fg = {n: fisher_g(ser[n][k]) for n in names}
            m = min(len(v[k]) for v in ser.values())
            r, t = _r_t(float(np.corrcoef(ser[names[0]][k][:m], ser[names[1]][k][:m])[0, 1]), m)
            cells = " | ".join(f"{per:.1f} | {g:.4f} | {pv:.3g}" for per, g, pv in fg.values())
            detail.append(f"| {p} | {k} | {cells} | {r:+.3f} ({t:.1f}) |")
            name = f"{p} Bot {k} periodicity (Fisher g; effect = peak period in ticks)"
            if findings.record(name, *((per, float(norm.isf(min(pv, 0.5)))) for per, _, pv in fg.values())):
                periodic.append(f"{p} {k}")
            if abs(t) >= 2:
                repeat.append(f"{p} {k} r {r:+.3f} (t {t:.1f})")
    hits = [f"periodic: {', '.join(periodic)}"] * bool(periodic) + [f"repeat: {'; '.join(repeat)}"] * bool(repeat)
    items.append(
        (
            "Predictable Bots",
            "found: " + "; ".join(hits) if hits else "absent: no period holds, no repeat across Halves",
            f"{len(products) * 2} periodicity tests, {len(products) * 2} across-Half correlations; "
            "see Predictable Bots",
        )
    )

    # Mean reversion to a fixed level
    adf_rows = {p: rows[f"{p} ADF level coefficient (t = normal quantile of ADF p)"] for p in products}
    rev = [p for p, r in adf_rows.items() if r[3]]
    phi = {e: rows[f"{e} Premium AR(1) phi (each Half fitted alone)"] for e in etfs}
    items.append(
        (
            "Mean reversion to a fixed level",
            f"found: {', '.join(rev)}" if rev else "absent: no product's ADF holds in both Halves",
            "ADF coef: "
            + "; ".join(f"{p} {_fmt(r)}" for p, r in adf_rows.items())
            + ". The ETFs revert to their NAV, a moving level: Premium AR(1) phi "
            + "; ".join(f"{e} {_fmt(r)}" for e, r in phi.items()),
        )
    )

    items.append(("Options", "absent", f"the only products are {', '.join(products)}; no strike or expiry"))
    cols = list(bots[names[0]].columns)
    items.append(
        (
            "Named counterparties",
            "absent" if not any("buyer" in c or "seller" in c for c in cols) else "found",
            f"Bot file columns: {', '.join(cols)}; no buyer or seller IDs",
        )
    )

    # Product groups: constant sums / mirrors among the Stocks, co-movement
    ratio = {}
    for n in names:
        lv = fr[n]["mid"][list(STOCKS)].where(~fr[n]["closed"])
        ratio[n] = min(
            float((lv[a] + s * lv[b]).std() / min(lv[a].std(), lv[b].std()))
            for i, a in enumerate(STOCKS)
            for b in STOCKS[i + 1 :]
            for s in (1, -1)
        )
    pairs = [f"{a}/{b}" for i, a in enumerate(STOCKS) for b in STOCKS[i + 1 :]]
    co = {q: rows[f"{q} Mid change correlation"] for q in pairs}
    items.append(
        (
            "Product groups",
            "found only as the ETFs (next row); among the Stocks no constant sum, mirror, snap-back or beta "
            "relationship, a weak common factor",
            f"lowest sd(Stock +- Stock) / smaller sd {both(lambda n: f'{ratio[n]:.3f}')} (0 = constant); "
            "Stock Mid-change correlations (equal sds, so beta = r, far from 0.6) "
            + "; ".join(f"{q} {_fmt(r)} {'holds' if r[3] else 'does not hold'}" for q, r in co.items())
            + "; Stock lag-1 ACF (snap-back would be negative) "
            + "; ".join(f"{st} {_fmt(rows[f'{st} autocorrelation lag 1'])}" for st in STOCKS)
            + "; the ETFs' Mid snap-back is the Premium reverting to NAV (Baskets)",
        )
    )

    # Baskets
    def prem_stats(n: str) -> str:
        p = fr[n]["prem"]
        d = (p["ETF_NVDA_PLUS"] - p["ETF_AI_TRIO"]).dropna()
        cells = [f"{e.split('_')[-1]} {p[e].mean():+.2f} sd {p[e].std():.1f}" for e in etfs]
        return ", ".join(cells) + f", PLUS - TRIO - NVDA {d.mean():+.2f} sd {d.std():.1f}"

    items.append(
        (
            "Baskets",
            "found: TRIO = ANT + GOOG + NVDA and PLUS = ANT + GOOG + 2 NVDA hold to integer noise with no offset",
            f"Premium on Open ticks (mean, sd) {both(prem_stats)}; basket arbitrage Ceiling "
            + both(
                lambda n: ", ".join(
                    f"{e.split('_')[-1]} {_ceil(per_half, n, e, 'basket arbitrage'):,.0f}" for e in etfs
                )
            )
            + "; constant offset tests: "
            + "; ".join(_fmt(rows[f"{e} constant offset Mid - NAV (Open ticks)"]) for e in etfs),
        )
    )

    # Council ideas 1-10
    def per_etf(f) -> str:
        return both(lambda n: ", ".join(f"{e.split('_')[-1]} {f(n, e)}" for e in etfs))

    keep = {(e, h): rows[f"{e} Take at touch beyond NAV keep({h})"] for e in etfs for h in (1, 2)}
    over = {
        (e, c): rows[f"{e} overlay - current taking, {c} at next Mid (per tick)"]
        for e in etfs
        for c in ("marked", "net")
    }
    edge1 = {(e, s): rows[f"{e} {s} Offset 1 Edge vs Fair value"] for e in etfs for s in ("buy", "sell")}

    def sd_open(n: str, e: str, c: str) -> float:
        shut = fr[n]["closed"].any(axis=1)
        return float(fvs[n].loc[~shut, f"{e} {c}"].std())

    def hedge(n: str, e: str, h: int) -> float:
        x, m = fr[n]["prem"][e], fr[n]["mid"][e]
        dp = x.shift(-h) - x
        return float(1 - dp.var() / (m.shift(-h) - m).where(dp.notna()).var())

    shut_n = {n: int(fr[n]["closed"].any(axis=1).sum()) for n in names}
    ideas = [
        (
            "1 Depth-aware taking around NAV",
            "viable: the largest ETF Ceiling",
            "Ceilings per tactic (taking), Feasible Ceiling",
            "taking Ceiling, Open ticks " + per_etf(lambda n, e: f"{_ceil(per_half, n, e, 'taking'):,.0f}"),
        ),
        (
            "2 Noise-timing overlay",
            "fails net of the exit spread",
            "Premium noise structure (overlay)",
            "forecast - current per tick, marked: "
            + "; ".join(f"{e.split('_')[-1]} {_fmt(over[e, 'marked'])}" for e in etfs)
            + "; net: "
            + "; ".join(f"{e.split('_')[-1]} {_fmt(over[e, 'net'])}" for e in etfs),
        ),
        (
            "3 Passive makers on both ETFs",
            "viable: Bots fill Quotes (the council's 'no fill model' is wrong)",
            "Ceilings per tactic (market making), Quote Fills and Markouts",
            "market making Ceiling, Open ticks "
            + per_etf(lambda n, e: f"{_ceil(per_half, n, e, 'market making'):,.0f}")
            + "; Offset 1 Edge vs Fair value "
            + "; ".join(f"{e.split('_')[-1]} {s} {_fmt(r)}" for (e, s), r in edge1.items()),
        ),
        (
            "4 Fast vs slow baseline, exit rule",
            "facts only (no rule chosen): NAV beats the ETF's own smoothed Mid",
            "Fair value candidates, Take Markouts",
            "Premium sd Open ticks, rebuilt vs smoothed "
            + per_etf(lambda n, e: f"{sd_open(n, e, 'rebuilt'):.1f} vs {sd_open(n, e, 'smoothed'):.1f}")
            + "; Take keep(1) "
            + "; ".join(f"{e.split('_')[-1]} {_fmt(keep[e, 1])}" for e in etfs)
            + "; keep(2) "
            + "; ".join(f"{e.split('_')[-1]} {_fmt(keep[e, 2])}" for e in etfs),
        ),
        (
            "5 Generic Closed flag",
            "found: needed; the rule finds every window",
            "Closed Stocks, Fair value candidates",
            f"ticks with a Stock Closed {both(lambda n: str(shut_n[n]))}; stale Premium on Closed ticks "
            + per_etf(lambda n, e: f"{fvs[n].loc[fr[n]['closed'].any(axis=1), f'{e} stale'].mean():+.1f}")
            + "; PLUS taking Ceiling on Closed ticks, stale vs rebuilt "
            + both(
                lambda n: (
                    f"{_ceil(per_half, n, 'ETF_NVDA_PLUS', 'taking', True, 'stale'):,.0f} vs "
                    f"{_ceil(per_half, n, 'ETF_NVDA_PLUS', 'taking', True):,.0f}"
                )
            ),
        ),
        (
            "6 Stacking TRIO and PLUS",
            "priced: same-side Positions add risk, opposite ones net; the limit is 40 per product (round doc), "
            "so both ETFs trade at 40",
            "Stacking TRIO and PLUS, priced",
            "Premium change correlation " + _fmt(rows["TRIO/PLUS Premium correlation in changes"]),
        ),
        (
            "7 Hedged inventory",
            "priced: removes little at a 1-tick hold, most at 50; sd removed passes the spread "
            "cost only at 50 (a scale check, not the keep rule)",
            "Hedge, priced",
            "variance removed at h = 1 "
            + per_etf(lambda n, e: f"{hedge(n, e, 1):.2f}")
            + "; at h = 50 "
            + per_etf(lambda n, e: f"{hedge(n, e, 50):.2f}"),
        ),
        (
            "8 PLUS vs TRIO + NVDA",
            "viable on its own line; overlaps PLUS taking (same PLUS volume)",
            "Ceilings per tactic (PLUS vs TRIO + NVDA)",
            "Ceiling "
            + both(
                lambda n: (
                    f"Open {_ceil(per_half, n, 'ETF_NVDA_PLUS', REL):,.0f}, "
                    f"Closed {_ceil(per_half, n, 'ETF_NVDA_PLUS', REL, True):,.0f}"
                )
            ),
        ),
        (
            "9 Closure information as a signal",
            "fails: the implied value carries ETF Premium noise",
            "Closure signal, sized",
            "NVDA taking vs implied, marked at next Mid per tick "
            + _fmt(rows["NVDA closure signal: taking vs implied, marked at next Mid (per tick)"]),
        ),
    ]

    # Generator structure (idea 10)
    gen: dict[str, str] = {}
    for n, h in halves.items():
        o = h.loc[~h["closed"]]
        gaps = pd.concat(
            [
                o["bid_price_1"] - o["bid_price_2"],
                o["bid_price_2"] - o["bid_price_3"],
                o["ask_price_2"] - o["ask_price_1"],
                o["ask_price_3"] - o["ask_price_2"],
            ]
        )
        spreads = ", ".join(f"{p} {sorted(set(h.query('product == @p')['spread'].astype(int)))}" for p in products)
        prem = pd.concat(list(fr[n]["prem"].values())).dropna()
        scan = []
        for e in etfs:
            a = fr[n]["prem"][e].to_numpy(dtype=float)
            m, _, _, _ = _shift_scan(a, a, range(1, len(a)))
            _, _, r, _ = _shift_scan(a, a, range(11, len(a)))
            scan.append(f"{e.split('_')[-1]} best match {m:.3f}, |corr| beyond lag 10 {r:.3f}")
        gen[n] = (
            f"spreads {spreads}; level gaps {sorted(set(gaps.astype(int)))}; integer Mid "
            f"{np.mean(o['mid'] % 1 == 0):.3f}, integer Premium {np.mean(prem % 1 == 0):.3f}; " + ", ".join(scan)
        )
    ideas.append(
        (
            "10 Generator structure",
            "constants found (fixed spreads, gaps of 1, integer Mids and noise); no repeating path",
            "Premium noise structure (repetition, generator structure)",
            f"in-sample: {gen[names[0]]}. held-out: {gen[names[1]]}",
        )
    )

    # Dead ideas re-tested
    detail += [
        "",
        "#### Lead-lag",
        "",
        "Next-tick correlation (_lead, pairs where both ticks are present, t = r sqrt(n-2)/sqrt(1-r^2)): the Premium",
        "(Open ticks) against the Stock's next Mid change (does the ETF lead?), and the Stock's Mid change against the",
        "ETF's next Premium change (does the Stock lead the ETF beyond NAV?).",
        "",
        "| leader | follower | in-sample r (t) | held-out r (t) | verdict |",
        "|---|---|---|---|---|",
    ]
    lead_hits, lead_r = [], []
    for e in etfs:
        for s in STOCKS:
            for lab, xy in (
                (f"{e} Premium leads {s} Mid change", {n: (fr[n]["prem"][e], fr[n]["dmid"][s]) for n in names}),
                (
                    f"{s} Mid change leads {e} Premium change",
                    {n: (fr[n]["dmid"][s], fr[n]["prem"][e].diff()) for n in names},
                ),
            ):
                res = [_lead(*xy[n]) for n in names]
                ok = findings.record(f"{lab} (next-tick corr)", *res)
                lead_r += [r for r, _ in res]
                detail.append(
                    f"| {lab.split(' leads ')[0]} | {lab.split(' leads ')[1]} | "
                    + " | ".join(f"{r:+.3f} ({t:.1f})" for r, t in res)
                    + f" | {'holds' if ok else 'does not hold'} |"
                )
                if ok:
                    lead_hits.append(lab)

    detail += [
        "",
        "#### Book imbalance",
        "",
        "Level-1 imbalance (bid volume - ask volume) / (bid + ask) on Open ticks against the next tick's Mid change.",
        "",
        "| product | in-sample r (t) | held-out r (t) | verdict |",
        "|---|---|---|---|",
    ]
    imb_hits, imb_r = [], []
    for p in products:
        res = []
        for n, h in halves.items():
            g = h.query("product == @p").set_index("timestamp").sort_index()
            imb = ((g["bid_volume_1"] - g["ask_volume_1"]) / (g["bid_volume_1"] + g["ask_volume_1"])).where(
                ~g["closed"]
            )
            res.append(_lead(pd.Series(imb, dtype=float), fr[n]["dmid"][p]))
        ok = findings.record(f"{p} level-1 imbalance leads Mid change (next-tick corr)", *res)
        imb_r += [r for r, _ in res]
        detail.append(
            f"| {p} | "
            + " | ".join(f"{r:+.3f} ({t:.1f})" for r, t in res)
            + f" | {'holds' if ok else 'does not hold'} |"
        )
        if ok:
            imb_hits.append(p)

    # scheduled GOOG shock: reopening jumps vs the ETF-implied value, against the largest Open move
    shocks, biggest = [], {}
    for n in names:
        fv = fvs[n]
        for s in STOCKS:
            c, mid, imp = (fv[f"{s} {k}"].to_numpy() for k in ("closed", "mid", "rebuilt"))
            for i, j in _windows(c.astype(bool)):
                if j + 1 < len(c):
                    base = mid[i - 1] if i > 0 else mid[i]
                    shocks.append(f"{s} {n} jump {mid[j + 1] - base:+g}, miss vs implied {mid[j + 1] - imp[j]:+g}")
        biggest[n] = ", ".join(f"{s} {np.nanmax(np.abs(fr[n]['dmid'][s])):g}" for s in STOCKS)

    # directional Stock bets: every Stock dynamics test
    fams = ("drift", "autocorrelation lag", "VR(", "ADF")
    stock_tests = [r for r in findings.rows if r[0].split(" ")[0] in STOCKS and any(f in r[0] for f in fams)]
    stock_hold = [r[0] for r in stock_tests if r[3]]

    # fitted weights: fitted in-sample on Open ticks, judged by held-out Premium sd against the published weights
    detail += [
        "",
        "#### Fitted weights",
        "",
        "OLS of ETF Mid on the three Stock Mids with an intercept, Open ticks, each Half fitted alone (weights +- se,",
        "se assumes independent ticks). held-out Premium sd: ETF Mid - fitted NAV on held-out with the in-sample fit",
        "(intercept included) against ETF Mid - published NAV.",
        "",
        "| ETF | Half | ANT | GOOG | NVDA | published | held-out Premium sd, in-sample fit | published |",
        "|---|---|---|---|---|---|---|---|",
    ]
    fitted_worse = []
    for e in etfs:
        fit = {}
        for n in names:
            m = fr[n]["mid"].loc[~fr[n]["closed"].any(axis=1)]
            x, y = m[list(STOCKS)].to_numpy(dtype=float), m[e].to_numpy(dtype=float)
            w, se = fit_weights(y, x)
            fit[n] = (w, float(np.mean(y - x @ w)))
            ws = " | ".join(f"{a:.3f} +- {b:.3f}" for a, b in zip(w, se, strict=True))
            pub = "/".join(str(WEIGHTS[e][s]) for s in STOCKS)
            extra = ""
            if n == names[1]:
                w0, c0 = fit[names[0]]
                sd_fit = float(np.std(y - x @ w0 - c0, ddof=1))
                sd_pub = float(np.std(y - x @ np.array([WEIGHTS[e][s] for s in STOCKS], dtype=float), ddof=1))
                extra = f"{sd_fit:.2f} | {sd_pub:.2f}"
                fitted_worse.append(sd_fit >= sd_pub)
            detail.append(f"| {e} | {n} | {ws} | {pub} | {extra or ' | '} |")

    dead = [
        (
            "Lead-lag (ETF and Stocks)",
            "found: " + ", ".join(lead_hits) if lead_hits else f"dead: none of {len(lead_r) // 2} holds",
            f"|r| at most {max(abs(r) for r in lead_r):.3f}; see Lead-lag",
        ),
        (
            "Book imbalance",
            "found: " + ", ".join(imb_hits) if imb_hits else f"dead: none of {len(imb_r) // 2} holds",
            f"|r| at most {max(abs(r) for r in imb_r):.3f}; see Book imbalance",
        ),
        (
            "Scheduled GOOG shock",
            "dead: the +63 is GOOG reopening at the value the ETFs already priced",
            "; ".join(shocks) + f"; largest Open Mid change per Stock {both(lambda n: biggest[n])}",
        ),
        (
            "Directional Stock bets",
            "dead: no Stock dynamics test holds"
            if not stock_hold
            else "dead in practice: " + ", ".join(stock_hold) + " hold, see Price dynamics",
            f"{len(stock_tests)} drift, autocorrelation, VR and ADF tests on the Stocks; {len(stock_hold)} hold",
        ),
        (
            "Fitted weights",
            "dead: the in-sample fit does no better on held-out than the published weights"
            if all(fitted_worse)
            else "fitted weights beat the published ones on held-out",
            "see Fitted weights",
        ),
    ]

    table = lambda head, rs: [f"| {head} |", "|---|---|---|", *(f"| {a} | {b} | {c} |" for a, b, c in rs)]  # noqa: E731
    return [
        "### Opportunity checklist",
        "",
        "Every item found or absent, numbers in-sample / held-out. Found needs the effect to hold in both Halves",
        "(findings rule) unless the evidence says otherwise. Checklist patterns from docs/COMPETITION_BRIEF.md;",
        "council ideas and dead ideas from Round3_council_notes.md §5, each pointing at its Ceiling or priced table.",
        "",
        *table("pattern | verdict | evidence (in-sample / held-out)", items),
        "",
        "#### Council ideas 1-10",
        "",
        "| idea | verdict | table | numbers (in-sample / held-out) |",
        "|---|---|---|---|",
        *(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in ideas),
        "",
        "#### Dead ideas re-tested",
        "",
        *table("idea | verdict | evidence (in-sample / held-out)", dead),
        "",
        *detail,
        "",
    ]


def _near(vals, claim: float, tol: float) -> bool:
    return all(abs(v - claim) <= tol for v in vals)


def council_section(halves: dict[str, pd.DataFrame], fvs: dict, findings: Findings) -> list[str]:
    """Every [CHAIR] and [ADVISOR] claim in the council notes §2-§3: our value per Half, holds or fails.

    Council ticks count from 0, ours from 1: council tick k is our tick k + 1. Their PnL figures (§4) are not
    reproduced. Reads tests recorded by the earlier sections and the checklist, so it runs last."""
    names = list(halves)
    fr = _frames(halves, fvs)
    rows: dict[str, tuple] = {r[0]: r for r in findings.rows}
    etfs, short = list(WEIGHTS), {"ETF_AI_TRIO": "TRIO", "ETF_NVDA_PLUS": "PLUS"}
    out: list[tuple[str, str, str, str, str, bool, str]] = []

    def add(sec: str, tag: str, claim: str, f, ok: bool, rule: str) -> None:
        out.append((sec, tag, claim, f(names[0]), f(names[1]), ok, rule))

    def eff(name: str, i: int) -> float:
        return rows[name][1 + i][0]

    # §2 the file
    cols = [f"{s}_{k}_{j}" for s in ("bid", "ask") for k in ("price", "volume") for j in (1, 2, 3)]
    shape = {}
    for n, h in halves.items():
        ts = np.unique(h["timestamp"].to_numpy())
        shape[n] = (
            h["product"].nunique(),
            sorted(set(h.groupby("product").size())),
            int(ts[0]),
            int(ts[-1]),
            sorted({int(v) for v in np.diff(ts)}),
            int(h[cols].isna().to_numpy().sum()),
        )
    add(
        "2",
        "CHAIR",
        "5 products, 5,000 ticks each, timestamps 100 to 500,000 in steps of 100, 3 levels, no NaN",
        lambda n: "{} products, ticks {}, timestamps {}-{}, steps {}, NaN {}".format(*shape[n]),
        shape[names[0]][2] == 100
        and shape[names[1]][3] == 500_000
        and all(s[0] == 5 and s[1] == [2500] and s[4] == [100] and s[5] == 0 for s in shape.values()),
        "exact; 2,500 a Half",
    )
    prods = {n: sorted(h["product"].unique()) for n, h in halves.items()}
    add(
        "2",
        "CHAIR",
        "Products ANT, GOOG, NVDA, ETF_AI_TRIO, ETF_NVDA_PLUS",
        lambda n: ", ".join(prods[n]),
        all(set(p) == {*STOCKS, *etfs} for p in prods.values()),
        "exact",
    )
    claim_sp = {"ANT": 4, "GOOG": 4, "NVDA": 4, "ETF_AI_TRIO": 10, "ETF_NVDA_PLUS": 4}
    sp = {
        n: {p: sorted(set(h.query("product == @p")["spread"].astype(int))) for p in claim_sp} for n, h in halves.items()
    }
    add(
        "2",
        "CHAIR",
        "Constant spread: ANT, GOOG, NVDA 4, TRIO 10, PLUS 4",
        lambda n: ", ".join(f"{short.get(p, p)} {v}" for p, v in sp[n].items()),
        all(v == [claim_sp[p]] for s in sp.values() for p, v in s.items()),
        "exact, every tick",
    )
    first = fr[names[0]]["mid"].iloc[0]
    claim_first = {"ANT": 2000, "GOOG": 1000, "NVDA": 1500, "ETF_AI_TRIO": 4500, "ETF_NVDA_PLUS": 6000}
    add(
        "2",
        "CHAIR",
        "First row Mids ANT 2000, GOOG 1000, NVDA 1500, TRIO 4500, PLUS 6000",
        lambda n: ", ".join(f"{short.get(p, p)} {fr[n]['mid'][p].iloc[0]:g}" for p in claim_first),
        all(first[p] == v for p, v in claim_first.items()),
        "exact, in-sample's first tick",
    )
    claim_rng = {
        "ANT": (1951, 2260),
        "GOOG": (881, 1121),
        "NVDA": (1450, 1626),
        "ETF_AI_TRIO": (4320, 4908),
        "ETF_NVDA_PLUS": (5797, 6520),
    }
    rng = {p: (min(fr[n]["mid"][p].min() for n in names), max(fr[n]["mid"][p].max() for n in names)) for p in claim_rng}
    add(
        "2",
        "CHAIR",
        "Mid ranges about ANT 1951-2260, GOOG 881-1121, NVDA 1450-1626, TRIO 4320-4908, PLUS 5797-6520",
        lambda n: ", ".join(
            f"{short.get(p, p)} {fr[n]['mid'][p].min():g}-{fr[n]['mid'][p].max():g}" for p in claim_rng
        ),
        all((abs(rng[p][0] - a) <= 2 and abs(rng[p][1] - b) <= 2) for p, (a, b) in claim_rng.items()),
        "file min and max within 2 ticks",
    )
    ladder = {}
    for n, h in halves.items():
        o = h.loc[~h["closed"]]
        gap1 = (
            (o["bid_price_1"] - o["bid_price_2"] == 1)
            & (o["bid_price_2"] - o["bid_price_3"] == 1)
            & (o["ask_price_2"] - o["ask_price_1"] == 1)
            & (o["ask_price_3"] - o["ask_price_2"] == 1)
        )
        ladder[n] = float(gap1.mean())
    add(
        "2",
        "ADVISOR",
        "Levels sit at steps of 1 from the best level on every product and side (a fixed ladder)",
        lambda n: f"share of Open ticks with every gap 1: {ladder[n]:.3f}",
        all(v == 1 for v in ladder.values()),
        "every Open tick; distance from Mid fixed too (Book levels), so the whole ladder moves with the best level",
    )
    vol = {}
    for n, h in halves.items():
        o = h.loc[~h["closed"]]
        l1 = o[["bid_volume_1", "ask_volume_1"]].to_numpy(dtype=float)
        depth = o[[f"bid_volume_{k}" for k in (1, 2, 3)]].sum(axis=1).to_numpy(dtype=float)
        vol[n] = (l1.min(), l1.max(), l1.mean(), depth.mean())
    add(
        "2",
        "CHAIR",
        "Top-of-book volume roughly 10 to 60, mean about 17",
        lambda n: "level 1 {:g}-{:g}, mean {:.1f}".format(*vol[n][:3]),
        all(abs(v[2] - 17) <= 1.7 and v[0] >= 5 and v[1] <= 70 for v in vol.values()),
        "mean within 10%",
    )
    add(
        "2",
        "ADVISOR",
        "About 19 at level 1 and about 96 over three levels per side",
        lambda n: f"level 1 {vol[n][2]:.1f}, 3 levels (bid) {vol[n][3]:.1f}",
        all(abs(v[2] - 19) <= 1.9 and abs(v[3] - 96) <= 9.6 for v in vol.values()),
        "within 10%",
    )

    # §3.1 Stocks
    sd = {n: {s: float(fr[n]["dmid"][s].std()) for s in STOCKS} for n in names}
    add(
        "3.1",
        "CHAIR",
        "Stocks: tick-change sd about 1.8 to 2.1",
        lambda n: ", ".join(f"{s} {v:.2f}" for s, v in sd[n].items()),
        all(1.8 <= v <= 2.1 for d in sd.values() for v in d.values()),
        "every Stock in 1.8-2.1",
    )
    add(
        "3.1",
        "CHAIR",
        "Stocks: lag-1 autocorrelation of Mid changes about 0",
        lambda n: ", ".join(f"{s} {eff(f'{s} autocorrelation lag 1', names.index(n)):+.3f}" for s in STOCKS),
        all(
            not rows[f"{s} autocorrelation lag 1"][3] and abs(eff(f"{s} autocorrelation lag 1", i)) <= 0.05
            for s in STOCKS
            for i in (0, 1)
        ),
        "|r| <= 0.05",
    )
    vr = {s: rows[f"{s} VR(10) - 1"] for s in STOCKS}
    add(
        "3.1",
        "CHAIR",
        "Stocks: 10-tick variance ratio about 1.0",
        lambda n: ", ".join(
            f"{s} {1 + vr[s][1 + names.index(n)][0]:.3f} (z {vr[s][1 + names.index(n)][1]:.1f})" for s in STOCKS
        ),
        all(abs(r[1 + i][1]) < 2 for r in vr.values() for i in (0, 1)),
        "|z| < 2 (a random walk)",
    )
    pairs = [f"{a}/{b}" for i, a in enumerate(STOCKS) for b in STOCKS[i + 1 :]]
    add(
        "3.1",
        "CHAIR",
        "Stocks: return correlations 0.1 to 0.17",
        lambda n: ", ".join(f"{q} {eff(f'{q} Mid change correlation', names.index(n)):+.3f}" for q in pairs),
        all(0.09 <= eff(f"{q} Mid change correlation", i) <= 0.19 for q in pairs for i in (0, 1)),
        "every pair in 0.09-0.19",
    )

    wins = {}
    for n in names:
        fv = fvs[n]
        for s in STOCKS:
            c, mid = fv[f"{s} closed"].to_numpy(dtype=bool), fv[f"{s} mid"].to_numpy()
            for i, j in _windows(c):
                after = mid[j + 1] if j + 1 < len(c) else np.nan
                wins.setdefault(s, {})[n] = (int(fv.index[i] // 100), int(fv.index[j] // 100), mid[i], after - mid[i])
    claim_win = {"GOOG": (751, 2000, 930, 63), "ANT": (2501, 3750, 2209, 0), "NVDA": (1501, 1575, None, None)}
    for s, (a, b, frozen, jump) in claim_win.items():
        w = wins.get(s, {})

        def cell(n: str, s: str = s) -> str:
            v = wins.get(s, {}).get(n)
            return "-" if v is None else f"ticks {v[0]}-{v[1]}, frozen {v[2]:g}, jump {v[3]:+g}"

        got = next(iter(w.values())) if len(w) == 1 else None
        ok = got is not None and got[:2] == (a, b) and (frozen is None or got[2] == frozen)
        text = {
            "GOOG": "GOOG Closed ticks 750-1999, frozen at 930, then jumps +63 to about 993/994",
            "ANT": "ANT Closed ticks 2500-3749, frozen at 2209, no jump after (largest ANT tick move 9)",
            "NVDA": "NVDA Closed ticks 1500-1574",
        }[s]
        if got is not None and s == "GOOG":
            ok = ok and abs(got[3] - jump) <= 1
        if got is not None and s == "ANT":
            big = float(np.nanmax(np.abs(fr[names[1]]["dmid"]["ANT"])))  # the window is held-out: judge it there only
            ok = ok and abs(got[3]) <= big
        add(
            "3.1",
            "CHAIR",
            text,
            cell,
            ok,
            "window exact (council tick + 1); jump within 1; ANT: jump within the largest Open move",
        )
    shut = {n: float(fr[n]["closed"].any(axis=1).mean()) for n in names}
    add(
        "3.1",
        "CHAIR",
        "Roughly half the ticks have a Stock Closed",
        lambda n: f"{shut[n]:.3f}",
        _near(shut.values(), 0.5, 0.05),
        "within 0.05 of 0.5",
    )

    # ETF-implied GOOG during its window, 25-tick trailing mean, at council ticks + 1
    claim_goog = {741: 931, 901: 943, 1101: 921, 1241: 897, 1501: 934, 1901: 989, 1991: 995}
    goog = implied_stocks(fr[names[0]]["mid"], fr[names[0]]["closed"])["GOOG"]
    trail = np.convolve(goog.to_numpy(dtype=float), np.ones(25) / 25, "valid")  # trailing 25-tick mean
    imp = dict(zip(goog.index[24:], trail, strict=True))
    got_goog = {t: imp[t * 100] for t in claim_goog}
    add(
        "3.1",
        "CHAIR",
        "ETF-implied GOOG (25-tick smoothed) moved while GOOG was frozen: 931, 943, 921, 897, 934, 989, 995",
        lambda n: ", ".join(f"{v:.0f}" for v in got_goog.values()) if n == names[0] else "-",
        all(abs(got_goog[t] - v) <= 5 for t, v in claim_goog.items()),
        "each within 5 ticks",
    )

    # ANT window: stale Premium block means, TRIO vs PLUS
    n1 = names[1]
    c = fr[n1]["closed"]["ANT"].to_numpy()
    (i, j), *_ = _windows(c)
    blocks = np.array_split(np.arange(i, j + 1), 4)
    bm = [
        (float(fvs[n1]["ETF_AI_TRIO stale"].iloc[b].mean()), float(fvs[n1]["ETF_NVDA_PLUS stale"].iloc[b].mean()))
        for b in blocks
    ]
    ant_gap = float(
        (
            implied_stocks(fr[n1]["mid"], fr[n1]["closed"])["ANT"].iloc[i : j + 1]
            - fr[n1]["mid"]["ANT"].iloc[i : j + 1]
        ).mean()
    )
    add(
        "3.1",
        "ADVISOR",
        "ANT window: TRIO and PLUS stale Premium block means nearly identical (-7.3/-7.0, -19.2/-19.0, "
        "-0.4/-0.1, -22.2/-22.1), a shared mis-specified leg",
        lambda n: "-" if n == names[0] else ", ".join(f"{a:+.1f}/{b:+.1f}" for a, b in bm),
        all(abs(a - b) <= 1 for a, b in bm),
        "TRIO and PLUS within 1 tick in each quarter of the window",
    )
    claim_bm = (-7.3, -19.2, -0.4, -22.2)
    add(
        "3.1",
        "ADVISOR",
        "ANT window: those block means are -7.3, -19.2, -0.4, -22.2 (TRIO)",
        lambda n: "-" if n == names[0] else ", ".join(f"{a:+.1f}" for a, _ in bm),
        all(abs(a - c) <= 1 for (a, _), c in zip(bm, claim_bm, strict=True)),
        "each within 1 (our quarters of the window; the council's blocks are unstated)",
    )
    add(
        "3.1",
        "ADVISOR",
        "ANT window: true ANT wandered about 20 below the frozen 2209",
        lambda n: "-" if n == names[0] else f"ETF-implied - frozen ANT, window mean {ant_gap:+.1f}",
        abs(ant_gap + 20) <= 2,
        "within 10%",
    )

    # §3.2 ETF fair value
    fv0 = fvs[names[0]].iloc[0]
    nav0 = {e: first[e] - fv0[f"{e} stale"] for e in etfs}
    add(
        "3.2",
        "CHAIR",
        "Tick 1: NAV TRIO = 4500, NAV PLUS = 6000 exactly",
        lambda n: ", ".join(f"{short[e]} {v:g}" for e, v in nav0.items()) if n == names[0] else "-",
        nav0["ETF_AI_TRIO"] == 4500 and nav0["ETF_NVDA_PLUS"] == 6000,
        "exact",
    )

    def weights(n: str, e: str, step: int = 0, mask: bool = False) -> tuple[np.ndarray, np.ndarray]:
        m = fr[n]["mid"]
        if mask:
            m = m.where(~fr[n]["closed"].any(axis=1))
        if step:
            m = m.iloc[::step].diff()
        m = m.dropna()
        return fit_weights(m[e].to_numpy(dtype=float), m[list(STOCKS)].to_numpy(dtype=float))

    lev = {n: weights(n, "ETF_AI_TRIO")[0] for n in names}
    claim_lev = {names[0]: (1.45, 0.51, 1.23), names[1]: (1.11, 0.98, 1.09)}
    add(
        "3.2",
        "CHAIR",
        "TRIO level regression, all ticks: H1 1.45/0.51/1.23, H2 1.11/0.98/1.09 (unstable)",
        lambda n: "/".join(f"{v:.2f}" for v in lev[n]),
        all(_near(lev[n] - np.array(claim_lev[n]), 0, 0.1) for n in names),
        "each weight within 0.1; the council's full-file fit (1.21/0.61/0.87) not run: it would pool the Halves",
    )
    dif = {(n, e): weights(n, e, step=10) for n in names for e in etfs}
    pub = {e: np.array([WEIGHTS[e][s] for s in STOCKS], dtype=float) for e in etfs}
    add(
        "3.2",
        "CHAIR",
        "10-tick difference regressions TRIO 1.06/0.74/1.21, PLUS 1.14/0.72/2.12, se 0.08-0.14, "
        "consistent with integer weights",
        lambda n: "; ".join(
            short[e] + " " + "/".join(f"{w:.2f}+-{s:.2f}" for w, s in zip(*dif[n, e], strict=True)) for e in etfs
        ),
        all(np.all(np.abs(dif[k][0] - pub[k[1]]) <= 2 * dif[k][1]) for k in dif),
        "every published weight within 2 se (non-overlapping 10-tick changes, all ticks)",
    )
    rel = {}
    for n in names:
        m = fr[n]["mid"].loc[~fr[n]["closed"]["NVDA"]]
        y, x = (m["ETF_NVDA_PLUS"] - m["ETF_AI_TRIO"]).to_numpy(dtype=float), m["NVDA"].to_numpy(dtype=float)
        (w,), (se,) = fit_weights(y, x[:, None])
        rel[n] = (w, se, float(np.mean(y - w * x)), float(np.std(y - w * x, ddof=2)))
    add(
        "3.2",
        "CHAIR",
        "PLUS - TRIO = 0.999 NVDA + 2.0, residual sd about 13",
        lambda n: "{:.3f} +- {:.3f} NVDA {:+.1f}, sd of the rest {:.1f}".format(*rel[n]),
        all(abs(v[0] - 1) <= 2 * v[1] and abs(v[3] - 13) <= 1.3 for v in rel.values()),
        "slope within 2 se of 1, sd within 10% (NVDA Open ticks); the level intercept is not judged",
    )
    blk = {}
    for n in names:
        d = (fr[n]["mid"]["ETF_NVDA_PLUS"] - fr[n]["mid"]["ETF_AI_TRIO"] - fr[n]["mid"]["NVDA"]).where(
            ~fr[n]["closed"]["NVDA"]
        )
        blk[n] = list(d.groupby((d.index // 100 - 1) // 1000).mean())
    add(
        "3.2",
        "ADVISOR",
        "PLUS - TRIO - NVDA about 0.2, flat in every 1000-tick block",
        lambda n: ", ".join(f"{v:+.2f}" for v in blk[n]),
        all(abs(v) <= 1 for b in blk.values() for v in b),
        "every block (cut at the Half) within 1 tick of 0",
    )
    stale = {(n, e): fvs[n][f"{e} stale"] for n in names for e in etfs}
    add(
        "3.2",
        "CHAIR",
        "Premium vs pinned NAV, unmasked: mean about +1.8 TRIO, +2.0 PLUS",
        lambda n: ", ".join(f"{short[e]} {stale[n, e].mean():+.2f}" for e in etfs),
        all(
            abs(np.mean([stale[n, e].mean() for n in names]) - v) <= 0.5 for e, v in zip(etfs, (1.8, 2.0), strict=True)
        ),
        "file mean (mean of the equal Halves) within 0.5",
    )
    tb = {
        n: [
            (float(g.mean()), float(g.std()))
            for _, g in stale[n, "ETF_AI_TRIO"].groupby((stale[n, "ETF_AI_TRIO"].index // 100 - 1) // 1000)
        ]
        for n in names
    }
    claim_tb = [(1.7, 14), (22.5, 42), None, (-8.4, 18), (0.1, 13)]  # block 3 (2001-3000) straddles the Halves
    ours = tb[names[0]][:2] + [None] + tb[names[1]][1:]
    add(
        "3.2",
        "CHAIR",
        "TRIO unmasked 1000-tick block means 1.7, 22.5, -6.7, -8.4, 0.1 (sd 14, 42, 17, 18, 13)",
        lambda n: ", ".join(f"{m:+.1f} (sd {s:.0f})" for m, s in tb[n]),
        all(
            abs(o[0] - c[0]) <= 1 and abs(o[1] - c[1]) <= 0.1 * c[1]
            for o, c in zip(ours, claim_tb, strict=True)
            if o and c
        ),
        "blocks 1, 2, 4, 5 mean within 1, sd within 10%; block 3 straddles the Halves",
    )
    off = {e: rows[f"{e} constant offset Mid - NAV (Open ticks)"] for e in etfs}
    add(
        "3.2",
        "ADVISOR",
        "Masked Premium mean about -4.8 TRIO, -4.7 PLUS",
        lambda n: ", ".join(f"{short[e]} {off[e][1 + names.index(n)][0]:+.2f}" for e in etfs),
        all(abs(off[e][1 + i][0] - v) <= 1 for e, v in zip(etfs, (-4.8, -4.7), strict=True) for i in (0, 1)),
        "within 1 (Open ticks, rebuilt = stale)",
    )
    integ = {n: {e: float(np.mean(fr[n]["prem"][e].dropna() % 1 == 0)) for e in etfs} for n in names}
    add(
        "3.2",
        "ADVISOR",
        "Masked Premiums are integers",
        lambda n: ", ".join(f"{short[e]} {v:.3f}" for e, v in integ[n].items()),
        all(v == 1 for d in integ.values() for v in d.values()),
        "share 1 (Open ticks; ours are 2,500 Open ticks, the council masked 3,076)",
    )

    # §3.3 ETF noise
    esd = {n: {p: float(fr[n]["dmid"][p].std()) for p in ("ETF_AI_TRIO", "NVDA")} for n in names}
    add(
        "3.3",
        "CHAIR",
        "ETF Mid tick-change sd about 24 (TRIO) against about 2 for Stocks",
        lambda n: f"TRIO {esd[n]['ETF_AI_TRIO']:.2f}, NVDA {esd[n]['NVDA']:.2f}",
        all(abs(d["ETF_AI_TRIO"] - 24) <= 2.4 for d in esd.values()),
        "within 10%",
    )
    for lab, key, claim, tol in (
        ("lag-1 autocorrelation of Mid changes", "autocorrelation lag 1", (-0.87, -0.78), 0.05),
        ("10-tick variance ratio", "VR(10) - 1", (0.08, 0.18), None),
    ):
        vals = {e: [eff(f"{e} {key}", i) + (1 if key.startswith("VR") else 0) for i in (0, 1)] for e in etfs}
        add(
            "3.3",
            "CHAIR",
            f"ETF {lab}: TRIO {claim[0]}, PLUS {claim[1]}",
            lambda n, vals=vals: ", ".join(f"{short[e]} {v[names.index(n)]:+.3f}" for e, v in vals.items()),
            all(_near(vals[e], c, tol or 0.1 * abs(c)) for e, c in zip(etfs, claim, strict=True)),
            "within 0.05" if tol else "within 10%",
        )
    dev = {
        n: {e: float((fr[n]["mid"][e] - fr[n]["mid"][e].rolling(21, center=True).median()).std()) for e in etfs}
        for n in names
    }
    add(
        "3.3",
        "CHAIR",
        "Deviation from a 21-tick centred rolling median: sd about 14 TRIO, 11 PLUS",
        lambda n: ", ".join(f"{short[e]} {v:.1f}" for e, v in dev[n].items()),
        all(abs(dev[n][e] - v) <= 0.1 * v for n in names for e, v in zip(etfs, (14, 11), strict=True)),
        "within 10% (window inside the Half)",
    )
    par, par_hold = {}, []
    for e in etfs:
        res = []
        for n in names:
            x = fr[n]["prem"][e]
            odd = (x.index.to_numpy() // 100) % 2 == 1
            a, b = x[odd].dropna().to_numpy(), x[~odd].dropna().to_numpy()
            d = a.mean() - b.mean()
            res.append((float(d), float(d / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))))
        par[e] = res
        par_hold.append(findings.record(f"{e} Premium mean on odd minus even ticks", *res))
    add(
        "3.3",
        "CHAIR",
        "No parity (odd/even tick) mean effect",
        lambda n: ", ".join(
            f"{short[e]} {r[names.index(n)][0]:+.2f} (t {r[names.index(n)][1]:.1f})" for e, r in par.items()
        ),
        not any(par_hold),
        "no parity test holds (findings rule; Premium, Open ticks)",
    )
    ll = {e: rows[f"{e} Premium leads NVDA Mid change (next-tick corr)"] for e in etfs}
    add(
        "3.3",
        "CHAIR",
        "corr(Premium, next NVDA change) about -0.02",
        lambda n: ", ".join(f"{short[e]} {r[1 + names.index(n)][0]:+.3f}" for e, r in ll.items()),
        not any(r[3] for r in ll.values()),
        "an 'about 0' claim: holds unless the test holds in both Halves (Lead-lag)",
    )
    im = {e: rows[f"{e} level-1 imbalance leads Mid change (next-tick corr)"] for e in etfs}
    add(
        "3.3",
        "CHAIR",
        "Level-1 imbalance against the next ETF Mid change about 0 (-0.004 to -0.007)",
        lambda n: ", ".join(f"{short[e]} {r[1 + names.index(n)][0]:+.3f}" for e, r in im.items()),
        all(abs(r[1 + i][0]) <= 0.05 for r in im.values() for i in (0, 1)),
        "|r| <= 0.05",
    )

    p0 = fr[names[0]]["prem"]["ETF_AI_TRIO"]
    early = [_acf(p0.loc[: 750 * 100], k)[0] for k in range(1, 6)]
    claim_early = (-0.82, 0.68, -0.55, 0.44, -0.36)
    add(
        "3.3",
        "ADVISOR",
        "TRIO Premium ACF lags 1-5, ticks 0-750: -0.82, +0.68, -0.55, +0.44, -0.36",
        lambda n: ", ".join(f"{v:+.2f}" for v in early) if n == names[0] else "-",
        all(abs(a - b) <= 0.05 for a, b in zip(early, claim_early, strict=True)),
        "each within 0.05",
    )
    acf = {e: [[eff(f"{e} Premium autocorrelation lag {k}", i) for k in range(1, 11)] for i in (0, 1)] for e in etfs}
    claim_b = {"ETF_AI_TRIO": (-0.13, 0.77, 0.04, 0.62), "ETF_NVDA_PLUS": (0.29, 0.86, 0.39, 0.77)}
    add(
        "3.3",
        "ADVISOR",
        "Premium ACF lags 1-4: TRIO -0.13/+0.77/+0.04/+0.62, PLUS +0.29/+0.86/+0.39/+0.77",
        lambda n: "; ".join(short[e] + " " + "/".join(f"{v:+.2f}" for v in acf[e][names.index(n)][:4]) for e in etfs),
        all(abs(acf[e][i][k] - c[k]) <= 0.05 for e, c in claim_b.items() for i in (0, 1) for k in range(4)),
        "each within 0.05",
    )
    ar2 = {(n, e): ar_fit(fr[n]["prem"][e], 2)[1:] for n in names for e in etfs}
    add(
        "3.3",
        "ADVISOR",
        "AR(2): lag-1 coefficient about 0, lag-2 about 0.77 TRIO / 0.85 PLUS",
        lambda n: "; ".join(f"{short[e]} {ar2[n, e][0]:+.2f}, {ar2[n, e][1]:+.2f}" for e in etfs),
        all(
            abs(ar2[n, e][0]) <= 0.05 and abs(ar2[n, e][1] - c) <= 0.05
            for n in names
            for e, c in zip(etfs, (0.77, 0.85), strict=True)
        ),
        "each within 0.05 (each Half fitted alone)",
    )
    claim_even = {"ETF_AI_TRIO": (0.77, 0.64, 0.55, 0.48), "ETF_NVDA_PLUS": (0.87, 0.78, 0.72, 0.68)}
    add(
        "3.3",
        "ADVISOR",
        "Even-lag ACF 2, 4, 6, 8: TRIO 0.77, 0.64, 0.55, 0.48; PLUS 0.87, 0.78, 0.72, 0.68",
        lambda n: "; ".join(
            short[e] + " " + ", ".join(f"{acf[e][names.index(n)][k]:+.2f}" for k in (1, 3, 5, 7)) for e in etfs
        ),
        all(
            abs(acf[e][i][k] - c[m]) <= 0.05
            for e, c in claim_even.items()
            for i in (0, 1)
            for m, k in enumerate((1, 3, 5, 7))
        ),
        "each within 0.05",
    )
    inn = {}
    for n in names:
        for e in etfs:
            x = fr[n]["prem"][e]
            f = ar_forecast(x, ar_fit(x, 1)).shift(1)
            inn[n, e] = (float((x - f).std()), float(x.std()))
    add(
        "3.3",
        "ADVISOR",
        "Innovation sd about 10.5 TRIO / 6.5 PLUS against marginal sd about 16 / 13",
        lambda n: "; ".join(f"{short[e]} {inn[n, e][0]:.1f} / {inn[n, e][1]:.1f}" for e in etfs),
        all(
            abs(inn[n, e][0] - a) <= 0.1 * a and abs(inn[n, e][1] - b) <= 0.1 * b
            for n in names
            for e, (a, b) in zip(etfs, ((10.5, 16), (6.5, 13)), strict=True)
        ),
        "within 10% (AR(1) innovation)",
    )
    r2 = {}
    for p in (4, 1):
        for e in etfs:
            c = ar_fit(fr[names[0]]["prem"][e], p)
            x = fr[names[1]]["prem"][e]
            r2[p, e] = _r2(x.to_numpy(), ar_forecast(x, c).shift(1).to_numpy())
    add(
        "3.3",
        "ADVISOR",
        "AR(4) fitted before tick 2500, held-out R^2 about 0.47 TRIO, 0.57 PLUS",
        lambda n: "-" if n == names[0] else ", ".join(f"{short[e]} {r2[4, e]:.3f}" for e in etfs),
        abs(r2[4, "ETF_AI_TRIO"] - 0.47) <= 0.05 and abs(r2[4, "ETF_NVDA_PLUS"] - 0.57) <= 0.05,
        "within 0.05",
    )
    add(
        "3.3",
        "ADVISOR",
        "About 60% (TRIO) and 70% (PLUS) of the noise variance predictable",
        lambda n: "-" if n == names[0] else ", ".join(f"{short[e]} {r2[1, e]:.3f}" for e in etfs),
        abs(r2[1, "ETF_AI_TRIO"] - 0.6) <= 0.05 and abs(r2[1, "ETF_NVDA_PLUS"] - 0.7) <= 0.05,
        "held-out R^2 of AR(1) fitted in-sample, within 0.05",
    )
    for kind, claim in (("levels", 0.62), ("changes", 0.26)):
        r = rows[f"TRIO/PLUS Premium correlation in {kind}"]
        add(
            "3.3",
            "ADVISOR",
            f"TRIO/PLUS noise correlation about {claim} in {kind}",
            lambda n, r=r: f"{r[1 + names.index(n)][0]:+.3f}",
            _near([r[1][0], r[2][0]], claim, 0.05),
            "within 0.05",
        )
    co = {}
    for n in names:
        for e in etfs:
            for s in STOCKS:
                d = fr[n]["prem"][e].diff()
                pairs_n = int((d.notna() & fr[n]["dmid"][s].notna()).sum())
                co[n, e, s] = _r_t(float(d.corr(fr[n]["dmid"][s])), pairs_n)
    add(
        "3.3",
        "ADVISOR",
        "Noise correlation with Stock moves about 0",
        lambda n: "; ".join(short[e] + " " + ", ".join(f"{s} {co[n, e, s][0]:+.3f}" for s in STOCKS) for e in etfs),
        not any(holds(co[names[0], e, s], co[names[1], e, s]) for e in etfs for s in STOCKS),
        "an 'about 0' claim: holds unless r holds in both Halves (findings rule; Premium change against "
        "same-tick Stock change)",
    )
    flip = {}
    for n in names:
        lag1 = []
        for e in etfs:
            x = fr[n]["prem"][e]
            for b in range(0, len(x), BLOCK):
                r, m = _acf(x.iloc[b : b + BLOCK], 1)
                if m >= 50:
                    lag1.append(r)
        flip[n] = (min(lag1), max(lag1))
    add(
        "3.3",
        "ADVISOR",
        "Autocorrelation sign flip around ticks 2000-3500",
        lambda n: "lag-1 per {}-tick block with Open ticks: {:+.3f} to {:+.3f}".format(BLOCK, *flip[n]),
        any(v[1] > 0 for v in flip.values()),
        "some Open block with lag-1 > 0",
    )

    held = sum(r[5] for r in out)
    return [
        "### Council claims re-checked",
        "",
        "Every [CHAIR] and [ADVISOR] claim in Round3_council_notes.md §2-§3, measured here per Half. Council ticks",
        "count from 0, ours from 1. holds = within the rule in the last column; '-' = the claim covers ticks of",
        f"the other Half only. Council PnL figures (§4) are not reproduced. {held} of {len(out)} hold.",
        "",
        "| § | tag | claim | in-sample | held-out | verdict | rule |",
        "|---|---|---|---|---|---|---|",
        *(f"| {s} | {t} | {c} | {a} | {b} | {'holds' if ok else 'fails'} | {r} |" for s, t, c, a, b, ok, r in out),
        "",
    ]


def main() -> None:
    raw = pd.read_csv(DATA)
    halves = {k: describe(v) for k, v in split_halves(raw).items()}
    products = sorted(halves["in_sample"]["product"].unique())
    figures = HERE / "figures"
    figures.mkdir(exist_ok=True)
    findings = Findings()
    summary = [
        "| product | Half | ticks | mean spread | spread range | share no Mid change | Mid change sd "
        "| Mid change range |",
        "|---|---|---|---|---|---|---|---|",
    ]
    dists = [
        "### Spread and Mid-change distributions",
        "",
        "Share of the Half's ticks per value, in ticks; with more than 20 distinct values, percentiles instead.",
        "",
    ]

    for prod in products:
        plot(halves, prod, figures)
        drift = {}
        for name, half in halves.items():
            p = half.query("product == @prod and not closed")
            x = p["dmid"].dropna().to_numpy(dtype=float)  # dropna: the Half's first change would cross the boundary
            print(f"\n== {prod} {name}: ticks {p['timestamp'].min() // 100}-{p['timestamp'].max() // 100}")
            sp_dist = p["spread"].value_counts(normalize=True).sort_index()
            dm_dist = pd.Series(x).value_counts(normalize=True).sort_index()
            dists += [
                f"- {prod} {name} spread: " + ", ".join(f"{k:g}: {v:.3f}" for k, v in sp_dist.items()),
                f"- {prod} {name} Mid change: " + _dist(dm_dist, x),
            ]
            zero = float(np.mean(x == 0))
            sp = p["spread"]
            summary.append(
                f"| {prod} | {name} | {len(p)} | {sp.mean():.3f} | {sp.min():g}-{sp.max():g} | {zero:.3f} | "
                f"{x.std(ddof=1):.2f} | {x.min():+g} to {x.max():+g} |"
            )
            drift[name] = (float(x.mean()), float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))))
        findings.record(f"{prod} drift (mean Mid change per tick)", drift["in_sample"], drift["held_out"])

    bots = split_halves(pd.read_csv(BOTS))
    fvs = {name: fair_value_frame(half) for name, half in halves.items()}
    fairs = {name: fair_frame(half, fvs[name]) for name, half in halves.items()}
    ffairs = filtered_fairs(halves)
    for name, half in halves.items():  # the Ceilings' filtered candidate: Premium against NAV at the Filtered price
        m = half.pivot(index="timestamp", columns="product", values="mid")
        fvs[name] = fvs[name].assign(
            **{f"{e} filtered": (m[e] - ffairs[name][e]).reindex(fvs[name].index) for e in WEIGHTS}
        )
    per_half = {name: half_ceilings(half, bots[name], fvs[name]) for name, half in halves.items()}
    retained_lines, retained = retained_section(halves, bots, fvs, fairs)
    body = [
        *closed_section(fvs, bots, findings),
        *bot_section(halves, bots, fairs, findings),
        *quote_section(halves, all_fills(halves, bots, products), fairs, products, findings, figures),
        *ceiling_section(per_half),
        *feasible_section(halves, bots, fvs, fairs, per_half),
        *noise_section(halves, bots, fvs, findings, figures),
        *risk_section(halves, bots, fvs, findings),
        *book_levels_table(halves, products),
        *dists,
        "",
        *dynamics(halves, products, findings, figures),
        "",
        *checklist_section(halves, bots, fvs, per_half, findings),  # reads tests the sections above recorded
        *council_section(halves, fvs, findings),
        *filter_section(halves),
        *retained_lines,
        *real_section(halves, bots, fvs, fairs),
        *stress_section(halves, bots, fvs, fairs),
        *covariance_section(halves["in_sample"], bots["in_sample"], fvs["in_sample"], fairs["in_sample"]),
        *lambda_section(halves, bots, fvs, fairs),
        *max_feasible_section(halves, bots, fvs, ffairs, retained),
    ]
    print("\n" + "\n".join(body) + "\n" + findings.markdown())
    figs = (
        "\n\nFigures: `figures/<product>.png` (grey: Closed ticks), `figures/dynamics.png`, `figures/markouts.png`,\n"
        "`figures/take_markouts.png`.\n\n"
        "Closed Stock ticks are left out of the table above and the book levels, distributions and dynamics below.\n\n"
    )
    findings.write(HERE / "notes.md", "\n".join(summary) + figs + "\n".join(body) + "\n")


if __name__ == "__main__":
    main()
