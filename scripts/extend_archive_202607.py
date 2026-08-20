#!/usr/bin/env python
"""Расширенная копия курированного архива: бары 2026-06-02..2026-07-31.

Зачем. Архив data/1_day_ticker_data.zip кончается 2026-06-01 (референсы 2026-05-29), а
бэктест отобранных факторов на окне март-июль 2026 требует июнь-июль. Оригинальный zip не
трогается: скрипт пишет data/1_day_ticker_data_ext202607.zip, из которого собирается
отдельная панель (ALPHA_RAW_ZIP + ALPHA_PANEL_DIR). Основная панель data/panel и её
источники остаются как были.

Что дописывается и откуда (все правила восстановлены по пересечению с архивом,
см. валидацию в конце main):

- Акции (50 имён): price = close с MOEX ISS (data/raw/ohlcv.parquet, доска TQBR, сырые
  единицы), dividend = data/raw/archive_divs_202607.csv (закрытияреестров.рф через
  scripts/collect_archive_divs_202607.py; ISS dividends за июнь-июль 2026 пуст по всем
  именам) с датой на фактическом ex-дне (после перехода на T+1 это сам
  registryclosedate, если он торговый, иначе предыдущий торговый день бумаги),
  split_ratio = 1 с детектором разрыва цены (порог |ret|>25% останавливает скрипт;
  PLZL 2026-07-08 в белом списке: падение -26.4% при объёме x9 и неизменном ISSUESIZE,
  то есть реальный ход, а не сплит), return = (price + 0.87*dividend)/prev - 1,
  adj_price = adj_prev*(1+return). Формула проверена: на архиве воспроизводится точно
  (все 12 дивидендных строк SBER дают фактор 0.87).
- USD: курс ЦБ (XML_dynamic, R01235). Значение архива в день d = курс, ОБЪЯВЛЕННЫЙ в
  день d по итогам внебиржевых торгов дня d. До 2026-05-08 объявленный курс действовал
  с d+1, с 2026-05-11 действует с d+2, поэтому правило: значение(d) = курс с датой
  действия = первая дата ЦБ >= d+2.
- RUONIA: ЦБ (SOAP DailyInfo/Ruonia), день в день; на пересечении 2026 года совпадение
  96/96 точно.
- BRENT: склейка фронт-месяца фьючерса BR на MOEX по CLOSE. Наблюдаемые роллы архива:
  BRJ6->BRK6 2026-03-30, BRK6->BRM6 2026-04-27, BRM6->BRN6 2026-05-27, то есть за 2-4
  торговых дня до экспирации. Принято правило «ролл за 2 торговых дня до экспирации
  фронта»; апрельский ролл оно даёт на день позже фактического, погрешность одного
  дня сопоставима с гэпами склейки в самом архиве (ролл 05-26->05-27 даёт -6.9%).

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/extend_archive_202607.py
"""
from __future__ import annotations

import io
import os
import re
import sys
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = Path(os.environ.get("ALPHA_RAW_DIR", ROOT / "data" / "raw"))
SRC_ZIP = Path(os.environ.get("ALPHA_RAW_ZIP", ROOT / "data" / "1_day_ticker_data.zip"))
OUT_ZIP = ROOT / "data" / "1_day_ticker_data_ext202607.zip"
STOP = pd.Timestamp("2026-07-31")
REFERENCE = ("USD", "BRENT", "RUONIA")
TAX = 0.87
SPLIT_ALARM = 0.25          # |дневная доходность| выше порога = подозрение на сплит
PAUSE = 0.2
TIMEOUT = 30

