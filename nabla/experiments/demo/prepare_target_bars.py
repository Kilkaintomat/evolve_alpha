"""Create a short pair fixture or extract two development sessions from local NHFData."""
import argparse
from pathlib import Path

import pandas as pd

SYMBOLS = ("CHMF", "NLMK")


def prepare(nhf_root, *, independent_legs=False):
    if independent_legs:
        clock = pd.date_range("2015-03-19 10:01", periods=5, freq="min", tz="Europe/Moscow")
        frames = [
            pd.DataFrame({"bar_end": clock, "symbol": "CHMF", "close": [99., 99., 100., 101., 102.],
                          "volume": [1000, 400, 200, 600, 0]}),
            pd.DataFrame({"bar_end": clock, "symbol": "NLMK", "close": [50., 50., 50., 50., 51.],
                          "volume": [1000, 0, 500, 0, 500]}),
        ]
    elif nhf_root is None:
        clock = pd.date_range("2015-03-19 10:01", periods=80, freq="min", tz="Europe/Moscow")
        frames = []
        for symbol in SYMBOLS:
            close = [100.0 if symbol == "NLMK" else 500.0 + 5 * (25 <= i < 42)
                     for i in range(len(clock))]
            frames.append(pd.DataFrame({"bar_end": clock, "symbol": symbol, "close": close, "volume": 5000}))
    else:
        frames = []
        for symbol in SYMBOLS:
            table = pd.read_csv(nhf_root / symbol / "2015.csv", sep=";", dtype={"<TIME>": str})
            table = table[table["<DATE>"].isin((20150319, 20150320))].copy()
            if set(table["<DATE>"]) != {20150319, 20150320}:
                raise ValueError("Missing development session for " + symbol)
            start = pd.to_datetime(table["<DATE>"].astype(str) + table["<TIME>"].str.zfill(6),
                                   format="%Y%m%d%H%M%S").dt.tz_localize("Europe/Moscow")
            frames.append(pd.DataFrame({"bar_end": start + pd.Timedelta(minutes=1), "symbol": symbol,
                                        "close": table["<CLOSE>"], "volume": table["<VOL>"]}))
    bars = pd.concat(frames, ignore_index=True)
    bars["bar_start"] = bars.bar_end - pd.Timedelta(minutes=1)
    bars["board"] = "TQBR"
    bars.attrs["market_source"] = "NHFData, CHMF/NLMK, 2015-03-19/20" if nhf_root else "Синтетический пример CHMF/NLMK"
    return bars


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--independent-legs", action="store_true", help="Two legs with asynchronous liquidity")
    source.add_argument("--nhf-root", type=Path, help="Directory with CHMF/2015.csv and NLMK/2015.csv")
    source.add_argument("--two-sessions", action="store_true", help="Repeat the synthetic fixture on March 20")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    bars = prepare(args.nhf_root, independent_legs=args.independent_legs)
    if args.two_sessions:
        tomorrow = bars.copy()
        for field in ("bar_start", "bar_end"):
            tomorrow[field] += pd.Timedelta(days=1)
        bars = pd.concat([bars, tomorrow], ignore_index=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as stream:
        bars.to_parquet(stream, index=False)
    print(f"{len(bars)} bars: {args.output}")
