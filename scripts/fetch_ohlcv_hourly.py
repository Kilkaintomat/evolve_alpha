"""Fetch hourly OHLCV bars for the panel universe from the MOEX ISS candles API.

The intraday contour trades on hourly bars (signal from the previous hour, execution in the
current hour, forward return over the next hour), so it needs the same price/volume series as
the daily panel but at interval=60. This pulls hourly candles for every secid of the daily
panel universe plus the rename predecessors (FIVE for X5, AGRO for RAGR; T already carries the
whole TCSG history rescaled to post-split units) and caches them for a future
build_panel_hourly step.

Endpoints (verified 2026-08-13):
  stocks:  https://iss.moex.com/iss/engines/stock/markets/shares/securities/{SECID}/candles.json
  indices: https://iss.moex.com/iss/engines/stock/markets/index/securities/{SECID}/candles.json
Both return open/close/high/low/value/volume/begin/end, max 500 rows per page, paginated by
``start``. The market-level stock endpoint serves the main board group line (TQBR era spliced
with the pre-2014 main boards), matching how the daily archive was assembled. Hourly candles
exist from 2011-11-17 for the old names; MCFTRR has NO hourly candles, so the total-return
benchmark stays daily. ``vwap`` is derived as value/volume (the candles endpoint has no
WAPRICE); NUMTRADES is not available at all on this endpoint, so unlike data/raw/ohlcv.parquet
there is no ``num_trades`` column.

Output:
  data/raw/ohlcv_hourly.parquet   long format: begin, secid, open, high, low, close,
                                  volume, value, vwap  (sorted by secid, begin)
  data/raw/imoex_hourly.csv       begin, close (hourly IMOEX for beta/market context)
  data/raw/hourly_coverage.csv    per-secid bars, first/last bar, trading days
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import time

import pandas as pd
import requests

RAW_DIR = Path("data/raw")
PANEL_DIR = Path(os.environ.get("ALPHA_PANEL_DIR", "data/panel"))
CANDLES_URL = "https://iss.moex.com/iss/engines/stock/markets/{market}/securities/{secid}/candles.json"
START = "2011-11-01"  # hourly candles begin 2011-11-17 for the oldest names
INTERVAL = 60
_HDR = {"User-Agent": "evolve-alpha/1.0"}

# Ренеймы: у X5 и RAGR история под новым secid начинается только с переезда (2025-01-09 и
# 2025-02-17), ранние бары лежат под старыми расписками. Склейка — забота сборки панели,
# сюда они входят, чтобы сырьё было полным.
PREDECESSORS = ["FIVE", "AGRO"]


def panel_secids() -> list[str]:
    """The union of secids across the daily panel partitions (incl. delisted names)."""
    out: set[str] = set()
    for part in ("train", "val", "test"):
        path = PANEL_DIR / f"{part}.parquet"
        if not path.exists():
            raise FileNotFoundError(f"{path}: daily panel is the universe source, build it first")
        out |= set(pd.read_parquet(path, columns=[]).index.get_level_values("secid").unique())
    return sorted(out | set(PREDECESSORS))


def _get(sess: requests.Session, url: str, params: dict, tries: int = 5) -> requests.Response:
    """GET with retry/backoff to ride out flaky proxy/connection errors."""
    last: Exception | None = None
    for k in range(tries):
        try:
            r = sess.get(url, params=params, timeout=60, headers=_HDR)
            r.raise_for_status()
            return r
        except requests.exceptions.RequestException as exc:
            last = exc
            time.sleep(1.5 * (k + 1))
    raise last  # type: ignore[misc]


def fetch_candles(sess: requests.Session, secid: str, market: str,
                  start: str, till: str) -> pd.DataFrame:
    rows: list = []
    page = 0
    while True:
        params = {"interval": INTERVAL, "from": start, "till": till, "start": page,
                  "iss.meta": "off", "iss.only": "candles",
                  "candles.columns": "begin,open,high,low,close,volume,value"}
        resp = _get(sess, CANDLES_URL.format(market=market, secid=secid), params)
        block = resp.json()["candles"]["data"]
        if not block:
            break
        rows.extend(block)
        page += len(block)
        time.sleep(0.1)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows, columns=["begin", "open", "high", "low", "close", "volume", "value"])
    df["begin"] = pd.to_datetime(df["begin"])
    df["secid"] = secid
    for c in ("open", "high", "low", "close", "volume", "value"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df.dropna(subset=["begin"]).drop_duplicates("begin", keep="last")


def _finalize(frames: list[pd.DataFrame]) -> pd.DataFrame:
    df = pd.concat([f for f in frames if len(f)], ignore_index=True)
    df["vwap"] = (df["value"] / df["volume"]).where(df["volume"] > 0)
    df["volume"] = df["volume"].astype("int64")
    df = df[["begin", "secid", "open", "high", "low", "close", "volume", "value", "vwap"]]
    return (df.sort_values(["secid", "begin"])
              .drop_duplicates(["secid", "begin"], keep="last").reset_index(drop=True))


def _coverage(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("secid")["begin"]
    return pd.DataFrame({
        "bars": g.size(),
        "first_bar": g.min(),
        "last_bar": g.max(),
        "days": g.apply(lambda s: s.dt.normalize().nunique()),
    }).rename_axis("secid").reset_index()


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="refetch everything even if cached")
    ap.add_argument("--update", action="store_true",
                    help="append bars since the last cached date per secid")
    args = ap.parse_args(argv)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_stocks = RAW_DIR / "ohlcv_hourly.parquet"
    out_imoex = RAW_DIR / "imoex_hourly.csv"
    out_cov = RAW_DIR / "hourly_coverage.csv"
    if out_stocks.exists() and out_imoex.exists() and not (args.force or args.update):
        print(f"cached ({out_stocks}, {out_imoex}); use --force or --update")
        return

    cached = pd.DataFrame()
    if args.update and out_stocks.exists():
        cached = pd.read_parquet(out_stocks)
        # заступ в 2 дня перекрывает бары, дописанные биржей задним числом
        last = cached.groupby("secid")["begin"].max() - pd.Timedelta(days=2)

    secids = panel_secids()
    till = pd.Timestamp.today().strftime("%Y-%m-%d")
    sess = requests.Session()
    frames = [cached] if len(cached) else []
    for i, secid in enumerate(secids, 1):
        start = START
        if args.update and len(cached) and secid in last.index:
            start = last[secid].strftime("%Y-%m-%d")
        df = fetch_candles(sess, secid, "shares", start, till)
        frames.append(df)
        rng = f"{df['begin'].min()}..{df['begin'].max()}" if len(df) else "empty"
        print(f"[{i}/{len(secids)}] {secid}: {len(df):>6} bars {rng}", flush=True)

    stocks = _finalize(frames)
    stocks.to_parquet(out_stocks, index=False)
    cov = _coverage(stocks)
    cov.to_csv(out_cov, index=False)
    print(f"\nwrote {out_stocks} ({len(stocks):,} rows, {stocks['secid'].nunique()} names) "
          f"and {out_cov}")

    print("IMOEX: fetching hourly candles ...", flush=True)
    imoex = fetch_candles(sess, "IMOEX", "index", START, till)
    imoex[["begin", "close"]].sort_values("begin").to_csv(out_imoex, index=False)
    print(f"wrote {out_imoex} ({len(imoex):,} rows, "
          f"{imoex['begin'].min()}..{imoex['begin'].max()})")


if __name__ == "__main__":
    main()
