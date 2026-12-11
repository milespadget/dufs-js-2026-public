"""Round 1 analysis: split into Halves first, then describe each product per Half.

Run: just analyse 1. Prints tables, saves figures/ beside this file, rewrites the generated block in notes.md.
Never imports the Trader: the bench loads it from its file for the baseline section.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from trading.bench import POSITION_LIMIT, build_book_index, pnl_split, run_section
from trading.common.bots import bot_sides
from trading.common.fills import markouts, quote_fills
from trading.common.findings import Findings, holds
from trading.common.stats import adf, autocorr, crosscorr, hurst, ols, runs_test, step_counts, variance_ratio

HERE = Path(__file__).parent
DATA = HERE.parents[2] / "vendor" / "dufs-sim" / "Data" / "Round_1.csv"
BOTS = DATA.with_name("Round_1_bots.csv")
OFFSETS = range(1, 6)
HORIZONS = (1, 5, 10)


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
    half["dmid"] = half.groupby("product")["mid"].diff()
    return half


def bot_table(bots: pd.DataFrame, half: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Print Bot orders by price relative to this Half's Mid and by size; return notes rows and claim checks."""
    b = bot_sides(bots).merge(half[["product", "timestamp", "mid"]], on=["product", "timestamp"])
    b["rel"] = b["price"] - b["mid"]
    rows, claims = [], []
    for (product, side), g in b.groupby(["product", "side"]):  # pyright: ignore[reportGeneralTypeIssues]
        live = g.dropna(subset=["volume"])
        print(f"\n-- Bot {side} {product}: {len(g)} ticks, zero-volume {len(g) - len(live)}")
        print(pd.crosstab(live["rel"], live["volume"].astype(int), margins=True).to_string())
        by_price = live.groupby("rel")["volume"].agg(["count", "mean"])
        by_price_md = ", ".join(f"{k:+g}: {n / len(live):.3f} (size {m:.1f})" for k, (n, m) in by_price.iterrows())
        sz = live["volume"]
        size = f"{sz.mean():.2f} | {sz.min():g}-{sz.max():g}"
        rows.append(f"| {product} | {side} | {len(live)} | {len(g) - len(live)} | {size} | {by_price_md} |")
        # preliminary claims: ANCHOR at 9999/10001, WALK at Mid +-3
        sign = 1 if side == "buy" else -1
        want, hit = (
            (f"price {10000 + sign}", live["price"] == 10000 + sign)
            if product == "ANCHOR"
            else (f"Mid {sign * 3:+d}", live["rel"] == sign * 3)
        )
        verdict = "holds" if bool(np.all(hit)) else "does not hold"
        claims.append(f"{product} Bot {side} at {want}: {hit.mean():.3f} of {len(live)} Bot orders, {verdict}")
    return rows, claims


