"""Create synthetic minute closes and volume for the offline SBER example."""
import argparse
from pathlib import Path

import pandas as pd


def bars():
    end = pd.date_range("2025-01-15 10:01", periods=10, freq="min", tz="Europe/Moscow")
    frame = pd.DataFrame({"board": "TQBR", "symbol": "SBER", "bar_start": end - pd.Timedelta(minutes=1),
                          "bar_end": end, "close": [100., 100., 100., 102., 103., 104., 100., 99., 98., 97.],
                          "volume": [1000, 1000, 1000, 1000, 400, 600, 1000, 300, 700, 1000]})
    frame.attrs["market_source"] = "Синтетические минутные свечи SBER"
    return frame


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        bars().to_parquet(stream, index=False)
    print(path)
