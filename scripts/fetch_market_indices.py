"""Fetch daily IMOEX and MCFTRR index history from the MOEX ISS API into data/raw.

IMOEX (price index) is the market series for beta residualization; MCFTRR (total-return
index) is the champion's absolute benchmark. Neither ships in the ticker zip, so we pull them
from ISS once and cache as CSV with columns ``date,close``. Re-runs refresh only when the
cache is missing or ``--force`` is given.

Endpoint (verified):
  https://iss.moex.com/iss/history/engines/stock/markets/index/securities/{SECID}.json
  paginated by ``start`` until the returned history block is empty.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd
import requests

RAW_DIR = Path("data/raw")
ISS_URL = "https://iss.moex.com/iss/history/engines/stock/markets/index/securities/{secid}.json"
START = "2012-01-01"  # headroom before TRAIN start (2013-05-31) for warmup and the beta window


def fetch_index(secid: str, start: str = START, till: str | None = None) -> pd.DataFrame:
    """Return a daily (date, close) frame for *secid* from ISS, following pagination."""
    till = till or pd.Timestamp.today().strftime("%Y-%m-%d")
    rows: list = []
    page = 0
    sess = requests.Session()
    while True:
        params = {
            "from": start, "till": till, "start": page,
            "iss.meta": "off", "iss.only": "history",
            "history.columns": "TRADEDATE,CLOSE",
        }
        resp = sess.get(ISS_URL.format(secid=secid), params=params, timeout=60,
                        headers={"User-Agent": "evolve-alpha/1.0"})
        resp.raise_for_status()
        block = resp.json()["history"]["data"]
        if not block:
            break
        rows.extend(block)
        page += len(block)
        time.sleep(0.1)
    df = pd.DataFrame(rows, columns=["date", "close"])
    df["date"] = pd.to_datetime(df["date"])
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    return df.dropna(subset=["close"]).drop_duplicates("date").sort_values("date").reset_index(drop=True)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="refetch even if cached")
    args = ap.parse_args(argv)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for secid, name in (("IMOEX", "imoex"), ("MCFTRR", "mcftrr")):
        out = RAW_DIR / f"{name}.csv"
        if out.exists() and out.stat().st_size > 0 and not args.force:
            print(f"{name}: cached ({out})")
            continue
        print(f"{name}: fetching {secid} from ISS ...")
        df = fetch_index(secid)
        df.to_csv(out, index=False)
        print(f"{name}: {len(df)} rows {df['date'].min().date()}..{df['date'].max().date()} -> {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
