"""Round 4 (Options on Spot) analysis: split into Halves first, then describe each product per Half.

Session shape copied from Round 3 (spec decision): run `just analyse 4`. Prints the block, saves figures/ beside
this file, rewrites the generated block in notes.md. Each Option is Live in one Half only (options 1-5 in-sample,
6-10 held-out); in the other Half its book is dormant, so it has numbers there only for book shape.
"""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import norm

from trading.common.bots import bot_sides
from trading.common.findings import Findings
from trading.common.stats import adf, autocorr, hurst, variance_ratio

HERE = Path(__file__).parent
DATA = HERE.parents[2] / "vendor" / "dufs-sim" / "Data" / "Round_4.csv"

SPOT = "BTC_SPOT"
LIFE = 499  # council rule: Expiry = listing + 499 ticks
TICK = 100  # timestamp units per tick
PRICES = [f"{s}_price_{k}" for s in ("bid", "ask") for k in (1, 2, 3)]
VOLUMES = [f"{s}_volume_{k}" for s in ("bid", "ask") for k in (1, 2, 3)]
MONEYNESS = ((0, 20, "out (Mid < 20)"), (20, 80, "near (20 <= Mid < 80)"), (80, 101, "in (Mid >= 80)"))
JUMP_SDS = 5  # a Spot jump: |Mid change| above this many robust sds of its Half
SIGMA_MIN_N = 20  # Spot changes seen before the causal robust σ (and so Fair value) is defined
COUNCIL = {"raw sd": 20, "robust sd": 12.5, "lag-1 ACF": 0.016}
# council §1.1, per option_001..010
COUNCIL_STRIKES = (60000, 60105, 60413, 60038, 59968, 59642, 60096, 60084, 60612, 60542)
COUNCIL_SETTLEMENTS = (100, 100, 0, 0, 0, 100, 0, 100, 0, 0)
RAMP = 100  # Option Bot orders outside ramps stay 40-90 Lots
BURST = 30  # Spot Bot orders outside Bursts stay 1-22 Lots
BURST_MIN = 2  # ticks: one large Spot Bot order alone is not a Burst
PROBE = 3  # idea 51: a Quote at ask + 3 / bid - 3, behind L1 and L2, fills only when a Bot sweeps past L2
WIDE = 30  # ticks: a wider directional-Ceiling window, to compare with the council's per-event PnL
POST = 10  # ticks after a Burst's last tick kept in its window (Spot move, directional Ceiling)
PRE_EXPIRY = 35  # council §1.2: one-sided Option Bot flow "about 35 ticks before expiry"


