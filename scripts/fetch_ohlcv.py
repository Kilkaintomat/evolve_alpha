"""Fetch daily OHLCV and shares outstanding for the panel names from the MOEX ISS API.

The zip is close-only, so the volume/OHLC factors (Amihud, turnover, spread, Pastor-Stambaugh,
formulaic alphas) need raw microstructure data. This pulls daily bars for each stock from the
TQBR board and each name's ISSUESIZE (shares outstanding), caching them for scripts/build_panel.py.

Endpoints (verified):
  OHLCV:  https://iss.moex.com/iss/history/engines/stock/markets/shares/boards/TQBR/securities/{SECID}.json
  shares: https://iss.moex.com/iss/securities/{SECID}.json  (description block, ISSUESIZE)
"""
from __future__ import annotations

import argparse
import os
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

RAW_DIR = Path("data/raw")
RAW_ZIP = Path(os.environ.get("ALPHA_RAW_ZIP", "data/1_day_ticker_data.zip"))
REFERENCE_TICKERS = {"USD", "BRENT", "RUONIA"}
HIST_URL = "https://iss.moex.com/iss/history/engines/stock/markets/shares/boards/TQBR/securities/{secid}.json"
SEC_URL = "https://iss.moex.com/iss/securities/{secid}.json"
START = "2012-01-01"
HIST_COLS = "TRADEDATE,OPEN,LOW,HIGH,CLOSE,VOLUME,VALUE,WAPRICE,NUMTRADES"
_HDR = {"User-Agent": "evolve-alpha/1.0"}


def stock_secids() -> list[str]:
    """The stock tickers of the panel universe (all zip .xlsx except reference series)."""
    with zipfile.ZipFile(RAW_ZIP) as zf:
        out = set()
        for name in zf.namelist():
            base = os.path.basename(name)
            if (name.endswith("/") or name.startswith("__MACOSX")
                    or base.startswith("~$") or not base.lower().endswith(".xlsx")):
                continue
            stem = os.path.splitext(base)[0].upper()
            if stem not in REFERENCE_TICKERS:
                out.add(stem)
    return sorted(out)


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


def fetch_ohlcv(sess: requests.Session, secid: str, till: str) -> pd.DataFrame:
    rows: list = []
    page = 0
    while True:
        params = {"from": START, "till": till, "start": page, "iss.meta": "off",
                  "iss.only": "history", "history.columns": HIST_COLS}
        resp = _get(sess, HIST_URL.format(secid=secid), params)
        block = resp.json()["history"]["data"]
        if not block:
            break
        rows.extend(block)
        page += len(block)
        time.sleep(0.05)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows, columns=["begin", "open", "low", "high", "close",
                                     "volume", "value", "vwap", "num_trades"])
    df["begin"] = pd.to_datetime(df["begin"])
    df["secid"] = secid
    for c in ("open", "low", "high", "close", "volume", "value", "vwap", "num_trades"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df.dropna(subset=["begin"]).drop_duplicates("begin")


def fetch_shares(sess: requests.Session, secid: str) -> float:
    try:
        resp = _get(sess, SEC_URL.format(secid=secid), {"iss.meta": "off", "iss.only": "description"})
        for row in resp.json()["description"]["data"]:
            if row and str(row[0]).upper() == "ISSUESIZE":
                return float(row[2])
    except Exception:
        pass
    return float("nan")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="refetch even if cached")
    args = ap.parse_args(argv)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_ohlcv, out_shares = RAW_DIR / "ohlcv.parquet", RAW_DIR / "shares.csv"
    if out_ohlcv.exists() and out_shares.exists() and not args.force:
        print(f"cached ({out_ohlcv}, {out_shares})")
        return

    secids = stock_secids()
    till = pd.Timestamp.today().strftime("%Y-%m-%d")
    sess = requests.Session()
    frames, shares = [], {}
    for i, secid in enumerate(secids, 1):
        df = fetch_ohlcv(sess, secid, till)
        sh = fetch_shares(sess, secid)
        shares[secid] = sh
        frames.append(df)
        rng = f"{df['begin'].min().date()}..{df['begin'].max().date()}" if len(df) else "empty"
        print(f"[{i}/{len(secids)}] {secid}: {len(df):>5} bars {rng} shares={sh:.4g}")

    panel = pd.concat([f for f in frames if len(f)], ignore_index=True)
    panel = panel[["begin", "secid", "open", "high", "low", "close",
                   "volume", "value", "vwap", "num_trades"]].sort_values(["secid", "begin"])
    panel.to_parquet(out_ohlcv, index=False)
    pd.Series(shares, name="shares_out").rename_axis("secid").reset_index().to_csv(out_shares, index=False)
    print(f"\nwrote {out_ohlcv} ({len(panel):,} rows, {panel['secid'].nunique()} names) and {out_shares}")


if __name__ == "__main__":
    main()
