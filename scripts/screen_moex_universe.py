#!/usr/bin/env python
"""Скрининг вселенной MOEX: кто торговался ликвидно на окне обучения (П-23).

Задача: собрать список кандидатов в панель, не выкачивая полную историю по каждой бумаге.
ISS отдаёт кросс-секцию за один день одним запросом
(``history/.../boards/TQBR/securities.json?date=...``), поэтому месячная сетка дат за
2014-2022 стоит около сотни запросов вместо тысяч.

Для каждой бумаги считается: в скольких месяцах окна обучения она вообще торговалась,
медианный дневной оборот по этим замерам и границы наблюдений. Дальше по этим числам
выбираются имена, которым имеет смысл качать полную историю.

Дивиденды проверяются отдельно: у ISS глубина ряда по бумагам разная (у SBER записи
начинаются с 2019 года), а без дивидендов полная доходность занижена, поэтому имя без
покрытия на окне обучения в панель брать нельзя.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/screen_moex_universe.py --out data/raw/moex_screen.csv
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

BOARD = "https://iss.moex.com/iss/history/engines/stock/markets/shares/boards/TQBR/securities.json"
DIVIDENDS = "https://iss.moex.com/iss/securities/{secid}/dividends.json"
LISTING = ("https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/"
           "securities.json?iss.meta=off&iss.only=securities&"
           "securities.columns=SECID,SHORTNAME,SECTYPE,ISSUESIZE,LOTSIZE")
TIMEOUT = 30
PAUSE = 0.12                      # ISS просит не долбить чаще ~10 запросов в секунду


def _get(sess: requests.Session, url: str, params: dict | None = None) -> dict:
    for attempt in range(5):
        try:
            r = sess.get(url, params=params, timeout=TIMEOUT)
            if r.status_code == 200:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"ISS не ответил: {url} {params}")


def month_ends(start: str, stop: str) -> list[pd.Timestamp]:
    """Последний календарный день каждого месяца окна: ISS сам вернёт пусто в выходной."""
    return list(pd.date_range(start, stop, freq="ME"))


def screen(sess: requests.Session, dates: list[pd.Timestamp], probes: int = 3) -> pd.DataFrame:
    """Кросс-секция оборота по месячной сетке: {secid: [обороты]} плюс даты наблюдений."""
    rows: list[dict] = []
    for i, d in enumerate(dates, 1):
        got = 0
        for back in range(probes):            # выходной или праздник: шаг назад по календарю
            day = (d - pd.Timedelta(days=back)).date()
            # ISS отдаёт страницами по сто строк: без цикла по start в срез попадали
            # только первые сто бумаг по алфавиту, то есть вселенная обрывалась на букве K
            start = 0
            while True:
                js = _get(sess, BOARD, {"iss.meta": "off", "iss.only": "history",
                                        "date": str(day), "start": start,
                                        "history.columns": "SECID,TRADEDATE,CLOSE,VALUE,VOLUME"})
                data = js.get("history", {}).get("data", [])
                time.sleep(PAUSE)
                if not data:
                    break
                for secid, tradedate, close, value, volume in data:
                    rows.append({"secid": secid, "date": tradedate, "close": close,
                                 "value": value, "volume": volume})
                got += len(data)
                start += len(data)
            if got:
                break
        print(f"  [{i}/{len(dates)}] {d.date()}: {got or 'нет торгов'}", flush=True)
    return pd.DataFrame(rows)


def dividend_coverage(sess: requests.Session, secids: list[str]) -> pd.DataFrame:
    """Глубина дивидендного ряда ISS по каждой бумаге: первая и последняя запись, число."""
    out = []
    for i, secid in enumerate(secids, 1):
        js = _get(sess, DIVIDENDS.format(secid=secid), {"iss.meta": "off"})
        data = js.get("dividends", {}).get("data", [])
        dates = sorted(str(r[2]) for r in data if r[2])
        out.append({"secid": secid, "n_dividends": len(data),
                    "first_dividend": dates[0] if dates else "",
                    "last_dividend": dates[-1] if dates else ""})
        time.sleep(PAUSE)
        if i % 25 == 0:
            print(f"  дивиденды {i}/{len(secids)}", flush=True)
    return pd.DataFrame(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2014-01-01")
    ap.add_argument("--stop", default="2022-12-31")
    ap.add_argument("--out", default="data/raw/moex_screen.csv")
    ap.add_argument("--min-months", type=int, default=90,
                    help="сколько месяцев окна бумага обязана торговаться, чтобы попасть в кандидаты")
    a = ap.parse_args()

    sess = requests.Session()
    sess.headers["User-Agent"] = "evolve_alpha/universe-screen"

    listing = _get(sess, LISTING)["securities"]
    cols = listing["columns"]
    lst = pd.DataFrame(listing["data"], columns=cols)
    shares = lst[lst["SECTYPE"].isin(["1", "2"])] if "SECTYPE" in lst.columns else lst
    print(f"в листинге TQBR: {len(lst)} инструментов, из них акций {len(shares)}")

    dates = month_ends(a.start, a.stop)
    print(f"скрининг оборота по {len(dates)} месячным срезам {a.start}..{a.stop}")
    raw_path = Path(a.out).with_name("moex_screen_raw.csv")
    if raw_path.exists():          # выкачанное не теряется при падении разбора
        obs = pd.read_csv(raw_path)
        print(f"срезы взяты из кэша {raw_path}: {len(obs)} строк")
    else:
        obs = screen(sess, dates)
        if obs.empty:
            raise SystemExit("ISS не вернул ни одного среза")
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        obs.to_csv(raw_path, index=False)

    obs["value"] = pd.to_numeric(obs["value"], errors="coerce")
    grp = obs.groupby("secid")
    stat = pd.DataFrame({
        "months_traded": grp.size(),
        "median_value_rub": grp["value"].median(),
        "first_seen": grp["date"].min(),
        "last_seen": grp["date"].max(),
    }).reset_index()
    shares = shares.rename(columns={"SECID": "secid"})
    stat = stat.merge(
        shares[[c for c in ("secid", "SHORTNAME", "SECTYPE", "ISSUESIZE")
                if c in shares.columns]],
        on="secid", how="left")

    cand = stat[(stat["months_traded"] >= a.min_months)].sort_values(
        "median_value_rub", ascending=False)
    print(f"\nторговались не менее {a.min_months} месяцев окна: {len(cand)} бумаг")

    div = dividend_coverage(sess, cand["secid"].tolist())
    stat = stat.merge(div, on="secid", how="left")

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    stat.sort_values("median_value_rub", ascending=False).to_csv(out, index=False)
    print(f"записано {out}: {len(stat)} строк")

    top = stat[stat["months_traded"] >= a.min_months].sort_values(
        "median_value_rub", ascending=False).head(70)
    print("\nтоп кандидатов (месяцев в окне / медианный оборот / дивиденды с):")
    for _, r in top.iterrows():
        print(f"  {r['secid']:6s} {int(r['months_traded']):3d} мес "
              f"{r['median_value_rub'] / 1e6:9.1f} млн "
              f"див.{r.get('first_dividend', '') or '—':>12}")


if __name__ == "__main__":
    main()