def split_halves(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Bench's split: the first (n + 1) // 2 timestamps in-sample (Round 4: ticks 1-2500), the rest held-out."""
    ts = sorted(df["timestamp"].unique())
    cut = ts[(len(ts) + 1) // 2]
    return {"in_sample": df.query(f"timestamp < {cut}"), "held_out": df.query(f"timestamp >= {cut}")}


def describe(half: pd.DataFrame) -> pd.DataFrame:
    """Per row, within this Half only: Mid, spread, book state and the Mid change between two Live ticks.

    state: live (volume on the book, more than one price); expiry (one price everywhere, volume on it: the
    Settlement tick); pre / post (no volume, before the Live window / after the expiry tick); other Half (no
    volume and the Option has no Live or expiry tick in this Half). Spot is always live.
    """
    h = half.sort_values(["product", "timestamp"]).copy()
    h["mid"] = (h["bid_price_1"] + h["ask_price_1"]) / 2
    h["spread"] = h["ask_price_1"] - h["bid_price_1"]
    vol = pd.Series(h[VOLUMES].to_numpy().sum(axis=1) > 0, index=h.index)
    px = h[PRICES].to_numpy()
    one = pd.Series((px == px[:, :1]).all(axis=1), index=h.index)
    g = h.groupby("product")
    seen_live = (vol & ~one).groupby(h["product"]).cummax()
    seen_expiry = (vol & one).groupby(h["product"]).cummax()
    active = vol.groupby(h["product"]).transform("any")
    h["state"] = np.select(
        [vol & ~one, vol & one, ~active, seen_expiry, ~seen_live],
        ["live", "expiry", "other Half", "post", "pre"],
        "post",
    )
    live = h["state"] == "live"
    h["dmid"] = g["mid"].diff().where(live & live.groupby(h["product"]).shift(fill_value=False))
    h["moneyness"] = pd.cut(h["mid"].where(live & (h["product"] != SPOT)), [m[0] for m in MONEYNESS] + [101],
                            right=False, labels=[m[2] for m in MONEYNESS])  # fmt: skip
    return h


def digital(s, k, sigma, tau):
    """Bachelier digital call 100·N((S - K) / (σ√τ)); at τ = 0 the payoff, 100 only if S > K."""
    s, tau = np.asarray(s, dtype=float), np.asarray(tau, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        live = 100 * norm.cdf((s - k) / (sigma * np.sqrt(tau)))
    return np.where(tau > 0, live, np.where(s > k, 100.0, 0.0))


def _robust_sd(x: np.ndarray) -> float:
    """IQR / 1.349: the sd of a normal with this IQR."""
    q75, q25 = np.percentile(x, [75, 25])
    return float((q75 - q25) / (2 * norm.ppf(0.75)))


def robust_sigma(dmid: np.ndarray, min_n: int = SIGMA_MIN_N) -> np.ndarray:
    """Causal robust sd per tick: IQR / 1.349 of every non-NaN change up to and including that tick (NaN until
    min_n changes are seen). O(n²) over a Half's 2,500 ticks: fine for analysis, not for a Trader."""
    out = np.full(len(dmid), np.nan)
    for i in range(len(dmid)):
        x = dmid[: i + 1][~np.isnan(dmid[: i + 1])]
        if len(x) >= min_n:
            out[i] = _robust_sd(x)
    return out


def fair_value_frame(h: pd.DataFrame, life: int = LIFE, min_n: int = SIGMA_MIN_N) -> pd.DataFrame:
    """Per Option Live and expiry tick of a described Half: the causal Fair value a Trader could compute.

    Strike = Spot Mid on the first Live tick; Expiry = first Live tick + life; tau = ticks to that Expiry.
    fv: Spot Mid and robust σ at t. fv_lag: the same at t - 1 (tau + 1). fv_half: fv_lag with Strike + 0.5
    (payoff needs Spot strictly above an integer Strike). Also carries S, σ and the Option Mid.
    """
    s = h.query("product == @SPOT").sort_values("timestamp")
    spot = pd.DataFrame(
        {"S": s["mid"].to_numpy(dtype=float), "sigma": robust_sigma(s["dmid"].to_numpy(dtype=float), min_n)},
        index=s["timestamp"].to_numpy(),
    )
    spot[["S_prev", "sigma_prev"]] = spot[["S", "sigma"]].shift()
    out = []
    for prod in sorted(set(h["product"]) - {SPOT}):
        p = h.query(f"product == '{prod}' and state in ('live', 'expiry')")
        if "live" not in set(p["state"]):
            continue
        first = p["timestamp"].iloc[0]
        f = p[["timestamp", "product", "state", "mid"]].join(spot, on="timestamp")
        f["strike"] = spot.loc[first, "S"]
        f["tau"] = (first + life * TICK - f["timestamp"]) / TICK
        f["fv"] = digital(f["S"], f["strike"], f["sigma"], f["tau"])
        f["fv_lag"] = digital(f["S_prev"], f["strike"], f["sigma_prev"], f["tau"] + 1)
        f["fv_half"] = digital(f["S_prev"], f["strike"] + 0.5, f["sigma_prev"], f["tau"] + 1)
        out.append(f)
    return pd.concat(out, ignore_index=True)


def calendar(halves: dict[str, pd.DataFrame]) -> list[dict]:
    """Per Option (in the Half it is Live in): Live window, Settlement, and the Strike / Expiry rule against the CSV.

    Inferred Strike = Spot Mid on the first Live tick; inferred Expiry = first Live timestamp + 499 ticks.
    """
    rows = []
    for name, h in halves.items():
        spot = dict(h.query("product == @SPOT")[["timestamp", "mid"]].to_numpy())
        for prod in sorted(set(h["product"]) - {SPOT}):
            live = h.query("product == @prod and state == 'live'").to_dict("records")
            exp = h.query("product == @prod and state == 'expiry'").to_dict("records")
            if not live:
                continue
            first, last = live[0]["timestamp"], live[-1]["timestamp"]
            strike, expiry = live[0]["strike"], live[0]["expiry_timestamp"]
            exp_ts = exp[0]["timestamp"] if exp else np.nan
            settle = exp[0]["bid_price_1"] if exp else np.nan
            spot_exp = spot.get(exp_ts, np.nan)
            rows.append(
                dict(
                    option=prod, half=name, first=first // TICK, last=last // TICK, live_ticks=len(live),
                    expiry_tick=exp_ts / TICK, settlement=settle, csv_strike=strike, csv_expiry=expiry,
                    inferred_strike=spot[first], inferred_expiry=first + LIFE * TICK, spot_at_expiry=spot_exp,
                    strike_ok=spot[first] == strike, expiry_ok=first + LIFE * TICK == expiry,
                    settles_as_payoff=settle == (100 if spot_exp > strike else 0),
                )
            )  # fmt: skip
    return rows


def calendar_section(cal: list[dict]) -> list[str]:
    lines = [
        "### Option calendar and the Strike / Expiry rule",
        "",
        "Live = volume on the book and more than one price. Inferred Strike = Spot Mid on the first Live tick; "
        "inferred Expiry = first Live timestamp + 499 ticks. CSV columns are used only for this check. Settlement = "
        "the price on the expiry tick; `payoff` checks it equals 100 if Spot Mid on the expiry tick > CSV Strike, "
        "else 0. Ticks are timestamp / 100.",
        "",
        "| Option | Half | first Live tick | last Live tick | Live ticks | expiry tick | Settlement | CSV Strike "
        "| inferred Strike | Strike rule | CSV Expiry | inferred Expiry | Expiry rule | Spot Mid at expiry | payoff |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    ok = {True: "holds", False: "**fails**"}
    for r in cal:
        lines.append(
            f"| {r['option']} | {r['half']} | {r['first']} | {r['last']} | {r['live_ticks']} | {r['expiry_tick']:g} "
            f"| {r['settlement']:g} | {r['csv_strike']:g} | {r['inferred_strike']:g} | {ok[r['strike_ok']]} "
            f"| {r['csv_expiry']:g} | {r['inferred_expiry']:g} | {ok[r['expiry_ok']]} | {r['spot_at_expiry']:g} "
            f"| {ok[r['settles_as_payoff']]} |"
        )
    n = {k: sum(r[k] for r in cal) for k in ("strike_ok", "expiry_ok", "settles_as_payoff")}
    bad = [r["option"] for r in cal if not r["expiry_ok"]]
    lines += [
        "",
        f"Strike rule holds on {n['strike_ok']} of {len(cal)} Options; Expiry rule on {n['expiry_ok']} of "
        f"{len(cal)}" + (f" (fails: {', '.join(bad)})" if bad else "") + "; "
        f"Settlement equals the payoff on {n['settles_as_payoff']} of {len(cal)}.",
        "An Option whose Expiry rule fails expires early on the round's last tick (CSV Expiry = expiry tick); the "
        "round's last tick is not in the state, so a Trader needs the tick count as a constant or a guard.",
        "",
    ]
    # council: option_k Live from (k-1)*50,000 + 100 to k*50,000 - 100; option_010 expires at 499,900
    k = [int(r["option"][-3:]) for r in cal]
    windows = all(
        r["first"] * TICK == (i - 1) * 50_000 + 100 and r["last"] * TICK == min(i * 50_000, 499_900) - 100
        for r, i in zip(cal, k, strict=True)
    )
    strikes = all(r["csv_strike"] == COUNCIL_STRIKES[i - 1] for r, i in zip(cal, k, strict=True))
    settles = all(r["settlement"] == COUNCIL_SETTLEMENTS[i - 1] for r, i in zip(cal, k, strict=True))
    v = {True: "Confirmed", False: "**Contradicted**"}
    return lines + [
        f"Council §1.1: Live windows {v[windows]}; option_010 expiring at 499,900 "
        f"{v[any(r['expiry_tick'] * TICK == 499_900 for r in cal if r['option'] == 'option_010')]}; "
        f"Strikes {v[strikes]}; Settlements {v[settles]}.",
        "",
    ]


def _dist(x: np.ndarray) -> str:
    """Share per value, or percentiles when there are more than 15 values."""
    s = pd.Series(x).value_counts(normalize=True).sort_index()
    if len(s) <= 15:
        return ", ".join(f"{k:g}: {v:.3f}" for k, v in s.items())
    q = (1, 5, 25, 50, 75, 95, 99)
    return ", ".join(f"p{k}: {v:+g}" for k, v in zip(q, np.percentile(x, q), strict=True))


def _groups(halves: dict[str, pd.DataFrame]) -> list[tuple[str, str, pd.DataFrame]]:
    """(label, Half, Live rows): Spot, each Option, then Options pooled per moneyness bucket."""
    out = []
    for name, h in halves.items():
        live = h.query("state == 'live'")
        out += [(prod, name, live.query("product == @prod")) for prod in sorted(set(live["product"]))]
        out += [(f"Options {m}", name, live.query("product != @SPOT and moneyness == @m")) for *_, m in MONEYNESS]
    return sorted(out, key=lambda g: (g[0] != SPOT, g[0].startswith("Options"), g[0]))


def book_section(halves: dict[str, pd.DataFrame]) -> list[str]:
    """Spread, Mid change and level structure per product and Half on Live ticks, Options also by moneyness."""
    lines = [
        "### Spread, Mid change and book levels (Live ticks)",
        "",
        "Mid change only between two consecutive Live ticks of the same Half. Moneyness buckets by the Option's own "
        "Mid on that tick. Gap k = |price at level k - price at level k + 1|, per side; vol = mean volume.",
        "",
        "| product | Half | ticks | mean spread | spread range | no Mid change share | Mid change sd "
        "| Mid change range | bid gap 1 / 2 (modal) | ask gap 1 / 2 (modal) "
        "| bid vol L1 / L2 / L3 | ask vol L1 / L2 / L3 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    dists = ["", "Distributions (share per value, or percentiles):", ""]
    for label, name, p in _groups(halves):
        if p.empty:
            lines.append(f"| {label} | {name} | 0 | | | | | | | | | |")
            continue
        x = p["dmid"].dropna().to_numpy(dtype=float)
        sp = p["spread"].to_numpy(dtype=float)
        gaps, vols = [], []
        for s in ("bid", "ask"):
            px = p[[f"{s}_price_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float)
            g = [np.abs(px[:, k] - px[:, k + 1]) for k in (0, 1)]
            gaps.append(" / ".join(f"{pd.Series(v).mode()[0]:g} ({v.min():g}-{v.max():g})" for v in g))
            vols.append(" / ".join(f"{p[f'{s}_volume_{k}'].mean():.1f}" for k in (1, 2, 3)))
        sd = f"{x.std(ddof=1):.2f}" if len(x) > 1 else ""
        rng = f"{x.min():+g} to {x.max():+g}" if len(x) else ""
        lines.append(
            f"| {label} | {name} | {len(p)} | {sp.mean():.2f} | {sp.min():g}-{sp.max():g} "
            f"| {np.mean(x == 0):.3f} | {sd} | {rng} | {gaps[0]} | {gaps[1]} | {vols[0]} | {vols[1]} |"
        )
        dists += [f"- {label} {name} spread: {_dist(sp)}"]
        if len(x):
            dists += [f"- {label} {name} Mid change: {_dist(x)}"]
    lines += [
        "",
        "Council §1.1 against the rows above (claims: near-money spread usually 13, narrowing to 4; Option "
        "L1 / L2 / L3 volume about 21 / 30-40 / 360; Spot Mid 59,454-60,695, spread always 4):",
        "",
    ]
    for name, h in halves.items():
        live, spot = h.query("state == 'live' and product != @SPOT"), h.query("product == @SPOT")
        near = live.query("moneyness == @MONEYNESS[1][2]")["spread"].to_numpy()
        vols = " / ".join(f"{live[[f'bid_volume_{k}', f'ask_volume_{k}']].to_numpy().mean():.1f}" for k in (1, 2, 3))
        lines.append(
            f"- {name}: near-money spread 13 on {np.mean(near == 13):.3f} of ticks, all-moneyness spread "
            f"{live['spread'].min():g}-{live['spread'].max():g}; Option volume L1 / L2 / L3 {vols}; Spot Mid "
            f"{spot['mid'].min():g}-{spot['mid'].max():g}, spread always 4: {bool((spot['spread'] == 4).all())}."
        )
    lines += [
        "",
        "Moneyness buckets go by the Mid after the change, so the in and out rows' Mid change sd and range carry the "
        "+-90 crossings caused by Spot jumps; their spreads and levels are not affected.",
    ]  # fmt: skip
    return lines + dists + [""]


def shapes_section(halves: dict[str, pd.DataFrame]) -> list[str]:
    """Option book shapes outside the Live window: ticks per state, and how many match the expected shape."""
    lines = [
        "### Option books outside the Live window",
        "",
        "Expected shapes: pre and settled-0 post: every price 0, every volume 0; expiry: every price the Settlement "
        "(100 or 0), every volume 160; post: every price the Settlement, every volume 0. `match` counts rows with "
        "exactly that shape. A settled-0 post book is identical to a pre-listing book.",
        "",
        "| Option | Half | pre (match) | expiry (match) | post (match) | other Half (prices) |",
        "|---|---|---|---|---|---|",
    ]
    for name, h in halves.items():
        for prod in sorted(set(h["product"]) - {SPOT}):
            p = h.query("product == @prod")
            px, vol, state = p[PRICES].to_numpy(), p[VOLUMES].to_numpy(), p["state"].to_numpy()
            settle = px[state == "expiry", 0]
            s = settle[0] if len(settle) else np.nan
            cells = []
            for st, price, v in (("pre", 0, 0), ("expiry", s, 160), ("post", s, 0)):
                m = state == st
                match = np.sum((px[m] == price).all(axis=1) & (vol[m] == v).all(axis=1))
                cells.append(f"{m.sum()} ({match})")
            o = state == "other Half"
            other = ", ".join(f"{v:g}" for v in np.unique(px[o]))
            lines.append(f"| {prod} | {name} | {' | '.join(cells)} | {o.sum()} ({other}) |")
    return lines + [""]


def spot_section(halves: dict[str, pd.DataFrame], findings: Findings, out: Path) -> list[str]:
    """Spot per Half: raw and robust sd, lag-1 ACF, jumps, and the earlier rounds' dynamics tests."""
    L, HORIZONS = 20, [2, 5, 10, 20]
    res = {}
    fig, axes = plt.subplots(1, 2, figsize=(14, 3))
    for col, (name, h) in enumerate(halves.items()):
        s = h.query("product == @SPOT")
        x = s["dmid"].dropna().to_numpy(dtype=float)  # dropna: the Half's first change would cross the boundary
        robust = _robust_sd(x)
        acf, band = autocorr(x, L)
        vr, z = variance_ratio(x, HORIZONS)
        up, down = int(np.sum(x > 0)), int(np.sum(x < 0))
        d = s[["timestamp", "dmid"]].to_numpy()
        jumps = d[np.abs(d[:, 1]) > JUMP_SDS * robust]  # NaN compares False
        res[name] = dict(
            x=x, raw=x.std(ddof=1), robust=robust, acf=acf, vr=vr, z=z, adf=adf(s["mid"].to_numpy(dtype=float)),
            hurst=hurst(s["mid"].to_numpy(dtype=float)), n=len(x), jumps=jumps,
            drift=(x.mean(), x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))),
            updown=((up - down) / (up + down), (up - down) / np.sqrt(up + down)),
            calm=x[np.abs(x) <= JUMP_SDS * robust].std(ddof=1),
            calm_acf=autocorr(x[np.abs(x) <= JUMP_SDS * robust], 6)[0],
            calm_vr=variance_ratio(x[np.abs(x) <= JUMP_SDS * robust], HORIZONS)[0],
        )  # fmt: skip
        axes[col].bar(range(1, L + 1), acf)
        for b in (band, -band):
            axes[col].axhline(b, ls="--", c="k", lw=0.7)
        axes[col].set_title(f"{SPOT} {name}: autocorrelation of Mid changes")
    fig.tight_layout()
    fig.savefig(out / "dynamics.png", dpi=110)
    plt.close(fig)

    lines = [
        "### Spot dynamics",
        "",
        f"Robust sd = IQR / 1.349. Jump = |Mid change| > {JUMP_SDS} robust sds of its Half. Calm sd = raw sd "
        f"without jumps. Council: raw sd {COUNCIL['raw sd']}, robust {COUNCIL['robust sd']}, lag-1 ACF "
        f"{COUNCIL['lag-1 ACF']}, jumps 400-600.",
        "",
        "| Half | changes | raw sd | robust sd | calm sd | lag-1 ACF | drift / tick (t) | VR(2,5,10,20) | z* "
        "| ADF coef | ADF t | ADF p | Hurst | jumps (tick: size) |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, r in res.items():
        g, t, p = r["adf"]
        j = ", ".join(f"{ts // TICK:g}: {d:+g}" for ts, d in r["jumps"])
        lines.append(
            f"| {name} | {r['n']} | {r['raw']:.2f} | {r['robust']:.2f} | {r['calm']:.2f} | {r['acf'][0]:+.3f} "
            f"| {r['drift'][0]:+.3f} ({r['drift'][1]:+.2f}) | {', '.join(f'{v:.3f}' for v in r['vr'])} "
            f"| {', '.join(f'{v:.1f}' for v in r['z'])} | {g:.4f} | {t:.2f} | {p:.3g} | {r['hurst']:.3f} | {j} |"
        )
    a, b = res["in_sample"], res["held_out"]
    for k in range(L):
        findings.record(
            f"{SPOT} autocorrelation lag {k + 1}",
            *((r["acf"][k], r["acf"][k] * np.sqrt(r["n"])) for r in (a, b)),
        )
    for i, q in enumerate(HORIZONS):
        findings.record(f"{SPOT} VR({q}) - 1", (a["vr"][i] - 1, a["z"][i]), (b["vr"][i] - 1, b["z"][i]))
    # ADF t is Dickey-Fuller, not normal: one-sided p as a normal quantile (p >= 0.5 -> 0)
    findings.record(
        f"{SPOT} ADF level coefficient (t = normal quantile of ADF p)",
        *((r["adf"][0], float(norm.ppf(min(r["adf"][2], 0.5)))) for r in (a, b)),
    )
    findings.record(f"{SPOT} drift (mean Mid change per tick)", a["drift"], b["drift"])
    findings.record(f"{SPOT} all steps up/down symmetry", a["updown"], b["updown"])
    lines += [
        "",
        "Without jumps (jump changes dropped, neighbours joined; a check on the table above, not a test):",
        "",
        "| Half | lag-1 ACF | lag-6 ACF | VR(2,5,10,20) |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| {n} | {r['calm_acf'][0]:+.3f} | {r['calm_acf'][5]:+.3f} | {', '.join(f'{v:.3f}' for v in r['calm_vr'])} |"
        for n, r in res.items()
    ]
    return lines + [
        "",
        "In-sample lag-6 ACF and VR(10), VR(20) come from the +508 / -365 jumps 6 ticks apart. Round 3's per-step-size "
        "up/down tests are left out: Spot has hundreds of step sizes, so they would add hundreds of tiny-sample tests.",
        "Figure: `figures/dynamics.png` (bands +-1.96/sqrt(n)). Hurst is shown, not tested.",
        "",
    ]


def plot(halves: dict[str, pd.DataFrame], cal: list[dict], out: Path) -> None:
    """Spot and the Live Options per Half: best bid / ask / Mid and spread, Expiries as dashed lines."""
    for fname, pick in ((SPOT, "product == @SPOT"), ("options", "product != @SPOT")):
        fig, axes = plt.subplots(2, 2, figsize=(14, 7), sharex="col", sharey="row")
        for col, (name, h) in enumerate(halves.items()):
            live = h.query(f"{pick} and state == 'live'")
            for prod in sorted(set(live["product"])):
                p = live.query("product == @prod")
                t = p["timestamp"] // TICK
                axes[0, col].fill_between(t, p["bid_price_1"], p["ask_price_1"], alpha=0.3, lw=0)
                axes[0, col].plot(t, p["mid"], lw=0.5, label=prod)
                axes[1, col].plot(t, p["spread"], lw=0.5)
            for e in (r["expiry_tick"] for r in cal if r["half"] == name):
                for ax in axes[:, col]:
                    ax.axvline(e, ls="--", c="k", lw=0.6)
            axes[0, col].set_title(f"{fname} {name}: best bid-ask band and Mid (dashed: Expiry)")
            axes[1, col].set_xlabel("tick")
        axes[0, 0].set_ylabel("price")
        axes[1, 0].set_ylabel("spread")
        fig.tight_layout()
        fig.savefig(out / f"{fname}.png", dpi=110)
        plt.close(fig)


def _rmse(r) -> float:
    return float(np.sqrt(np.nanmean(np.asarray(r, dtype=float) ** 2)))


def _fit(g: pd.DataFrame) -> tuple[float, ...]:
    """RMSE and mean residual of Mid at t and t - 1, RMSE of the previous Mid, and corr of the Mid change with
    the Fair value change at lag 0 and 1 (changes within each Option, pooled across the Options in g)."""
    r0, r1 = (g["mid"] - g["fv"]).to_numpy(dtype=float), (g["mid"] - g["fv_lag"]).to_numpy(dtype=float)
    d = g.groupby("product")[["mid", "fv", "fv_lag"]].diff().to_numpy(dtype=float)
    c = [np.corrcoef(d[m][:, 0], d[m][:, k])[0, 1] for k in (1, 2) for m in [~np.isnan(d[:, [0, k]]).any(axis=1)]]
    prev = g["mid"] - g["prev_mid"]
    return _rmse(r0), _rmse(r1), _rmse(prev), float(np.nanmean(r0)), float(np.nanmean(r1)), c[0], c[1]


def fair_value_section(halves: dict[str, pd.DataFrame]) -> list[str]:
    """Stories 21-26: fit of Fair value at t and t - 1, implied σ, K + 0.5, slow offsets, Settlement, delta."""
    fit = [
        "### Option Fair value (ticket 04)",
        "",
        f"Fair value = 100·N((S - K) / (σ√τ)), S = Spot Mid, K = inferred Strike, τ = ticks to the inferred Expiry, "
        f"σ = causal robust sd (IQR / 1.349 of Spot changes so far in the Half; undefined for the first "
        f"{SIGMA_MIN_N} changes, so each Half's first Option has no Fair value on its first ~{SIGMA_MIN_N} ticks). "
        "Live ticks only. Candidates for each Option's Mid: Fair value on Spot at t, on Spot at t - 1, and the "
        "previous Mid (the naive baseline). Residual = Mid - candidate. corr = correlation of the Mid change with "
        "the candidate's change between consecutive Live ticks.",
        "",
        "| Option | Half | ticks with FV | RMSE at t | RMSE at t - 1 | RMSE previous Mid | mean residual at t "
        "| mean residual at t - 1 | corr lag 0 | corr lag 1 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    fv = {n: fair_value_frame(h) for n, h in halves.items()}
    live = {n: f.query("state == 'live'").copy() for n, f in fv.items()}
    for f in live.values():
        f["prev_mid"] = f.groupby("product")["mid"].shift()
    pooled = {}
    for name, f in live.items():
        for prod, g in [*f.groupby("product"), ("pooled", f)]:
            e0, e1, ep, m0, m1, c0, c1 = _fit(g)
            fit.append(
                f"| {prod} | {name} | {g['fv'].notna().sum()} | {e0:.2f} | {e1:.2f} | {ep:.2f} | {m0:+.2f} "
                f"| {m1:+.2f} | {c0:+.3f} | {c1:+.3f} |"
            )
        _, e1, *_, c0, c1 = _fit(f)
        pooled[name] = (c0, c1, e1)

    # implied σ: the one constant σ that best fits the Mids, grid 5.0-30.0 step 0.1
    grid = np.arange(5, 30.05, 0.1)
    imp = [
        "",
        "Implied σ: the constant σ minimising RMSE of Mid against Fair value over the Half's Live ticks "
        "(grid 5.0-30.0, step 0.1), against Spot's raw and robust sd of the whole Half.",
        "",
        "| Half | implied σ at t (RMSE) | implied σ at t - 1 (RMSE) | robust Spot sd | raw Spot sd |",
        "|---|---|---|---|---|",
    ]
    best = {}
    for name, f in live.items():
        x = halves[name].query("product == @SPOT")["dmid"].dropna().to_numpy(dtype=float)
        cells = []
        for s in ("S", "S_prev"):
            g = f.dropna(subset=[s])
            e = [_rmse(g["mid"] - digital(g[s], g["strike"], sg, g["tau"] + (s == "S_prev"))) for sg in grid]
            cells.append(f"{grid[np.argmin(e)]:.1f} ({min(e):.2f})")
            best[name] = float(grid[np.argmin(e)])  # the t - 1 fit, written last
        imp.append(f"| {name} | {cells[0]} | {cells[1]} | {_robust_sd(x):.2f} | {x.std(ddof=1):.2f} |")

    # K + 0.5, by ticks to Expiry, on the t - 1 basis
    k_half = [
        "",
        "K + 0.5: Fair value at t - 1 with Strike K against K + 0.5 (Spot Mids are integers, so the payoff "
        "S > K is S >= K + 0.5). RMSE by ticks to Expiry τ:",
        "",
        "| Half | τ | ticks | RMSE K | RMSE K + 0.5 |",
        "|---|---|---|---|---|",
    ]
    for name, f in live.items():
        for lo, hi in ((1, 1), (2, 5), (6, 20), (21, 500)):
            g = f.query("@lo <= tau <= @hi")
            k_half.append(
                f"| {name} | {lo}-{hi} | {g['fv_lag'].notna().sum()} | {_rmse(g['mid'] - g['fv_lag']):.2f} "
                f"| {_rmse(g['mid'] - g['fv_half']):.2f} |"
            )

    # slow offset: 50-tick rolling mean of the t - 1 residual
    off = [
        "",
        "Slow offset: residual at t - 1 per Option, its 50-tick rolling mean (sd and range) and lag-1 "
        "autocorrelation. Council idea 33 says about +-1.5.",
        "",
        "| Option | Half | mean | rolling-50 sd | rolling-50 range | residual lag-1 ACF |",
        "|---|---|---|---|---|---|",
    ]
    for name, f in live.items():
        for prod, g in f.groupby("product"):
            r = (g["mid"] - g["fv_lag"]).to_numpy(dtype=float)
            r = r[~np.isnan(r)]
            m = np.convolve(r, np.ones(50) / 50, "valid")  # 50-tick rolling mean
            off.append(
                f"| {prod} | {name} | {r.mean():+.2f} | {m.std():.2f} | {m.min():+.2f} to {m.max():+.2f} "
                f"| {np.corrcoef(r[:-1], r[1:])[0, 1]:+.3f} |"
            )

    # calibration of Fair value (at t) against Settlement
    calib = [
        "",
        "Calibration (for scale only: 5 Options a Half, so ticks within an Option are not independent): "
        "Live ticks bucketed by Fair value at t, against the share whose Option settled at 100.",
        "",
        "| Half | FV bucket | ticks | Options | mean FV | share settled 100 |",
        "|---|---|---|---|---|---|",
    ]
    for name, f in live.items():
        settle = dict(fv[name].query("state == 'expiry'")[["product", "mid"]].to_numpy())
        g = f.dropna(subset=["fv"])
        g = g.assign(won=[settle[p] == 100 for p in g["product"]])
        for lo in range(0, 100, 20):
            b = g.query("@lo <= fv < @lo + 20 or (@lo == 80 and fv == 100)")
            calib.append(
                f"| {name} | {lo}-{lo + 20} | {len(b)} | {b['product'].nunique()} | {b['fv'].mean():.1f} "
                f"| {b['won'].mean():.3f} |"
            )

    # delta per Lot: dFV / dS = 100 φ(d) / (σ√τ); hedging a full-limit Option Position needs delta × limit Spot,
    # beyond the Spot limit (equal to the Option limit) once delta > 1; each Spot unit crosses half of spread 4.
    dl = [
        "",
        "Delta per Lot = 100·φ(d) / (σ√τ) (Fair value at t). Option and Spot each have a limit of the same size "
        "(80 or 40), so a full-limit Option Position needs more Spot than the limit allows once delta > 1. "
        "Hedge cost per Lot held for the whole life, re-hedged every tick = "
        "half-spread 2 × (entry delta + sum |delta change| + last delta).",
        "",
        "| Half | τ | ticks | median delta | p95 delta | max delta | share delta > 1 |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, f in live.items():
        d = (f["S"] - f["strike"]) / (f["sigma"] * np.sqrt(f["tau"]))
        f["delta"] = 100 * norm.pdf(d) / (f["sigma"] * np.sqrt(f["tau"]))
        for lo, hi in ((1, 1), (2, 5), (6, 20), (21, 100), (101, 500)):
            x = f.query("@lo <= tau <= @hi")["delta"].to_numpy(dtype=float)
            x = x[~np.isnan(x)]
            dl.append(
                f"| {name} | {lo}-{hi} | {len(x)} | {np.median(x):.3f} | {np.percentile(x, 95):.3f} | {x.max():.2f} "
                f"| {np.mean(x > 1):.3f} |"
            )
    # entry hedge + every re-hedge + unwind of the last Live tick's hedge
    cost = {
        n: {p: 2 * (d[0] + np.abs(np.diff(d)).sum() + d[-1]) for p, g in f.groupby("product")
            for d in [g["delta"].dropna().to_numpy(dtype=float)]}
        for n, f in live.items()
    }  # fmt: skip
    dl += [
        "",
        "Hedge cost per Lot held through the life: "
        + "; ".join(f"{p} {c:.1f}" for n in cost for p, c in cost[n].items()),
    ]

    # council §1 claims
    v = lambda ok: "Confirmed" if ok else "**Contradicted**"  # noqa: E731
    claims = [
        "",
        "Council claims (§1); tolerances: lag-1 corr > 0.8 with |lag-0| < 0.1, σ within 1, RMSE within 0.5:",
        "",
    ]
    claims.append(
        "- Lag 1 (corr of Mid change with Fair value change 0.93 at lag 1, 0.006 at lag 0): "
        + v(all(c1 > 0.8 and abs(c0) < 0.1 for c0, c1, _ in pooled.values()))
        + "; pooled "
        + ", ".join(f"{n} {c1:.3f} at lag 1, {c0:+.3f} at lag 0" for n, (c0, c1, _) in pooled.items())
        + "."
    )
    claims.append(
        "- σ about 12.5 (book σ = robust Spot sd, not raw 20): "
        + v(all(abs(b - 12.5) <= 1 for b in best.values()))
        + "; implied σ at t - 1 "
        + ", ".join(f"{n} {b:.1f}" for n, b in best.items())
        + "."
    )
    claims.append(
        "- Residual RMSE about 3.4: "
        + v(all(abs(r - 3.4) <= 0.5 for *_, r in pooled.values()))
        + "; RMSE at t - 1 with the causal σ "
        + ", ".join(f"{n} {r:.2f}" for n, (*_, r) in pooled.items())
        + "."
    )
    return fit + imp + k_half + off + calib + dl + claims + [""]


def bot_frame(h: pd.DataFrame, bots: pd.DataFrame) -> pd.DataFrame:
    """Bot orders (zero-volume sides dropped) on a described Half's Live ticks, with the book, moneyness and Fair
    value: an Option's Fair value at t, Spot's its Mid. s = +1 for a Bot buy, -1 for a sell. opp_k = the opposite
    level-k price (ask k for a Bot buy, bid k for a sell); edge_k = s × (opp_k - Fair value), the Edge a Quote of
    ours resting at opp_k earns when the Bot fills it."""
    cols = ["product", "timestamp", "mid", "moneyness", *PRICES]
    b = bot_sides(bots).dropna(subset=["volume"]).merge(h.query("state == 'live'")[cols], on=["product", "timestamp"])
    fv = fair_value_frame(h)[["product", "timestamp", "fv"]]
    b = b.merge(fv, on=["product", "timestamp"], how="left")
    b["fv"] = b["fv"].where(b["product"] != SPOT, b["mid"])
    b["s"] = np.where(b["side"] == "buy", 1, -1)
    for k in (1, 2, 3):
        b[f"opp_{k}"] = np.where(b["s"] > 0, b[f"ask_price_{k}"], b[f"bid_price_{k}"])
        b[f"edge_{k}"] = b["s"] * (b[f"opp_{k}"] - b["fv"])
    return b.sort_values(["product", "side", "timestamp"], ignore_index=True)


def level_shares(b: pd.DataFrame) -> list[float]:
    """Share of Bot orders whose price equals the opposite L1, L2, L3, and none of them."""
    px, opp = b["price"].to_numpy(), b[[f"opp_{k}" for k in (1, 2, 3)]].to_numpy()
    eq = [np.mean(px == opp[:, k]) for k in range(3)]
    return [*eq, float(np.mean((px[:, None] != opp).all(axis=1)))]


def causal_estimates(q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per tick, what a Trader knows before it: the previous quantity and the mean of all past ones (NaN on the
    first tick)."""
    prev = np.r_[np.nan, q[:-1]]
    mean = np.r_[np.nan, np.cumsum(q)[:-1] / np.arange(1, len(q))]
    return prev, mean


def _groups_b(b: pd.DataFrame, moneyness: bool = True) -> list[tuple[str, pd.DataFrame]]:
    out = [(p, b.query("product == @p")) for p in sorted(set(b["product"]))]
    out.append(("Options pooled", b.query("product != @SPOT")))
    if moneyness:
        out += [(f"Options {m}", b.query("product != @SPOT and moneyness == @m")) for *_, m in MONEYNESS]
    return out


def bots_section(halves: dict[str, pd.DataFrame], bots: pd.DataFrame, findings: Findings) -> list[str]:
    """Stories 27-31: Bot price against the opposite levels (Round 3 beside), quantities, how predictable they are,
    Bot prices against Fair value, and Option Bot flow before each Expiry against Settlement."""
    fr = {n: bot_frame(h, bots) for n, h in halves.items()}
    pre = {n: fair_value_frame(h) for n, h in halves.items()}
    v3 = lambda c, p=False: "Confirmed" if c else ("Partly" if p else "**Contradicted**")  # noqa: E731

    # 27: price rule
    rule = [
        "### Bots (ticket 05)",
        "",
        "Bot orders on Live ticks only (the Bot file has volume nowhere else: 0 orders on pre, expiry, post and "
        "other-Half rows; 3 Live sides have volume 0 and are dropped). One price level per side per tick by the "
        "file's format (`bid_price_1` / `ask_price_1` only).",
        "",
        "Bot price against the opposite level: share of orders whose price equals the opposite L1, L2, L3 (ask k for "
        "a Bot buy, bid k for a sell), or none.",
        "",
    ]
    head = [
        "| product | Half | buy orders | buy = L1 / L2 / L3 / none | sell orders | sell = L1 / L2 / L3 / none |",
        "|---|---|---|---|---|---|",
    ]
    rule += head
    r4 = {}
    for name, b in fr.items():
        for label, g in _groups_b(b, moneyness=False):
            cells = []
            for side in ("buy", "sell"):
                x = g.query("side == @side")
                sh = level_shares(x)
                r4[label, name, side] = sh
                cells += [str(len(x)), " / ".join(f"{v:.3f}" for v in sh)]
            rule.append(f"| {label} | {name} | {' | '.join(cells)} |")
    from trading.rounds.round_3.analysis import split_halves as r3_split  # Round 3 splits at n // 2

    d3 = DATA.with_name("Round_3.csv")
    b3 = bot_sides(pd.read_csv(d3.with_name("Round_3_bots.csv"))).dropna(subset=["volume"])
    rule += ["", "Round 3 beside it (its own Halves, every order):", "", *head]
    r3 = {}
    for name, h3 in r3_split(pd.read_csv(d3)).items():
        x3 = b3.merge(h3[["product", "timestamp", *PRICES]], on=["product", "timestamp"])
        for k in (1, 2, 3):
            x3[f"opp_{k}"] = np.where(x3["side"] == "buy", x3[f"ask_price_{k}"], x3[f"bid_price_{k}"])
        for prod in [*sorted(set(x3["product"])), "pooled"]:
            g = x3 if prod == "pooled" else x3.query("product == @prod")
            cells = []
            for side in ("buy", "sell"):
                x = g.query("side == @side")
                r3[prod, name, side] = level_shares(x)
                cells += [str(len(x)), " / ".join(f"{v:.3f}" for v in r3[prod, name, side])]
            rule.append(f"| {prod} | {name} | {' | '.join(cells)} |")
    l3_all = all(sh[2] == 1 for sh in r4.values())
    r3_l3 = max(r3[k][2] for k in r3 if k[0] == "pooled")
    r3_l1 = [r3[k][0] for k in r3 if k[0] == "pooled"]
    rule += [
        "",
        "Council §1.2:",
        "",
        f"- Bot price = opposite L3 on 100% of orders, Spot and Options: {v3(l3_all)}; lowest share over every row "
        f"{min(sh[2] for sh in r4.values()):.3f}.",
        f"- Round 3 about 0% at L3: {v3(r3_l3 < 0.01)} (pooled, at most {r3_l3:.3f}); about 4% at opposite L1: "
        f"{v3(all(0.02 <= s <= 0.06 for s in r3_l1))} (pooled, per Half and side "
        f"{', '.join(f'{s:.3f}' for s in r3_l1)}).",
        "- At most one Bot price level per side, product and tick: Confirmed by the file's format.",
        "- Bot quantity not visible to the Trader: Confirmed by the state (order book, Positions, products and limit "
        "only; spec).",
        "",
    ]

    # 28: quantities
    qty = [
        f"Bot quantity per order. Ramp = an order above {RAMP} Lots (Option orders outside ramps stay 40-90). "
        "Moneyness by the Option's Mid on that tick.",
        "",
        "| product | side | Half | orders | mean | sd | p1 / p5 / p50 / p95 / p99 | range | share 68-78 | share <= 22 "
        f"| orders > {RAMP} |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    means = {}
    for name, b in fr.items():
        for label, g in _groups_b(b):
            for side in ("buy", "sell"):
                q = g.query("side == @side")["volume"].to_numpy(dtype=float)
                if not len(q):
                    continue
                means[label, name, side] = (q.mean(), np.mean((q >= 68) & (q <= 78)), q.max(), np.mean(q <= 22),
                                            q[q <= RAMP].mean())  # fmt: skip
                pc = " / ".join(f"{v:g}" for v in np.percentile(q, (1, 5, 50, 95, 99)))
                qty.append(
                    f"| {label} | {side} | {name} | {len(q)} | {q.mean():.1f} | {q.std(ddof=1):.1f} | {pc} "
                    f"| {q.min():g}-{q.max():g} | {np.mean((q >= 68) & (q <= 78)):.3f} | {np.mean(q <= 22):.3f} "
                    f"| {int(np.sum(q > RAMP))} |"
                )
    opt = [means[k] for k in means if k[0] == "Options pooled"]
    mon = [means[k] for k in means if k[0].startswith("Options ") and k[0] != "Options pooled"]
    mon_mean, mon_calm = [m[0] for m in mon], [m[4] for m in mon]
    sp = [means[k] for k in means if k[0] == SPOT]
    big = np.concatenate([b.query("product == @SPOT")["volume"].to_numpy(dtype=float) for b in fr.values()])
    big = big[big > BURST]
    qty += [
        "",
        "Council §1.2:",
        "",
        f"- Options about 68-78 Lots a side on every Live tick: "
        f"{v3(min(m[1] for m in opt) >= 0.9, all(66 <= m[0] <= 80 for m in opt))}"
        f"; pooled means {', '.join(f'{m[0]:.1f}' for m in opt)}, but only {min(m[1] for m in opt):.2f}-"
        f"{max(m[1] for m in opt):.2f} of orders fall in 68-78 (in-sample buy, sell; held-out buy, sell).",
        "- About the same at all moneyness: "
        f"{v3(max(mon_mean) - min(mon_mean) <= 5, max(mon_calm) - min(mon_calm) <= 2)}"
        f"; bucket means {min(mon_mean):.1f}-{max(mon_mean):.1f}, without ramp orders {min(mon_calm):.1f}-"
        f"{max(mon_calm):.1f} (ramps land in whichever bucket the Option is in at the time).",
        f"- Spot mean about 9 a side: {v3(all(abs(m[0] - 9) <= 1.5 for m in sp))} "
        f"({', '.join(f'{m[0]:.1f}' for m in sp)}); normally 22 or fewer: {v3(min(m[3] for m in sp) >= 0.95)} "
        f"(share <= 22 at least {min(m[3] for m in sp):.3f}); "
        f"bursts 105-202: {v3(big.min() >= 105 and big.max() <= 202)} (Spot orders above {BURST}: {len(big)}, "
        f"{big.min():g}-{big.max():g}).",
        "",
    ]

    # 29: predictability
    pred = [
        "How predictable Bot quantity is from past ticks, per product and side over the Half's Live ticks in time "
        "order. ACF = autocorrelation of quantity at lags 1, 2, 5 (Options pooled: mean over the five Options). "
        "Errors of three estimates of the next order: previous quantity, causal running mean of all past orders "
        "(both causal), and the Half's own mean (not causal: the floor a constant estimate can reach, i.e. the sd). "
        "Each Option's first order has no causal estimate and is left out of every error. calm rows drop "
        f"Spot Burst orders (> {BURST}) and Option ramp orders (> {RAMP}), joining their neighbours.",
        "",
        "| product | side | Half | orders | ACF 1 / 2 / 5 | RMSE previous | RMSE running mean | RMSE Half mean "
        "| MAE previous | MAE running mean | MAE Half mean |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    acf1 = {}
    for name, b in fr.items():
        for (label, g), calm in [(lg, c) for c in (False, True) for lg in _groups_b(b, moneyness=False)]:
            for side in ("buy", "sell"):
                acfs, errs = [], []
                for prod, x in g.query("side == @side").groupby("product"):
                    q = x["volume"].to_numpy(dtype=float)
                    if calm:  # shortcut: drops Burst / ramp orders and joins their neighbours
                        q = q[q <= (BURST if prod == SPOT else RAMP)]
                    acfs.append((autocorr(q, 5)[0][[0, 1, 4]], len(q)))
                    prev, mean = causal_estimates(q)
                    errs.append(np.c_[q - prev, q - mean, q - np.mean(q[1:])][1:])
                e = np.vstack(errs)
                a = np.mean([x for x, _ in acfs], axis=0)
                n = sum(k for _, k in acfs)
                acf1[label, name, side, calm] = (float(a[0]), float(a[0] * np.sqrt(n)))
                rm, ma = np.sqrt((e**2).mean(axis=0)), np.abs(e).mean(axis=0)
                pred.append(
                    f"| {label}{' calm' if calm else ''} | {side} | {name} | {n} "
                    f"| {' / '.join(f'{v:+.3f}' for v in a)} "
                    f"| {' | '.join(f'{v:.1f}' for v in rm)} | {' | '.join(f'{v:.1f}' for v in ma)} |"
                )
    for label in (SPOT, "Options pooled"):
        for side in ("buy", "sell"):
            for calm in (False, True):
                findings.record(
                    f"{label} Bot {side} quantity lag-1 ACF{' (calm)' if calm else ''}",
                    *(acf1[label, n, side, calm] for n in fr),
                )
    pred += [
        "",
        "Ideas 8, 13, 14 (learning Bot quantity) are Strategy-phase; the rows above are what learning can buy: the "
        "gap between the causal errors and the Half-mean floor.",
        "",
    ]

    # 30: price against Fair value at each Level
    edge = [
        "Bot prices against Fair value (Options: Fair value at t; Spot: its Mid). Edge at Lk = side × (opposite Lk "
        "price - Fair value): what a Quote of ours resting at that level earns per Lot when the Bot fills it (the "
        "Bot's own price is L3). Findings' t treats orders as independent; ramps make them autocorrelated, so t "
        "overstates. A Penny Quote sits 1 inside L1, so its Edge is the L1 Edge - 1. Options without "
        "Fair value (each Half's first ~20 ticks) are left out.",
        "",
        "| product | side | Half | orders | Edge L1 mean (share > 0) | Edge L2 mean (share > 0) "
        "| Edge L3 mean (share > 0) | Edge L3 p5 / p95 | Bot price - Mid mean |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    e3 = {}
    for name, b in fr.items():
        for label, g in _groups_b(b):
            for side in ("buy", "sell"):
                x = g.query("side == @side").dropna(subset=["fv"])
                if x.empty:
                    continue
                cells = [f"{x[f'edge_{k}'].mean():+.2f} ({np.mean(x[f'edge_{k}'] > 0):.3f})" for k in (1, 2, 3)]
                e = x["edge_3"].to_numpy(dtype=float)
                with np.errstate(divide="ignore"):  # Spot's Edge is a constant: sd 0
                    e3[label, name, side] = (e.mean(), e.mean() / (e.std(ddof=1) / np.sqrt(len(e))))
                p5, p95 = np.percentile(e, (5, 95))
                vm = (x["s"] * (x["price"] - x["mid"])).mean()
                edge.append(
                    f"| {label} | {side} | {name} | {len(x)} | {' | '.join(cells)} | {p5:+.1f} / {p95:+.1f} "
                    f"| {vm:+.2f} |"
                )
    for side in ("buy", "sell"):  # Spot's L3 is always Mid ± 6: nothing to test
        findings.record(
            f"Options Bot {side} Edge at opposite L3 vs Fair value", *(e3["Options pooled", n, side] for n in fr)
        )
    edge += ["", "Spot's book is always L1 / L2 / L3 at Mid ± 2 / 4 / 6, so its Edge per level is fixed.", ""]

    # 31: pre-Expiry flow
    flow = [
        f"Option Bot flow over the last {PRE_EXPIRY} Live ticks before each Expiry (by position) against "
        f"Settlement. Net = Bot buy - sell Lots; the flow calls 100 when net > 0. Ramp ticks = ticks with an order "
        f"above {RAMP} on that side. Large = any ramp tick in the window (the council's 'large one-sided flow'). "
        f"Fair value at the window's first tick (calls 100 above 50) beside it as the baseline.",
        "",
        "| Option | Half | buy Lots | sell Lots | net | buy / sell ramp ticks | Settlement | flow right | FV at start "
        "| FV right |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    large, fv_right = {n: [] for n in fr}, {n: [] for n in fr}
    for name, b in fr.items():
        settle = dict(pre[name].query("state == 'expiry'")[["product", "mid"]].to_numpy())
        for prod, f in pre[name].query("state == 'live'").groupby("product"):
            w = f.tail(PRE_EXPIRY)  # by position: option_010's inferred τ is one too high
            x = b.merge(w[["product", "timestamp"]], on=["product", "timestamp"])
            buy, sell = (x.query("side == @s")["volume"].sum() for s in ("buy", "sell"))
            ramps = [int(np.sum(x.query("side == @s")["volume"].to_numpy() > RAMP)) for s in ("buy", "sell")]
            st = settle.get(prod, np.nan)
            right = (buy > sell) == (st == 100)
            fv0 = w["fv"].iloc[0]
            fv_right[name].append((fv0 > 50) == (st == 100))
            if sum(ramps):
                large[name].append(right)
            flow.append(
                f"| {prod} | {name} | {buy:g} | {sell:g} | {buy - sell:+g} | {ramps[0]} / {ramps[1]} | {st:g} "
                f"| {'yes' if right else 'no'} | {fv0:.1f} | {'yes' if fv_right[name][-1] else 'no'} |"
            )
    lg = [x for n in fr for x in large[n]]
    flow += [
        "",
        f"Council §1.2, large one-sided Option Bot flow ~35 ticks before Expiry right in 3 of 6: "
        f"{v3(len(lg) == 6 and sum(lg) == 3, 1 / 3 <= sum(lg) / max(len(lg), 1) <= 2 / 3)} over both Halves "
        f"({sum(lg)} right of {len(lg)} windows with a ramp). Per Half: "
        + "; ".join(
            f"{n} {sum(large[n])} right of {len(large[n])} with a ramp, Fair value right in {sum(fv_right[n])} "
            f"of {len(fv_right[n])}"
            for n in fr
        )
        + ". Too few Options a Half to test.",
        "",
    ]
    return rule + qty + pred + edge + flow


LEVELS = ("Penny", "Skip-1", "Skip-2", "Clear-1", "Clear-2")
_AT = (0, 1, 2, 1, 2)  # the book level each Level choice Quotes one tick inside
_TAKEN = (0, 0, 0, 1, 2)  # book levels taken first
_S, _B = np.divmod(np.arange(len(LEVELS) ** 2), len(LEVELS))  # pair index -> (sell-side, buy-side) Level choice


def _side(t: pd.DataFrame, sell: bool, q: np.ndarray) -> dict[str, np.ndarray]:
    """One side of our Quotes per tick (rows) and Level choice (columns). sell: our sell Quote, filled by the Bot
    BUY of q Lots at the opposite L3 unless perturbed (below). edge = Edge per Lot of the Quote against
    ref; avail = Lots the Bot leaves after the book's untaken volume at our price or better; take_n / take_e = Lots
    and Edge of the levels taken first (Clear-k). A Quote that would cross the other side's L1 is not placed:
    avail 0. If t has a `guard` column (idea 28), a Quote whose Edge per Lot is below -guard is not placed either.
    If t has `reach_buy` / `reach_sell` (story 53: the Bot's price is the opposite level k, not L3), a Quote priced
    beyond that Bot's price gets no Fill."""
    own, opp, s = ("ask", "bid", 1) if sell else ("bid", "ask", -1)
    px = t[[f"{own}_price_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float)
    vol = t[[f"{own}_volume_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float)
    ref = t["ref"].to_numpy(dtype=float)[:, None]
    price = px[:, _AT] - s
    ahead = np.stack(
        [(vol * (s * (px - price[:, [j]]) <= 0) * (np.arange(3) >= _TAKEN[j])).sum(axis=1) for j in range(len(LEVELS))],
        axis=1,
    )
    zero = np.zeros((len(t), 1))
    cum_n, cum_e = np.c_[zero, vol.cumsum(axis=1)], np.c_[zero, (vol * s * (ref - px)).cumsum(axis=1)]
    crosses = s * (price - t[f"{opp}_price_1"].to_numpy(dtype=float)[:, None]) <= 0
    edge = s * (price - ref)
    if "guard" in t:
        crosses |= edge < -t["guard"].to_numpy(dtype=float)[:, None]
    if f"reach_{'buy' if sell else 'sell'}" in t:
        crosses |= s * (price - _bot_price(t, sell)[:, None]) > 0
    avail = np.where(crosses, 0, np.maximum(np.nan_to_num(q)[:, None] - ahead, 0))
    return dict(edge=edge, avail=avail, take_n=cum_n[:, _TAKEN], take_e=cum_e[:, _TAKEN])


def _bot_price(t: pd.DataFrame, sell: bool) -> np.ndarray:
    """The price of the Bot that fills our sell (its BUY: ask k) or buy Quote (its SELL: bid k), k = reach_buy /
    reach_sell where t has it, else L3 (this seed's rule)."""
    own, side = ("ask", "buy") if sell else ("bid", "sell")
    px = t[[f"{own}_price_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float)
    k = t[f"reach_{side}"].to_numpy(dtype=int) if f"reach_{side}" in t else np.full(len(t), 3)
    return px[np.arange(len(t)), k - 1]


def _pairs(t: pd.DataFrame, q_buy: np.ndarray, q_sell: np.ndarray) -> dict[str, np.ndarray]:
    """Per tick and pair of Level choices (sell side, buy side): both sides' arrays, suffix _s / _b."""
    s, b = _side(t, True, q_buy), _side(t, False, q_sell)
    return {f"{k}_s": v[:, _S] for k, v in s.items()} | {f"{k}_b": v[:, _B] for k, v in b.items()}


def _takes_fit(p, tb, ts, limit: int, oversized: bool, order: str = "either"):
    """Clear's Takes fit within the limit when listed in `order` (buys first, sells first, or either); without
    oversized orders each side's Takes must also fit the room at submission.
    shortcut: Clear-k takes its levels whole or not at all, so a Clear the limit would clip is missing (the FC is
    low by that); model partial Takes if a Trader ever Clears near the limit."""
    buys = (p + tb <= limit) & (p + tb - ts >= -limit)
    sells = (p - ts >= -limit) & (p - ts + tb <= limit)
    ok = {"buys first": buys, "sells first": sells, "either": buys | sells}[order]
    return ok if oversized else ok & (tb <= limit - p) & (ts <= limit + p)


def _step(c: dict, i: int, p: int, limit: int, oversized: bool, quote_s, quote_b) -> tuple[np.ndarray, ...]:
    """Every pair at tick i from Position p, each Quote sized to all the room it may use (0 where quote_* is False):
    our Takes, then the Bot BUY fills our sell Quote, then the Bot SELL our buy Quote, the limit checked Fill by
    Fill. Without oversized orders each side's orders together fit the room at submission. Returns (Edge of the sell
    side, Edge of the buy side, end Position, feasible)."""
    tb, ts = c["take_n_s"][i], c["take_n_b"][i]
    ok = _takes_fit(p, tb, ts, limit, oversized)
    p1 = p + tb - ts
    x = np.maximum(np.minimum(c["avail_s"][i], limit + (p1 if oversized else p - ts)), 0) * quote_s
    y = np.maximum(np.minimum(c["avail_b"][i], limit - (p1 - x if oversized else p + tb)), 0) * quote_b
    return c["take_e_s"][i] + x * c["edge_s"][i], c["take_e_b"][i] + y * c["edge_b"][i], p1 - x + y, ok


def _options(t: pd.DataFrame) -> list[pd.DataFrame]:
    """One frame per Option life (a Position never carries from one Option to the next)."""
    return [g for _, g in t.groupby("product", sort=False)] if "product" in t else [t]


def ceiling(t: pd.DataFrame) -> float:
    """Story 32's Ceiling: every Bot Lot filled at the Bot's own price (`_bot_price`: the opposite L3 unless perturbed)
    with positive Edge against ref; no limit, no book priority. Unlike the Glossary's Ceiling it leaves out book
    Takes (ticket 10)."""
    ref = t["ref"].to_numpy(dtype=float)
    up = np.nan_to_num(t["q_buy"].to_numpy(dtype=float)) * (_bot_price(t, True) - ref)
    down = np.nan_to_num(t["q_sell"].to_numpy(dtype=float)) * (ref - _bot_price(t, False))
    return float(np.maximum(up, 0).sum() + np.maximum(down, 0).sum())


def fixed_rule(t: pd.DataFrame, rule: str, limit: int, oversized: bool = True, positions: list | None = None) -> float:
    """Edge of one Level choice on both sides every tick, each Quote sized to its room, from flat at each listing.
    Where Clear-k's Takes don't fit the limit it Quotes as Skip-k; where the Quote would cross, no Quote.
    positions: if given, gets the end-of-tick Position of every tick appended."""
    j = LEVELS.index(rule)
    total = 0.0
    for g in _options(t):
        c, p = _pairs(g, g["q_buy"].to_numpy(dtype=float), g["q_sell"].to_numpy(dtype=float)), 0
        for i in range(len(g)):
            es, eb, end, ok = _step(c, i, p, limit, oversized, True, True)
            same = len(LEVELS) + 1  # pair (k, k) is k * same
            k = next((k * same for k in (j, j - 2 if j >= 3 else j) if ok[k * same]), None)
            if k is not None:
                total, p = total + es[k] + eb[k], int(end[k])
            if positions is not None:
                positions.append(p)
    return total


def _rewards(c: dict, i: int, pv: np.ndarray, limit: int, oversized: bool, order: str) -> tuple[np.ndarray, ...]:
    """Best Edge of each pair at tick i from start Position p (axis 1) to end Position p' (axis 2), sizes free; -inf
    where p' can't be reached. For a given p' the Lots sold x fix the Lots bought (p' - p1 + x), so Edge is linear in
    x: the largest feasible x if the two sides' Edges sum above 0, else the smallest. Returns (Edge, x)."""
    p, pp = pv[None, :, None], pv[None, None, :]
    g = {k: v[i][:, None, None] for k, v in c.items()}
    p1 = p + g["take_n_s"] - g["take_n_b"]
    xmax = np.minimum(g["avail_s"], limit + (p1 if oversized else p - g["take_n_b"]))
    yc = g["avail_b"] if oversized else np.minimum(g["avail_b"], limit - p - g["take_n_s"])
    lo, hi = np.maximum(0, p1 - pp), np.minimum(xmax, yc + p1 - pp)
    ok = _takes_fit(p, g["take_n_s"], g["take_n_b"], limit, oversized, order) & (lo <= hi)
    x = np.where(g["edge_s"] + g["edge_b"] > 0, hi, lo)
    edge = g["take_e_s"] + g["take_e_b"] + x * g["edge_s"] + (pp - p1 + x) * g["edge_b"]
    return np.where(ok, edge, -np.inf), x


def _reset_cost(g: pd.DataFrame, i: int, pv: np.ndarray) -> np.ndarray:
    """Edge of moving from p (rows) to q (columns) by Taking L1 at the start of the tick: buy at the L1 ask or sell
    at the L1 bid, at most the level's volume; -inf beyond it."""
    r = g.iloc[i]
    d = pv[None, :] - pv[:, None]
    cost = np.where(d > 0, d * (r["ref"] - r["ask_price_1"]), -d * (r["bid_price_1"] - r["ref"]))
    return np.where((d <= r["ask_volume_1"]) & (-d <= r["bid_volume_1"]), cost, -np.inf)


def feasible_ceiling(
    t: pd.DataFrame, limit: int, oversized: bool = True, reset: bool = False, order: str = "either"
) -> dict:
    """The most Edge any per-tick, per-side Level choice and sizing could earn with Bot quantity known: backward
    induction over the Position on each Option's ticks from flat at listing, Takes, Bot BUY before Bot SELL and the
    limit Fill by Fill as in `_step`. reset: also allow start-of-tick Takes at L1 to move the Position first.
    order: the order Clear's Takes are listed in ("either": whichever fits).
    shortcut: reset Takes don't remove the L1 volume they take, so a Clear may take it again and Skip-1 sees less
    ahead: an upper bound for idea 19; model the shared L1 if a Trader ever resets with Takes.
    Risk controls (ticket 10), optional columns of t: `cap` (the end-of-tick Position must stay within +-cap) and
    `flat` (where True, the end-of-tick Position must lie between 0 and the start Position).
    shortcut: flat allows both sides to Quote as long as the net moves toward 0, a little looser than Quoting only
    the reducing side; model it per side if flatten ever comes close to the keep rule.

    Returns edge; by_level (2 x 5: sell side, buy side by Level choice, Clear's Take Edge included); reset_edge;
    start (start-of-tick Positions on the path); myopic (per start Position, the sum over ticks of the best
    single-tick Edge from it, sizes free); free (the sum over ticks of the best single-tick Edge from the best start
    Position: a free reset every tick, an upper bound on the FC); end (end-of-tick Positions on the path)."""
    n, pv = 2 * limit + 1, np.arange(-limit, limit + 1)
    out: dict[str, Any] = dict(edge=0.0, by_level=np.zeros((2, len(LEVELS))), reset_edge=0.0,
                               start=[], end=[], myopic=np.zeros(n), free=0.0)  # fmt: skip
    for g in _options(t):
        c = _pairs(g, g["q_buy"].to_numpy(dtype=float), g["q_sell"].to_numpy(dtype=float))
        cap = g["cap"].to_numpy(dtype=float) if "cap" in g else np.full(len(g), np.inf)
        flat = g["flat"].to_numpy(dtype=bool) if "flat" in g else np.zeros(len(g), bool)
        p0, p1 = pv[:, None], pv[None, :]
        choice, xs, moves = np.zeros((len(g), n), int), np.zeros((len(g), n)), np.zeros((len(g), n), int)
        v = np.zeros(n)
        for i in reversed(range(len(g))):
            r, x = _rewards(c, i, pv, limit, oversized, order)
            ok = (np.abs(p1) <= cap[i]) & (~flat[i] | ((p1 >= np.minimum(p0, 0)) & (p1 <= np.maximum(p0, 0))))
            r = np.where(ok[None], r, -np.inf)
            vs = np.where(np.abs(pv) <= cap[i], v, -np.inf)  # staying put must respect the cap too
            both = (r + v).transpose(1, 0, 2).reshape(n, -1)
            k = both.argmax(axis=1)
            w = both[np.arange(n), k]
            stay = vs >= w  # no order at all: Position unchanged
            choice[i] = np.where(stay, -1, k)
            xs[i] = x.transpose(1, 0, 2).reshape(n, -1)[np.arange(n), k]
            w = np.maximum(w, vs)
            one = np.maximum(r.max(axis=(0, 2)), 0)
            out["myopic"] += one
            out["free"] += one.max()
            if reset:
                m = _reset_cost(g, i, pv) + w[None, :]
                moves[i] = m.argmax(axis=1)
                w = m.max(axis=1)
            v = w
        p = limit  # index of Position 0
        for i in range(len(g)):
            out["start"].append(p - limit)
            if reset:
                q = moves[i, p]
                out["reset_edge"] += _reset_cost(g, i, pv)[p, q]
                p = q
            if choice[i, p] < 0:
                out["end"].append(p - limit)
                continue
            k, q = divmod(choice[i, p], n)
            x = xs[i, p]
            p1 = p - limit + c["take_n_s"][i, k] - c["take_n_b"][i, k]
            sell = c["take_e_s"][i, k] + x * c["edge_s"][i, k]
            buy = c["take_e_b"][i, k] + (q - limit - p1 + x) * c["edge_b"][i, k]
            out["by_level"][0, _S[k]] += sell
            out["by_level"][1, _B[k]] += buy
            p = q
            out["end"].append(p - limit)
    out["edge"] = float(out["by_level"].sum() + out["reset_edge"])
    return out


def greedy_floor(t: pd.DataFrame, limit: int, oversized: bool = True, decide: str = "ref") -> float:
    """Edge of the greedy causal floor: each tick, the pair with the most expected Edge this tick, from the causal
    Bot quantity estimates qhat_buy / qhat_sell; a side Quotes (sized to its room) only where its Edge per Lot is
    positive. Penny on both sides until there is an estimate. Fills use the true Bot quantity. decide: the column
    the choice measures Edge against (idea 34: "mid" chooses without Fair value); Edge is always against ref."""
    total = 0.0
    for g in _options(t):
        hb, hs = g["qhat_buy"].to_numpy(dtype=float), g["qhat_sell"].to_numpy(dtype=float)
        est = _pairs(g.assign(ref=g[decide]), hb, hs)
        real = _pairs(g, g["q_buy"].to_numpy(dtype=float), g["q_sell"].to_numpy(dtype=float))
        p = 0
        for i in range(len(g)):
            qs, qb = est["edge_s"][i] > 0, est["edge_b"][i] > 0
            es, eb, _, ok = _step(est, i, p, limit, oversized, qs, qb)
            val = np.where(ok, es + eb, -np.inf)
            if np.isnan(hb[i]) or np.isnan(hs[i]):
                val[1:] = -np.inf  # pair 0 = Penny on both sides
            k = int(val.argmax())
            if val[k] < 0:
                continue
            es, eb, end, _ = _step(real, i, p, limit, oversized, qs, qb)
            total, p = total + es[k] + eb[k], int(end[k])
    return total


def take_ceiling(t: pd.DataFrame, limit: int | None = None, value: str = "ref") -> float:
    """Story 41's Take Ceiling: every book Lot priced through ref (an ask below it or a bid above it), each worth
    |ref - price|, on each tick (the book reloads, so ticks are independent). With a limit: backward induction over
    the Position from flat at each listing, holding free (Edge against ref, which a Position does not change).
    value: the column the chosen Lots are valued against (e.g. Settlement, for what they realised); the Lots are
    always chosen by Edge against ref."""
    total = 0.0
    for g in _options(t):
        ref, val = (g[c].to_numpy(dtype=float)[:, None] for c in ("ref", value))
        ask, bid = (g[[f"{s}_price_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float) for s in ("ask", "bid"))
        av, bv = (g[[f"{s}_volume_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float) for s in ("ask", "bid"))
        buy, sell = np.where(ask < ref, av, 0), np.where(bid > ref, bv, 0)  # mispriced Lots per level, best first
        if limit is None:
            total += float((buy * (val - ask)).sum() + (sell * (bid - val)).sum())
            continue
        pv, ks = np.arange(-limit, limit + 1), np.arange(2 * limit + 1)
        d = pv[None, :] - pv[:, None]  # Lots bought moving from p (rows) to p' (columns)

        v, move = np.zeros(len(pv)), np.zeros((len(g), len(pv)), int)
        worth = np.zeros((len(g), len(pv)))  # value (against `value`) of the move chosen from each p
        for i in reversed(range(len(g))):  # the Lots are chosen by Edge against ref, never by value (no hindsight)
            got = {c: np.zeros(d.shape) for c in ("ref", "val")}
            for lots, px, sgn in ((buy[i], ask[i], 1), (sell[i], bid[i], -1)):
                # the first k mispriced Lots, walking the levels best first (as `take`); -inf past them all
                n = np.diff(np.minimum(np.cumsum(lots)[None, :], ks[:, None]), axis=1, prepend=0)
                for c, x in (("ref", ref), ("val", val)):
                    gain = np.where(ks <= lots.sum(), n @ (sgn * (x[i, 0] - px)), -np.inf)
                    got[c] = np.where(sgn * d > 0, gain[np.abs(d)], got[c])
            w = got["ref"] + v[None, :]
            move[i], v = w.argmax(axis=1), w.max(axis=1)
            worth[i] = got["val"][np.arange(len(pv)), move[i]]
        p = limit  # index of Position 0
        for i in range(len(g)):
            total += float(worth[i, p])
            p = move[i, p]
    return total


def inventory_pnl(end: np.ndarray, fv: np.ndarray, settle: float) -> tuple[float, float]:
    """One Option life: Inventory PnL of each end-of-tick Position over the next Fair value change, the last
    Position's to the Settlement, and its realised variance (the sum of those terms squared: Position-value
    variance, since Fair value is a martingale under its own model)."""
    terms = end * np.diff(np.r_[fv, settle])
    return float(terms.sum()), float((terms**2).sum())


def level_ticks(h: pd.DataFrame, bots: pd.DataFrame) -> pd.DataFrame:
    """Option Live ticks of a described Half that have a Fair value, in time order, with the book, Fair value (fv),
    Mid, Bot quantities (q_buy, q_sell; 0 where a side has no order) and their causal running means pooled over the
    Half's Options so far (qhat_*: what a Trader can know; NaN on the Half's first Live tick)."""
    fv = fair_value_frame(h).query("state == 'live'").dropna(subset=["fv"])[["product", "timestamp", "fv"]]
    q = bot_sides(bots).pivot_table(index=["product", "timestamp"], columns="side", values="volume").reset_index()
    t = fv.merge(h[["product", "timestamp", "mid", *PRICES, *VOLUMES]], on=["product", "timestamp"])
    t = t.merge(q, on=["product", "timestamp"], how="left").sort_values("timestamp", ignore_index=True)
    t = t.rename(columns={"buy": "q_buy", "sell": "q_sell"}).fillna({"q_buy": 0, "q_sell": 0})
    for side in ("buy", "sell"):
        t[f"qhat_{side}"] = causal_estimates(t[f"q_{side}"].to_numpy(dtype=float))[1]
    return t


RULES = ("Penny", "Skip-1", "Clear-1", "Clear-2")
LIMITS = (80, 40)
COUNCIL_LEVELS = {  # council §4 PnL at limit 80 (in-sample / held-out where given), shown beside, not reproduced
    1: "3,233,410 (1,576,576 / 1,655,862); 1,974,683 at 40", 3: "2,394,520", 4: "2,741,926 (one build)",
    5: "about 2.4-2.8M", 7: "4,360,049 (2.096M / 2.262M)", 16: "+47-50k at 80; 1.97M -> 3.21M at 40",
}  # fmt: skip


def level_section(halves: dict[str, pd.DataFrame], bots: pd.DataFrame) -> list[str]:
    """Stories 32-40: per Option and Half, at limit 80 and 40, against Fair value and Mid: Ceiling, Feasible
    Ceiling (with and without oversized orders), greedy causal floor, fixed rules, the Feasible Ceiling by Level
    choice, start-of-tick Position and Takes. Each Option is its own product: from flat at listing."""
    rows, fcs = [], {}
    for name, h in halves.items():
        t = level_ticks(h, bots)
        for prod, g in [*t.groupby("product"), ("pooled", t)]:
            for ref in ("fv", "mid"):
                g = g.assign(ref=g[ref])
                for lim in LIMITS:
                    r = dict(option=prod, half=name, ref=ref, limit=lim, ticks=len(g), ceiling=ceiling(g))
                    for os in (True, False):
                        sfx = "" if os else " w/o"
                        if (ref == "fv" or os) and prod != "pooled":
                            fcs[name, prod, ref, lim, os] = [feasible_ceiling(g, lim, os)]
                        elif ref == "fv" or os:  # pooled: the Options' own FCs (each starts flat)
                            fcs[name, prod, ref, lim, os] = [
                                fcs[name, p, ref, lim, os][0] for p in sorted(set(g["product"]))
                            ]
                        if ref == "fv" or os:
                            r["FC" + sfx] = sum(x["edge"] for x in fcs[name, prod, ref, lim, os])
                        r["greedy" + sfx] = greedy_floor(g, lim, os)
                        for rule in RULES:
                            r[rule + sfx] = fixed_rule(g, rule, lim, os)
                    rows.append(r)
    res = pd.DataFrame(rows)

    def f(v):
        return "-" if pd.isna(v) else f"{v:,.0f}"

    def pct(a, b):
        return "-" if pd.isna(a) or pd.isna(b) or b == 0 else f"{100 * a / b:.1f}%"

    lines = [
        "### Option Level-choice Ceilings (ticket 06)",
        "",
        "Edge in price units x Lots against the reference (Fair value at t, or the Option's Mid), Live ticks with a "
        "Fair value only (each Half's first ~20 ticks have none). Each Option starts flat at listing; its Position "
        "never carries to the next. Ceiling: every Bot Lot at the Bot's own price (the opposite L3) with positive "
        "Edge, no limit or priority (story 32; book Takes are ticket 10's Take Ceiling). Rows with ref = mid measure "
        "the same quantities against the Option's Mid instead of Fair value. "
        "Feasible Ceiling (FC): backward induction over the Position, per tick and side "
        "one Level choice among Penny, Skip-1, Skip-2, Clear-1, Clear-2 with any size, Bot quantity known, the "
        "book's untaken volume ahead at each price, Takes first (in whichever order fits), Bot BUY before Bot "
        "SELL, the limit Fill by Fill. Greedy: per tick the pair with the most expected Edge this tick from the "
        "causal running-mean Bot quantity (pooled over the Half's Options), a side Quoting only at positive Edge per "
        "Lot. Fixed rules: the same Level choice both sides every tick, sized to the room (Clear-k falls back to "
        "Skip-k where its Takes don't fit). Oversized orders (sized past the room at submission, clipped by the "
        "engine: mild rule risk) count in the headline columns; `w/o` keeps every side's orders within the room "
        "at submission. FC w/o is computed against Fair value only. capture = Edge / FC.",
        "",
        "| Option | Half | ref | limit | ticks | Ceiling | FC | FC w/o | greedy | greedy w/o | Penny | Penny w/o "
        "| Skip-1 | Clear-1 | Clear-2 | greedy capture | Penny capture | FC / Ceiling |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in res.to_dict("records"):
        lines.append(
            f"| {r['option']} | {r['half']} | {r['ref']} | {r['limit']} | {r['ticks']} | {f(r['ceiling'])} "
            f"| {f(r.get('FC'))} | {f(r.get('FC w/o'))} | {f(r['greedy'])} | {f(r['greedy w/o'])} | {f(r['Penny'])} "
            f"| {f(r['Penny w/o'])} | {f(r['Skip-1'])} | {f(r['Clear-1'])} | {f(r['Clear-2'])} "
            f"| {pct(r['greedy'], r.get('FC'))} | {pct(r['Penny'], r.get('FC'))} | {pct(r.get('FC'), r['ceiling'])} |"
        )
    lines += [
        "",
        "Fixed rules without oversized orders (Edge):",
        "",
        "| Half | ref | limit | Penny w/o | Skip-1 w/o | Clear-1 w/o | Clear-2 w/o |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in res.query("option == 'pooled'").to_dict("records"):
        lines.append(
            f"| {r['half']} | {r['ref']} | {r['limit']} | " + " | ".join(f(r[k + " w/o"]) for k in RULES) + " |"
        )

    # 36: FC by Level choice (pooled over Options)
    lines += [
        "",
        "Feasible Ceiling by Level choice used (pooled, oversized orders allowed): Edge of each side's Quote plus "
        "its own Clear Takes; share of the FC.",
        "",
        "| Half | ref | limit | side | " + " | ".join(LEVELS) + " |",
        "|---|---|---|---|" + "---|" * len(LEVELS),
    ]
    split = {}
    for name in halves:
        for ref in ("fv", "mid"):
            for lim in LIMITS:
                parts = fcs[name, "pooled", ref, lim, True]
                by = np.sum([p["by_level"] for p in parts], axis=0)
                split[name, ref, lim] = by
                tot = by.sum()
                for i, side in enumerate(("sell", "buy")):
                    cells = " | ".join(f"{f(v)} ({100 * v / tot:.1f}%)" for v in by[i])
                    lines.append(f"| {name} | {ref} | {lim} | {side} | {cells} |")

    # 38 and 21: start-of-tick Position, reset Takes, Take order (Fair value, oversized)
    lines += [
        "",
        "Start-of-tick Position (Fair value, oversized orders allowed). myopic(p) = the sum over ticks of the best "
        "one-tick Edge from start Position p, as if the Position were reset to p for free every tick; free reset = "
        "the same from the best p of each tick, an upper bound on any start-of-tick Position policy. FC with reset "
        "= the FC when the Trader may also Take at L1 at the start of each tick to move its Position (an upper "
        "bound: those Takes don't remove the L1 volume they take, so a Clear or Skip-1 may count it again). "
        "FC buys / sells first: Clear's "
        "Takes always listed in that order, against the FC's choice of order each tick (idea 21).",
        "",
        "| Half | limit | FC | free reset | best constant p | myopic(best p) | myopic(0) "
        "| FC path start p mean / p10 / p50 / p90 | FC with reset | reset Take Edge | FC buys first | FC sells first |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    start = {}
    for name, h in halves.items():
        t = level_ticks(h, bots).assign(ref=lambda d: d["fv"])
        opts = [g for _, g in t.groupby("product")]
        for lim in LIMITS:
            parts = fcs[name, "pooled", "fv", lim, True]
            my = np.sum([p["myopic"] for p in parts], axis=0)
            st = np.concatenate([p["start"] for p in parts])
            rs = [feasible_ceiling(g, lim, reset=True) for g in opts]
            x = dict(
                fc=sum(p["edge"] for p in parts), free=sum(p["free"] for p in parts), best=int(my.argmax()) - lim,
                my_best=my.max(), my0=my[lim], mean=st.mean(), reset=sum(p["edge"] for p in rs),
                reset_take=sum(p["reset_edge"] for p in rs),
                buys=sum(feasible_ceiling(g, lim, order="buys first")["edge"] for g in opts),
                sells=sum(feasible_ceiling(g, lim, order="sells first")["edge"] for g in opts),
            )  # fmt: skip
            start[name, lim] = x
            lines.append(
                f"| {name} | {lim} | {f(x['fc'])} | {f(x['free'])} | {x['best']:+d} | {f(x['my_best'])} "
                f"| {f(x['my0'])} | {x['mean']:+.1f} / "
                + " / ".join(f"{v:+.0f}" for v in np.percentile(st, (10, 50, 90)))
                + f" | {f(x['reset'])} | {f(x['reset_take'])} | {f(x['buys'])} | {f(x['sells'])} |"
            )

    # ideas 1-7, 16-19, 21, 25, 27 for the verdict table
    P = res.query("option == 'pooled'").set_index(["half", "ref", "limit"])
    hv = list(halves)

    def both(col, ref="fv", lim=80):
        return " / ".join(f(P.loc[(n, ref, lim), col]) for n in hv)

    def cap(col, ref="fv", lim=80):
        return " / ".join(pct(P.loc[(n, ref, lim), col], P.loc[(n, ref, lim), "FC"]) for n in hv)

    def lvl(i, lim=80):
        return " / ".join(f(split[n, "fv", lim][:, i].sum()) for n in hv)

    lines += [
        "",
        "Ideas for the verdict table (in-sample / held-out, against Fair value, limit 80 unless stated; council "
        "figures are PnL from their own Traders, shown beside, not reproduced):",
        "",
        f"- 1 Penny: Edge {both('Penny')} ({cap('Penny')} of FC); at 40 {both('Penny', lim=40)}. Council "
        f"{COUNCIL_LEVELS[1]}.",
        f"- 2 Penny upper bound ~3.3M: the fixed Penny rule over the round is {both('Penny')}; the no-limit Ceiling "
        f"{both('ceiling')}.",
        f"- 3 Skip-1 fixed: {both('Skip-1')} ({cap('Skip-1')}); at 40 {both('Skip-1', lim=40)}. Within the FC "
        f"Skip-1 carries {lvl(1)}. Council {COUNCIL_LEVELS[3]}.",
        f"- 4 Clear-1 fixed: {both('Clear-1')} ({cap('Clear-1')}); at 40 {both('Clear-1', lim=40)}. Within the FC "
        f"Clear-1 carries {lvl(3)}. Council {COUNCIL_LEVELS[4]}.",
        f"- 5 Clear-2 fixed: {both('Clear-2')} ({cap('Clear-2')}); at 40 {both('Clear-2', lim=40)}. Council "
        f"{COUNCIL_LEVELS[5]}.",
        f"- 6 clearing to L3 (Clear-2) inside the FC: {lvl(4)}; Skip-2 {lvl(2)}.",
        f"- 7 per-tick Level choice: FC {both('FC')}, at 40 {both('FC', lim=40)}; greedy causal floor "
        f"{both('greedy')} ({cap('greedy')}), at 40 {both('greedy', lim=40)} ({cap('greedy', lim=40)}). Knowing "
        "Bot quantity (FC - greedy) is worth "
        + " / ".join(f(P.loc[(n, "fv", 80), "FC"] - P.loc[(n, "fv", 80), "greedy"]) for n in hv)
        + f" (council ~0.3M). Council {COUNCIL_LEVELS[7]}.",
        "- 16, 17, 24 oversized orders (buy sized past the room, sell to L + Position), mild rule risk: FC "
        + "; ".join(f"at {lim} {both('FC', lim=lim)} with, {both('FC w/o', lim=lim)} without" for lim in LIMITS)
        + "; Penny "
        + "; ".join(f"at {lim} {both('Penny', lim=lim)} with, {both('Penny w/o', lim=lim)} without" for lim in LIMITS)
        + f". Council {COUNCIL_LEVELS[16]}.",
        "- 18 start each tick long: best constant start Position "
        + " / ".join(f"{start[n, 80]['best']:+d}" for n in hv)
        + " at 80, "
        + " / ".join(f"{start[n, 40]['best']:+d}" for n in hv)
        + " at 40; the FC path already starts ticks at a mean "
        + " / ".join(f"{start[n, 80]['mean']:+.1f}" for n in hv)
        + " at 80. A free reset to the best start Position every tick bounds what any start-of-tick Position "
        "policy can add over the FC: "
        + "; ".join(
            f"at {lim} " + " / ".join(f(start[n, lim]["free"] - start[n, lim]["fc"]) for n in hv) for lim in LIMITS
        )
        + ".",
        "- 19 start-of-tick Takes to reset the Position: FC with reset - FC = "
        + "; ".join(
            f"at {lim} " + " / ".join(f(start[n, lim]["reset"] - start[n, lim]["fc"]) for n in hv) for lim in LIMITS
        )
        + " (the reset Takes themselves cost "
        + " / ".join(f(start[n, 80]["reset_take"]) for n in hv)
        + " at 80).",
        "- 21 choosing the Take order each tick, against the better fixed order: "
        + "; ".join(
            f"at {lim} "
            + " / ".join(f(start[n, lim]["fc"] - max(start[n, lim]["buys"], start[n, lim]["sells"])) for n in hv)
            for lim in LIMITS
        )
        + "; buys first always costs "
        + "; ".join(
            f"at {lim} " + " / ".join(f(start[n, lim]["fc"] - start[n, lim]["buys"]) for n in hv) for lim in LIMITS
        )
        + ".",
        "- 25 the limit scales capture: FC at 40 / 80 = "
        + " / ".join(pct(P.loc[(n, "fv", 40), "FC"], P.loc[(n, "fv", 80), "FC"]) for n in hv)
        + " with oversized orders, "
        + " / ".join(pct(P.loc[(n, "fv", 40), "FC w/o"], P.loc[(n, "fv", 80), "FC w/o"]) for n in hv)
        + " without.",
        f"- 27 Fair value vs Mid as the reference: Ceiling {both('ceiling')} vs Fair value, {both('ceiling', 'mid')} "
        f"vs Mid; FC {both('FC')} vs {both('FC', 'mid')}; Penny {both('Penny')} vs {both('Penny', 'mid')}. The "
        "council's negative result is about quoting around Fair value in a Trader, not about how Edge is measured.",
        "",
    ]
    return lines


def spot_ticks(h: pd.DataFrame, bots: pd.DataFrame) -> pd.DataFrame:
    """Spot ticks of a described Half in time order with the book, Mid (also ref: Spot has no Fair value, ticket 07
    measures its Edge against Mid) and Bot quantities q_buy / q_sell (0 where a side has no order)."""
    q = bot_sides(bots).query("product == @SPOT").pivot_table(index="timestamp", columns="side", values="volume")
    t = h.query("product == @SPOT")[["product", "timestamp", "mid", "dmid", *PRICES, *VOLUMES]]
    t = t.merge(q.reset_index(), on="timestamp", how="left").rename(columns={"buy": "q_buy", "sell": "q_sell"})
    return (
        t.fillna({"q_buy": 0, "q_sell": 0}).sort_values("timestamp", ignore_index=True).assign(ref=lambda d: d["mid"])
    )


def find_bursts(t: pd.DataFrame) -> list[dict]:
    """Bursts: runs of at least BURST_MIN consecutive ticks with a Bot order above BURST Lots on one side. side is the
    Bot's (buy: a Bot BUY Burst); start / end are ticks; i0 / i1 the row slice."""
    tick, out = (t["timestamp"] // TICK).to_numpy(), []
    for side in ("buy", "sell"):
        q = t[f"q_{side}"].to_numpy(dtype=float)
        edges = np.flatnonzero(np.diff(np.r_[0, (q > BURST).astype(int), 0]))
        for a, b in zip(edges[::2], edges[1::2], strict=True):
            if b - a >= BURST_MIN:
                out.append(dict(side=side, start=int(tick[a]), end=int(tick[b - 1]), lots=q[a:b].astype(int).tolist(),
                                i0=int(a), i1=int(b)))  # fmt: skip
    return sorted(out, key=lambda b: b["start"])


def probe_fills(t: pd.DataFrame, offset: int = PROBE) -> dict[str, np.ndarray]:
    """Per Bot side, the Lots it leaves at our Quote `offset` outside L1 (a sell at ask 1 + offset for the Bot BUY, a
    buy at bid 1 - offset for the Bot SELL) after the book's volume at that price or better; 0 where the Bot's price
    (the opposite L3, ticket 05) doesn't reach it."""
    out = {}
    for side, own, s in (("buy", "ask", 1), ("sell", "bid", -1)):
        px = t[[f"{own}_price_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float)
        vol = t[[f"{own}_volume_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float)
        price = px[:, 0] + s * offset
        ahead = (vol * (s * (px - price[:, None]) <= 0)).sum(axis=1)
        reach = s * (px[:, 2] - price) >= 0
        out[side] = np.where(reach, np.maximum(t[f"q_{side}"].to_numpy(dtype=float) - ahead, 0), 0)
    return out


def detect(t: pd.DataFrame, offset: int = PROBE) -> tuple[list[dict], list[tuple[str, int]]]:
    """Bursts with the probe's first fill tick inside each (None if it never fills), delay (ticks from the start) and
    fill_lots; and the false triggers (side, tick): probe fills outside every Burst of that side. The Trader sees a
    fill on the tick after it."""
    found, fills, tick = find_bursts(t), probe_fills(t, offset), (t["timestamp"] // TICK).to_numpy()
    false = []
    for side in ("buy", "sell"):
        inside = np.zeros(len(t), bool)
        for b in (b for b in found if b["side"] == side):
            inside[b["i0"] : b["i1"]] = True
        false += [(side, int(k)) for k in tick[(fills[side] > 0) & ~inside]]
    for b in found:
        f = fills[b["side"]][b["i0"] : b["i1"]]
        hit = np.flatnonzero(f > 0)
        b["first_fill"] = int(tick[b["i0"] + hit[0]]) if len(hit) else None
        b["delay"] = b["first_fill"] - b["start"] if len(hit) else None
        b["fill_lots"] = float(f.sum())
    return found, sorted(false, key=lambda x: x[1])


def burst_ceiling(w: pd.DataFrame, limit: int) -> float:
    """Directional Ceiling on a window: perfect foresight within the limit, trading at the L1 ask / bid (no depth)
    from flat and back to flat by the window's last tick. Positions -limit, 0, +limit only: with linear costs an
    optimal path needs no other. A loose bound, for scale."""
    pos = np.array([-limit, 0, limit], dtype=float)
    v = np.where(pos == 0, 0.0, -np.inf)  # best cash so far, per Position
    for ask, bid in w[["ask_price_1", "bid_price_1"]].to_numpy(dtype=float):
        d = pos[None, :] - pos[:, None]  # from (rows) to (columns)
        v = (v[:, None] - np.where(d > 0, d * ask, d * bid)).max(axis=0)
    return float(v[1])


RAMP_GAP = 2  # ticks: a ramp's orders dip back under RAMP for a tick now and then (959, 961, 963)


def find_ramps(b: pd.DataFrame) -> list[dict]:
    """Option Bot ramps: per product and side, the ticks with an order above RAMP Lots, joined across gaps of at most
    RAMP_GAP ticks. start / end are ticks; peak the largest order."""
    out = []
    for key, g in b.query("volume > @RAMP").sort_values("timestamp").groupby(["product", "side"]):
        prod, side = key  # type: ignore[misc]  # pandas types a list key's groups as Hashable
        tick, q = (g["timestamp"] // TICK).to_numpy(), g["volume"].to_numpy()
        cuts = np.flatnonzero(np.diff(tick) > RAMP_GAP) + 1
        for tk, qq in zip(np.split(tick, cuts), np.split(q, cuts), strict=True):
            out.append(dict(product=prod, side=side, start=int(tk[0]), end=int(tk[-1]), peak=int(qq.max())))
    return sorted(out, key=lambda r: r["start"])


def take(prices, volumes, n: int) -> tuple[float, float]:
    """Lots and cash to take n Lots walking the levels in order (as many as the levels hold)."""
    lots = np.diff(np.minimum(np.cumsum(volumes), n), prepend=0)
    return float(lots.sum()), float(lots @ np.asarray(prices, dtype=float))


SPOT_CAPS = (80, 40, 20, 10)  # idea 50: Penny with its Position capped (the cap is the limit fixed_rule sees)


def spot_level_section(halves: dict[str, pd.DataFrame], bots: pd.DataFrame, findings: Findings) -> list[str]:
    """Stories 45-49: Spot Ceilings (all ticks, and calm: Burst orders removed), Bursts, the move and directional
    Ceiling after each, probe detection, Penny's Inventory PnL, and calm book and Bot features against the next Mid
    change."""
    lines = [
        "### Spot: Ceilings, Bursts and detection (ticket 08)",
        "",
        f"Edge against Spot's Mid. Burst = at least {BURST_MIN} consecutive ticks with a Spot Bot order above {BURST} "
        "Lots on one side. calm = the same ticks with the Burst orders removed (quantity 0). Ceiling, FC and fixed "
        "rules as in the Option table (oversized orders allowed; the whole Half is one life from flat). They count "
        "Edge only, not Inventory PnL: Penny's (Position x next Mid change) is in the second table.",
        "",
        "| Half | flow | limit | Ceiling | FC | " + " | ".join(LEVELS) + " | Penny capture | FC by Level choice |",
        "|---|---|---|---|---|" + "---|" * len(LEVELS) + "---|---|",
    ]
    res: dict[str, dict] = {}
    for name, h in halves.items():
        t = spot_ticks(h, bots)
        found, false = detect(t)
        calm = t.copy()
        for b in found:
            calm.loc[b["i0"] : b["i1"] - 1, f"q_{b['side']}"] = 0
        r: dict[Any, Any] = {"t": t, "found": found, "false": false}
        ahead = np.r_[t[["ask_volume_1", "ask_volume_2"]].sum(axis=1), t[["bid_volume_1", "bid_volume_2"]].sum(axis=1)]
        r["ahead"] = (ahead.min(), np.median(ahead), ahead.max())
        r["calm_max"] = calm[["q_buy", "q_sell"]].to_numpy().max()
        res[name] = r
        for flow, g in (("all", t), ("calm", calm)):
            for lim in LIMITS:
                fc = feasible_ceiling(g, lim)
                rules = {k: fixed_rule(g, k, lim) for k in LEVELS}
                r[flow, lim] = dict(ceiling=ceiling(g), fc=fc["edge"], **rules)
                by = fc["by_level"].sum(axis=0)
                split = ", ".join(f"{k} {100 * v / fc['edge']:.0f}%" for k, v in zip(LEVELS, by, strict=True) if v)
                lines.append(
                    f"| {name} | {flow} | {lim} | {ceiling(g):,.0f} | {fc['edge']:,.0f} | "
                    + " | ".join(f"{v:,.0f}" for v in rules.values())
                    + f" | {100 * rules['Penny'] / fc['edge']:.1f}% | {split} |"
                )

    # Penny's Inventory PnL: Position held over each Mid change, split into Burst windows and jumps
    lines += [
        "",
        f"Penny with its Position capped (idea 50; cap 80 = plain Penny, idea 49). inventory = Inventory PnL, "
        f"the sum of end-of-tick Position x next Mid change; Burst windows = from a Burst's first tick to {POST} "
        "ticks after its last; jumps = Mid "
        f"changes above {JUMP_SDS} robust sds (as in Spot dynamics). PnL = Edge + inventory.",
        "",
        "| Half | cap | Edge | inventory | PnL | inventory in Burst windows | inventory on jumps "
        "| Edge on Burst ticks (from flat) "
        "| Position before each jump (tick: Position) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for name, r in res.items():
        t, found = r["t"], r["found"]
        dm = np.r_[np.diff(t["mid"].to_numpy(dtype=float)), 0.0]  # next Mid change; 0 after the Half's last tick
        jump = np.abs(dm) > JUMP_SDS * _robust_sd(t["dmid"].dropna().to_numpy(dtype=float))
        win = np.zeros(len(t), bool)
        for b in found:
            win[b["i0"] : b["i1"] + POST] = True
        r["penny"] = {}
        for cap in SPOT_CAPS:
            pos: list[int] = []
            edge = fixed_rule(t, "Penny", cap, positions=pos)
            p = np.array(pos, dtype=float)
            burst_edge = sum(fixed_rule(t.iloc[b["i0"] : b["i1"]], "Penny", cap) for b in found)  # from flat
            mark = p * dm  # Inventory PnL per tick
            r["penny"][cap] = dict(
                edge=edge, mark=mark.sum(), win=mark[win].sum(), jump=mark[jump].sum(), burst=burst_edge
            )
            lines.append(
                f"| {name} | {cap} | {edge:,.0f} | {mark.sum():+,.0f} | {edge + mark.sum():,.0f} "
                f"| {mark[win].sum():+,.0f} "
                f"| {mark[jump].sum():+,.0f} | {burst_edge:,.0f} | "
                + ", ".join(
                    f"{int(k)}: {int(v):+d}" for k, v in zip((t["timestamp"] // TICK)[jump], p[jump], strict=True)
                )
                + " |"
            )

    # Bursts: move after, directional Ceiling, detection
    lines += [
        "",
        f"Bursts. Mid move = Mid {POST} ticks after the last Burst tick minus Mid on the tick before the start; "
        "largest "
        f"change = the largest |Mid change| in the window (tick, size, ticks after the start). Probe = a Quote at ask "
        f"+ {PROBE} (Bot BUY Burst) or bid - {PROBE} (Bot SELL), behind L1 and L2: its first fill and Lots the Bot "
        f"leaves there over the Burst; Lots after the largest change = idea 55's sell into the continuing Burst (at "
        f"a3 - 1 where levels are 2 apart, as on every Spot tick here). Idea 55 Edge = the first `limit` of those "
        f"Lots (selling a long of the limit) x the probe's own price against Mid. The Trader sees a fill on the "
        f"next tick. "
        f"Directional Ceiling = perfect foresight within the limit (L1 prices, no depth, flat to flat) over the "
        f"window; after detection = the same from the tick after the first fill.",
        "",
        "| Half | side | start | length | Lots per tick | Mid move | largest change | probe first fill (delay) "
        "| probe Lots (after the largest change) | idea 55 Edge 80 / 40 | Ceiling 80 / 40 | after detection 80 / 40 "
        f"| Ceiling 80, window {WIDE} |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, r in res.items():
        t = r["t"]
        mid, dmid = t["mid"].to_numpy(dtype=float), t["dmid"].to_numpy(dtype=float)
        fills = probe_fills(t)
        own = {"buy": t["ask_price_1"].to_numpy(dtype=float) + PROBE - mid,
               "sell": mid - t["bid_price_1"].to_numpy(dtype=float) + PROBE}  # fmt: skip
        for b in r["found"]:
            i0, i1, j1 = b["i0"], b["i1"], min(b["i1"] + POST, len(t))
            k = i0 + int(np.nanargmax(np.abs(dmid[i0:j1])))
            f = fills[b["side"]][k:i1]
            after, e = f.sum(), own[b["side"]][k:i1]
            sell = [float((np.diff(np.minimum(np.cumsum(f), lim), prepend=0) * e).sum()) for lim in LIMITS]
            w = t.iloc[i0:j1]
            ff = None if b["first_fill"] is None else i0 + b["delay"] + 1
            det = [burst_ceiling(t.iloc[ff:j1], lim) if ff is not None and ff < j1 else 0.0 for lim in LIMITS]
            b |= dict(move=mid[j1 - 1] - mid[i0 - 1] if i0 else np.nan, big=dmid[k], big_at=k - i0,
                      ceil=[burst_ceiling(w, lim) for lim in LIMITS], det=det, after=after, sell=sell)  # fmt: skip
            lines.append(
                f"| {name} | {b['side']} | {b['start']} | {len(b['lots'])} | {', '.join(map(str, b['lots']))} "
                f"| {b['move']:+g} | {int(t['timestamp'].iloc[k] // TICK)}: {dmid[k]:+g} (+{k - i0}) "
                f"| {b['first_fill']} ({b['delay']}) | {b['fill_lots']:g} ({after:g}) "
                f"| {' / '.join(f'{v:,.0f}' for v in sell)} "
                f"| {' / '.join(f'{v:,.0f}' for v in b['ceil'])} | {' / '.join(f'{v:,.0f}' for v in det)} "
                f"| {burst_ceiling(t.iloc[i0 : i1 + WIDE], 80):,.0f} |"
            )
    lines += [
        "",
        "Probe false triggers (fills outside every Burst of that side): "
        + "; ".join(
            f"{n} {len(r['false'])}" + (f" ({', '.join(f'{s} {k}' for s, k in r['false'])})" if r["false"] else "")
            for n, r in res.items()
        )
        + ". Lots ahead of the probe (L1 + L2, per side) and the largest calm Bot order (outside Bursts): "
        + "; ".join(
            f"{n} ahead {r['ahead'][0]:g}-{r['ahead'][2]:g} (median {r['ahead'][1]:g}), calm Bot max {r['calm_max']:g}"
            for n, r in res.items()
        )
        + ".",
    ]

    # 49 / idea 60: calm features against the next Mid change
    lines += [
        "",
        "Outside Burst windows (every Burst tick and the next "
        f"{POST} dropped): correlation of each tick's book or Bot feature with the next Mid change (and its size). "
        "imbalance L1 = (bid vol 1 - ask vol 1) / (sum); imbalance 3 = the same over three levels; depth = all six "
        "volumes; Bot net = Bot buy - sell Lots (not visible to a Trader). t = corr x sqrt(n). Findings rows below.",
        "",
        "| Half | n | imbalance L1 | imbalance 3 | depth | Bot net | depth vs size | Bot total vs size |",
        "|---|---|---|---|---|---|---|---|",
    ]
    feats = {}
    for name, r in res.items():
        t = r["t"]
        nxt = np.r_[np.diff(t["mid"].to_numpy(dtype=float)), np.nan]
        keep = ~np.isnan(nxt)
        for b in r["found"]:
            keep[b["i0"] : b["i1"] + POST] = False
        bv = t[[f"bid_volume_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float)
        av = t[[f"ask_volume_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float)
        qb, qs = t["q_buy"].to_numpy(dtype=float), t["q_sell"].to_numpy(dtype=float)
        x = {
            "imbalance L1": ((bv[:, 0] - av[:, 0]) / (bv[:, 0] + av[:, 0]), nxt),
            "imbalance 3": ((bv.sum(1) - av.sum(1)) / (bv.sum(1) + av.sum(1)), nxt),
            "depth": (bv.sum(1) + av.sum(1), nxt),
            "Bot net": (qb - qs, nxt),
            "depth vs size": (bv.sum(1) + av.sum(1), np.abs(nxt)),
            "Bot total vs size": (qb + qs, np.abs(nxt)),
        }
        n = int(keep.sum())
        feats[name] = {k: (float(np.corrcoef(a[keep], y[keep])[0, 1]), n) for k, (a, y) in x.items()}
        lines.append(f"| {name} | {n} | " + " | ".join(f"{c:+.3f}" for c, _ in feats[name].values()) + " |")
    a, b = feats["in_sample"], feats["held_out"]
    for k in a:
        y = "size of next Mid change" if "size" in k else "next Mid change"
        findings.record(f"{SPOT} {y} vs {k} outside Bursts (corr)",
                        *((r[k][0], r[k][0] * np.sqrt(r[k][1])) for r in (a, b)))  # fmt: skip
    return lines + [""] + spot_ideas(res) + [""]


def spot_ideas(res: dict) -> list[str]:
    """Ideas 49-52, 55, 56, 58-60 for the verdict table, in-sample / held-out."""

    def both(fn):
        return " / ".join(fn(r) for r in res.values())

    def n(v):
        return f"{v:,.0f}"

    def sell(r, i):
        return sum(b["sell"][i] for b in r["found"])

    burst = [b for r in res.values() for b in r["found"]]
    return [
        "Ideas for the verdict table (in-sample / held-out; Edge against Mid at limit 80 unless stated):",
        "",
        f"- 49 Spot Penny: Edge {both(lambda r: n(r['penny'][80]['edge']))}, Inventory PnL "
        f"{both(lambda r: n(r['penny'][80]['mark']))}, PnL "
        f"{both(lambda r: n(r['penny'][80]['edge'] + r['penny'][80]['mark']))}"
        f"; Inventory PnL in Burst windows {both(lambda r: n(r['penny'][80]['win']))}. Council: 4k (24.6k / -21k).",
        "- 50 Penny with a Position cap, PnL at cap "
        + "; ".join(f"{c} {both(lambda r, c=c: n(r['penny'][c]['edge'] + r['penny'][c]['mark']))}" for c in SPOT_CAPS)
        + ". Council: 54-90k, noise.",
        f"- 51, 52 Burst detection: {len(burst)} Bursts, probe first fill on the Burst's first tick in "
        f"{sum(b['delay'] == 0 for b in burst)}, never in {sum(b['delay'] is None for b in burst)}; false triggers "
        f"{both(lambda r: str(len(r['false'])))}. Directional Ceiling summed over Bursts "
        + "; ".join(
            f"at {lim} {both(lambda r, i=i: n(sum(b['ceil'][i] for b in r['found'])))} (after detection "
            f"{both(lambda r, i=i: n(sum(b['det'][i] for b in r['found'])))})"
            for i, lim in enumerate(LIMITS)
        )
        + ". Council: 293,641 (146,437 / 146,409) at 80, 168,133 at 40 (51); +246k / +92k (52).",
        f"- 55 sell a long of the limit into the continuing Burst at a3 - 1 after the jump: Edge "
        f"{both(lambda r: n(sell(r, 0)))} at 80, {both(lambda r: n(sell(r, 1)))} at 40. Council: ~3k.",
        f"- 56 pull Spot Quotes around a jump: Penny's Inventory PnL on jump ticks "
        f"{both(lambda r: n(r['penny'][80]['jump']))}, "
        f"against its Edge on Burst ticks {both(lambda r: n(r['penny'][80]['burst']))} (what pulling during the Burst "
        "gives up).",
        f"- 58 Spot market making at L3 (Skip-2) calm: {both(lambda r: n(r['calm', 80]['Skip-2']))}; with Bursts "
        f"{both(lambda r: n(r['all', 80]['Skip-2']))}. Council: +250-400k claimed, rejected.",
        f"- 59 Spot Level choice / Clear: calm FC {both(lambda r: n(r['calm', 80]['fc']))} against calm Penny "
        f"{both(lambda r: n(r['calm', 80]['Penny']))}; calm Clear-1 {both(lambda r: n(r['calm', 80]['Clear-1']))}, "
        f"Clear-2 {both(lambda r: n(r['calm', 80]['Clear-2']))}.",
        "- 60 calm predictability: see the correlation table and Findings.",
    ]


RAMP_MATCH = 5  # ticks: a Burst starting within this many ticks after a ramp's last tick follows that ramp


def ramp_section(halves: dict[str, pd.DataFrame], bots: pd.DataFrame, cal: list[dict]) -> list[str]:
    """Stories 50-51 (descriptive): Option Bot ramps against Spot Bursts, what a Trader could see of a ramp, idea 53's
    early Spot entry, and each Burst's effect on the Live Option (idea 54, option_004's reversion)."""
    expiry = {c["option"]: int(c["expiry_tick"]) for c in cal}
    settle = {c["option"]: c["settlement"] for c in cal}
    lines = [
        "### Option ramps, Spot Bursts and the Live Option (ticket 09)",
        "",
        f"Ramp = Option Bot orders above {RAMP} Lots on one side, joined across dips of up to {RAMP_GAP} ticks. Each "
        f"Option is Live alone, so its orders are the council's 'total'. A Burst follows a ramp if it starts within "
        f"{RAMP_MATCH} ticks of the ramp's last tick. A Trader sees Bot quantity only through its own Fills (the book "
        "is reloaded from the CSV each tick, ticket 02): a Penny Quote sits ahead of the whole book, so it fills "
        "min(Bot Lots, its size, room). visible = the first ramp tick whose order beats the Half's largest calm Option "
        "order (all orders up to "
        f"{RAMP}), and the Position it takes for a Penny Quote to have that much room at limit 80 (room = 80 + "
        "Position for a sell against a Bot BUY ramp; at limit 40 room is at most 80, below every calm maximum). "
        "Option Mid - Fair value = its mean over the 30 ticks before the ramp, then during it. Idea 53 at 80 = the "
        "limit taken at Spot L1 on the tick after visible, in the ramp's direction; for a ramp a Burst follows, "
        "against the same entry on the tick after the probe's first fill (ticket 08); for one with none, closed at L1 "
        "on the tick after the ramp's last (a round trip). L1 prices, no depth, as the directional Ceiling.",
        "",
        "| Half | Option | side | ticks | length | peak | ticks to Expiry (from end) | visible from (Position at 80) "
        "| Burst after (from start / end) | Spot Mid change over ramp | Option Mid - FV before / during "
        "| idea 53 at 80 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    res: dict[str, dict] = {}
    for name, h in halves.items():
        b = bot_frame(h, bots).query("product != @SPOT")
        calm_max = b.query("volume <= @RAMP")["volume"].max()
        t = spot_ticks(h, bots).assign(tick=lambda d: d["timestamp"] // TICK).set_index("tick")
        found, _ = detect(t.reset_index(drop=True))
        fv = fair_value_frame(h).assign(tick=lambda d: d["timestamp"] // TICK)
        ramps, used = find_ramps(b), set()
        for r in ramps:
            s = 1 if r["side"] == "buy" else -1
            o = b.query("product == @r['product'] and side == @r['side']").assign(tick=lambda d: d["timestamp"] // TICK)
            o = o.set_index("tick")["volume"].loc[r["start"] : r["end"]]
            vis = int(o.index[np.argmax(o.to_numpy() > calm_max)])
            burst = next(
                (x for x in found if x["side"] == r["side"] and x["start"] not in used
                 and 0 <= x["start"] - r["end"] <= RAMP_MATCH),
                None,
            )  # fmt: skip
            f = fv.query("product == @r['product']").set_index("tick")
            off = f["mid"] - f["fv"]
            before, during = off.loc[r["start"] - 30 : r["start"] - 1].mean(), off.loc[r["start"] : r["end"]].mean()
            buy, sell = ("ask_price_1", "bid_price_1")[::s]  # entry and exit side at L1
            after = "none"
            if burst is not None:
                used.add(burst["start"])
                after = (
                    f"{burst['side']} {burst['start']} (+{burst['start'] - r['start']} / +{burst['start'] - r['end']})"
                )
            if burst is not None and burst["first_fill"] is not None:
                # how much cheaper the ramp's entry is than the entry after detection
                gain = s * 80 * (t.loc[burst["first_fill"] + 1, buy] - t.loc[vis + 1, buy])
            else:  # shortcut: a Burst the probe never sees is priced as no Burst (a round trip); none on this seed
                gain = s * 80 * (t.loc[r["end"] + 1, sell] - t.loc[vis + 1, buy])
                after += " undetected" if burst is not None else ""
            r |= dict(half=name, vis=vis, burst=burst, gain=gain)
            lines.append(
                f"| {name} | {r['product']} | {r['side']} | {r['start']}-{r['end']} | {r['end'] - r['start'] + 1} "
                f"| {r['peak']} | {expiry[r['product']] - r['end']} "
                f"| {vis} ({s * (o.loc[vis] - 80):+g}) | {after} "
                f"| {t.loc[r['end'], 'mid'] - t.loc[r['start'] - 1, 'mid']:+g} | {before:+.1f} / {during:+.1f} "
                f"| {gain:+,.0f} |"
            )
        res[name] = dict(ramps=ramps, found=found, lonely=[x for x in found if x["start"] not in used],
                         calm_max=calm_max, t=t, h=h, fv=fv)  # fmt: skip
    lines += [
        "",
        "Bursts with no ramp before them: "
        + "; ".join(
            f"{n} " + (", ".join(f"{x['side']} {x['start']}" for x in r["lonely"]) or "none") for n, r in res.items()
        )
        + ". Largest calm Option order: "
        + "; ".join(f"{n} {r['calm_max']:g}" for n, r in res.items())
        + ". Every Burst start against the Live Option's Expiry (ticks before): "
        + "; ".join(
            f"{n} "
            + ", ".join(
                f"{x['start']} ({min((e - x['start'] for e in expiry.values() if e > x['start']), default=0)})"
                for x in r["found"]
            )
            for n, r in res.items()
        )
        + ".",
        "",
        "Each Burst and the Live Option. Bid / ask (Fair value) on the tick before the Burst, on the tick after the "
        "probe's first fill (when a Trader can act), on the tick of the largest Spot change and the tick after; "
        "then the last Live tick and Settlement. Later Spot jumps = Spot changes above "
        f"{JUMP_SDS} robust sds after the largest one, up to Expiry. Idea 54 = the limit taken through the Option's "
        "levels in the Burst's direction on the tick after the first fill, held to Settlement; exit after jump = "
        "the same closed through the levels on the tick after the largest change.",
        "",
        "| Half | Burst | Option | Expiry | before | after detection | jump tick | after the jump | last Live "
        "| Settlement | later Spot jumps | idea 54 80 / 40 | exit after jump 80 / 40 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    idea54: dict[str, list] = {n: [] for n in res}
    for name, r in res.items():
        t, h, fv = r["t"], r["h"], r["fv"]
        sd = _robust_sd(t["dmid"].dropna().to_numpy(dtype=float))
        for x in r["found"]:
            if x["first_fill"] is None:  # the probe never saw it: no entry tick (none on this seed)
                continue
            prod = next(p for p, e in expiry.items() if e > x["start"] and e - LIFE <= x["start"])
            book = h.query("product == @prod and state == 'live'").assign(tick=lambda d: d["timestamp"] // TICK)
            book = book.set_index("tick")
            f = fv.query("product == @prod").set_index("tick")["fv"]
            w = t.loc[x["start"] : x["end"] + POST, "dmid"]
            big = int(w.abs().idxmax())
            later = t.loc[big + 1 : expiry[prod], "dmid"]
            later = later[later.abs() > JUMP_SDS * sd]
            s = 1 if x["side"] == "buy" else -1
            entry, exit_ = x["first_fill"] + 1, big + 1

            def quote(k: int, book=book, f=f) -> str:
                return f"{book.loc[k, 'bid_price_1']:g} / {book.loc[k, 'ask_price_1']:g} ({f.loc[k]:.0f})"

            def side_levels(k: int, buy: bool, book=book) -> tuple[list, list]:
                own = "ask" if buy else "bid"
                cols = [book.loc[k, f"{own}_{c}_{j}"] for c in ("price", "volume") for j in (1, 2, 3)]
                return cols[:3], cols[3:]

            hold, flip = [], []
            for lim in LIMITS:
                n, cash = take(*side_levels(entry, s > 0), lim)
                n2, cash2 = take(*side_levels(exit_, s < 0), int(n))
                hold.append(s * (n * settle[prod] - cash))
                flip.append(s * (cash2 + (n - n2) * settle[prod] - cash))  # Lots the exit can't close settle
            idea54[name].append(hold)
            lines.append(
                f"| {name} | {x['side']} {x['start']} | {prod} | {expiry[prod]} | {quote(x['start'] - 1)} "
                f"| {quote(entry)} | {quote(big)} | {quote(exit_)} | {quote(expiry[prod] - 1)} | {settle[prod]:g} | "
                + (", ".join(f"{k}: {v:+g}" for k, v in later.items()) or "none")
                + f" | {' / '.join(f'{v:+,.0f}' for v in hold)} | {' / '.join(f'{v:+,.0f}' for v in flip)} |"
            )
    n53 = {n: sum(r["gain"] for r in v["ramps"]) for n, v in res.items()}
    lines += [
        "",
        "Ideas for the verdict table (in-sample / held-out):",
        "",
        "- 53 enter Spot off the ramp: "
        + " / ".join(f"{v:+,.0f}" for v in n53.values())
        + " at 80 (sum of the idea 53 column). Council: ~+50k, false positives a risk.",
        "- 54 take the Live Option on Burst detection, held to Settlement: "
        + " / ".join(f"{sum(h[0] for h in v):+,.0f}" for v in idea54.values())
        + " at 80, "
        + " / ".join(f"{sum(h[1] for h in v):+,.0f}" for v in idea54.values())
        + " at 40. Council: ~7k an event, ~28k total.",
        "- 61 Options as a signal for Spot: see ideas 53 and the Option Fair value section (Option Mid lags Spot).",
        "",
    ]
    return lines


PIN = 20  # ticks: council ideas 37, 39 and 41's "last ~20 ticks"
PIN_BAND = (20, 80)  # idea 37: the cap applies while Fair value is in this band
PIN_CAP = 20  # idea 37: cap the residual Position at about 20 Lots
GUARDS = (6, 0)  # idea 28: the council's margin 6, and 0 (never Quote through Fair value)
TAIL = (5, 95)  # Take Ceiling split: Fair value below 5 or above 95 rests on the model's tail


def expiry_section(halves: dict[str, pd.DataFrame], bots: pd.DataFrame) -> list[str]:
    """Stories 41-44 (ideas 28-46): Take Ceiling, last-Live-tick value, the Fair value guard within the FC, choosing
    the Level by Fair value, and the pin-risk cap and flatten-near-Expiry priced as risk controls on the FC path."""

    def f(v):
        return f"{v:,.0f}"

    take_rows, last_rows, guard_rows, risk_rows, lean_rows, misc = [], [], [], [], [], []
    for name, h in halves.items():
        fr = fair_value_frame(h)
        settle = dict(fr.query("state == 'expiry'")[["product", "mid"]].to_numpy())
        t = level_ticks(h, bots).assign(ref=lambda d: d["fv"])
        t = t.merge(fr[["product", "timestamp", "tau", "S", "strike", "sigma"]], on=["product", "timestamp"])
        t["settle"] = [float(settle[p]) for p in t["product"]]
        t["left"] = t.groupby("product").cumcount(ascending=False)  # Live ticks after this one
        s = h.query("product == @SPOT")
        moved = s["timestamp"][s["dmid"].abs() > 2 * _robust_sd(s["dmid"].dropna().to_numpy(dtype=float))]
        t["jump"] = t["timestamp"].isin(moved.tolist())
        tail = ((t["fv"] < TAIL[0]) | (t["fv"] > TAIL[1])).to_numpy()

        # story 41, ideas 30, 32, 41: Take Ceiling, by where Fair value sits and whether Spot just moved
        parts = {"all": t, "tails": t[tail], "body": t[~tail], "body, Spot move > 2 sd": t[~tail & t["jump"]],
                 f"last {PIN} Live ticks": t[t["left"] < PIN]}  # fmt: skip
        for label, g in parts.items():
            ask = g[[f"ask_price_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float) < g[["fv"]].to_numpy()
            bid = g[[f"bid_price_{k}" for k in (1, 2, 3)]].to_numpy(dtype=float) > g[["fv"]].to_numpy()
            lots = (g[[f"ask_volume_{k}" for k in (1, 2, 3)]].to_numpy() * ask).sum(axis=1) + (
                g[[f"bid_volume_{k}" for k in (1, 2, 3)]].to_numpy() * bid
            ).sum(axis=1)
            take_rows.append(
                f"| {name} | {label} | {len(g)} | {int((lots > 0).sum())} | {int(lots.sum()):,} "
                f"| {f(take_ceiling(g))} | {f(take_ceiling(g, value='settle'))} | {f(take_ceiling(g, 80))} "
                f"| {f(take_ceiling(g, 40))} | {f(take_ceiling(g, 80, value='settle'))} |"
            )

        # story 42, ideas 40, 42: the last Live tick
        for prod, g in t.groupby("product"):
            r = g.iloc[[-1]]
            x = r.iloc[0]
            up = x["fv"] > 50  # idea 42: lean the limit to the side Fair value favours, walking the levels
            side = ("ask", 1) if up else ("bid", -1)
            n, cash = take(r[[f"{side[0]}_price_{k}" for k in (1, 2, 3)]].to_numpy()[0],
                           r[[f"{side[0]}_volume_{k}" for k in (1, 2, 3)]].to_numpy()[0], 80)  # fmt: skip
            last_rows.append(
                f"| {prod} | {name} | {x['timestamp'] // TICK:g} | {x['tau']:g} | {x['S'] - x['strike']:+g} "
                f"| {x['sigma']:.2f} | {x['fv']:.1f} | {x['bid_price_1']:g} ({x['bid_volume_1']:g}) "
                f"| {x['ask_price_1']:g} ({x['ask_volume_1']:g}) | {x['settle']:g} | {f(take_ceiling(r, 80))} "
                f"| {f(take_ceiling(r, 80, value='settle'))} | {'buy' if up else 'sell'} {n:g} "
                f"| {f(side[1] * (n * x['fv'] - cash))} | {f(side[1] * (n * x['settle'] - cash))} |"
            )
            # ideas 31, 43: hold the limit on Fair value's side from PIN Live ticks out to Settlement
            e = g.iloc[[-PIN]]
            y = e.iloc[0]
            up = y["fv"] > 50
            sd = "ask" if up else "bid"
            n, cash = take(e[[f"{sd}_price_{k}" for k in (1, 2, 3)]].to_numpy()[0],
                           e[[f"{sd}_volume_{k}" for k in (1, 2, 3)]].to_numpy()[0], 80)  # fmt: skip
            sg = 1 if up else -1
            lean_rows.append((name, prod, y["fv"], sg * (n * y["fv"] - cash), sg * (n * y["settle"] - cash),
                              n * np.sqrt(y["fv"] * (100 - y["fv"]))))  # fmt: skip

        # story 43, idea 28 guard and idea 34 (choose the Level by Fair value or by Mid), Edge against Fair value
        pin = ((t["left"] < PIN) & t["fv"].between(*PIN_BAND)).to_numpy()
        for lim in LIMITS:
            controls = {
                "FC": t,
                "cap": t.assign(cap=np.where(pin, PIN_CAP, np.inf)),
                "flatten": t.assign(flat=t["left"] < PIN),
            }
            fcs = {k: [feasible_ceiling(g, lim) for g in _options(v)] for k, v in controls.items()}
            gfc = {m: sum(feasible_ceiling(g, lim)["edge"] for g in _options(t.assign(guard=m))) for m in GUARDS}
            pen = {m: fixed_rule(t.assign(guard=m), "Penny", lim) for m in GUARDS}
            base = sum(x["edge"] for x in fcs["FC"])
            guard_rows.append(
                f"| {name} | {lim} | {f(base)} | "
                + " | ".join(f"{f(gfc[m])} ({f(gfc[m] - base)})" for m in GUARDS)
                + f" | {f(p0 := fixed_rule(t, 'Penny', lim))} | "
                + " | ".join(f"{f(pen[m])} ({f(pen[m] - p0)})" for m in GUARDS)
                + f" | {f(greedy_floor(t, lim))} | {f(greedy_floor(t, lim, decide='mid'))} |"
            )
            # story 44, ideas 37, 39: Edge given up against Position-value variance removed, on the FC path
            for k, runs in fcs.items():
                inv = [inventory_pnl(np.asarray(x["end"]), g["fv"].to_numpy(dtype=float), g["settle"].iloc[0])
                       for x, g in zip(runs, _options(t), strict=True)]  # fmt: skip
                pnl, var = np.array(inv).T
                last = [
                    inventory_pnl(
                        np.asarray(x["end"][-PIN:]), g["fv"].to_numpy(dtype=float)[-PIN:], g["settle"].iloc[0]
                    )[1]
                    for x, g in zip(runs, _options(t), strict=True)
                ]
                edge = sum(x["edge"] for x in runs)
                risk_rows.append(
                    dict(
                        half=name,
                        limit=lim,
                        control=k,
                        edge=edge,
                        given=base - edge,
                        inv=pnl.sum(),
                        sd=np.sqrt(var.sum()),
                        last_sd=np.sqrt(sum(last)),
                        inv_sd=pnl.std(ddof=1),
                        worst=pnl.min(),
                        end=np.mean([abs(x["end"][-1]) for x in runs]),
                    )  # fmt: skip
                )

        # ideas 44-46: Bots outside the Live window, the first Live tick
        b = bot_sides(bots).dropna(subset=["volume"]).merge(h[["product", "timestamp", "state"]],
                                                            on=["product", "timestamp"])  # fmt: skip
        off = b.query("product != @SPOT and state != 'live'")
        first = h.query("state == 'live' and product != @SPOT").groupby("product")
        sp = first["spread"].agg(["first", "median"])
        t0 = set(zip(sp.index, first["timestamp"].first(), strict=True))
        q = b[[(p, ts) in t0 for p, ts in zip(b["product"], b["timestamp"], strict=True)]]
        misc.append(
            f"- {name}: pin ticks (last {PIN} Live ticks with Fair value {PIN_BAND[0]}-{PIN_BAND[1]}): "
            f"{int(pin.sum())} "
            f"({', '.join(sorted(set(t.loc[pin, 'product'])))}). "
            f"Bot orders on Option ticks that are not Live: {len(off)} (expiry, post, pre or other Half). "
            "First Live tick spread / median spread: "
            + ", ".join(f"{p} {r['first']:g} / {r['median']:g}" for p, r in sp.iterrows())
            + f"; Bot Lots on first Live ticks: {q['volume'].sum():,.0f} across {len(q)} orders."
        )

    lines = [
        "### Fair value and expiry ideas (ticket 10)",
        "",
        "Edge against Fair value at t on Option Live ticks with a Fair value, each Option from flat at listing. "
        "Take Ceiling (story 41): every book Lot priced through Fair value (an ask below it or a bid above it; "
        "|Fair value - Mid| beyond the half-spread at L1, and deeper levels when further), worth |Fair value - "
        "price| a Lot; each tick's book is fresh. `at 80` / `at 40`: backward induction over the Position, holding "
        "free. `realised` values the same Lots against the Option's Settlement instead (5 Options a Half: for scale "
        f"only). Tails: Fair value below {TAIL[0]} or above {TAIL[1]}; Spot move: |Spot Mid change| that tick "
        "above 2 robust sds of the Half (the book prices off Spot at t - 1, so this is idea 32's stale book).",
        "",
        "| Half | ticks | n | mispriced ticks | Lots | Take Ceiling | realised | at 80 | at 40 | at 80 realised |",
        "|---|---|---|---|---|---|---|---|---|---|",
        *take_rows,
        "",
        "Last Live tick (story 42, ideas 40, 42). τ = ticks to the inferred Expiry (option_010's is one high: it "
        "expires a tick early). Take at 80 = the Take Ceiling on that tick alone at limit 80, vs Fair value and "
        "realised at Settlement. Lean = take up to 80 Lots walking the levels on the side Fair value favours "
        "(idea 42), vs Fair value and at Settlement.",
        "",
        "| Option | Half | tick | τ | S - K | σ | Fair value | bid (vol) | ask (vol) | Settlement | Take at 80 "
        "| realised | lean | lean vs FV | lean realised |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
        *last_rows,
        "",
        f"Holding the limit on Fair value's side from {PIN} Live ticks before the last (ideas 31, 43): take up to 80 "
        "Lots walking the levels, hold to Settlement. sd = Lots x sqrt(FV (100 - FV)), the Settlement's sd under "
        "Fair value.",
        "",
        "| Option | Half | Fair value at entry | vs Fair value | realised | sd |",
        "|---|---|---|---|---|---|",
        *[f"| {p} | {n} | {fv:.1f} | {f(a)} | {f(r)} | {f(sd)} |" for n, p, fv, a, r, sd in lean_rows],
        *[
            f"| all | {n} | | {f(sum(x[3] for x in lean_rows if x[0] == n))} "
            f"| {f(sum(x[4] for x in lean_rows if x[0] == n))} "
            f"| {f(np.sqrt(sum(x[5] ** 2 for x in lean_rows if x[0] == n)))} |"
            for n in halves
        ],
        "",
        f"Fair value guard (story 43, idea 28) within the FC and on Penny: a Quote whose Edge against Fair value is "
        f"below -margin is not placed (margins {', '.join(map(str, GUARDS))}); change against no guard in brackets. "
        "Idea 34: the greedy causal floor choosing its Level by Edge against Fair value (as ticket 06) and against "
        "Mid, both scored against Fair value.",
        "",
        "| Half | limit | FC | "
        + " | ".join(f"FC guard {m}" for m in GUARDS)
        + " | Penny | "
        + " | ".join(f"Penny guard {m}" for m in GUARDS)
        + " | greedy on FV | greedy on Mid |",
        "|---|---|---|---|---|---|---|---|---|---|",
        *guard_rows,
        "",
        f"Risk controls on the FC path (story 44, ideas 37, 39). cap: end-of-tick Position within +-{PIN_CAP} on the "
        f"last {PIN} Live ticks while Fair value is {PIN_BAND[0]}-{PIN_BAND[1]}; flatten: on the last {PIN} Live "
        "ticks the end Position moves only toward 0. The DP re-plans the whole life under each. Inventory PnL = each "
        "end-of-tick Position over the next Fair value change, the last to Settlement; Position-value sd = sqrt of "
        "the sum of those terms squared (realised; Fair value is a martingale under its own model), `last` the same "
        f"over the last {PIN} ticks. Per-Option Inventory PnL sd and worst over the Half's 5 Options (too few for a "
        "5th percentile: the worst stands in). |end| = mean |Position| on the last Live tick.",
        "",
        "| Half | limit | control | Edge | Edge given up | Inventory PnL | Position-value sd | sd last "
        "| per-Option Inventory PnL sd | worst Option | mean |end| |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
        *[
            f"| {r['half']} | {r['limit']} | {r['control']} | {f(r['edge'])} | {f(r['given'])} | {f(r['inv'])} "
            f"| {f(r['sd'])} | {f(r['last_sd'])} | {f(r['inv_sd'])} | {f(r['worst'])} | {r['end']:.1f} |"
            for r in risk_rows
        ],
        "",
        "Ideas 44-46:",
        "",
        *misc,
        "",
    ]
    return lines


BASE = "Base (L3, x1)"
PERTURB = {  # story 53: label -> (reach: the opposite level the Bot's price sits at, None = random L1-L3; quantity
    # factor; council idea 63's realised PnL at 80 over both Halves, Penny / their combo Trader)
    BASE: (3, 1.0, "3.23M / 4.79M"), "price = opposite L1": (1, 1.0, "3.23M / 3.34M"),
    "price = opposite L2": (2, 1.0, "-"), "price random L1-L3 (seed 0)": (None, 1.0, "3.23M / 3.04M"),
    "quantity x0.5": (3, 0.5, "1.62M / 2.15M"), "quantity x2": (3, 2.0, "3.95M / 10.14M"),
}  # fmt: skip


def perturb(t: pd.DataFrame, reach: int | None, qty: float, seed: int = 0) -> pd.DataFrame:
    """Story 53: the Bot file changed, the book not. reach: the opposite level every Bot price sits at (None: drawn
    uniformly from 1-3 per tick and side, shared by that tick's Bot orders); qty: Bot quantities scaled and rounded
    to whole Lots."""
    rng = np.random.default_rng(seed)
    level = {s: np.full(len(t), reach) if reach else rng.integers(1, 4, len(t)) for s in ("buy", "sell")}
    lots = {f"q_{s}": np.round(t[f"q_{s}"].to_numpy(dtype=float) * qty) for s in ("buy", "sell")}
    return t.assign(reach_buy=level["buy"], reach_sell=level["sell"], **lots)


def robustness_section(halves: dict[str, pd.DataFrame], bots: pd.DataFrame, cal: list[dict]) -> list[str]:
    """Stories 52-54: the Option Feasible Ceiling and fixed rules on perturbed Bot files, each seed-specific fact
    (idea 72) per Half, and the book shapes a Trader's crash guards must handle."""
    lines = [
        "### Robustness (ticket 11)",
        "",
        "Option Ceiling, Feasible Ceiling (FC) and fixed-rule Edge against Fair value on perturbed Bot files (the book "
        "unchanged), from flat at each listing, oversized orders allowed. `% base` = FC against the Base FC of the "
        "same Half and limit. Council idea 63 (realised PnL at 80, both Halves together, Penny / combo) beside, on "
        "the in-sample rows.",
        "",
        "| perturbation | Half | limit | Ceiling | FC | % base | Penny | Skip-1 | Clear-1 | Clear-2 | best rule | "
        "council 63 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    base: dict = {}
    for name, h in halves.items():
        t0 = level_ticks(h, bots).assign(ref=lambda d: d["fv"])
        for label, (reach, qty, council) in PERTURB.items():
            t = perturb(t0, reach, qty)
            for lim in LIMITS:
                fc = feasible_ceiling(t, lim)["edge"]
                if label == BASE:
                    base[name, lim] = fc
                rules = {r: fixed_rule(t, r, lim) for r in RULES}
                best = max(rules, key=rules.__getitem__)
                lines.append(
                    f"| {label} | {name} | {lim} | {ceiling(t):,.0f} | {fc:,.0f} | {fc / base[name, lim]:.0%} | "
                    + " | ".join(f"{v:,.0f}" for v in rules.values())
                    + f" | {best} | {council if lim == 80 and name == 'in_sample' else ''} |"
                )
    lines += ["", *seed_facts(halves, bots, cal), *guard_shapes(halves)]
    return lines


def seed_facts(halves: dict[str, pd.DataFrame], bots: pd.DataFrame, cal: list[dict]) -> list[str]:
    """Story 52: each council idea 72 fact measured per Half."""
    rows: dict[str, list[str]] = {}
    for name, h in halves.items():
        b = bot_frame(h, bots)
        opt, spot = b.query("product != @SPOT"), b.query("product == @SPOT")
        st = spot_ticks(h, bots)
        bursts = find_bursts(st)
        f = fair_value_frame(h).query("state == 'live'").dropna(subset=["fv", "fv_lag"])
        rmse = {c: float(np.sqrt(np.mean((f["mid"] - f[c]) ** 2))) for c in ("fv", "fv_lag")}
        c = [r for r in cal if r["half"] == name]
        facts = {
            "Bot price = opposite L3 (Options; Spot)": f"{level_shares(opt)[2]:.3f}; {level_shares(spot)[2]:.3f}",
            "Bot quantity median (Options; Spot)": f"{opt['volume'].median():.0f}; {spot['volume'].median():.0f}",
            "Spot Bursts (buy, sell; start ticks)": f"{sum(x['side'] == 'buy' for x in bursts)}, "
            f"{sum(x['side'] == 'sell' for x in bursts)}; " + ", ".join(str(x["start"]) for x in bursts),
            "Book prices off Spot at t - 1 (RMSE at t - 1; at t)": f"{rmse['fv_lag']:.2f}; {rmse['fv']:.2f}",
            "robust Spot σ (whole Half)": f"{_robust_sd(st['dmid'].dropna().to_numpy()):.2f}",
            "Strike = Spot Mid at listing; Expiry = listing + 499": f"{sum(r['strike_ok'] for r in c)} / {len(c)}; "
            f"{sum(r['expiry_ok'] for r in c)} / {len(c)}",
        }
        for k, v in facts.items():
            rows.setdefault(k, []).append(v)
    return [
        "Seed-specific facts (council idea 72) per Half:",
        "",
        "| fact | " + " | ".join(halves) + " |",
        "|---|" + "---|" * len(halves),
        *(f"| {k} | " + " | ".join(v) + " |" for k, v in rows.items()),
        "",
    ]


def guard_shapes(halves: dict[str, pd.DataFrame]) -> list[str]:
    """Story 54: the book shapes a Trader's run() meets, per Half (rows = product-ticks)."""
    lines = [
        "Book shapes for crash guards (rows = product-ticks):",
        "",
        "| Half | products per tick | Option rows pre / expiry / post / other Half | settled prices | "
        "Option Live spread | Option Live L1 bid / ask range | Option Live L3 bid / ask range | "
        "Live rows with a 0-volume level | Spot spread |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for name, h in halves.items():
        o, sp = h.query("product != @SPOT"), h.query("product == @SPOT")
        lv = o.query("state == 'live'")
        n = {s: int(np.sum(o["state"].to_numpy() == s)) for s in ("pre", "expiry", "post", "other Half")}
        settled = sorted(set(o.query("state in ('expiry', 'post')")["bid_price_1"]))
        span = lambda c, lv=lv: f"{lv[c].min():g}-{lv[c].max():g}"  # noqa: E731
        zero = int((lv[VOLUMES].to_numpy() == 0).any(axis=1).sum())
        lines.append(
            f"| {name} | {', '.join(map(str, sorted(set(h.groupby('timestamp').size()))))} | "
            f"{' / '.join(map(str, n.values()))} | {', '.join(f'{x:g}' for x in settled)} | "
            f"{lv['spread'].min():g}-{lv['spread'].max():g} | {span('bid_price_1')} / {span('ask_price_1')} | "
            f"{span('bid_price_3')} / {span('ask_price_3')} | {zero} | {sp['spread'].min():g}-{sp['spread'].max():g} |"
        )
    return lines + [""]


def main() -> None:
    halves = {k: describe(v) for k, v in split_halves(pd.read_csv(DATA)).items()}
    figures = HERE / "figures"
    figures.mkdir(exist_ok=True)
    findings = Findings()
    cal = calendar(halves)
    bots = pd.read_csv(DATA.with_name("Round_4_bots.csv"))
    plot(halves, cal, figures)
    head = [
        "Halves split before any calculation: "
        + ", ".join(
            f"{n} ticks {h['timestamp'].min() // TICK}-{h['timestamp'].max() // TICK}" for n, h in halves.items()
        )
        + ". Figures: `figures/BTC_SPOT.png`, `figures/options.png`, `figures/dynamics.png`.",
        "",
    ]
    body = [
        *head,
        *calendar_section(cal),
        *book_section(halves),
        *shapes_section(halves),
        *spot_section(halves, findings, figures),
        *fair_value_section(halves),
        *bots_section(halves, bots, findings),
        *level_section(halves, bots),
        *spot_level_section(halves, bots, findings),
        *ramp_section(halves, bots, cal),
        *expiry_section(halves, bots),
        *robustness_section(halves, bots, cal),
    ]
    print("\n".join(body) + "\n" + findings.markdown())
    findings.write(HERE / "notes.md", "\n".join(body) + "\n")


if __name__ == "__main__":
    main()