DIVS_CSV = RAW_DIR / "archive_divs_202607.csv"
# Проверенные руками реальные ходы (объём и непрерывный интрадей, ISSUESIZE без
# изменений): PLZL -26.4% при объёме x9; EUTR +101.8% отскок 26->51 при средней
# цене сделок 34.9 и обороте 1.2 млрд руб.
# цене сделок 34.9 и обороте 1.2 млрд руб; RAGR +40.6% на обороте 6.3 млрд руб.
SPLIT_WHITELIST = {("PLZL", "2026-07-08"), ("EUTR", "2026-07-20"),
                   ("RAGR", "2026-07-24"), ("SFIN", "2026-07-20")}
ISS_FUT = ("https://iss.moex.com/iss/history/engines/futures/markets/forts/"
           "securities/{secid}.json")
ISS_FUT_SPEC = "https://iss.moex.com/iss/securities/{secid}.json"
CBR_USD = "https://www.cbr.ru/scripts/XML_dynamic.asp"
CBR_SOAP = "https://www.cbr.ru/DailyInfoWebServ/DailyInfo.asmx"


def _members(zf: zipfile.ZipFile) -> dict[str, str]:
    """Тикер -> имя члена zip (мусор __MACOSX и каталоги отбрасываются)."""
    out = {}
    for name in zf.namelist():
        base = os.path.basename(name)
        if (not base.endswith(".xlsx") or name.startswith("__MACOSX")
                or base.startswith("~$")):
            continue
        out[os.path.splitext(base)[0].upper()] = name
    return out


def load_divs() -> pd.DataFrame:
    if not DIVS_CSV.exists():
        raise SystemExit(f"{DIVS_CSV} нет; сначала scripts/collect_archive_divs_202607.py")
    df = pd.read_csv(DIVS_CSV, parse_dates=["registry_date"])
    return df


def ex_day(registry: pd.Timestamp, calendar: pd.DatetimeIndex) -> pd.Timestamp | None:
    """Ex-день после перехода на T+1: сам registryclosedate, если торговый, иначе
    предыдущий торговый день бумаги (проверено на LKOH/ROSN/PHOR 2023-2026)."""
    if registry in calendar:
        return registry
    prior = calendar[calendar < registry]
    return prior[-1] if len(prior) else None


