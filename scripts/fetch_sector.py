"""Fetch MOEX sector-index membership per panel name -> data/raw/sector.csv.

MOEX ISS exposes no per-security industry field (the description block carries only the
security *type*). The only sector signal in the API is membership in a MOEX sector index.
For each secid we GET /iss/securities/{SECID}/indices.json and pick the sector index it
belongs to (MOEXOG/MOEXEU/.../MOEXCH), together with its membership FROM/TILL dates. Names
in no sector index get sector="" and the factor falls back to whole-market neutralization.
build_panel gates the label by FROM/TILL (a name gets its sector only on bars within
[FROM, TILL]; earlier bars fall back to whole-market), so a young sector index (e.g. MOEXRE)
never back-classifies a long-history name — no forward leak from applying a sector to bars
before its membership existed.

Run (after the panel exists):
    PYTHONPATH=src gigaevo_env/bin/python scripts/fetch_sector.py
"""
from __future__ import annotations

import time
from pathlib import Path

import pandas as pd
import requests

PANEL_DIR = Path("data/panel")
OUT = Path("data/raw/sector.csv")
IDX_URL = "https://iss.moex.com/iss/securities/{secid}/indices.json"
HDR = {"User-Agent": "evolve-alpha/1.0"}

# MOEX sector (industry) indices -> readable label.
SECTORS = {
    "MOEXOG": "oil_gas", "MOEXEU": "electric_utilities", "MOEXTL": "telecom",
    "MOEXMM": "metals_mining", "MOEXFN": "financials", "MOEXCN": "consumer",
    "MOEXIT": "it", "MOEXRE": "real_estate", "MOEXTN": "transport", "MOEXCH": "chemicals",
}


def universe() -> list[str]:
    secids: set[str] = set()
    for part in ("train", "val", "test"):
        p = PANEL_DIR / f"{part}.parquet"
        if p.exists():
            idx = pd.read_parquet(p, columns=[]).index.get_level_values("secid")
            secids |= set(map(str, idx.unique()))
    return sorted(secids)


def sector_of(sess: requests.Session, secid: str) -> tuple[str, str, str, str]:
    r = sess.get(IDX_URL.format(secid=secid), params={"iss.meta": "off"},
                 timeout=30, headers=HDR)
    r.raise_for_status()
    blk = r.json()["indices"]
    cols = blk["columns"]
    i_sec, i_from, i_till = cols.index("SECID"), cols.index("FROM"), cols.index("TILL")
    hits = [(str(row[i_sec]).upper(), str(row[i_from]), str(row[i_till]))
            for row in blk["data"] if str(row[i_sec]).upper() in SECTORS]
    if not hits:
        return "", "", "", ""

    def span_days(h: tuple[str, str, str]) -> int:
        try:
            return (pd.Timestamp(h[2]) - pd.Timestamp(h[1])).days
        except Exception:
            return 0

    code, d_from, d_till = max(hits, key=span_days)  # widest-span membership = representative
    return code, SECTORS[code], d_from, d_till


def main() -> None:
    secs = universe()
    if not secs:
        raise SystemExit("no panel found under data/panel/*.parquet; build the panel first")
    sess = requests.Session()
    rows = []
    for i, s in enumerate(secs, 1):
        try:
            code, name, d_from, d_till = sector_of(sess, s)
        except Exception as exc:  # noqa: BLE001
            code, name, d_from, d_till = "", "", "", ""
            print(f"[{i}/{len(secs)}] {s}: FAIL {type(exc).__name__}")
        rows.append({"secid": s, "sector_index": code, "sector": name,
                     "sector_from": d_from, "sector_till": d_till})
        print(f"[{i}/{len(secs)}] {s} -> {code or '(none)':8s} {name:18s} "
              f"{d_from or '-'}..{d_till or '-'}")
        time.sleep(0.05)
    df = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    n_known = int((df["sector"] != "").sum())
    print(f"\nwrote {OUT}: {len(df)} names, {n_known} with sector, "
          f"{len(df) - n_known} fallback (whole-market)")


if __name__ == "__main__":
    main()
