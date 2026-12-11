"""Round 2 (FX) analysis: split into Halves first, then describe each Pair per Half.

Copied from Round 1's analysis and edited for FX (spec decision: copy, don't refactor).
Run: just analyse 2. Prints tables, saves figures/ beside this file, rewrites the generated block in notes.md.
"""

from itertools import combinations, pairwise, product
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import norm

from trading.bench import (
    FX_POSITION_LIMIT,
    SIM,
    bot_orders_from_index,
    build_book_index,
    orders_from_index,
    run_section,
)
from trading.common.bots import bot_sides
from trading.common.fills import markouts, quote_fills
from trading.common.findings import Findings
from trading.common.stats import (
    adf,
    autocorr,
    crosscorr,
    fisher_g,
    hurst,
    ols,
    runs_test,
    step_counts,
    variance_ratio,
)

HERE = Path(__file__).parent
DATA = HERE.parents[2] / "vendor" / "dufs-sim" / "Data" / "Round_2.csv"
BOTS = DATA.with_name("Round_2_bots.csv")
PIP = 100  # ticks per pip on JPY Pairs; non-JPY Pairs bin in single ticks
OFFSETS = range(1, 6)  # in price_unit: ticks, or pips on JPY Pairs
HORIZONS = (1, 5, 10)
LOT = 100_000  # Base units per Lot


def price_unit(pair: str) -> tuple[int, str]:
    """Ticks per binning unit and its name: pips on JPY Pairs, single ticks elsewhere."""
    return (PIP, "pip") if pair.endswith("JPY") else (1, "tick")


SCALE = 10_000  # prices are quoted x 10,000
CROSSES = ["EUR_GBP", "EUR_JPY", "GBP_JPY"]


def cross_rates(mid: pd.DataFrame) -> pd.DataFrame:
    """Cross rates in ticks from the USD Pairs' Mids (columns EUR_USD, GBP_USD, USD_JPY), one row per tick."""
    eu, gu, uj = mid["EUR_USD"], mid["GBP_USD"], mid["USD_JPY"]
    return pd.DataFrame(dict(zip(CROSSES, (eu / gu * SCALE, eu * uj / SCALE, gu * uj / SCALE), strict=True)))


def usd_value(mid) -> dict:
    """USD per unit of each currency at the USD-Pair Mids; mid is a dict of one tick's Mids or a DataFrame of ticks."""
    return {"USD": 1.0, "EUR": mid["EUR_USD"] / SCALE, "GBP": mid["GBP_USD"] / SCALE, "JPY": SCALE / mid["USD_JPY"]}


def usd_per_tick_lot(pair: str, mid: pd.DataFrame) -> pd.Series:
    """USD value of 1 tick on 1 Lot of pair (LOT / SCALE Quote units), at each row's USD-Pair Mids."""
    return LOT / SCALE * pd.Series(usd_value(mid)[pair.split("_")[1]], index=mid.index)


def triangle_cycles() -> list[tuple[str, ...]]:
    """Each triangle of currencies both ways round, starting from USD where it is in the triangle, else EUR."""
    out = []
    for trio in combinations(("EUR", "GBP", "JPY", "USD"), 3):
        start = "USD" if "USD" in trio else "EUR"
        b, c = sorted(set(trio) - {start})
        out += [(start, b, c, start), (start, c, b, start)]
    return out


def _triangle(books: dict, cycle: tuple[str, ...], usd: dict) -> dict:
    """Round trip along cycle at best bids and asks: USD profit, Lots on the first leg, USD of Lot-rounding residual.

    shortcut: best levels only, so deeper levels that still profit are missed; walk the book if this Ceiling matters.
    """
    x, legs = 1.0, []  # x: currency held per unit of the start currency; legs: (Pair, Lots per start unit, Lots shown)
    for frm, to in pairwise(cycle):
        if f"{frm}_{to}" in books:  # sell frm (the Base currency) at the best bid
            pair = f"{frm}_{to}"
            px = max(books[pair]["BUY"])
            legs.append((pair, x / LOT, books[pair]["BUY"][px]))
            x *= px / SCALE
        else:  # buy to (the Base currency) at the best ask
            pair = f"{to}_{frm}"
            px = min(books[pair]["SELL"])
            x *= SCALE / px
            legs.append((pair, x / LOT, books[pair]["SELL"][px]))
    if x <= 1:
        return dict(usd=0.0, lots=0.0, residual_usd=0.0)
    n = min(shown / per for _, per, shown in legs)  # start-currency units every leg's volume allows
    residual = sum(abs(n * per - round(n * per)) * LOT * usd[pair[:3]] for pair, per, _ in legs)
    return dict(usd=n * (x - 1) * usd[cycle[0]], lots=n * legs[0][1], residual_usd=residual)


