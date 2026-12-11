"""Ticket 06: USD_JPY keep (Edge - Markout(10)) and JPY room use, Offset 1 vs 2, per Half, under the real limit.

uv run python -m trading.rounds.round_2.offset_report
"""

import tempfile
from pathlib import Path

import pandas as pd

from trading.bench import SIM, build_book_index, run_section

TRADER = Path(__file__).with_name("trader.py")
JPY_LIMIT = 1e9
H = 10  # Markout horizon in ticks


def offset_variant(pips: int, folder: Path) -> Path:
    """A copy of the Round 2 Trader with OFFSET_PIPS set to pips, written into folder."""
    src = TRADER.read_text()
    old = "OFFSET_PIPS = 1 "
    assert src.count(old) == 1, "trader.py's OFFSET_PIPS line moved; update offset_variant"
    out = folder / f"trader_offset_{pips}.py"
    out.write_text(src.replace(old, f"OFFSET_PIPS = {pips} "))
    return out


def main() -> None:
    df = pd.read_csv(SIM / "Data" / "Round_2.csv")
    bots = build_book_index(pd.read_csv(SIM / "Data" / "Round_2_bots.csv"), levels=1)
    book, products = build_book_index(df), df["product"].unique().tolist()
    ts = sorted(df["timestamp"].unique())
    uj = df[df["product"] == "USD_JPY"].set_index("timestamp").sort_index()
    mid = (uj["bid_price_1"] + uj["ask_price_1"]) / 2
    with tempfile.TemporaryDirectory() as tmp:
        for pips in (1, 2):
            algo = offset_variant(pips, Path(tmp))
            for half, v in (("in_sample", ts[: len(ts) // 2]), ("held_out", ts[len(ts) // 2 :])):
                r = run_section(algo, book, bots, products, v, fx=True, attribution=True, balances=True)
                f = r["fills"]
                f = f[(f["pair"] == "USD_JPY") & (f["tactic"] == "Quote")]
                m = mid.loc[v]
                pos = m.index.get_indexer(f["timestamp"])
                g = f[pos + H < len(m)]  # Fills in the Half's last H ticks have no Markout
                ahead = pd.Series(m.to_numpy()[pos[pos + H < len(m)] + H], index=g.index)
                # Edge is USD per tick x (Fair value - price); the same USD per tick scales (Mid at t+H - price)
                keep = (g["edge_usd"] * (ahead - g["price"]) / (g["fair"] - g["price"])).sum()
                jpy = r["balances"]["JPY"].abs() / JPY_LIMIT
                lots, edge = f["lots"].sum(), f["edge_usd"].sum()
                print(
                    f"Offset {pips} {half}: PnL {r['total_pnl']:,.0f}, breaches {r['position_limit_breaches']}, "
                    f"USD_JPY Quote Lots {lots:,.0f}, Edge {edge:,.0f} ({edge / lots:.2f}/Lot), "
                    f"keep{H} {keep:,.0f} ({keep / g['lots'].sum():.2f}/Lot, {keep / len(v):.1f}/tick), "
                    f"JPY mean |Balance|/limit {jpy.mean():.3f}, ticks >= 99% {(jpy >= 0.99).mean():.3f}"
                )
                print(r["limit_blocked"].round(0).to_string(), "\n")


if __name__ == "__main__":
    main()
