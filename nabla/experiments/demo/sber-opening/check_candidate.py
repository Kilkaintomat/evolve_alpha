"""Check a newly written SBER opening breakout candidate before accessing market data."""
import argparse
import runpy
from pathlib import Path

import pandas as pd


def fixture():
    start = pd.date_range("2024-06-03 07:00", periods=30, freq="min", tz="UTC")
    prices = [100, 101, 100, 99, 100, 101, 102, 103, 101, 100] + [105] * 20
    bars = pd.DataFrame(dict(board="TQBR", symbol="SBER", bar_start=start,
                             bar_end=start + pd.Timedelta(minutes=1), close=prices, volume=5000))
    bars.attrs["market_source"] = "Синтетические контрольные свечи SBER"
    return bars


def check(generate):
    bars = fixture()
    columns = ["decision_id", "decision_at", "valid_until", "symbol", "target_rub"]

    def verify(frame, expected, allocation=200000):
        result = generate(frame.copy(), ["SBER"], {"allocation_rub": allocation})
        if list(result) != columns or result.isna().any().any() or not result.decision_id.is_unique:
            raise AssertionError("Invalid target-rub-v1 packet")
        if list(zip(result.decision_at, result.target_rub)) != expected:
            raise AssertionError(f"Expected {expected}, got {result.to_dict('records')}")
        if not result.symbol.eq("SBER").all() or not result.valid_until.eq(bars.bar_end.iloc[-1]).all():
            raise AssertionError("Wrong symbol or expiry")
        return result

    expected = [(bars.bar_end[6], 200000), (bars.bar_end[8], 0)]
    complete = verify(bars, expected)
    verify(bars, [(bars.bar_end[6], 50000), (bars.bar_end[8], 0)], allocation=50000)
    for count in range(1, len(bars) + 1):
        earlier = complete[complete.decision_at <= bars.bar_end[count - 1]]
        actual = verify(bars.iloc[:count], list(zip(earlier.decision_at, earlier.target_rub)))
        pd.testing.assert_frame_equal(actual.reset_index(drop=True), earlier.reset_index(drop=True))
    verify(bars.drop(index=1), [])
    verify(bars.assign(close=100), [])
    verify(bars.assign(close=[100] * 19 + [101] * 11), [])  # first breakout at 10:20
    sustained = bars.copy()
    sustained.loc[7:, "close"] = 103
    verify(sustained, [expected[0], (bars.bar_end[24], 0)])
    verify(sustained.drop(index=24), [expected[0], (bars.bar_end[25], 0)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--fixture", type=Path, help="Save synthetic rehearsal bars to a new file")
    args = parser.parse_args()
    check(runpy.run_path(str(args.candidate))["generate"])
    if args.fixture:
        with args.fixture.open("xb") as stream:
            fixture().to_parquet(stream, index=False)
    print("PASS: entry, exit, deadline, missing minutes, no reentry and prefix stability")
