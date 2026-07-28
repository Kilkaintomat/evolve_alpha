#!/usr/bin/env python
"""Догрузка бумаг MOEX, которых нет в курированном архиве data/1_day_ticker_data.zip.

Панель до сих пор собиралась из пятидесяти xlsx-файлов, где есть цена, дивиденд и
коэффициент сплита. Чтобы вселенная оценивания на окне обучения стала шире, недостающие
имена берутся напрямую с ISS:

  история  history/engines/stock/markets/shares/boards/TQBR/securities/{SECID}
           TRADEDATE, CLOSE, OPEN, HIGH, LOW, VOLUME, VALUE, WAPRICE, NUMTRADES
  дивиденды securities/{SECID}/dividends  (registryclosedate, value, currencyid)

Две вещи, которые здесь нельзя сделать молча.

1. Дата дивиденда. ISS отдаёт дату закрытия реестра, а курированный архив ставит дивиденд
   ЗА ДЕНЬ до неё (проверено на GAZP и LKOH: 2014-07-16 против 2014-07-17 и так далее).
   Чтобы новые имена жили по той же конвенции, дата сдвигается на один торговый день назад
   по календарю самой бумаги.
2. Глубина ряда дивидендов у ISS разная: у SBER записи начинаются с 2019 года, у MTSS с
   2018, хотя обе платили и раньше. Поэтому скрипт печатает по каждому имени, с какого года
   есть дивиденды, и сколько лет окна обучения остаются без записей: имя с дырой даёт
   заниженную полную доходность, и брать его в панель нельзя без явного решения.

Валюта: записи не в рублях пропускаются с предупреждением (пересчёт по курсу дня внёс бы
ещё один источник ошибки в полную доходность).

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/fetch_extra_stocks.py --min-months 100 --min-value 10e6
"""
from __future__ import annotations

import argparse
import os
import sys
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

# История берётся на уровне РЫНКА, а не доски: у многих бумаг данные доски TQBR начинаются
# только с 2014-06-09, тогда как на прежних досках (EQNL, EQBR) торги видны с 2013 года.
# Дубликаты по дате разрешаются в пользу строки с наибольшим оборотом, то есть основной
# доски дня.
HIST = "https://iss.moex.com/iss/history/engines/stock/markets/shares/securities/{secid}.json"
DIVIDENDS = "https://iss.moex.com/iss/securities/{secid}/dividends.json"
RAW_DIR = Path(os.environ.get("ALPHA_RAW_DIR", "data/raw"))
RAW_ZIP = Path(os.environ.get("ALPHA_RAW_ZIP", "data/1_day_ticker_data.zip"))
HIST_COLS = "BOARDID,TRADEDATE,CLOSE,OPEN,HIGH,LOW,VOLUME,VALUE,WAPRICE,NUMTRADES"
PAUSE = 0.1
TIMEOUT = 30


def _get(sess: requests.Session, url: str, params: dict) -> dict:
    for attempt in range(5):
        try:
            r = sess.get(url, params=params, timeout=TIMEOUT)
            if r.status_code == 200:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"ISS не ответил: {url} {params}")


def zip_tickers() -> set[str]:
    if not RAW_ZIP.exists():
        return set()
    with zipfile.ZipFile(RAW_ZIP) as zf:
        names = [n for n in zf.namelist()
                 if n.lower().endswith(".xlsx") and not n.startswith("__MACOSX")
                 and not os.path.basename(n).startswith("~$")]
    return {os.path.splitext(os.path.basename(n))[0].upper() for n in names}


def fetch_history(sess: requests.Session, secid: str, start: str, stop: str) -> pd.DataFrame:
    """Полная дневная история бумаги; ISS отдаёт страницами по сто строк."""
    rows: list[list] = []
    cursor = 0
    while True:
        js = _get(sess, HIST.format(secid=secid),
                  {"iss.meta": "off", "iss.only": "history", "from": start, "till": stop,
                   "start": cursor, "history.columns": HIST_COLS})
        data = js.get("history", {}).get("data", [])
        if not data:
            break
        rows.extend(data)
        cursor += len(data)
        time.sleep(PAUSE)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows, columns=HIST_COLS.split(","))
    df = df.rename(columns={"TRADEDATE": "begin", "CLOSE": "close", "OPEN": "open",
                            "HIGH": "high", "LOW": "low", "VOLUME": "volume",
                            "VALUE": "value", "WAPRICE": "vwap", "NUMTRADES": "num_trades"})
    df["begin"] = pd.to_datetime(df["begin"])
    df["secid"] = secid
    for c in ("close", "open", "high", "low", "volume", "value", "vwap", "num_trades"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["begin", "close"])
    # одна дата может прийти с нескольких досок: берём строку с наибольшим оборотом
    df = (df.sort_values(["begin", "value"], ascending=[True, False])
            .drop_duplicates("begin", keep="first")
            .sort_values("begin"))
    return df.drop(columns=[c for c in ("BOARDID",) if c in df.columns])


