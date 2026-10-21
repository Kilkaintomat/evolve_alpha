"""Causal NHF 30-minute features on the hourly decision grid. No engine dependency."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import tarfile

import numpy as np
import pandas as pd

EXCLUDED = {"trades/sweep_slippage": "requires the last execution in the full day's file"}
ADDITIVE = {"trade_count", "notional_turnover", "volume_check"}


def hourly_feature(frame, feature, *, lag_minutes=30):
    """Value is usable only after its 30-minute window closes plus publication lag.

    Hour h is decided at h+1. An availability timestamp exactly on h+1 belongs
    to h; all other timestamps are rounded up to the next decision boundary.
    This is an aggregation of completed source windows, not a recomputed feature.
    """
    if type(lag_minutes) is not int or lag_minutes < 0:
        raise ValueError("NHF publication lag must be an integer >= 0")
    if not isinstance(frame.index, pd.DatetimeIndex) or frame.index.tz is None or frame.index.hasnans:
        raise ValueError("NHF candle_start must be timezone-aware (Europe/Moscow)")
    if frame.index.has_duplicates or frame.columns.has_duplicates:
        raise ValueError("NHF duplicate timestamps/tickers")
    frame = frame.sort_index().astype(float)
    if np.isinf(frame.to_numpy()).any():
        raise ValueError("NHF infinity is invalid; use NaN for unavailable observations")
    starts = frame.index.tz_convert("Europe/Moscow").tz_localize(None)
    if not starts.equals(starts.floor("30min")):
        raise ValueError("NHF candle_start must be on a 30-minute grid")
    minute_ns = 60_000_000_000
    available_ns = starts.as_unit("ns").asi8 + (30 + lag_minutes) * minute_ns
    hour_ns = 60 * minute_ns
    hour = pd.to_datetime(((available_ns - 1) // hour_ns) * hour_ns)
    grouped = frame.groupby(hour)
    result = grouped.sum(min_count=1) if feature in ADDITIVE else grouped.mean()
    result.index.name, result.columns.name = "begin", "secid"
    return result


def export_features(source, output, *, lag_minutes=30):
    """Stream an archive of hourly features. Reads the source without modifying it."""
    source = Path(source)
    paths = [(group, p) for group in ("trades", "order_log")
             for p in sorted((source / group / "parquet").glob("*.parquet"))
             if f"{group}/{p.stem}" not in EXCLUDED]
    if not paths:
        raise ValueError(f"NHF parquet files not found under {source}")
    meta = {"version": 1, "publication_lag_minutes": lag_minutes,
            "availability": "candle_start + 30min + publication lag <= hourly bar close",
            "aggregation": "sum for trade_count/notional_turnover/volume_check; mean of available 30min windows otherwise; no ffill",
            "excluded": EXCLUDED, "source_sha256": {}, "columns": [], "coverage": {}}
    with tarfile.open(fileobj=output, mode="w|") as archive:
        def add(name, content):
            item = tarfile.TarInfo(name)
            item.size = len(content)
            archive.addfile(item, io.BytesIO(content))
        for group, path in paths:
            col = f"nhf_{group}_{path.stem}"
            raw = path.read_bytes()
            frame = hourly_feature(pd.read_parquet(io.BytesIO(raw)), path.stem, lag_minutes=lag_minutes)
            meta["source_sha256"][col] = hashlib.sha256(raw).hexdigest()
            meta["columns"].append(col)
            valid = frame.notna().any(axis=1)
            meta["coverage"][col] = {"start": str(frame.index[valid].min()), "end": str(frame.index[valid].max())}
            buf = io.BytesIO()
            frame.to_parquet(buf)
            add(col + ".parquet", buf.getvalue())
        add("nhf_columns.json", (json.dumps(meta, ensure_ascii=False, indent=2) + "\n").encode())


def extra_metadata(directory, prefix):
    path = Path(directory) / "nhf_columns.json"
    meta = json.loads(path.read_text())
    columns = [c for c in meta["columns"] if c.startswith(prefix)]
    if not columns:
        raise ValueError(f"{path}: no columns match {prefix!r}")
    return meta, columns


if __name__ == "__main__":
    import argparse
    import sys
    ap = argparse.ArgumentParser(description="Export NHF hourly features to a tar stream on stdout")
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--lag-minutes", type=int, default=30)
    args = ap.parse_args()
    export_features(args.source, sys.stdout.buffer, lag_minutes=args.lag_minutes)
