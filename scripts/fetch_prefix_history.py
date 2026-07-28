#!/usr/bin/env python
"""Догрузка истории ДО начала курированного архива: первый год окна обучения.

Проблема. Тринадцать имён курированного архива (GAZP, ROSN, SNGS, GMKN, CHMF, NLMK, MAGN,
PLZL, SIBN, AFKS, BSPB, FESH, SELG) начинаются 2014-06-09: с этой даты ведёт историю доска
TQBR, из которой собран архив. Вселенная оценивания требует 250 баров истории, поэтому такое
имя входит в неё только к середине 2015 года. Вместе с обрезанным дивидендным рядом это и
даёт 21 имя во вселенной за 2014 год при цели около полусотни.

Решение. ISS отдаёт историю на уровне РЫНКА, а не доски: там те же бумаги видны с января
2013 года (на прежних досках EQNL, EQBR). Скрипт качает этот префикс и пишет его отдельным
файлом; склейкой занимается build_panel, он же сверяет цены на пересечении и отказывается
клеить имя, у которого они разошлись.

Выход: data/raw/prefix_ohlcv.parquet (та же схема, что extra_ohlcv.parquet) и отчёт
data/raw/prefix_coverage.csv.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/fetch_prefix_history.py
    PYTHONPATH=src .venv/bin/python scripts/fetch_prefix_history.py --start 2012-01-01
"""
from __future__ import annotations

import argparse
import io
import os
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from fetch_extra_stocks import fetch_history  # noqa: E402

RAW_DIR = Path(os.environ.get("ALPHA_RAW_DIR", "data/raw"))
RAW_ZIP = Path(os.environ.get("ALPHA_RAW_ZIP", "data/1_day_ticker_data.zip"))
REFERENCE_TICKERS = {"USD", "BRENT", "RUONIA"}


def archive_first_bars() -> dict[str, pd.Timestamp]:
    """Первый бар каждой бумаги курированного архива."""
    out: dict[str, pd.Timestamp] = {}
    with zipfile.ZipFile(RAW_ZIP) as zf:
        for name in zf.namelist():
            base = os.path.basename(name)
            if (name.endswith("/") or name.startswith("__MACOSX")
                    or base.startswith("~$") or not base.lower().endswith(".xlsx")):
                continue
            secid = os.path.splitext(base)[0].upper()
            if secid in REFERENCE_TICKERS:
                continue
            df = pd.read_excel(io.BytesIO(zf.read(name)), engine="openpyxl")
            col = next((c for c in df.columns if str(c).strip().lower() == "date"), None)
            if col is None:
                continue
            s = df[col]
            # даты в архиве лежат порядковым номером Excel
            dates = (pd.Timestamp("1899-12-30")
                     + pd.to_timedelta(pd.to_numeric(s, errors="coerce").round(), unit="D")
                     if pd.api.types.is_numeric_dtype(s)
                     else pd.to_datetime(s, errors="coerce"))
            dates = pd.Series(dates).dropna()
            if len(dates):
                out[secid] = pd.Timestamp(dates.min())
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2013-01-01",
                    help="с какой даты тянуть префикс (панель начинается 2013-03-01)")
    ap.add_argument("--after", default="2013-06-01",
                    help="имена, чей архив начинается позже этой даты, получают префикс")
    ap.add_argument("--overlap-days", type=int, default=60,
                    help="сколько дней истории тянуть ЗА начало архива: на этом отрезке "
                         "build_panel сверяет цены двух источников перед склейкой")
    a = ap.parse_args()

    first = archive_first_bars()
    cutoff = pd.Timestamp(a.after)
    todo = sorted(s for s, d in first.items() if d > cutoff)
    print(f"в архиве {len(first)} бумаг, префикс нужен {len(todo)}: {', '.join(todo)}")
    if not todo:
        return

    sess = requests.Session()
    sess.headers["User-Agent"] = "evolve_alpha/prefix-history"
    frames, report = [], []
    for i, secid in enumerate(todo, 1):
        # Тянем ЗА начало архива: перекрытие нужно build_panel, чтобы сверить цены двух
        # источников на одних и тех же барах и отказаться клеить имя, у которого они
        # разошлись. Сама склейка берёт только бары строго до начала архива.
        stop = (first[secid] + pd.Timedelta(days=a.overlap_days)).date()
        h = fetch_history(sess, secid, a.start, str(stop))
        if h.empty:
            print(f"  [{i}/{len(todo)}] {secid}: префикса нет")
            report.append({"secid": secid, "archive_first": str(first[secid].date()),
                           "prefix_bars": 0, "overlap_bars": 0,
                           "prefix_first": "", "prefix_last": ""})
            continue
        frames.append(h)
        cal = pd.DatetimeIndex(h["begin"])
        n_pre = int((cal < first[secid]).sum())
        report.append({"secid": secid, "archive_first": str(first[secid].date()),
                       "prefix_bars": n_pre, "overlap_bars": int(len(h) - n_pre),
                       "prefix_first": str(cal.min().date()),
                       "prefix_last": str(cal.max().date())})
        print(f"  [{i}/{len(todo)}] {secid}: {n_pre} баров до архивного "
              f"{first[secid].date()} (с {cal.min().date()}), "
              f"перекрытие {len(h) - n_pre} баров", flush=True)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if frames:
        hist = pd.concat(frames, ignore_index=True)
        hist.to_parquet(RAW_DIR / "prefix_ohlcv.parquet", index=False)
        print(f"\nпрефикс истории: {len(hist):,} строк -> {RAW_DIR / 'prefix_ohlcv.parquet'}")
    rep = pd.DataFrame(report)
    rep.to_csv(RAW_DIR / "prefix_coverage.csv", index=False)
    print(f"отчёт: {RAW_DIR / 'prefix_coverage.csv'}")


if __name__ == "__main__":
    main()
