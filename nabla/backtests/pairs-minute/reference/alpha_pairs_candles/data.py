"""Streaming NHFData candles; explicit units, close-time availability, no context inference."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import numpy as np

from alpha_pairs_minute.frozen.src.pairs_minute.fast_replay import PreparedDay
from alpha_pairs_minute.frozen.src.pairs_minute.replay import DayInputs

HEADER = ("<DATE>", "<TIME>", "<OPEN>", "<HIGH>", "<LOW>", "<CLOSE>", "<VOL>")
VOLUME_POLICIES = ("shares_to_lots", "legacy_units")


@dataclass(frozen=True, slots=True)
class Candle:
    day: str
    start: int  # Moscow-local minute start; available only at start + 1.
    open: float
    high: float
    low: float
    close: float
    volume: Decimal  # source physical shares, not currency turnover

    @property
    def available_at(self):
        return self.start + 1


def read_days(path: Path):
    """Yield (YYYYMMDD, {completed-minute: Candle}), keeping at most one day.

    Explicit year files only: no directory scan and no opening 2025–2026 files.
    Dates inside a renamed file are checked too. Ordering/duplicates are errors,
    not silently sorted or dropped. Source prices are used without adjustment.
    """
    path = Path(path)
    if path.suffix != ".csv" or path.stem not in {str(y) for y in range(2014, 2025)}:
        raise ValueError("only explicit 2014–2024 year CSV files are allowed")
    previous, bucket = ("", -1), {}
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream, delimiter=";")
        if tuple(next(reader, ())) != HEADER:
            raise ValueError("unexpected candle header")
        for fields in reader:
            if len(fields) != 7:
                raise ValueError("expected seven candle fields")
            day, clock = fields[:2]
            if (len(day) != 8 or not day.isdigit() or day[:4] != path.stem
                    or len(clock) != 6 or not clock.isdigit()):
                raise ValueError("invalid candle date/year/clock")
            hour, minute, second = int(clock[:2]), int(clock[2:4]), int(clock[4:])
            if hour >= 24 or minute >= 60 or second:
                raise ValueError("expected a minute-start clock")
            key = day, hour * 60 + minute
            if key <= previous:
                raise ValueError("candle keys must be strictly increasing")
            if day != previous[0]:
                datetime.strptime(day, "%Y%m%d")
            op, hi, lo, cl = map(float, fields[2:6])
            volume = Decimal(fields[6])
            if (not all(np.isfinite(x) and x > 0 for x in (op, hi, lo, cl))
                    or not lo <= min(op, cl) <= max(op, cl) <= hi
                    or not volume.is_finite() or volume < 0):
                raise ValueError("invalid candle OHLCV")
            if bucket and day != previous[0]:
                yield previous[0], bucket
                bucket = {}
            bucket[key[1] + 1] = Candle(day, key[1], op, hi, lo, cl, volume)
            previous = key
        if bucket:
            yield previous[0], bucket


def _quantity(bar, lot, volume_policy):
    divisor = lot if volume_policy == "shares_to_lots" else 1
    # Check exact source lexemes BEFORE division: Decimal's default precision
    # must not round a tiny fractional share into an apparently integral lot.
    volume = bar.volume
    if (not volume.is_finite() or volume != volume.to_integral_value()
            or not 0 <= volume <= (2**53 - 1) * divisor):
        raise ValueError("fractional or unrepresentable kernel quantity; no floor")
    quantity, remainder = divmod(int(volume), divisor)
    if remainder:
        raise ValueError("fractional kernel lots; no floor")
    return quantity


def prepare_day(left, right, daily: DayInputs, *, spread_bps=5, volume_policy="shares_to_lots"):
    """Prepare the previous long-pilot interval-HLC3 rows, not observed BBO/VWAP.

    Daily context is caller-owned: no future-derived rolling bands, dividends,
    lots, commissions or sessions are invented by this adapter. If a leg is
    missing inside the day, its quote stays missing. At the common terminal
    clock only, the latest same-core close values positions; both flows are
    zero if either terminal quote is carried. Missing whole-day legs fail.
    """
    if spread_bps not in (0, 2, 5, 10) or volume_policy not in VOLUME_POLICIES:
        raise ValueError("unsupported spread or volume policy")
    if not "20140101" <= daily.day <= "20241231":
        raise ValueError("development dates must be in 2014–2024")
    start = max(daily.sessions[0][0].start, daily.sessions[1][0].start)
    end = min(daily.sessions[0][-1].end, daily.sessions[1][-1].end)
    if start >= end:
        raise ValueError("no common core session")
    rows = np.zeros((end - start, 12), dtype=np.float64)
    rows[:, 0] = np.arange(start + 1, end + 1)
    rows[:, 1:5] = np.nan
    carry = end not in left or end not in right
    for leg, source in enumerate((left, right)):
        seen = []
        for now, bar in source.items():
            if not start < now <= end:
                continue
            if bar.day != daily.day or bar.available_at != now:
                raise ValueError("candle day/availability differs")
            index = now - start - 1
            rows[index, 1 + 2 * leg] = bar.close * (1 - spread_bps / 20000)
            rows[index, 2 + 2 * leg] = bar.close * (1 + spread_bps / 20000)
            quantity = _quantity(bar, daily.round_lots[leg], volume_policy)
            if carry and now == end:
                quantity = 0
            rows[index, 5 + leg] = quantity
            rows[index, 7 + leg] = quantity * ((bar.high + bar.low + bar.close) / 3)
            seen.append(now)
        if not seen:
            raise ValueError("whole core leg missing; do not omit the date")
        if carry:
            latest = source[max(seen)]
            rows[-1, 1 + 2 * leg] = latest.close * (1 - spread_bps / 20000)
            rows[-1, 2 + 2 * leg] = latest.close * (1 + spread_bps / 20000)
            rows[-1, 5 + leg] = rows[-1, 7 + leg] = 0
    valid = np.all(np.isfinite(rows[:, 1:5]) & (rows[:, 1:5] > 0), axis=1)
    rows[:, 9:12] = np.nan
    rows[valid, 9] = np.round((rows[valid, 1] + rows[valid, 2]) / 2, 6)
    rows[valid, 10] = np.round((rows[valid, 3] + rows[valid, 4]) / 2, 6)
    rows[valid, 11] = np.round(
        (rows[valid, 9] + daily.dividend_sums[0]) / (rows[valid, 10] + daily.dividend_sums[1]), 5
    )
    values = np.array([daily.avg_ratio, daily.std_ratio, *daily.dividend_sums,
                       *daily.round_lots, *daily.prior_volumes, *daily.commission_rates], dtype=np.float64)
    return PreparedDay(daily.day, rows, values,
                       np.array([(s.start, s.end) for s in daily.sessions[0]], dtype=np.int64),
                       np.array([(s.start, s.end) for s in daily.sessions[1]], dtype=np.int64))