def fetch_dividends(sess: requests.Session, secid: str) -> pd.DataFrame:
    js = _get(sess, DIVIDENDS.format(secid=secid), {"iss.meta": "off"})
    block = js.get("dividends", {})
    data = block.get("data", [])
    if not data:
        return pd.DataFrame(columns=["secid", "registry_date", "value", "currency"])
    cols = [c.lower() for c in block["columns"]]
    df = pd.DataFrame(data, columns=cols)
    df = df.rename(columns={"registryclosedate": "registry_date", "currencyid": "currency"})
    df["registry_date"] = pd.to_datetime(df["registry_date"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.dropna(subset=["registry_date", "value"])[
        ["secid", "registry_date", "value", "currency"]]


def to_ex_dates(div: pd.DataFrame, calendar: pd.DatetimeIndex) -> pd.Series:
    """Дивиденды на торговый день ПЕРЕД датой закрытия реестра (конвенция архива)."""
    out = pd.Series(0.0, index=calendar)
    for _, r in div.iterrows():
        if str(r["currency"]).upper() not in ("RUB", "SUR", ""):
            print(f"    пропуск дивиденда не в рублях: {r['secid']} {r['registry_date'].date()} "
                  f"{r['value']} {r['currency']}")
            continue
        prior = calendar[calendar < r["registry_date"]]
        if len(prior) == 0:
            continue
        out.loc[prior[-1]] += float(r["value"])
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--screen", default="data/raw/moex_screen.csv")
    ap.add_argument("--min-months", type=int, default=100)
    ap.add_argument("--min-value", type=float, default=10e6)
    ap.add_argument("--start", default="2013-01-01")
    ap.add_argument("--stop", default=str(pd.Timestamp.today().date()))
    ap.add_argument("--fit-start", default="2014-01-01")
    ap.add_argument("--fit-stop", default="2022-12-31")
    a = ap.parse_args()

    screen = pd.read_csv(a.screen)
    have = zip_tickers()
    cand = screen[(screen["months_traded"] >= a.min_months)
                  & (screen["median_value_rub"] >= a.min_value)].copy()
    cand["in_zip"] = cand["secid"].isin(have)
    todo = cand[~cand["in_zip"]].sort_values("median_value_rub", ascending=False)
    print(f"ликвидных на окне обучения: {len(cand)} (в архиве уже {int(cand['in_zip'].sum())}), "
          f"качаю {len(todo)} новых")

    sess = requests.Session()
    sess.headers["User-Agent"] = "evolve_alpha/extra-stocks"
    fit = (pd.Timestamp(a.fit_start), pd.Timestamp(a.fit_stop))

    hist_frames, div_frames, report = [], [], []
    for i, row in enumerate(todo.itertuples(), 1):
        secid = row.secid
        h = fetch_history(sess, secid, a.start, a.stop)
        if h.empty:
            print(f"  [{i}/{len(todo)}] {secid}: истории нет, пропуск")
            continue
        d = fetch_dividends(sess, secid)
        time.sleep(PAUSE)
        cal = pd.DatetimeIndex(h["begin"])
        in_fit = h[(h["begin"] >= fit[0]) & (h["begin"] <= fit[1])]
        div_fit = d[(d["registry_date"] >= fit[0]) & (d["registry_date"] <= fit[1])]
        years_with_div = sorted({int(x.year) for x in div_fit["registry_date"]})
        fit_years = sorted({int(x.year) for x in in_fit["begin"]})
        gap_years = [y for y in fit_years if y not in years_with_div]
        hist_frames.append(h)
        if not d.empty:
            div_frames.append(d)
        report.append({"secid": secid, "bars": len(h), "bars_fit": len(in_fit),
                       "first_bar": str(cal.min().date()), "last_bar": str(cal.max().date()),
                       "median_value_rub": float(row.median_value_rub),
                       "n_div_total": len(d), "n_div_fit": len(div_fit),
                       "first_div": str(d["registry_date"].min().date()) if len(d) else "",
                       "years_without_dividends_in_fit": len(gap_years),
                       "gap_years": ",".join(str(y) for y in gap_years)})
        print(f"  [{i}/{len(todo)}] {secid}: {len(h)} баров {cal.min().date()}..{cal.max().date()}, "
              f"дивидендов на окне {len(div_fit)}, лет без записей {len(gap_years)}", flush=True)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if hist_frames:
        hist = pd.concat(hist_frames, ignore_index=True)
        hist.to_parquet(RAW_DIR / "extra_ohlcv.parquet", index=False)
        print(f"\nистория: {len(hist):,} строк -> {RAW_DIR / 'extra_ohlcv.parquet'}")
    if div_frames:
        div = pd.concat(div_frames, ignore_index=True)
        div.to_csv(RAW_DIR / "extra_dividends.csv", index=False)
        print(f"дивиденды: {len(div)} записей -> {RAW_DIR / 'extra_dividends.csv'}")
    rep = pd.DataFrame(report).sort_values("median_value_rub", ascending=False)
    rep.to_csv(RAW_DIR / "extra_coverage.csv", index=False)
    print(f"покрытие: {RAW_DIR / 'extra_coverage.csv'}")

    clean = rep[rep["years_without_dividends_in_fit"] == 0]
    print(f"\nбез дыр в дивидендах на окне обучения: {len(clean)} из {len(rep)}")
    print(rep[["secid", "bars_fit", "first_div", "years_without_dividends_in_fit"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()