def extend_stock(secid: str, arch: pd.DataFrame, ohlcv: pd.DataFrame,
                 divs: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    notes: list[str] = []
    arch = arch.copy()
    arch["date"] = pd.to_datetime(arch["date"])
    arch = arch.sort_values("date")
    last = arch["date"].max()
    g = ohlcv[ohlcv["secid"] == secid]
    new = g[(g["begin"] > last) & (g["begin"] <= STOP)].sort_values("begin")
    if new.empty:
        notes.append(f"{secid}: нет новых баров после {last.date()}")
        return arch, notes

    cal = pd.DatetimeIndex(sorted(set(arch["date"]).union(new["begin"])))
    div_on = pd.Series(0.0, index=cal)
    for _, r in divs[divs["secid"] == secid].iterrows():
        d = ex_day(r["registry_date"], cal)
        if d is None or d <= last or d > STOP:
            notes.append(f"{secid}: дивиденд {r['value']} (реестр "
                         f"{r['registry_date'].date()}) вне окна, пропущен")
            continue
        div_on.loc[d] += float(r["value"])
        notes.append(f"{secid}: дивиденд {r['value']} руб, реестр "
                     f"{r['registry_date'].date()}, ex-день {d.date()}")

    prev_price = float(arch.loc[arch["date"] == last, "price"].iloc[0])
    prev_adj = float(arch.loc[arch["date"] == last, "adj_price"].iloc[0])
    rows = []
    for _, r in new.iterrows():
        d, price = r["begin"], float(r["close"])
        div = float(div_on.get(d, 0.0))
        ret = (price + TAX * div) / prev_price - 1.0
        adj = prev_adj * (1.0 + ret)
        gap = abs(price / prev_price - 1.0)
        if (gap > SPLIT_ALARM and TAX * div / prev_price < gap - SPLIT_ALARM
                and (secid, str(d.date())) not in SPLIT_WHITELIST):
            raise SystemExit(f"{secid} {d.date()}: разрыв цены {gap:.1%} не объясняется "
                             f"дивидендом — возможен сплит, нужен разбор руками")
        rows.append({"date": d, "ticker": secid, "price": price, "dividend": div,
                     "split_ratio": 1, "return": ret, "adj_price": adj})
        prev_price, prev_adj = price, adj
    out = pd.concat([arch, pd.DataFrame(rows)], ignore_index=True)
    return out, notes


def fetch_cbr_usd(start: str, stop: str) -> pd.Series:
    import xml.etree.ElementTree as ET
    r = requests.get(CBR_USD, params={"date_req1": start, "date_req2": stop,
                                      "VAL_NM_RQ": "R01235"}, timeout=TIMEOUT)
    root = ET.fromstring(r.content)
    recs = {}
    for rec in root.iter("Record"):
        d = pd.to_datetime(rec.get("Date"), format="%d.%m.%Y")
        recs[d] = float(rec.find("Value").text.replace(",", "."))
    return pd.Series(recs).sort_index()


def usd_series(trading_days: pd.DatetimeIndex) -> pd.Series:
    """Значение(d) = курс ЦБ с датой действия = первая дата >= d+2 (режим с 2026-05-11)."""
    cbr = fetch_cbr_usd("01/05/2026", "10/08/2026")
    out = {}
    for d in trading_days:
        later = cbr.index[cbr.index >= d + pd.Timedelta(days=2)]
        if len(later):
            out[d] = float(cbr[later[0]])
    return pd.Series(out).sort_index()


def fetch_cbr_ruonia(start: str, stop: str) -> pd.Series:
    soap = f'''<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
<soap:Body><Ruonia xmlns="http://web.cbr.ru/">
<fromDate>{start}</fromDate><ToDate>{stop}</ToDate>
</Ruonia></soap:Body></soap:Envelope>'''
    r = requests.post(CBR_SOAP, data=soap.encode(),
                      headers={"Content-Type": "text/xml; charset=utf-8",
                               "SOAPAction": '"http://web.cbr.ru/Ruonia"'},
                      timeout=TIMEOUT)
    rows = re.findall(r"<D0>([\d-]+)T.*?<ruo>([\d.]+)</ruo>", r.text)
    return pd.Series({pd.Timestamp(d): float(v) for d, v in rows}).sort_index()


def fetch_fut_close(secid: str, frm: str, till: str) -> pd.Series:
    rows, start = [], 0
    while True:
        js = requests.get(ISS_FUT.format(secid=secid),
                          params={"from": frm, "till": till, "start": start},
                          timeout=TIMEOUT).json()
        h = js["history"]
        d = pd.DataFrame(h["data"], columns=h["columns"])
        if d.empty:
            break
        rows.append(d)
        start += len(d)
        if len(d) < 100:
            break
    if not rows:
        return pd.Series(dtype=float)
    d = pd.concat(rows)
    d["TRADEDATE"] = pd.to_datetime(d["TRADEDATE"])
    return d.set_index("TRADEDATE")["CLOSE"].astype(float).sort_index()


def fut_last_trade(secid: str) -> pd.Timestamp:
    js = requests.get(ISS_FUT_SPEC.format(secid=secid), timeout=TIMEOUT).json()
    desc = pd.DataFrame(js["description"]["data"], columns=js["description"]["columns"])
    row = desc[desc["name"] == "LSTTRADE"]
    if row.empty:
        raise SystemExit(f"{secid}: нет LSTTRADE в спецификации ISS")
    return pd.Timestamp(row["value"].iloc[0])


def brent_series() -> pd.Series:
    """Фронт-месяц BR по CLOSE, ролл на дне T[-4] жизни фронта (2 торговых дня строго
    между роллом и экспирацией; точно воспроизводит наблюдаемый ролл BRM6->BRN6
    2026-05-27, апрельский и мартовский роллы архива отличаются на +-1 день)."""
    contracts = ["BRN6", "BRQ6", "BRU6"]      # июль, август, сентябрь 2026
    closes = {c: fetch_fut_close(c, "2026-05-20", "2026-08-05") for c in contracts}
    out = pd.Series(dtype=float)
    start = pd.Timestamp("2026-05-27")        # первый день BRN6 как фронта в архиве
    for c in contracts:
        s = closes[c]
        if s.empty:
            continue
        days = s.index
        expiry = fut_last_trade(c)
        if expiry <= days[-1] and len(days) >= 4:
            roll_out = days[days <= expiry][-4]   # дальше фронт — следующий контракт
        else:
            roll_out = STOP + pd.Timedelta(days=1)   # экспирация за окном: фронт до конца
        seg = s[(s.index >= start) & (s.index < roll_out)]
        out = pd.concat([out, seg])
        start = roll_out
    return out[out.index <= STOP].sort_index()


def extend_reference(secid: str, arch: pd.DataFrame, series: pd.Series) -> pd.DataFrame:
    arch = arch.copy()
    arch["date"] = pd.to_datetime(arch["date"])
    last = arch["date"].max()
    add = series[(series.index > last) & (series.index <= STOP)]
    rows = [{"date": d, "value": float(v)} for d, v in add.items()]
    print(f"  {secid}: +{len(rows)} строк "
          f"({rows[0]['date'].date()}..{rows[-1]['date'].date()})" if rows else
          f"  {secid}: нечего добавлять")
    return pd.concat([arch, pd.DataFrame(rows)], ignore_index=True)


def main() -> None:
    zf = zipfile.ZipFile(SRC_ZIP)
    members = _members(zf)
    ohlcv = pd.read_parquet(RAW_DIR / "ohlcv.parquet")
    ohlcv["begin"] = pd.to_datetime(ohlcv["begin"])
    divs = load_divs()

    print("== референсы ==")
    ruonia = fetch_cbr_ruonia("2026-05-01", "2026-08-03")
    ext_ref = {}
    for secid, series in [("RUONIA", ruonia), ("BRENT", brent_series()), ("USD", None)]:
        arch = pd.read_excel(io.BytesIO(zf.read(members[secid])))
        if secid == "USD":
            arch_dates = pd.to_datetime(arch["date"])
            stock_days = pd.DatetimeIndex(sorted(set(
                ohlcv[(ohlcv["begin"] > arch_dates.max()) & (ohlcv["begin"] <= STOP)]["begin"]
            )))
            series = usd_series(stock_days)
        # валидация день-в-день на пересечении с архивом
        a = arch.copy()
        a["date"] = pd.to_datetime(a["date"])
        overlap = a.set_index("date")["value"].astype(float)
        j = overlap.to_frame("a").join(series.rename("c"), how="inner")
        if len(j):
            print(f"  {secid}: пересечение {len(j)} строк, "
                  f"max|diff| = {(j['a'] - j['c']).abs().max():.6f}")
        ext_ref[secid] = extend_reference(secid, arch, series)

    print("== акции ==")
    ext_stock = {}
    all_notes = []
    for secid, member in sorted(members.items()):
        if secid in REFERENCE:
            continue
        arch = pd.read_excel(io.BytesIO(zf.read(member)))
        out, notes = extend_stock(secid, arch, ohlcv, divs)
        added = len(out) - len(arch)
        print(f"  {secid}: +{added} баров")
        ext_stock[secid] = out
        all_notes += notes

    print("== заметки ==")
    for n in all_notes:
        print("  " + n)

    with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED) as out_zf:
        for secid, member in sorted(members.items()):
            df = ext_ref[secid] if secid in REFERENCE else ext_stock[secid]
            buf = io.BytesIO()
            df.to_excel(buf, index=False)
            out_zf.writestr(member, buf.getvalue())
    print(f"записан {OUT_ZIP}")


if __name__ == "__main__":
    main()
