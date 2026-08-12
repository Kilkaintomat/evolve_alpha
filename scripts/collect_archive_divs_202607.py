#!/usr/bin/env python
"""Дивиденды 50 архивных имён с реестром в июне-августе 2026 с закрытияреестров.рф.

ISS securities/{secid}/dividends за июнь-июль 2026 пуст по всем 50 именам (лаг
источника, проверено 2026-08-04), поэтому единственный рабочий источник — страницы
эмитентов на закрытияреестров.рф (тот же сайт, что у fetch_dividends_backfill.py,
парсер переиспользован). Слаги взяты из индекса «Дивидендные истории А-Я» самого сайта.

Выход: data/raw/archive_divs_202607.csv (secid, registry_date, value) — читается
scripts/extend_archive_202607.py. Имена без страницы на сайте печатаются отдельным
списком для ручной проверки.

Запуск: PYTHONPATH=src .venv/bin/python scripts/collect_archive_divs_202607.py
"""
from __future__ import annotations

import importlib.util
import os
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = Path(os.environ.get("ALPHA_RAW_DIR", ROOT / "data" / "raw"))
SRC_ZIP = Path(os.environ.get("ALPHA_RAW_ZIP", ROOT / "data" / "1_day_ticker_data.zip"))
OUT = RAW_DIR / "archive_divs_202607.csv"
LO, HI = pd.Timestamp("2026-06-02"), pd.Timestamp("2026-08-03")

spec = importlib.util.spec_from_file_location(
    "fb", ROOT / "scripts" / "fetch_dividends_backfill.py")
fb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fb)

# Тикер -> слаг страницы. Из индекса /_/ сайта; тип акции у всех 50 обыкновенный
# (префы в архиве не представлены).
SLUGS: dict[str, str] = {
    "AFKS": "afk-sistema", "AFLT": "aeroflot", "ALRS": "alrosa", "BSPB": "bank-sankt-peterburg",
    "CHMF": "severstal", "EUTR": "evrotrans", "FLOT": "sovkomflot", "GAZP": "gazprom",
    "GMKN": "norilskiy-nikel", "HEAD": "hedhanter", "IRAO": "inter-rao", "LKOH": "lukoyl",
    "MAGN": "mmk", "MGNT": "magnit", "MOEX": "moskovskaya-birzha", "MTLR": "mechel",
    "MTSS": "mts", "NLMK": "nlmk", "NVTK": "novatek", "OZON": "ozon", "PHOR": "fosagro",
    "PIKK": "pik", "PLZL": "polyus", "POSI": "gruppa-pozitiv", "RAGR": "rusagro",
    "ROSN": "rosneft", "RTKM": "rostelekom", "RUAL": "rusal", "SBER": "sberbank",
    "SELG": "seligdar", "SFIN": "esefay", "SIBN": "gazprom-neft", "SMLT": "samolet",
    "SNGS": "surgutneftegaz", "SVCB": "sovkombank", "T": "t-tehnologii", "TATN": "tatneft",
    "UPRO": "yunipro", "VTBR": "vtb", "X5": "x5", "YDEX": "yandeks",
}
# Нет страницы на сайте (новые/неплатящие имена) — проверяются руками:
NO_PAGE = ["ASTR", "ENPG", "FESH", "IVAT", "RNFT", "SPBE", "UGLD", "VKCO", "WUSH"]


def main() -> None:
    zf = zipfile.ZipFile(SRC_ZIP)
    stocks = sorted({os.path.splitext(os.path.basename(n))[0].upper()
                     for n in zf.namelist()
                     if n.endswith(".xlsx") and not n.startswith("__MACOSX")
                     and not os.path.basename(n).startswith("~$")}
                    - {"USD", "BRENT", "RUONIA"})
    unmapped = [s for s in stocks if s not in SLUGS and s not in NO_PAGE]
    if unmapped:
        raise SystemExit(f"нет слага и нет в NO_PAGE: {unmapped}")

    sess = requests.Session()
    sess.headers["User-Agent"] = "Mozilla/5.0"
    rows = []
    for secid in stocks:
        slug = SLUGS.get(secid)
        if slug is None:
            continue
        try:
            page = fb.fetch_page(sess, slug)
        except (FileNotFoundError, RuntimeError) as e:
            print(f"{secid}: {e}")
            continue
        recs = fb.parse_page(page, secid, fb.ORDINARY)
        if recs.empty:
            time.sleep(fb.PAUSE)
            continue
        got = recs[(recs["registry_date"] >= LO) & (recs["registry_date"] <= HI)
                   & (recs["value"] > 0)]
        for _, r in got.iterrows():
            rows.append({"secid": secid, "registry_date": r["registry_date"],
                         "value": float(r["value"])})
            print(f"  {secid}: реестр {r['registry_date'].date()}, {r['value']} руб "
                  f"({r.get('period', '')})")
        time.sleep(fb.PAUSE)

    df = pd.DataFrame(rows, columns=["secid", "registry_date", "value"])
    df.to_csv(OUT, index=False)
    print(f"{len(df)} записей -> {OUT}")
    print("без страницы (проверить руками):", ", ".join(NO_PAGE))


if __name__ == "__main__":
    main()