def tick_ceiling(books: dict, bots: dict, fair: dict, fair_next: dict | None = None) -> pd.DataFrame:
    """One tick's Ceiling per Pair and tactic, in Lot-ticks and USD (Quote currency at the tick's USD-Pair Mids).

    books / bots: Pair -> {"BUY": {price: Lots}, "SELL": {...}} as the simulator builds them; fair: Pair -> Fair value.
    Market making: each Bot order filled at its own price; taking: every book level better than Fair value.
    Both count Edge against Fair value where positive; lots = the Lots with positive Edge.
    Directional: |fair_next - fair| x the most Lots this Pair alone can trade before its Base or Quote currency
    Balance hits the limit (Quote at Fair value); 0 without fair_next (a Half's last tick). Scale only.
    Triangle (name = currency cycle): round trip at best bids and asks, lots on the first leg, no Fair value.
    shortcut: no limit on these; a tick's Lots (30 at most in Round 2) stay below the limit (52 Lots at least, on
    GBP_JPY), but Balances carried across ticks are not modelled; cap them if a strategy holds Balances.
    """
    mids = {p: (max(b["BUY"]) + min(b["SELL"])) / 2 for p, b in books.items()}
    usd = usd_value(mids)
    rows = []
    for pair, f in fair.items():
        usd_tick = LOT / SCALE * usd[pair.split("_")[1]]  # 1 tick on 1 Lot, in the Quote currency, in USD
        # a resting buy (BUY side) is worth selling into above Fair value, a resting sell buying below it
        for tactic, side in (("market making", bots[pair]), ("taking", books[pair])):
            edges = [(v, p - f) for p, v in side["BUY"].items()] + [(v, f - p) for p, v in side["SELL"].items()]
            ticks = sum(v * e for v, e in edges if e > 0)
            lots = sum(v for v, e in edges if e > 0)
            rows.append(dict(name=pair, tactic=tactic, ticks=ticks, usd=ticks * usd_tick, lots=lots))
        # Base currency allows limit / LOT Lots; the Quote currency binds when the price is above 1
        cap = min(FX_POSITION_LIMIT // LOT, int(FX_POSITION_LIMIT // (LOT * f / SCALE)))
        ticks = abs(fair_next[pair] - f) * cap if fair_next else 0.0
        rows.append(dict(name=pair, tactic="directional", ticks=ticks, usd=ticks * usd_tick, lots=cap))
    rows += [dict(name=">".join(c), tactic="triangle", **_triangle(books, c, usd)) for c in triangle_cycles()]
    return pd.DataFrame(rows)


def inside_quote(
    is_buy: np.ndarray, price: np.ndarray, bid: np.ndarray, ask: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Our best quote strictly inside the book that a Bot order still fills, and whether one exists.

    A Bot buy at price fills our ask at min(price, best ask - 1) (better than the book, so ahead of it); that ask
    must stay above the best bid. A Bot sell mirrors it.
    """
    q = np.where(is_buy, np.minimum(price, ask - 1), np.maximum(price, bid + 1))
    return q, np.where(is_buy, q > bid, q < ask)


def split_halves(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Bench's definition: first half of the round's timestamps is in-sample, the rest held-out."""
    ts = sorted(df["timestamp"].unique())
    cut = ts[len(ts) // 2]
    return {"in_sample": df.query(f"timestamp < {cut}"), "held_out": df.query(f"timestamp >= {cut}")}


def describe(half: pd.DataFrame) -> pd.DataFrame:
    """Per-Pair Mid, Wall mid, spread and Mid change, computed within this Half only (first change is NaN)."""
    half = half.sort_values(["product", "timestamp"])
    half["mid"] = (half["bid_price_1"] + half["ask_price_1"]) / 2
    half["wall_mid"] = (half["bid_price_3"] + half["ask_price_3"]) / 2
    half["spread"] = half["ask_price_1"] - half["bid_price_1"]
    half["dmid"] = half.groupby("product")["mid"].diff()
    return half


def bot_table(bots: pd.DataFrame, half: pd.DataFrame) -> list[str]:
    """Print Bot orders by price relative to this Half's Mid (pips on JPY Pairs) and by size; return notes rows."""
    b = bot_sides(bots).merge(half[["product", "timestamp", "mid"]], on=["product", "timestamp"])
    b["rel"] = b["price"] - b["mid"]
    rows = []
    for (pair, side), g in b.groupby(["product", "side"]):  # pyright: ignore[reportGeneralTypeIssues]
        live = g.dropna(subset=["volume"])
        u, label = price_unit(str(pair))
        rel = (live["rel"] / u).round() + 0.0 if u > 1 else live["rel"]  # JPY: nearest pip; + 0.0 drops -0
        print(f"\n-- Bot {side} {pair}: {len(g)} ticks, zero-volume {len(g) - len(live)} (price - Mid in {label}s)")
        print(pd.crosstab(rel, live["volume"].astype(int), margins=True).to_string())
        top = rel.value_counts(normalize=True).head(5)
        sz = live["volume"]
        rows.append(
            f"| {pair} | {side} | {len(live)} | {len(g) - len(live)} | {sz.mean():.2f} | {sz.min():g}-{sz.max():g} | "
            f"{label} | {rel.mean():+.2f} | {rel.min():+g} to {rel.max():+g} | "
            + ", ".join(f"{k:+g}: {v:.3f}" for k, v in top.items())
            + " |"
        )
    return rows


def book_levels_table(halves: dict[str, pd.DataFrame], pairs: list[str]) -> list[str]:
    """Book level gaps and volumes; ticks where gap 1 departs from the same tick's gap 2."""
    lines = [
        "### Book levels",
        "",
        "Gap k = |price at level k - price at level k+1| in ticks, per side. Departure = gap 1 differs from gap 2",
        "on the same tick (JPY gaps move with the price, so no fixed usual gap).",
        "",
        "| Pair | Half | side | gap 1 mean | gap 2 mean | departure share | gap 1 when departed (mean) "
        "| vol L1 when departed | vol L1 | vol L2 | vol L3 |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for pair in pairs:
        for name, half in halves.items():
            p = half.query("product == @pair")
            for side in ("bid", "ask"):
                px = [p[f"{side}_price_{k}"].to_numpy(dtype=float) for k in (1, 2, 3)]
                g1, g2 = np.abs(px[0] - px[1]), np.abs(px[1] - px[2])
                dep = g1 != g2
                vol = [p[f"{side}_volume_{k}"].mean() for k in (1, 2, 3)]
                v1 = p[f"{side}_volume_1"].to_numpy(dtype=float)
                when = f"{g1[dep].mean():.1f} | {v1[dep].mean():.1f}" if dep.any() else "- | -"
                lines.append(
                    f"| {pair} | {name} | {side} | {g1.mean():.2f} | {g2.mean():.2f} | {dep.mean():.3f} | "
                    f"{when} | {vol[0]:.1f} | {vol[1]:.1f} | {vol[2]:.1f} |"
                )
    return lines + [""]


def mid_vs_wall_mid_table(halves: dict[str, pd.DataFrame], pairs: list[str]) -> list[str]:
    """Share of ticks where Mid differs from Wall mid, and the size of the difference."""
    lines = [
        "### Mid vs Wall mid",
        "",
        "Difference = Mid - Wall mid in ticks; size stats over ticks where they differ.",
        "",
        "| Pair | Half | share differs | mean |diff| | max |diff| | mean diff |",
        "|---|---|---|---|---|---|",
    ]
    for pair in pairs:
        for name, half in halves.items():
            p = half.query("product == @pair")
            d = (p["mid"] - p["wall_mid"]).to_numpy(dtype=float)
            nz = d[d != 0]
            stats = f"{np.abs(nz).mean():.2f} | {np.abs(nz).max():g} | {nz.mean():+.2f}" if nz.size else "- | - | -"
            lines.append(f"| {pair} | {name} | {np.mean(d != 0):.3f} | {stats} |")
    return lines + [""]


def _band(ax, band: float) -> None:
    ax.axhline(band, ls="--", c="k", lw=0.7)
    ax.axhline(-band, ls="--", c="k", lw=0.7)


def dynamics(halves: dict[str, pd.DataFrame], pairs: list[str], findings: Findings, out: Path) -> list[str]:
    """Per Pair and Half: ACF, VR, ADF, Hurst, steps; Mid-change correlations; cross Pair vs Cross rate lead-lag."""
    L, X, HORIZONS = 20, 5, [2, 5, 10, 20]
    res: dict[str, dict] = {}
    fig, axes = plt.subplots(len(pairs) + len(CROSSES), 2, figsize=(14, 3 * (len(pairs) + len(CROSSES))))
    for col, (name, half) in enumerate(halves.items()):
        lvl = half.pivot(index="timestamp", columns="product", values="mid")
        # dropna keeps each Half blind: its first Mid change has no previous tick inside the Half
        d = lvl.diff().dropna()
        dx = cross_rates(lvl).diff().dropna()
        r = res[name] = {"n": len(d), "corr": d.corr()}
        for row, pair in enumerate(pairs):
            x = d[pair].to_numpy(dtype=float)
            level = lvl[pair].to_numpy(dtype=float)
            u, _ = price_unit(pair)
            acf, band = autocorr(x, L)
            vr, z = variance_ratio(x, HORIZONS)
            up, down = int(np.sum(x > 0)), int(np.sum(x < 0))  # every move, however small (pip bins drop sub-pip ones)
            r[pair] = dict(
                updown=((up - down) / (up + down), (up - down) / np.sqrt(up + down)),
                acf=acf, vr=vr, z=z, adf=adf(level), hurst=hurst(level), steps=step_counts(np.round(x / u)),
                mean=level.mean(), sd=level.std(ddof=1),
            )  # fmt: skip
            ax = axes[row, col]
            ax.bar(range(1, L + 1), acf)
            _band(ax, band)
            ax.set_title(f"{pair} {name}: autocorrelation of Mid changes")
        for i, c in enumerate(CROSSES):
            r[c]["xc"], band = crosscorr(d[c].to_numpy(dtype=float), dx[c].to_numpy(dtype=float), X)
            ax = axes[len(pairs) + i, col]
            ax.bar(range(-X, X + 1), r[c]["xc"])
            _band(ax, band)
            ax.set_title(f"{name}: corr({c} Mid change t, Cross rate change t+k); k > 0: {c} leads")
        axes[-1, col].set_xlabel("lag k")
    fig.tight_layout()
    fig.savefig(out / "dynamics.png", dpi=110)
    plt.close(fig)

    ins, out_ = res["in_sample"], res["held_out"]
    lines = [
        "### Price dynamics",
        "",
        "| Pair | Half | mean Mid | sd Mid | VR(2,5,10,20) | z* | ADF coef | ADF t | ADF p | Hurst | lag-1 ACF |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for pair in pairs:
        for name, r in res.items():
            s = r[pair]
            g, t, p = s["adf"]
            vr = ", ".join(f"{v:.3f}" for v in s["vr"])
            zz = ", ".join(f"{v:.1f}" for v in s["z"])
            lines.append(f"| {pair} | {name} | {s['mean']:.1f} | {s['sd']:.1f} | {vr} | {zz} | ")
            lines[-1] += f"{g:.4f} | {t:.2f} | {p:.3g} | {s['hurst']:.3f} | {s['acf'][0]:+.3f} |"
        a, b = ins[pair], out_[pair]
        for k in range(L):
            findings.record(
                f"{pair} autocorrelation lag {k + 1}",
                (a["acf"][k], a["acf"][k] * np.sqrt(ins["n"])),
                (b["acf"][k], b["acf"][k] * np.sqrt(out_["n"])),
            )
        for i, q in enumerate(HORIZONS):
            findings.record(f"{pair} VR({q}) - 1", (a["vr"][i] - 1, a["z"][i]), (b["vr"][i] - 1, b["z"][i]))
        # ADF t is Dickey-Fuller, not normal: one-sided p as a normal quantile (p >= 0.5 -> 0)
        findings.record(
            f"{pair} ADF level coefficient (t = normal quantile of ADF p)",
            *((s["adf"][0], float(norm.ppf(min(s["adf"][2], 0.5)))) for s in (a, b)),
        )
        findings.record(f"{pair} all steps up/down symmetry", a["updown"], b["updown"])
        sa, sb = (s["steps"].set_index("size") for s in (a, b))
        _, label = price_unit(pair)
        for size in sorted(set(sa.index) | set(sb.index)):
            ea, eb = (
                (float(t.at[size, "effect"]), float(t.at[size, "z"])) if size in t.index else (np.nan, np.nan)
                for t in (sa, sb)
            )
            findings.record(f"{pair} step {size:g} {label} up/down symmetry", ea, eb)

    lines += ["", "Correlation of Mid changes across Pairs (t = r sqrt(n-2) / sqrt(1-r^2)):", ""]
    for name, r in res.items():
        lines += [f"{name}:", "", "| | " + " | ".join(pairs) + " |", "|---" * (len(pairs) + 1) + "|"]
        lines += [f"| {p} | " + " | ".join(f"{r['corr'].at[p, q]:+.3f}" for q in pairs) + " |" for p in pairs]
        lines.append("")
    for i, p in enumerate(pairs):
        for q in pairs[i + 1 :]:
            ra, rb = (float(r["corr"].at[p, q]) for r in (ins, out_))
            findings.record(
                f"{p}/{q} Mid change correlation",
                *((rr, rr * np.sqrt((r["n"] - 2) / (1 - rr**2))) for rr, r in ((ra, ins), (rb, out_))),
            )

    lines += [
        "Lead-lag: corr(cross Pair Mid change at t, Cross rate change at t+k), Cross rate from the USD Pairs' Mids.",
        "",
        "| Pair | Half | " + " | ".join(f"k={k:+d}" for k in range(-X, X + 1)) + " |",
        "|---|---|" + "---|" * (2 * X + 1),
    ]
    for c in CROSSES:
        for name, r in res.items():
            lines.append(f"| {c} | {name} | " + " | ".join(f"{v:+.3f}" for v in r[c]["xc"]) + " |")
        for i, k in enumerate(range(-X, X + 1)):
            findings.record(
                f"{c}/Cross rate cross-correlation lag {k:+d}",
                *((r[c]["xc"][i], r[c]["xc"][i] * np.sqrt(r["n"])) for r in (ins, out_)),
            )

    lines += ["", "Step sizes (up/down counts; JPY Pairs in pips, rounded, so sub-pip moves count as 0):", ""]
    for pair in pairs:
        for name, r in res.items():
            st = r[pair]["steps"]
            lines.append(f"- {pair} {name}: " + ", ".join(f"{t.size:g}: {t.up}/{t.down}" for t in st.itertuples()))
    # -0.44 / -0.47: the spec's discarded first look, re-checked here, not fitted
    lag1 = {c: (ins[c]["acf"][0], out_[c]["acf"][0]) for c in ("EUR_GBP", "EUR_JPY")}
    lines += [
        "",
        "Preliminary claims, re-checked blind:",
        "",
        *(
            f"- {c} lag-1 autocorrelation about {want}: {a:.3f} / {b:.3f}, "
            f"t vs {want}: {(a - want) * np.sqrt(ins['n']):.2f} / {(b - want) * np.sqrt(out_['n']):.2f}."
            for (c, (a, b)), want in zip(lag1.items(), (-0.44, -0.47), strict=True)
        ),
        "",
        "Figure: `figures/dynamics.png` (bands are +-1.96/sqrt(n)).",
        "Hurst has no valid t (its lagged differences overlap), so it is shown but not counted as a test.",
        "",
    ]
    return lines


def bot_flow(
    halves: dict[str, pd.DataFrame], bot_halves: dict[str, pd.DataFrame], pairs: list[str], findings: Findings
) -> list[str]:
    """OLS of the t+1 Mid change on Bot signed volume at t, and a runs test on its sign, per Pair and Half."""
    res: dict[tuple[str, str], tuple] = {}
    for name, half in halves.items():
        sides = bot_sides(bot_halves[name]).fillna({"volume": 0})  # an absent side is 0 in signed volume
        sides["signed"] = np.where(sides["side"] == "buy", 1, -1) * sides["volume"]
        signed = sides.pivot_table(index=["product", "timestamp"], values="signed", aggfunc="sum").reset_index()
        h = half.sort_values(["product", "timestamp"])
        h["next"] = h.groupby("product")["dmid"].shift(-1)  # NaN on the Half's last tick: never borrowed
        h = h.merge(signed, on=["product", "timestamp"], how="left").fillna({"signed": 0})
        for pair in pairs:
            p = h.query("product == @pair")
            fit = p.dropna(subset=["next"])
            sign = np.sign(p["signed"].to_numpy(dtype=float))
            # no Bot volume, or buy volume == sell volume, gives sign 0: no direction, out of the runs test
            res[pair, name] = (
                *ols(fit["next"].to_numpy(dtype=float), fit["signed"].to_numpy(dtype=float)),
                *runs_test(sign[sign != 0]),
            )
    lines = [
        "### Bot flow",
        "",
        "Signed volume = Bot buy Lots - Bot sell Lots at t (absent side = 0). OLS target: Mid change t -> t+1 in",
        "ticks, dropped on the Half's last tick. Runs test on the sign of signed volume, ticks with sign 0 left out;",
        "runs effect = runs / expected - 1 (< 0: buying and selling cluster).",
        "",
        "| Pair | Half | OLS coef (ticks per Lot) | t | R^2 | runs | expected runs | z |",
        "|---|---|---|---|---|---|---|---|",
    ]
    verdicts = []
    for pair in pairs:
        for name in halves:
            c, t, r2, runs, e, z = res[pair, name]
            lines.append(f"| {pair} | {name} | {c:.4g} | {t:.2f} | {r2:.4f} | {runs} | {e:.1f} | {z:.2f} |")
        a, b = res[pair, "in_sample"], res[pair, "held_out"]
        ols_ok = findings.record(f"{pair} Bot signed volume -> next Mid change (OLS coef)", a[:2], b[:2])
        runs_ok = findings.record(
            f"{pair} Bot signed-volume sign runs (runs/expected - 1)",
            (a[3] / a[4] - 1, a[5]),
            (b[3] / b[4] - 1, b[5]),
        )
        verdicts += [
            f"- {pair}: Bot flow predicts the next Mid change: {'holds' if ols_ok else 'does not hold'}.",
            f"- {pair}: Bot direction clusters or alternates: {'holds' if runs_ok else 'does not hold'}.",
        ]
    return lines + ["", *verdicts, ""]


def all_fills(halves: dict[str, pd.DataFrame], bot_halves: dict[str, pd.DataFrame], pairs: list[str]) -> dict:
    """(Half, Offset) -> Quote Fills of every Pair at Offset x its price unit, plus usd = USD per tick per Lot.

    Each Pair runs alone through the shared helper (plain portfolio, no limit), so Fills measure the Bots.
    """
    out = {}
    for name, half in halves.items():
        book, bots = build_book_index(half), build_book_index(bot_halves[name], levels=1)
        ts = sorted(half["timestamp"].unique())
        mid = half.pivot(index="timestamp", columns="product", values="mid")
        usd = pd.DataFrame({p: usd_per_tick_lot(p, mid) for p in pairs})
        for k in OFFSETS:
            f = pd.concat([quote_fills(book, bots, [p], ts, k * price_unit(p)[0]) for p in pairs], ignore_index=True)
            rows, cols = (
                usd.index.get_indexer(f["timestamp"].to_numpy()),
                usd.columns.get_indexer(f["product"].to_numpy()),
            )
            f["usd"] = usd.to_numpy()[rows, cols]
            out[name, k] = f
    return out


def quote_table(halves: dict[str, pd.DataFrame], fills: dict, pairs: list[str]) -> list[str]:
    """Quotes at Offsets 1-5 through the simulator engine, per Pair, side and Half. Descriptive, not a test."""
    lines = [
        "### Quote Fills at Offsets 1-5",
        "",
        "Offset k is k ticks, or k pips (100 ticks) on JPY Pairs. Bid floor(Mid - Offset), ask ceil(Mid + Offset),",
        "size above any Bot, no limit, each Pair alone through vendor process_tick. Fill prob = share of the Half's",
        "ticks with a Fill on that side; size in Lots; Edge per Lot filled against the Mid, in ticks and in USD",
        "(Quote currency at that tick's USD-Pair Mids).",
        "",
        "| Pair | side | Offset | in-sample fill prob | size | Edge | Edge USD | held-out fill prob | size | Edge "
        "| Edge USD |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    stats = {}
    for name, half in halves.items():
        n = half["timestamp"].nunique()
        for k in OFFSETS:
            for (pair, side), g in fills[name, k].groupby(["product", "side"]):  # pyright: ignore[reportGeneralTypeIssues]
                w = g["size"] / g["size"].sum()
                stats[pair, side, k, name] = (
                    g["timestamp"].nunique() / n,
                    g["size"].mean(),
                    (g["edge"] * w).sum(),
                    (g["edge"] * g["usd"] * w).sum(),
                )
    for pair in pairs:
        unit = price_unit(pair)[1]
        for side in ("buy", "sell"):
            for k in OFFSETS:
                cells = [stats.get((pair, side, k, n), (0.0, np.nan, np.nan, np.nan)) for n in halves]
                lines.append(
                    f"| {pair} | {side} | {k} {unit} | "
                    + " | ".join(f"{p:.3f} | {s:.2f} | {e:.2f} | {u:.2f}" for p, s, e, u in cells)
                    + " |"
                )
    return lines + [""]


def _wmean_t(x: np.ndarray, w: np.ndarray, h: int) -> tuple[float, float]:
    """Size-weighted mean of per-Lot values and its t, NaNs dropped.

    shortcut: t is divided by sqrt(h) because h-tick Markouts of consecutive Fills overlap (an upper bound for
    positively correlated overlap); use Newey-West if a verdict sits near |t| = 2.
    """
    ok = ~np.isnan(x)
    x, w = x[ok], w[ok]
    m = float((w * x).sum() / w.sum())
    se = float(np.sqrt((w**2 * (x - m) ** 2).sum()) / w.sum())
    with np.errstate(divide="ignore", invalid="ignore"):
        return m, float(np.float64(m) / se / np.sqrt(h))


def markout_section(
    halves: dict[str, pd.DataFrame], fills: dict, pairs: list[str], findings: Findings, out: Path
) -> list[str]:
    """Markouts at t+1, t+5, t+10 after Quote Fills vs the Mid; Edge - Markout(10) per Pair, side, Offset, Half."""
    last = HORIZONS[-1]
    res: dict[tuple, tuple] = {}  # (Pair, side, k, Half) -> (Fills, Edge, [(m, t) per h], keep (m, t), USD triple)
    for name, half in halves.items():
        mids = half.pivot(index="timestamp", columns="product", values="mid").sort_index()
        for k in OFFSETS:
            m = markouts(fills[name, k], mids, HORIZONS)
            for (pair, side), g in m.groupby(["product", "side"]):  # pyright: ignore[reportGeneralTypeIssues]
                a = {
                    c: g[c].to_numpy(dtype=float) for c in ["edge", "size", "usd", *(f"markout_{h}" for h in HORIZONS)]
                }
                edge, size, usd, m_last = a["edge"], a["size"], a["usd"], a[f"markout_{last}"]
                mk = [_wmean_t(a[f"markout_{h}"], size, h) for h in HORIZONS]
                keep = _wmean_t(edge - m_last, size, last)
                in_usd = tuple(_wmean_t(x * usd, size, 1)[0] for x in (edge, m_last, edge - m_last))
                res[pair, side, k, name] = (len(g), _wmean_t(edge, size, 1)[0], mk, keep, in_usd)

    hz = ", ".join(map(str, HORIZONS))
    lines = [
        "### Markouts",
        "",
        f"Markout_h = side * (Mid at Fill - Mid at t+h), h in ({hz}), in ticks per Lot: positive = the Mid moved",
        f"against us. Size-weighted. Keep = Edge - Markout({last}) = side * (Mid at t+{last} - price). Markouts whose",
        "t+h is past the Half's last tick are dropped. t is divided by sqrt(h) for overlapping windows. USD columns:",
        "per Lot, each Fill converted at its own tick's USD-Pair Mids.",
        "",
        "| Pair | side | Offset | Half | Fills | Edge | " + " | ".join(f"M{h} (t)" for h in HORIZONS)
        + f" | keep (t) | Edge USD | M{last} USD | keep USD |",
        "|---|---|---|---|---|---|" + "---|" * (len(HORIZONS) + 4),
    ]  # fmt: skip
    for (pair, side, k, name), (n, edge, mk, keep, u) in sorted(res.items()):
        cells = " | ".join(f"{m:.2f} ({t:.1f})" for m, t in [*mk, keep])
        usd = " | ".join(f"{x:.2f}" for x in u)
        lines.append(f"| {pair} | {side} | {k} {price_unit(pair)[1]} | {name} | {n} | {edge:.2f} | {cells} | {usd} |")

    adverse, favour, kept, lost = [], [], [], []
    for pair in pairs:
        for side in ("buy", "sell"):
            for k in OFFSETS:
                a, b = (res.get((pair, side, k, n)) for n in halves)
                if a is None or b is None:
                    continue  # this Offset never filled in a Half: nothing to test
                for i, h in enumerate(HORIZONS):
                    if findings.record(f"{pair} {side} Offset {k} Markout({h}) vs Mid", a[2][i], b[2][i]):
                        row = f"{pair} {side} Offset {k} h={h} ({a[2][i][0]:.2f} / {b[2][i][0]:.2f})"
                        (adverse if a[2][i][0] > 0 else favour).append(row)
                if findings.record(f"{pair} {side} Offset {k} Edge - Markout({last})", a[3], b[3]):
                    row = f"{pair} {side} Offset {k} ({a[3][0]:.2f} / {b[3][0]:.2f} ticks, "
                    row += f"{a[4][2]:.2f} / {b[4][2]:.2f} USD)"
                    (kept if a[3][0] > 0 else lost).append(row)
    lines += [
        "",
        f"- Adverse selection (positive Markout holding in both Halves): {'; '.join(adverse) or 'none'}.",
        f"- Markouts in our favour that hold: {'; '.join(favour) or 'none'}.",
        f"- Positive keep that holds in both Halves: {'; '.join(kept) or 'none'}.",
        f"- Negative keep that holds in both Halves: {'; '.join(lost) or 'none'}.",
        "",
        "Figure: `figures/markouts.png` (against the Mid; solid in-sample, dashed held-out).",
        "",
    ]

    fig, axes = plt.subplots(len(pairs), 2, figsize=(14, 3 * len(pairs)), sharex=True)
    x = [0, *HORIZONS]
    for row, pair in enumerate(pairs):
        for col, side in enumerate(("buy", "sell")):
            ax = axes[row, col]
            for k in OFFSETS:
                for name, ls in zip(halves, ("-", "--"), strict=True):
                    r = res.get((pair, side, k, name))
                    if r:
                        ax.plot(x, [0, *(m for m, _ in r[2])], ls=ls, c=f"C{k - 1}", label=f"Offset {k} {name}")
            ax.axhline(0, c="k", lw=0.7)
            ax.set_title(f"{pair} {side} Fills: Markout vs Mid (ticks)")
    for ax in axes[-1]:
        ax.set_xlabel("ticks after Fill")
    axes[0, 0].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(out / "markouts.png", dpi=110)
    plt.close(fig)
    return lines


def fair_candidates(half: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Fair value candidates per tick (rows) and Pair (columns): Mid, Wall mid, and Cross rate on the crosses only."""
    mid = half.pivot(index="timestamp", columns="product", values="mid").sort_index()
    wall = half.pivot(index="timestamp", columns="product", values="wall_mid").sort_index()
    return {"Mid": mid, "Wall mid": wall, "Cross rate": cross_rates(mid)}


def fair_value_section(halves: dict[str, pd.DataFrame], pairs: list[str], findings: Findings) -> tuple[list[str], dict]:
    """Each candidate's error predicting Mid(t+h), and OLS of the Mid move on (candidate - Mid).

    Returns the lines and Pair -> chosen candidate: lowest in-sample RMSE at the longest horizon (held-out unseen).
    """
    res: dict[tuple, tuple] = {}  # (Pair, candidate, h, Half) -> (RMSE, OLS slope, t)
    for name, half in halves.items():
        cands = fair_candidates(half)
        mid = cands["Mid"]
        for h in HORIZONS:
            move = (mid.shift(-h) - mid).iloc[:-h]  # t+h past the Half's end is dropped
            for cand, fv in cands.items():
                for pair in fv.columns:
                    gap = (fv[pair] - mid[pair]).iloc[:-h].to_numpy(dtype=float)
                    y = move[pair].to_numpy(dtype=float)
                    rmse = float(np.sqrt(np.mean((y - gap) ** 2)))
                    b, t = ols(y, gap)[:2] if gap.std() > 0 else (np.nan, np.nan)
                    res[pair, cand, h, name] = (rmse, b, t / np.sqrt(h))  # overlapping h-tick moves
    lines = [
        "### Fair value candidates",
        "",
        "RMSE = root mean square of Mid(t+h) - candidate(t) in ticks (lower predicts the Mid better; the Mid itself",
        "is the no-change baseline). Slope: OLS of Mid(t+h) - Mid(t) on candidate(t) - Mid(t); 1 means the Mid moves",
        "all the way to the candidate. t is divided by sqrt(h) for overlapping windows. Cross rate from the USD Pairs.",
        "",
        "| Pair | candidate | Half | " + " | ".join(f"RMSE h={h} | slope h={h} (t)" for h in HORIZONS) + " |",
        "|---|---|---|" + "---|---|" * len(HORIZONS),
    ]
    chosen = {}
    for pair in pairs:
        cands = [c for c in ("Mid", "Wall mid", "Cross rate") if (pair, c, 1, "in_sample") in res]
        for cand in cands:
            for name in halves:
                cells = " | ".join(
                    f"{r:.2f} | " + ("-" if np.isnan(b) else f"{b:.3f} ({t:.1f})")
                    for r, b, t in (res[pair, cand, h, name] for h in HORIZONS)
                )
                lines.append(f"| {pair} | {cand} | {name} | {cells} |")
            if cand != "Mid":
                for h in HORIZONS:
                    a, b = (res[pair, cand, h, n][1:] for n in halves)
                    findings.record(f"{pair} Mid move on {cand} - Mid, h={h} (OLS slope)", a, b)
        chosen[pair] = min(cands, key=lambda c: res[pair, c, HORIZONS[-1], "in_sample"][0])
    lines += ["", "Chosen Fair value (lowest in-sample RMSE at h=10): "]
    lines[-1] += ", ".join(f"{p}: {c}" for p, c in chosen.items()) + "."
    return lines + [""], chosen


def cross_section(halves: dict[str, pd.DataFrame], findings: Findings) -> list[str]:
    """Each cross's Mid minus its Cross rate per Half: mean, sd, extremes, lag-1 autocorrelation of the level, ADF."""
    lines = [
        "### Crosses vs Cross rates",
        "",
        "Deviation = cross Mid - Cross rate (from the USD Pairs' Mids), ticks. ACF = lag-1 autocorrelation of the",
        "deviation level; ADF with a constant on the deviation (coef < 0: pulled back to a level).",
        "",
        "| Pair | Half | mean | sd | min | max | lag-1 ACF | ADF coef | ADF t | ADF p |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    res: dict[tuple, tuple] = {}
    for name, half in halves.items():
        c = fair_candidates(half)
        for pair in CROSSES:
            d = (c["Mid"][pair] - c["Cross rate"][pair]).to_numpy(dtype=float)
            acf = autocorr(d, 1)[0][0]
            res[pair, name] = (acf, acf * np.sqrt(len(d)), adf(d))
            g, t, p = res[pair, name][2]
            lines.append(
                f"| {pair} | {name} | {d.mean():+.2f} | {d.std(ddof=1):.2f} | {d.min():+.1f} | {d.max():+.1f} | "
                f"{acf:+.3f} | {g:.4f} | {t:.2f} | {p:.3g} |"
            )
    for pair in CROSSES:
        a, b = (res[pair, n] for n in halves)
        findings.record(f"{pair} - Cross rate lag-1 autocorrelation", a[:2], b[:2])
        findings.record(
            f"{pair} - Cross rate ADF coefficient (t = normal quantile of ADF p)",
            *((r[2][0], float(norm.ppf(min(r[2][2], 0.5)))) for r in (a, b)),
        )
    return lines + [""]


def chosen_fair(half: pd.DataFrame, pairs: list[str], chosen: dict) -> pd.DataFrame:
    """The chosen Fair value per tick (rows) and Pair (columns)."""
    cands = fair_candidates(half)
    return pd.DataFrame({p: cands[chosen[p]][p] for p in pairs}).rename_axis(columns="product")


def half_ceilings(half: pd.DataFrame, bots: pd.DataFrame, pairs: list[str], chosen: dict) -> pd.DataFrame:
    """tick_ceiling on every tick of a Half with the chosen Fair value per Pair; adds a timestamp column."""
    book, bot = build_book_index(half), build_book_index(bots, levels=1)
    fair = chosen_fair(half, pairs, chosen)
    ts = list(fair.index)
    out = []
    for i, t in enumerate(ts):
        nxt = fair.loc[ts[i + 1]].to_dict() if i + 1 < len(ts) else None  # the Half's last tick: no next Fair value
        books = {p: orders_from_index(book, t, p) for p in pairs}
        bt = {p: bot_orders_from_index(bot, t, p) for p in pairs}
        out.append(tick_ceiling(books, bt, fair.loc[t].to_dict(), nxt).assign(timestamp=t))
    return pd.concat(out, ignore_index=True)


def ceiling_section(
    halves: dict[str, pd.DataFrame], bot_halves: dict[str, pd.DataFrame], pairs: list[str], chosen: dict
) -> tuple[list[str], dict[str, float]]:
    """Triangle arbitrage per cycle and Half, then the Ceiling per tactic per Pair per Half and USD totals.
    Also returns the market making Ceiling in USD per Half."""
    per_half = {name: half_ceilings(half, bot_halves[name], pairs, chosen) for name, half in halves.items()}
    lines = [
        "### Triangle arbitrage",
        "",
        "Round trip along each currency cycle at best bids and asks (no Fair value), size = the Lots all three legs'",
        "best levels allow, profit in the start currency at USD-Pair Mids. Lots on the first leg. Residual = USD value",
        "of the fractional Lots left open if every leg is rounded to whole Lots, per tick with profit:",
        "an open Balance, not PnL (exact rounded execution not run).",
        "",
        "| cycle | Half | ticks with profit | mean Lots | mean USD when profitable | USD total | mean residual USD |",
        "|---|---|---|---|---|---|---|",
    ]
    for cycle in (">".join(x) for x in triangle_cycles()):
        for name, df in per_half.items():
            g = df.query("tactic == 'triangle' and name == @cycle and usd > 0")
            stats = f"{g['lots'].mean():.2f} | {g['usd'].mean():.1f}" if len(g) else "- | -"
            resid = f"{g['residual_usd'].mean():.0f}" if len(g) else "-"
            lines.append(f"| {cycle} | {name} | {len(g)} | {stats} | {g['usd'].sum():.0f} | {resid} |")
    lines += [
        "",
        "### Ceilings",
        "",
        "Per Pair: Lot-ticks and USD summed over the Half, against the chosen Fair value. Market making: every Bot",
        "order at its own price; taking: every book level better than Fair value; no limit on either. Directional:",
        "|Fair value change| x the most Lots the limit allows on the Pair alone, scale only. Triangles are summed",
        "over cycles; they reuse book levels the takes also count, so the tactics overlap and the totals are loose.",
        "",
        "| Pair | Half | MM Lot-ticks | MM USD | taking Lot-ticks | taking USD | directional Lot-ticks (scale only) "
        "| directional USD (scale only) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    sums = {
        name: df.pivot_table(index="name", columns="tactic", values=["ticks", "usd"], aggfunc="sum")
        for name, df in per_half.items()
    }
    for pair in pairs:
        for name in per_half:
            g = sums[name]
            lines.append(
                f"| {pair} | {name} | "
                + " | ".join(
                    f"{g.at[pair, ('ticks', t)]:.0f} | {g.at[pair, ('usd', t)]:.0f}"
                    for t in ("market making", "taking", "directional")
                )
                + " |"
            )
    lines += ["", "USD totals per Half:", "", "| Half | market making | taking | triangle | directional (scale only) |"]
    lines.append("|---|---|---|---|---|")
    for name, g in sums.items():
        t = g["usd"].sum()  # each tactic's column summed over Pairs and cycles
        lines.append(
            f"| {name} | "
            + " | ".join(f"{t[k]:.0f}" for k in ("market making", "taking", "triangle", "directional"))
            + " |"
        )
    return lines + [""], {name: g[("usd", "market making")].sum(skipna=True).item() for name, g in sums.items()}


THIN = 3  # Lots: displaced best levels hold 2 Lots, every other best level 4 or more; no side is ever empty
JUMP_SD, SNAP = 3, 5  # a jump is a Mid change of 3 sd of the Half's changes or more; snap-back read 5 ticks later


def _welch(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    """Difference of means a - b and its Welch t."""
    d = float(a.mean() - b.mean())
    return d, d / float(np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def _corr_t(a, b) -> tuple[float, float]:
    """Pearson r and its t = r sqrt(n-2) / sqrt(1-r^2); (0, 0) when either series is constant."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.std() == 0 or b.std() == 0:
        return 0.0, 0.0
    r = float(np.corrcoef(a, b)[0, 1])
    return r, r * float(np.sqrt((len(a) - 2) / (1 - r**2)))


def _fmt(r: tuple) -> str:
    """One findings row's effects as 'in-sample (t) / held-out (t)'."""
    return " / ".join(f"{e:+.3g} (t {t:.1f})" for e, t in r[1:3])


def _bot_frame(half: pd.DataFrame, bots: pd.DataFrame, pairs: list[str], chosen: dict) -> pd.DataFrame:
    """Live Bot orders with the tick's best levels, chosen Fair value and USD per tick-Lot.

    s = +1 for a Bot buy, -1 for a Bot sell; edge = s (price - Fair value), positive when the Bot pays us;
    facing = the best-level Lots on the book side the Bot trades into (a Bot buy meets the asks).
    """
    mid = half.pivot(index="timestamp", columns="product", values="mid")
    usd = pd.DataFrame({p: usd_per_tick_lot(p, mid) for p in pairs}).rename_axis(columns="product")
    ext = pd.concat({"fair": chosen_fair(half, pairs, chosen).stack(), "usd": usd.stack()}, axis=1).reset_index()
    cols = ["product", "timestamp", "bid_price_1", "ask_price_1", "bid_volume_1", "ask_volume_1"]
    b = bot_sides(bots).dropna(subset=["volume"]).merge(half[cols], on=["product", "timestamp"])
    b = b.merge(ext, on=["product", "timestamp"])
    b["s"] = np.where(b["side"] == "buy", 1, -1)
    b["edge"] = b["s"] * (b["price"] - b["fair"])
    b["facing"] = np.where(b["s"] > 0, b["ask_volume_1"], b["bid_volume_1"])
    return b


def _bot_series(bots: pd.DataFrame, half: pd.DataFrame, pairs: list[str]) -> dict[str, pd.DataFrame]:
    """Per tick (rows, every tick of the Half) and Pair: activity = live Bot sides (0-2), size = Bot Lots on both
    sides, direction = buy Lots - sell Lots."""
    s = bot_sides(bots)
    s["live"] = s["volume"].notna().astype(int)
    s["lots"] = s["volume"].fillna(0)
    s["signed"] = np.where(s["side"] == "buy", 1, -1) * s["lots"]
    ts = sorted(half["timestamp"].unique())
    return {
        k: s.pivot_table(index="timestamp", columns="product", values=c, aggfunc="sum").reindex(
            index=ts, columns=pairs, fill_value=0
        )
        for k, c in (("activity", "live"), ("size", "lots"), ("direction", "signed"))
    }


def checklist_section(
    halves: dict[str, pd.DataFrame],
    bot_halves: dict[str, pd.DataFrame],
    pairs: list[str],
    chosen: dict,
    findings: Findings,
) -> list[str]:
    """The opportunity checklist: every item found or absent, with numbers from both Halves."""
    names = list(halves)
    rows = {r[0]: r for r in findings.rows}  # tests recorded by earlier sections
    bf = {n: _bot_frame(halves[n], bot_halves[n], pairs, chosen) for n in names}
    ser = {n: _bot_series(bot_halves[n], halves[n], pairs) for n in names}
    lvl: dict[str, pd.DataFrame] = {
        n: h.pivot(index="timestamp", columns="product", values="mid").reindex(columns=pairs) for n, h in halves.items()
    }
    summary: list[tuple[str, str, str]] = []  # (item, verdict, evidence)
    detail: list[str] = []

    # Stable / drifting
    drift = {p: rows[f"{p} drift (mean Mid change per tick)"] for p in pairs}
    found = [p for p, r in drift.items() if r[3]]
    summary.append((
        "Stable / drifting assets",
        f"found: drift holds on {', '.join(found)}" if found else "absent: no Pair's drift holds in both Halves",
        "drift in ticks per tick: " + "; ".join(f"{p} {_fmt(r)}" for p, r in drift.items())
        + ". Fair value: " + ", ".join(f"{p} {c}" for p, c in chosen.items()),
    ))  # fmt: skip

    # Wide fills
    detail += [
        "#### Wide fills",
        "",
        f"Thin = best level below {THIN} Lots (no book side is ever empty). Edge = Bot price against the chosen Fair",
        "value in ticks, positive when the Bot pays us. Facing thin = the Bot trades into a thin best level.",
        "",
        "| Pair | Half | thin bid share | thin ask share | Bot orders facing thin | Edge facing thin: mean | max "
        "| Edge otherwise: mean | max | difference (t) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    thin_pairs, wide, empty = [], [], 0
    for pair in pairs:
        res = {}
        for n in names:
            h, b = halves[n].query("product == @pair"), bf[n].query("product == @pair")
            mask = (b["facing"] < THIN).to_numpy()
            e1, e0 = b["edge"].to_numpy(dtype=float)[mask], b["edge"].to_numpy(dtype=float)[~mask]
            res[n] = _welch(e1, e0) if len(e1) > 1 else (np.nan, np.nan)
            share = [float(np.mean(h[f"{s}_volume_1"].to_numpy() < THIN)) for s in ("bid", "ask")]
            empty += int((h[["bid_volume_1", "ask_volume_1"]].fillna(0) <= 0).to_numpy().sum())
            if max(share) > 0:
                thin_pairs.append(pair)
            on = f"{e1.mean():+.1f} | {e1.max():+.1f}" if len(e1) else "- | -"
            diff = "-" if np.isnan(res[n][0]) else f"{res[n][0]:+.1f} ({res[n][1]:.1f})"
            detail.append(
                f"| {pair} | {n} | {share[0]:.3f} | {share[1]:.3f} | {len(e1)} | {on} | {e0.mean():+.1f} | "
                f"{e0.max():+.1f} | {diff} |"
            )
        if not any(np.isnan(r[0]) for r in res.values()):
            name = f"{pair} Bot Edge vs Fair value facing thin levels minus otherwise"
            if findings.record(name, *res.values()):
                wide.append(f"{pair} {_fmt(findings.rows[-1])}")
    summary.append((
        "Wide fills",
        f"found: {'; '.join(wide)}" if wide else "absent: Bots trade no further from Fair value facing thin levels",
        f"{empty} empty book sides over both Halves; thin best levels only on " + ", ".join(dict.fromkeys(thin_pairs))
        + "; see Wide fills",
    ))  # fmt: skip

    # Predictable Bots
    detail += [
        "",
        "#### Predictable Bots",
        "",
        "Per tick and Pair: activity = live Bot sides (0-2), size = Bot Lots on both sides, direction = buy - sell",
        "Lots. Period = the largest periodogram peak, tested by Fisher's g (findings t = normal quantile of p, p >= .5",
        "-> 0; effect = the period, so holding needs a significant peak in both Halves at periods within 2x). Across",
        "Halves: correlation of the i-th tick in-sample with the i-th tick held-out, t = r sqrt(n-2)/sqrt(1-r^2)",
        "(one number, so not a findings test; |t| >= 2 counts as a repeat).",
        "",
        "| Pair | series | in-sample period | g | p | held-out period | g | p | across-Halves r (t) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    periodic, repeat = [], []
    for pair in pairs:
        for k in ("activity", "size", "direction"):
            x = {n: ser[n][k][pair].to_numpy(dtype=float) for n in names}
            fg = {n: fisher_g(x[n]) for n in names}
            m = min(len(v) for v in x.values())
            r, t = _corr_t(x[names[0]][:m], x[names[1]][:m])
            cells = " | ".join(f"{per:.1f} | {g:.4f} | {p:.3g}" for per, g, p in fg.values())
            detail.append(f"| {pair} | {k} | {cells} | {r:+.3f} ({t:.1f}) |")
            name = f"{pair} Bot {k} periodicity (Fisher g; effect = peak period in ticks)"
            if findings.record(name, *((per, float(norm.isf(min(p, 0.5)))) for per, _, p in fg.values())):
                periodic.append(f"{pair} {k}")
            if abs(t) >= 2:
                repeat.append(f"{pair} {k} r {r:+.3f} (t {t:.1f})")
    detail += [
        "",
        "Across Pairs: correlation of the same tick's Bot activity, size and direction between two Pairs.",
        "",
        "| Pairs | series | in-sample r (t) | held-out r (t) | verdict |",
        "|---|---|---|---|---|",
    ]
    linked = []
    for i, p in enumerate(pairs):
        for q in pairs[i + 1 :]:
            for k in ("activity", "size", "direction"):
                res = [_corr_t(ser[n][k][p], ser[n][k][q]) for n in names]
                ok = findings.record(f"{p}/{q} Bot {k} correlation", *res)
                cells = " | ".join(f"{r:+.3f} ({t:.1f})" for r, t in res)
                detail.append(f"| {p}/{q} | {k} | {cells} | {'holds' if ok else 'does not hold'} |")
                if ok:
                    linked.append(f"{p}/{q} {k}")
    hits = (
        [f"periodic: {', '.join(periodic)}"] * bool(periodic)
        + [f"same tick across Halves: {'; '.join(repeat)}"] * bool(repeat)
        + [f"linked across Pairs: {', '.join(linked)}"] * bool(linked)
    )
    summary.append((
        "Predictable Bots",
        "found: " + "; ".join(hits) if hits else "absent: no period, no repeat across Halves, no link across Pairs",
        f"{len(pairs) * 3} periodicity tests, {len(pairs) * 3} across-Half correlations, "
        f"{len(pairs) * (len(pairs) - 1) * 3 // 2} across-Pair tests; see Predictable Bots",
    ))  # fmt: skip

    # Mean reversion to a fixed level
    detail += [
        "",
        "#### Mean reversion to a fixed level",
        "",
        "ADF with a constant on each Half's Mid level (test recorded under Price dynamics); half-life = ln 2 / -coef",
        "ticks. Shift = held-out mean Mid - in-sample mean Mid, in in-sample sds: a fixed level keeps it near 0.",
        "",
        "| Pair | mean Mid in / out | sd in / out | shift (in-sample sds) | ADF coef (t) in / out | half-life in / out "
        "| verdict |",
        "|---|---|---|---|---|---|---|",
    ]
    revert = []
    for pair in pairs:
        r = rows[f"{pair} ADF level coefficient (t = normal quantile of ADF p)"]
        mu, sd = ([lvl[n][pair].agg(f) for n in names] for f in ("mean", "std"))
        hl = " / ".join(f"{np.log(2) / -c:.0f}" if c < 0 else "inf" for c, _ in r[1:3])
        detail.append(
            f"| {pair} | {mu[0]:.1f} / {mu[1]:.1f} | {sd[0]:.1f} / {sd[1]:.1f} | {(mu[1] - mu[0]) / sd[0]:+.2f} | "
            f"{_fmt(r)} | {hl} | {'holds' if r[3] else 'does not hold'} |"
        )
        if r[3]:
            revert.append(pair)
    summary.append((
        "Mean reversion to a fixed level",
        f"found: {', '.join(revert)}" if revert else "absent: no Pair's ADF holds in both Halves",
        "ADF coef: " + "; ".join(
            f"{p} {_fmt(rows[f'{p} ADF level coefficient (t = normal quantile of ADF p)'])}" for p in pairs
        ) + ". Crosses revert to their Cross rate instead: see Crosses vs Cross rates",
    ))  # fmt: skip

    # Options and named counterparties
    summary.append((
        "Options",
        "absent",
        f"the only products are the {len(pairs)} Pairs ({', '.join(pairs)}); no strike, expiry or option product",
    ))  # fmt: skip
    cols = list(bot_halves[names[0]].columns)
    summary.append((
        "Named counterparties",
        "absent" if not any("buyer" in c or "seller" in c for c in cols) else "found",
        f"Bot file columns: {', '.join(cols)}; no buyer or seller IDs",
    ))  # fmt: skip

    # Product groups
    detail += [
        "",
        "#### Product groups",
        "",
        "Every combination of 2 or 3 Pairs with +-1 coefficients, on Mid levels (sum) and log Mid levels (product).",
        "Ratio = sd of the combination / smallest sd among its Pairs: near 0 means a constant sum or product. The five",
        "lowest in-sample ratios per kind, with held-out beside them. Mirrored Pairs would show as a 2-Pair sum.",
        "Found when below 0.1 in both Halves. A 3-Pair product is a triangle identity: a cross against its Cross rate.",
        "",
        "| kind | combination | in-sample ratio | held-out ratio |",
        "|---|---|---|---|",
    ]
    combos = {}
    for kind in ("sum", "product"):
        for k in (2, 3):
            for c in combinations(pairs, k):
                for signs in product((1, -1), repeat=k - 1):
                    w = np.array((1, *signs))
                    label = c[0] + "".join(f" {'+' if s > 0 else '-'} {p}" for s, p in zip(signs, c[1:], strict=True))
                    x = {n: lvl[n][list(c)].to_numpy(dtype=float) for n in names}
                    x = {n: v if kind == "sum" else np.log(v) for n, v in x.items()}
                    combos[kind, label] = [float((x[n] @ w).std() / x[n].std(axis=0).min()) for n in names]
    const = []
    for kind in ("sum", "product"):
        best = sorted((v, lab) for (kd, lab), v in combos.items() if kd == kind)[:5]
        detail += [f"| {kind} | {lab} | {v[0]:.4f} | {v[1]:.4f} |" for v, lab in best]
        const += [f"{kind} {lab} ({v[0]:.4f} / {v[1]:.4f})" for v, lab in best if max(v) < 0.1]
    detail += [
        "",
        "Beta-linked returns: OLS of one Pair's log Mid change on another's per Half (the Mid-change correlation",
        "tests under Price dynamics already test the link); the five largest in-sample R^2.",
        "",
        "| y | x | in-sample beta (t) | R^2 | held-out beta (t) | R^2 |",
        "|---|---|---|---|---|---|",
    ]
    ret = {n: pd.DataFrame(np.diff(np.log(v.to_numpy(dtype=float)), axis=0), columns=pairs) for n, v in lvl.items()}
    fits = {
        (p, q): [ols(ret[n][p].to_numpy(dtype=float), ret[n][q].to_numpy(dtype=float)) for n in names]
        for i, p in enumerate(pairs)
        for q in pairs[i + 1 :]
    }
    top = sorted(fits.items(), key=lambda kv: -kv[1][0][2])[:5]
    detail += [
        f"| {p} | {q} | " + " | ".join(f"{b:+.3f} ({t:.1f}) | {r2:.3f}" for b, t, r2 in f) + " |" for (p, q), f in top
    ]
    detail += [
        "",
        f"Jumps: Mid changes of {JUMP_SD} sd of the Half's changes or more; reversal = -(Mid {SNAP} ticks after the",
        "jump - Mid at the jump) / jump (1 = fully snapped back). Jumps whose window passes the Half's end dropped.",
        "",
        "| Pair | Half | threshold (ticks) | jumps | mean reversal (t) | share reversed >= half |",
        "|---|---|---|---|---|---|",
    ]
    snaps = []
    for pair in pairs:
        res = {}
        for n in names:
            lv = lvl[n][pair].to_numpy(dtype=float)
            d = np.diff(lv)
            thr = JUMP_SD * d.std(ddof=1)
            j = np.flatnonzero(np.abs(d) >= thr)
            j = j[j + 1 + SNAP < len(lv)]
            rev = -(lv[j + 1 + SNAP] - lv[j + 1]) / d[j]
            t = rev.mean() / rev.std(ddof=1) * np.sqrt(len(rev)) if len(rev) > 1 else np.nan
            res[n] = (float(rev.mean()) if len(rev) else np.nan, float(t))
            share = f"{np.mean(rev >= 0.5):.3f}" if len(rev) else "-"
            detail.append(f"| {pair} | {n} | {thr:.1f} | {len(j)} | {res[n][0]:+.3f} ({res[n][1]:.1f}) | {share} |")
        if findings.record(f"{pair} jump reversal after {SNAP} ticks", *res.values()) and res[names[0]][0] > 0:
            snaps.append(f"{pair} {_fmt(findings.rows[-1])}")
    corr_hold = [r[0].split(" Mid")[0] for r in findings.rows if r[0].endswith("Mid change correlation") and r[3]]
    hits = [f"constant {'; '.join(const)} (3-Pair products are triangle identities: Crosses vs Cross rates)"] * bool(
        const
    ) + [f"Mid jumps snap back: {'; '.join(snaps)} (compare the lag-1 ACF under Price dynamics)"] * bool(snaps)
    summary.append((
        "Product groups",
        "found: " + "; ".join(hits) if hits else "absent: no constant combination, no jump snap-back",
        f"lowest sum ratio {min(v[0] for (k, _), v in combos.items() if k == 'sum'):.4f}, lowest product ratio "
        f"{min(v[0] for (k, _), v in combos.items() if k == 'product'):.4f} in-sample; Mid-change correlations "
        f"holding: {', '.join(corr_hold) or 'none'}; top return R^2 {top[0][0][0]} on {top[0][0][1]} "
        f"{top[0][1][0][2]:.3f} / {top[0][1][1][2]:.3f}; see Product groups",
    ))  # fmt: skip

    # Market making
    detail += [
        "",
        "#### Market making inside the spread",
        "",
        "Each live Bot order meets our best quote strictly inside the book that it still crosses (ask at",
        "min(Bot price, best ask - 1), bid at max(Bot price, best bid + 1)); reachable if that quote stays inside.",
        "Edge = that quote against the chosen Fair value, per Lot, size-weighted; USD at the tick's USD-Pair Mids.",
        "",
        "| Pair | Half | reachable Lots per tick | share of Bot Lots | Edge ticks (t) | Edge USD per Lot "
        "| USD total, positive Edge only |",
        "|---|---|---|---|---|---|---|",
    ]
    mm, edges = [], {}
    for pair in pairs:
        res = {}
        for n in names:
            b = bf[n].query("product == @pair")
            q, ok = inside_quote(
                (b["s"] > 0).to_numpy(), *(b[c].to_numpy(dtype=float) for c in ("price", "bid_price_1", "ask_price_1"))
            )
            e = (b["s"].to_numpy() * (q - b["fair"].to_numpy(dtype=float)))[ok]
            v, usd = b["volume"].to_numpy(dtype=float)[ok], b["usd"].to_numpy(dtype=float)[ok]
            res[n] = _wmean_t(e, v, 1)
            detail.append(
                f"| {pair} | {n} | {v.sum() / halves[n]['timestamp'].nunique():.2f} | "
                f"{v.sum() / b['volume'].sum():.3f} | "
                f"{res[n][0]:+.2f} ({res[n][1]:.1f}) | {(e * usd * v).sum() / v.sum():+.2f} | "
                f"{(np.clip(e, 0, None) * usd * v).sum():.0f} |"
            )
        ok = findings.record(f"{pair} Bot volume reachable inside the spread: Edge vs Fair value", *res.values())
        edges[pair] = findings.rows[-1]
        if ok and res[names[0]][0] > 0:
            mm.append(f"{pair} {_fmt(edges[pair])}")
    summary.append((
        "Market making",
        f"found, same-tick Edge before Markout (see Markouts for keep): {'; '.join(mm)}"
        if mm
        else "absent: no positive inside-spread Edge holds",
        "Edge in ticks per Lot: " + "; ".join(f"{p} {_fmt(r)}" for p, r in edges.items())
        + "; see Market making inside the spread",
    ))  # fmt: skip

    head = [
        "### Opportunity checklist",
        "",
        "Every item on the opportunity checklist (docs/COMPETITION_BRIEF.md), found or absent. Found",
        "needs the effect to hold in both Halves (findings rule) unless the evidence says otherwise.",
        "",
        "| item | verdict | evidence (in-sample / held-out) |",
        "|---|---|---|",
        *(f"| {a} | {b} | {c} |" for a, b, c in summary),
        "",
    ]
    return head + detail + [""]


def baseline(
    halves: dict[str, pd.DataFrame],
    bot_halves: dict[str, pd.DataFrame],
    pairs: list[str],
    mm_ceiling: dict[str, float],
    out: Path,
) -> list[str]:
    """The simulator's example FX algo on each Half, fresh Trader and FX portfolio, via bench FX mode."""
    lines = [
        "### Baseline: simulator example FX algo per Half",
        "",
        "`vendor/dufs-sim/examplefxalgo.py` (quotes 5 Lots one tick inside any spread over 2 ticks), bench run_section",
        f"with fx=True on each Half alone. Max |Balance| in currency units; limit {FX_POSITION_LIMIT:,} per currency.",
        "It market makes, so capture is against the market making Ceiling (no limit) from the Ceilings section.",
        "Pairs run in bench's (file) order: near a limit the order Pairs fill in decides which Fills are clipped, and",
        "sorted order moves PnL by a few hundred USD.",
        "",
        "| Half | USD PnL | capture of MM Ceiling | max abs Balance: USD | EUR | GBP | JPY "
        "| breaches USD / EUR / GBP / JPY |",
        "|---|---|---|---|---|---|---|---|",
    ]
    ccys = ["USD", "EUR", "GBP", "JPY"]  # table column order; must match the header above
    split = [
        "",
        "USD attribution (bench attribution=True): Edge against Fair value (Cross rate on EUR_GBP / EUR_JPY, Mid",
        "elsewhere) per Pair and tactic, the mark term (mark rate - Fair value, only GBP_JPY), and",
        "Inventory PnL per currency. Edge + mark + Inventory = USD PnL.",
        "",
        "| Half | Pair | tactic | Lots | Edge USD | mark USD |",
        "|---|---|---|---|---|---|",
    ]
    inventory = [
        "",
        "| Half | Edge total | mark total | Inventory PnL: USD | EUR | GBP | JPY | sum |",
        "|---|---|---|---|---|---|---|---|",
    ]
    fig, axes = plt.subplots(len(ccys), 2, figsize=(14, 9), sharex="col", sharey="row")
    for col, (name, half) in enumerate(halves.items()):
        book, bots = build_book_index(half), build_book_index(bot_halves[name], levels=1)
        ts = sorted(half["timestamp"].unique())
        r = run_section(SIM / "examplefxalgo.py", book, bots, pairs, ts, fx=True, balances=True, attribution=True)
        a, inv = r["attribution"], r["inventory"]
        split += [
            f"| {name} | {pair} | {tactic} | {x.lots:,.0f} | {round(x.edge_usd):,} | {round(x.mark_usd):,} |"
            for (pair, tactic), x in a.iterrows()
        ]
        edge, mark = a["edge_usd"].sum(), a["mark_usd"].sum()
        inventory.append(
            f"| {name} | {edge:,.0f} | {mark:,.0f} | "
            + " | ".join(f"{inv[c]:,.0f}" for c in ccys)
            + f" | {edge + mark + sum(inv.values()):,.0f} |"
        )
        m, br = r["max_abs_position"], r["position_limit_breaches"]
        lines.append(
            f"| {name} | {r['total_pnl']:,.0f} | {r['total_pnl'] / mm_ceiling[name]:.1%} | "
            + " | ".join(f"{m[c]:,.0f}" for c in ccys)
            + " | "
            + " / ".join(str(br[c]) for c in ccys)
            + " |"
        )
        for row, c in enumerate(ccys):
            ax = axes[row, col]
            ax.plot(np.asarray(ts) // 100, r["balances"][c] / 1e6, lw=0.6)
            ax.set_title(f"{c} {name}: Balance (millions; limit +/-{FX_POSITION_LIMIT / 1e6:,.0f})")
        axes[-1, col].set_xlabel("tick")
    fig.tight_layout()
    fig.savefig(out / "baseline.png", dpi=110)
    plt.close(fig)
    return lines + split + inventory + ["", "Figure: `figures/baseline.png` (own scale per currency).", ""]


def plot(halves: dict[str, pd.DataFrame], pair: str, out: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14, 7), sharex="col", sharey="row")
    for col, (name, half) in enumerate(halves.items()):
        p = half.query("product == @pair")
        t = p["timestamp"] // 100
        ax = axes[0, col]
        ax.plot(t, p["ask_price_1"], lw=0.5, label="best ask")
        ax.plot(t, p["bid_price_1"], lw=0.5, label="best bid")
        ax.plot(t, p["mid"], lw=0.5, color="k", label="Mid")
        ax.set_title(f"{pair} {name}")
        ax.legend(loc="upper right")
        axes[1, col].plot(t, p["spread"], lw=0.5)
        axes[1, col].set_xlabel("tick")
    axes[0, 0].set_ylabel("price (ticks)")
    axes[1, 0].set_ylabel("spread (ticks)")
    fig.tight_layout()
    fig.savefig(out / f"{pair}.png", dpi=110)
    plt.close(fig)


def main() -> None:
    raw = pd.read_csv(DATA)
    halves = {k: describe(v) for k, v in split_halves(raw).items()}
    bot_halves = split_halves(pd.read_csv(BOTS))
    pairs = sorted(halves["in_sample"]["product"].unique())
    figures = HERE / "figures"
    figures.mkdir(exist_ok=True)
    findings = Findings()
    summary = [
        "| Pair | Half | ticks | mean spread | spread range | share no Mid change | Mid change sd | Mid change range |",
        "|---|---|---|---|---|---|---|---|",
    ]

    for pair in pairs:
        plot(halves, pair, figures)
        drift = {}
        for name, half in halves.items():
            p = half.query("product == @pair")
            x = p["dmid"].dropna().to_numpy(dtype=float)  # dropna: the Half's first change would cross the boundary
            print(f"\n== {pair} {name}: ticks {p['timestamp'].min() // 100}-{p['timestamp'].max() // 100}")
            print("spread distribution:\n" + p["spread"].value_counts(normalize=True).sort_index().to_string())
            print("Mid change distribution:\n" + pd.Series(x).value_counts(normalize=True).sort_index().to_string())
            zero = float(np.mean(x == 0))
            sp = p["spread"]
            summary.append(
                f"| {pair} | {name} | {len(p)} | {sp.mean():.3f} | {sp.min():g}-{sp.max():g} | {zero:.3f} | "
                f"{x.std(ddof=1):.2f} | {x.min():+g} to {x.max():+g} |"
            )
            drift[name] = (float(x.mean()), float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))))
        findings.record(f"{pair} drift (mean Mid change per tick)", drift["in_sample"], drift["held_out"])

    bots = [
        "### Bot orders",
        "",
        "Price - Mid in ticks, or in pips (100 ticks, rounded) on JPY Pairs. Zero-volume sides are no Bot order",
        "and are left out of sizes and prices. Top bins: the five most common price - Mid values and their shares.",
        "",
    ]
    for name, half in halves.items():
        print(f"\n== Bot orders {name}")
        head = (
            "| Pair | side | Bot orders | zero-volume | mean size | size range | unit | mean price - Mid | range "
            "| top bins |"
        )
        rule = "|---|---|---|---|---|---|---|---|---|---|"
        bots += [f"{name}:", "", head, rule, *bot_table(bot_halves[name], half), ""]

    dyn = dynamics(halves, pairs, findings, figures) + bot_flow(halves, bot_halves, pairs, findings)
    fills = all_fills(halves, bot_halves, pairs)
    dyn += quote_table(halves, fills, pairs) + markout_section(halves, fills, pairs, findings, figures)
    fv, chosen = fair_value_section(halves, pairs, findings)
    ceilings, mm_ceiling = ceiling_section(halves, bot_halves, pairs, chosen)
    dyn += fv + cross_section(halves, findings) + ceilings
    dyn += checklist_section(halves, bot_halves, pairs, chosen, findings)
    # bench's Pair order (file order): near a limit, the order Pairs fill in decides which Fills get clipped
    dyn += baseline(halves, bot_halves, raw["product"].unique().tolist(), mm_ceiling, figures)
    body = [*book_levels_table(halves, pairs), *mid_vs_wall_mid_table(halves, pairs), *bots, *dyn]
    print("\n" + "\n".join(body) + "\n" + findings.markdown())
    figs = (
        "\n\nFigures: `figures/<Pair>.png`, `figures/dynamics.png`, `figures/markouts.png`, `figures/baseline.png`.\n\n"
    )
    findings.write(HERE / "notes.md", "\n".join(summary) + figs + "\n".join(body) + "\n")


if __name__ == "__main__":
    main()