def dynamics(halves: dict[str, pd.DataFrame], products: list[str], findings: Findings, out: Path) -> list[str]:
    """Stories 9-13 and 26 per product and Half: record every test, plot ACF and cross-correlation, return notes."""
    L, X, HORIZONS = 20, 5, [2, 5, 10, 20]
    res: dict[str, dict] = {}
    fig, axes = plt.subplots(len(products) + 1, 2, figsize=(14, 9))
    for col, (name, half) in enumerate(halves.items()):
        # dropna keeps each Half blind: its first Mid change has no previous tick inside the Half
        d = half.pivot(index="timestamp", columns="product", values="dmid").dropna()
        lvl = half.pivot(index="timestamp", columns="product", values="mid")
        r = res[name] = {}
        for row, product in enumerate(products):
            x = d[product].to_numpy(dtype=float)
            n = len(x)
            acf, band = autocorr(x, L)
            vr, z = variance_ratio(x, HORIZONS)
            level = lvl[product].to_numpy(dtype=float)
            r[product] = dict(
                n=n, acf=acf, vr=vr, z=z, adf=adf(level), hurst=hurst(level), steps=step_counts(x),
                mean=level.mean(), sd=level.std(ddof=1),
            )  # fmt: skip
            ax = axes[row, col]
            ax.bar(range(1, L + 1), acf)
            ax.axhline(band, ls="--", c="k", lw=0.7)
            ax.axhline(-band, ls="--", c="k", lw=0.7)
            ax.set_title(f"{product} {name}: autocorrelation of Mid changes")
        a, b = (d[p].to_numpy(dtype=float) for p in products[:2])
        r["xc"], band = crosscorr(a, b, X)
        r["xn"] = len(a)
        ax = axes[-1, col]
        ax.bar(range(-X, X + 1), r["xc"])
        ax.axhline(band, ls="--", c="k", lw=0.7)
        ax.axhline(-band, ls="--", c="k", lw=0.7)
        ax.set_title(f"{name}: corr({products[0]} change t, {products[1]} change t+k); k > 0: {products[0]} leads")
        ax.set_xlabel("lag k")
    fig.tight_layout()
    fig.savefig(out / "dynamics.png", dpi=110)
    plt.close(fig)

    ins, out_ = res["in_sample"], res["held_out"]
    lines = [
        "### Price dynamics",
        "",
        "| product | Half | mean Mid | sd Mid | VR(2,5,10,20) | z* | ADF coef | ADF t | ADF p | Hurst |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for product in products:
        for name, r in res.items():
            s = r[product]
            g, t, p = s["adf"]
            vr = ", ".join(f"{v:.3f}" for v in s["vr"])
            zz = ", ".join(f"{v:.1f}" for v in s["z"])
            lines.append(f"| {product} | {name} | {s['mean']:.2f} | {s['sd']:.2f} | {vr} | {zz} | ")
            lines[-1] += f"{g:.4f} | {t:.2f} | {p:.3g} | {s['hurst']:.3f} |"
        a, b = ins[product], out_[product]
        for k in range(L):
            findings.record(
                f"{product} autocorrelation lag {k + 1}",
                (a["acf"][k], a["acf"][k] * np.sqrt(a["n"])),
                (b["acf"][k], b["acf"][k] * np.sqrt(b["n"])),
            )
        for i, q in enumerate(HORIZONS):
            findings.record(f"{product} VR({q}) - 1", (a["vr"][i] - 1, a["z"][i]), (b["vr"][i] - 1, b["z"][i]))
        findings.record(f"{product} ADF level coefficient (t = ADF stat)", a["adf"][:2], b["adf"][:2])
        sa, sb = (s["steps"].set_index("size") for s in (a, b))
        for size in sorted(set(sa.index) | set(sb.index)):
            ea, eb = (
                (float(t.at[size, "effect"]), float(t.at[size, "z"])) if size in t.index else (np.nan, np.nan)
                for t in (sa, sb)
            )
            findings.record(f"{product} step {size:g} up/down symmetry", ea, eb)
    for i, k in enumerate(range(-X, X + 1)):
        findings.record(
            f"{products[0]}/{products[1]} cross-correlation lag {k:+d}",
            (ins["xc"][i], ins["xc"][i] * np.sqrt(ins["xn"])),
            (out_["xc"][i], out_["xc"][i] * np.sqrt(out_["xn"])),
        )
    lines += ["", "Step sizes (up/down counts):", ""]
    for product in products:
        for name, r in res.items():
            st = r[product]["steps"]
            lines.append(f"- {product} {name}: " + ", ".join(f"{t.size:g}: {t.up}/{t.down}" for t in st.itertuples()))
    an_a, an_b = ins[products[0]], out_[products[0]]
    wk_a, wk_b = ins[products[1]], out_[products[1]]
    # ADF t follows Dickey-Fuller, not normal (5% critical about -2.86), so the claim also needs p < 0.05
    centre_t = [(r["mean"] - 10000) / (r["sd"] / np.sqrt(r["n"])) for r in (an_a, an_b)]
    anchor = (
        holds(an_a["adf"][:2], an_b["adf"][:2])
        and max(an_a["adf"][2], an_b["adf"][2]) < 0.05
        and holds((an_a["vr"][-1] - 1, an_a["z"][-1]), (an_b["vr"][-1] - 1, an_b["z"][-1]))
        and max(map(abs, centre_t)) < 2
    )
    walk_t = [(r["acf"][0] + 0.12) * np.sqrt(r["n"]) for r in (wk_a, wk_b)]
    walk = holds(*((r["acf"][0], r["acf"][0] * np.sqrt(r["n"])) for r in (wk_a, wk_b))) and max(map(abs, walk_t)) < 2
    lines += [
        "",
        "Preliminary claims, re-checked blind:",
        "",
        f"- {products[0]} mean-reverts to 10000: {'holds' if anchor else 'does not hold'}. Half mean Mid "
        f"{an_a['mean']:.2f} / {an_b['mean']:.2f}, ADF t {an_a['adf'][1]:.1f} / {an_b['adf'][1]:.1f}, "
        f"t of (mean - 10000) {centre_t[0]:.2f} / {centre_t[1]:.2f}, "
        f"VR(20) {an_a['vr'][-1]:.3f} / {an_b['vr'][-1]:.3f}, Hurst {an_a['hurst']:.3f} / {an_b['hurst']:.3f}.",
        f"- {products[1]} lag-1 autocorrelation about -0.12: {'holds' if walk else 'does not hold'}. "
        f"{wk_a['acf'][0]:.3f} / {wk_b['acf'][0]:.3f} (t vs -0.12: {walk_t[0]:.2f} / {walk_t[1]:.2f}); "
        f"ADF does not reject a unit root (p {wk_a['adf'][2]:.2f} / "
        f"{wk_b['adf'][2]:.2f}), Hurst {wk_a['hurst']:.3f} / {wk_b['hurst']:.3f}.",
    ]
    lines += [
        "",
        "Figure: `figures/dynamics.png` (bands are +-1.96/sqrt(n)).",
        "Hurst has no valid t (its lagged differences overlap), so it is shown but not counted as a test.",
        "",
    ]
    return lines


def bot_flow(
    halves: dict[str, pd.DataFrame], bot_halves: dict[str, pd.DataFrame], products: list[str], findings: Findings
) -> list[str]:
    """Stories 21-22: OLS of the t+1 Mid change on Bot signed volume at t, and a runs test on its sign."""
    res: dict[tuple[str, str], tuple] = {}
    for name, half in halves.items():
        sides = bot_sides(bot_halves[name]).fillna({"volume": 0})  # an absent side is 0 in signed volume
        sides["signed"] = np.where(sides["side"] == "buy", 1, -1) * sides["volume"]
        signed = sides.pivot_table(index=["product", "timestamp"], values="signed", aggfunc="sum").reset_index()
        h = half.sort_values(["product", "timestamp"])
        h["next"] = h.groupby("product")["dmid"].shift(-1)  # NaN on the Half's last tick: never borrowed
        h = h.merge(signed, on=["product", "timestamp"], how="left").fillna({"signed": 0})
        for product in products:
            p = h.query("product == @product")
            fit = p.dropna(subset=["next"])
            sign = np.sign(p["signed"].to_numpy(dtype=float))
            # no Bot volume, or buy volume == sell volume, gives sign 0: no direction, out of the runs test
            res[product, name] = (
                *ols(fit["next"].to_numpy(dtype=float), fit["signed"].to_numpy(dtype=float)),
                *runs_test(sign[sign != 0]),
            )
    lines = [
        "### Bot flow",
        "",
        "Signed volume = Bot buy volume - Bot sell volume at t (absent side = 0). OLS target: Mid change t -> t+1,",
        "dropped on the Half's last tick. Runs test on the sign of signed volume, ticks with sign 0 left out;",
        "runs effect = runs / expected - 1 (< 0: buying and selling cluster).",
        "",
        "| product | Half | OLS coef | t | R^2 | runs | expected runs | z |",
        "|---|---|---|---|---|---|---|---|",
    ]
    verdicts = []
    for product in products:
        for name in halves:
            c, t, r2, runs, e, z = res[product, name]
            lines.append(f"| {product} | {name} | {c:.4g} | {t:.2f} | {r2:.4f} | {runs} | {e:.1f} | {z:.2f} |")
        a, b = res[product, "in_sample"], res[product, "held_out"]
        ols_ok = findings.record(f"{product} Bot signed volume -> next Mid change (OLS coef)", a[:2], b[:2])
        runs_ok = findings.record(
            f"{product} Bot signed-volume sign runs (runs/expected - 1)",
            (a[3] / a[4] - 1, a[5]),
            (b[3] / b[4] - 1, b[5]),
        )
        verdicts += [
            f"- {product}: Bot flow predicts the next Mid change: {'holds' if ols_ok else 'does not hold'}.",
            f"- {product}: Bot direction clusters or alternates: {'holds' if runs_ok else 'does not hold'}.",
        ]
    return lines + ["", *verdicts, ""]


def all_fills(halves: dict[str, pd.DataFrame], bot_halves: dict[str, pd.DataFrame], products: list[str]) -> dict:
    """(Half, Offset) -> quote_fills for Offsets 1-5, each Half run on its own book and Bots."""
    out = {}
    for name, half in halves.items():
        book, bots = build_book_index(half), build_book_index(bot_halves[name], levels=1)
        ts = sorted(half["timestamp"].unique())
        for k in OFFSETS:
            out[name, k] = quote_fills(book, bots, products, ts, k)
    return out


def quote_table(halves: dict[str, pd.DataFrame], fills: dict, products: list[str]) -> list[str]:
    """Stories 14-17: Quotes at Offsets 1-5 through the simulator engine, per Half. Descriptive, not a test."""
    lines = [
        "### Quote Fills at Offsets 1-5",
        "",
        "Bid floor(Mid - k), ask ceil(Mid + k), size above any Bot, no position limit, matched by vendor process_tick.",
        "Fill prob = share of the Half's ticks with a Fill on that side; Edge = per unit filled, against the Mid.",
        "",
        "| product | side | Offset | in-sample fill prob | size | Edge | held-out fill prob | size | Edge |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    stats = {}
    for name, half in halves.items():
        ts = half["timestamp"].unique()
        for k in OFFSETS:
            f = fills[name, k]
            for (product, side), g in f.groupby(["product", "side"]):  # pyright: ignore[reportGeneralTypeIssues]
                prob = g["timestamp"].nunique() / len(ts)
                stats[product, side, k, name] = (
                    prob,
                    g["size"].mean(),
                    (g["edge"] * g["size"]).sum() / g["size"].sum(),
                )
    for product in products:
        for side in ("buy", "sell"):
            for k in OFFSETS:
                cells = [stats.get((product, side, k, n), (0.0, np.nan, np.nan)) for n in halves]
                lines.append(
                    f"| {product} | {side} | {k} | "
                    + " | ".join(f"{p:.3f} | {s:.2f} | {e:.2f}" for p, s, e in cells)
                    + " |"
                )
    return lines + [""]


def baseline(
    halves: dict[str, pd.DataFrame], bot_halves: dict[str, pd.DataFrame], products: list[str], out: Path
) -> list[str]:
    """Stories 23-25: the Round 1 Trader on each Half with a fresh Trader and portfolio; position and PnL split."""
    lines = [
        "### Baseline Trader per Half",
        "",
        "Bench run_section on each Half alone. Spread capture = sum over ticks of Mid * dposition + dcash",
        "(each Fill's qty * (Mid - price)); Inventory PnL = total - Spread capture (position held as the Mid moves).",
        "",
        "| product | Half | total PnL | Spread capture | Inventory PnL | share of ticks at +40 | at -40 |",
        "|---|---|---|---|---|---|---|",
    ]
    totals = []
    fig, axes = plt.subplots(len(products), 2, figsize=(14, 6), sharey=True)
    for col, (name, half) in enumerate(halves.items()):
        book, bots = build_book_index(half), build_book_index(bot_halves[name], levels=1)
        ts = sorted(half["timestamp"].unique())
        r = run_section(HERE / "trader.py", book, bots, products, ts, trace=True)
        split = pnl_split(r["trace"])
        for row, product in enumerate(products):
            pos = r["trace"].query("product == @product")["position"].to_numpy()
            s = split.loc[product]
            lines.append(
                f"| {product} | {name} | {s['total']:.0f} | {s['spread_capture']:.0f} | {s['inventory']:.0f} | "
                f"{np.mean(pos == POSITION_LIMIT):.3f} | {np.mean(pos == -POSITION_LIMIT):.3f} |"
            )
            ax = axes[row, col]
            ax.plot(np.asarray(ts) // 100, pos, lw=0.6)
            ax.set_title(f"{product} {name}: baseline position")
        axes[-1, col].set_xlabel("tick")
        totals.append(f"- {name}: bench total_pnl {r['total_pnl']:.0f}, breaches {r['position_limit_breaches']}")
    fig.tight_layout()
    fig.savefig(out / "baseline.png", dpi=110)
    plt.close(fig)
    return lines + ["", *totals, "", "Figure: `figures/baseline.png`.", ""]


def _wmean_t(x: np.ndarray, w: np.ndarray, h: int) -> tuple[float, float]:
    """Size-weighted mean of per-unit values and its t, NaNs dropped.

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
    halves: dict[str, pd.DataFrame], fills: dict, products: list[str], findings: Findings, out: Path
) -> list[str]:
    """Stories 18-20: Markouts at t+1, t+5, t+10 after Quote Fills; Edge minus Markout per Offset, side, Half."""
    refs = {p: ["Mid", "Half mean Mid"] if p == "ANCHOR" else ["Mid"] for p in products}  # ANCHOR has a centre
    res: dict[tuple, tuple] = {}  # (product, ref, side, k, Half) -> (fills, Edge, (m, t) per h, (keep, t))
    for name, half in halves.items():
        mids = half.pivot(index="timestamp", columns="product", values="mid").sort_index()
        for k in OFFSETS:
            for product in products:
                f = fills[name, k].query("product == @product")
                for ref in refs[product]:
                    c = (
                        None if ref == "Mid" else float(mids[product].to_numpy(dtype=float).mean())
                    )  # this Half's own mean
                    m = markouts(f, mids, HORIZONS, ref=c)
                    for side, g in m.groupby("side"):
                        a = {col: g[col].to_numpy(dtype=float) for col in g.columns if col not in ("side", "product")}
                        edge, size, last = a["edge"], a["size"], HORIZONS[-1]
                        mk = [_wmean_t(a[f"markout_{h}"], size, h) for h in HORIZONS]
                        keep = _wmean_t(edge - a[f"markout_{last}"], size, last)
                        res[product, ref, side, k, name] = (len(g), _wmean_t(edge, size, 1)[0], mk, keep)

    hz = ", ".join(map(str, HORIZONS))
    lines = [
        "### Markouts",
        "",
        f"Markout_h = side * (reference - Mid at t+h), h in ({hz}): positive = the Mid moved against us.",
        "Edge and Markout are per unit filled, weighted by size. Edge - Markout = side * (Mid at t+h - price), the",
        f"same whatever the reference; only the split changes. Keep = Edge - Markout({HORIZONS[-1]}). Markouts whose",
        "t+h is past the Half's last tick are dropped. t is divided by sqrt(h) for overlapping windows.",
        "",
        "| product | reference | side | Offset | Half | Fills | Edge | " + " | ".join(f"M{h} (t)" for h in HORIZONS)
        + " | keep (t) |",
        "|---|---|---|---|---|---|---|" + "---|" * (len(HORIZONS) + 1),
    ]  # fmt: skip
    for (product, ref, side, k, name), (n, edge, mk, keep) in sorted(res.items()):
        cells = " | ".join(f"{m:.2f} ({t:.1f})" for m, t in [*mk, keep])
        lines.append(f"| {product} | {ref} | {side} | {k} | {name} | {n} | {edge:.2f} | {cells} |")

    adverse, against, kept = [], [], []
    ts = [abs(t) for (_, ref, *_), r in res.items() if ref != "Mid" for _, t in r[2]]
    centre_t = np.nanmax(ts) if ts and not np.isnan(ts).all() else np.nan  # NaN: no centre Markouts to judge
    for product in products:
        for side in ("buy", "sell"):
            for k in OFFSETS:
                a, b = (res.get((product, "Mid", side, k, n)) for n in halves)
                if a is None or b is None:
                    continue  # this Offset never filled in a Half: nothing to test
                for i, h in enumerate(HORIZONS):
                    if findings.record(f"{product} {side} Offset {k} Markout({h}) vs Mid", a[2][i], b[2][i]):
                        row = f"{product} {side} Offset {k} h={h} ({a[2][i][0]:.2f} / {b[2][i][0]:.2f})"
                        (against if a[2][i][0] > 0 else adverse).append(row)
                if findings.record(f"{product} {side} Offset {k} Edge - Markout({HORIZONS[-1]})", a[3], b[3]):
                    kept.append(f"{product} {side} Offset {k} ({a[3][0]:.2f} / {b[3][0]:.2f})")
    lines += [
        "",
        f"- Negative Markouts (in our favour) that hold: {'; '.join(adverse) or 'none'}.",
        f"- Preliminary claim of no adverse selection: {'does not hold' if against else 'holds'}"
        + (f" (positive, holding: {'; '.join(against)})." if against else " (no positive Markout holds)."),
        f"- ANCHOR against the Half mean Mid: largest |t| of any Markout is {centre_t:.1f}"
        + (
            ", so its positive Markouts against the Mid are the Mid reverting to the centre, not adverse selection."
            if centre_t < 2
            else ": Markouts persist even against the centre."
            if centre_t >= 2
            else ": not computable."
        ),
        f"- Keep that holds in both Halves: {'; '.join(kept) or 'none'}.",
        "",
        "Figure: `figures/markouts.png` (against the Mid; solid in-sample, dashed held-out).",
        "",
    ]

    fig, axes = plt.subplots(len(products), 2, figsize=(14, 4 * len(products)), sharex=True)
    x = [0, *HORIZONS]
    for row, product in enumerate(products):
        for col, side in enumerate(("buy", "sell")):
            ax = axes[row, col]
            for k in OFFSETS:
                for name, ls in zip(halves, ("-", "--"), strict=True):
                    r = res.get((product, "Mid", side, k, name))
                    if r:
                        ax.plot(x, [0, *(m for m, _ in r[2])], ls=ls, c=f"C{k - 1}", label=f"Offset {k} {name}")
            ax.axhline(0, c="k", lw=0.7)
            ax.set_title(f"{product} {side} Fills: Markout vs Mid")
            ax.set_xlabel("ticks after Fill")
    axes[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "markouts.png", dpi=110)
    plt.close(fig)
    return lines


def plot(halves: dict[str, pd.DataFrame], product: str, out: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14, 7), sharex="col", sharey="row")
    for col, (name, half) in enumerate(halves.items()):
        p = half.query("product == @product")
        t = p["timestamp"] // 100
        ax = axes[0, col]
        ax.plot(t, p["ask_price_1"], lw=0.5, label="best ask")
        ax.plot(t, p["bid_price_1"], lw=0.5, label="best bid")
        ax.plot(t, p["mid"], lw=0.5, color="k", label="Mid")
        ax.set_title(f"{product} {name}")
        ax.legend(loc="upper right")
        axes[1, col].plot(t, p["spread"], lw=0.5)
        axes[1, col].set_xlabel("tick")
    axes[0, 0].set_ylabel("price")
    axes[1, 0].set_ylabel("spread")
    fig.tight_layout()
    fig.savefig(out / f"{product}.png", dpi=110)
    plt.close(fig)


def main() -> None:
    halves = {k: describe(v) for k, v in split_halves(pd.read_csv(DATA)).items()}
    bot_halves = split_halves(pd.read_csv(BOTS))
    products = sorted(halves["in_sample"]["product"].unique())
    figures = HERE / "figures"
    figures.mkdir(exist_ok=True)
    findings = Findings()
    summary = ["| product | Half | ticks | mean spread | share no Mid change |", "|---|---|---|---|---|"]

    for product in products:
        plot(halves, product, figures)
        drift = {}
        for name, half in halves.items():
            p = half.query("product == @product")
            d = p["dmid"].dropna()
            x = d.to_numpy(dtype=float)
            print(f"\n== {product} {name}: ticks {p['timestamp'].min() // 100}-{p['timestamp'].max() // 100}")
            print("spread distribution:\n" + p["spread"].value_counts(normalize=True).sort_index().to_string())
            print("Mid change distribution:\n" + d.value_counts(normalize=True).sort_index().to_string())
            zero = float(np.mean(x == 0))
            print(f"share of ticks with no Mid change: {zero:.3f}")
            summary.append(f"| {product} | {name} | {len(p)} | {p['spread'].mean():.3f} | {zero:.3f} |")
            drift[name] = (float(x.mean()), float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))))
        findings.record(f"{product} drift (mean Mid change per tick)", drift["in_sample"], drift["held_out"])

    bots = [
        "### Bot orders",
        "",
        "Bots cross the Mid: a Bot buy is priced above it, a Bot sell below.",
        "Zero-volume sides are no Bot order and are left out of sizes.",
        "Claim checks are exact descriptive counts (holds = every Bot order), not in the test count.",
        "",
    ]
    for name, half in halves.items():
        print(f"\n== Bot orders {name} (price - Mid by size; zero-volume sides excluded)")
        rows, claims = bot_table(bot_halves[name], half)
        head = "| product | side | Bot orders | zero-volume | mean size | size range | price - Mid: share (mean size) |"
        bots += [f"{name}:", "", head, "|---|---|---|---|---|---|---|", *rows, "", *(f"- {c}" for c in claims), ""]

    dyn = dynamics(halves, products, findings, figures)
    dyn += bot_flow(halves, bot_halves, products, findings)
    fills = all_fills(halves, bot_halves, products)
    dyn += quote_table(halves, fills, products)
    dyn += markout_section(halves, fills, products, findings, figures)
    dyn += baseline(halves, bot_halves, products, figures)
    print("\n" + "\n".join(bots + dyn) + "\n" + findings.markdown())
    body = "\n".join(summary) + "\n\nFigures: `figures/<product>.png`.\n\n" + "\n".join(bots + dyn) + "\n"
    findings.write(HERE / "notes.md", body)


if __name__ == "__main__":
    main()
