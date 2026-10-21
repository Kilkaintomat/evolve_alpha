#!/usr/bin/env python
"""Панели data/panel_iss_{legal,last}: цены и объёмы акций заново из MOEX ISS, по спецификации данных эталонного лонг-шорт портфеля от 09.10 (§3).

Просьба Павла 12.10 («давай соберём сами панель»): найти, почему наш medium53 в равновзвешенном лонг-шорт портфеле
расходится с её числами за 2023–2024. Обучение у нас одинаковое (знаки, веса, код альф), разница
во входных данных. Спецификация: «MOEX ISS, основная торговая сессия TRADINGSESSION=3; VWAP = рублёвый
оборот / количество акций. Дивиденды — события из evolve_alpha. Цены, объём и дивиденды приведены
к непрерывным единицам с учётом корпоративных действий, без будущего обратного исправления».

Что делает:
1. fetch: история торгов каждой бумаги оси data/panel_t1fix с ISS (все режимы, все сессии) и
   список сплитов ISS, кэш в data/raw_iss_full/. Повторный запуск берёт кэш.
2. build: панель data/panel_t1fix с заменёнными колонками open, high, low, close, volume, value,
   vwap, ret и пересчитанными пропорционально adj_close, turnover, cap, div_yield.
   Строка дня: режим TQBR (раньше него EQBR), сессия 3 (итог дня), если ISS отдаёт сессии.
   Непрерывные единицы: цена × F, объём / F, F — произведение after/before сплитов ISS по дату
   включительно (как shares_factor нашей панели). Дивиденды, покрытие, рынок, курс, RUONIA,
   сектор — из data/panel_t1fix; дивиденды переводятся из прежних единиц S в единицы F.
   День без сделок: close = прошлый close, vwap пусто, value = 0; доходность учитывает дивиденд, как в нашей панели.
   ret = (close + 0.87 · дивиденд) / прошлый close − 1, обрезка |ret| ≤ 1 (как build_panel).
3. diff: где новая панель расходится с data/panel_t1fix в 2023–2024 (close, vwap, value, сплиты).

ISS запрашивается по последнюю дату test.parquet панели t1fix. Первая загрузка 12.10 шла по
31.12.2024; повторный fetch докачивает только хвост (data/raw_iss_full/_meta.json хранит дату).
Сборка теста — это данные, а не чтение результатов на тесте.

    PYTHONPATH=src .venv/bin/python scripts/build_panel_iss.py fetch
    PYTHONPATH=src .venv/bin/python scripts/build_panel_iss.py build legal   # или last
    PYTHONPATH=src .venv/bin/python scripts/build_panel_iss.py diff legal

Цена закрытия: legal — официальная (LEGALCLOSEPRICE), last — последняя сделка (CLOSE). Наш архив
1_day_ticker_data.zip смешивает их по тикерам: у большинства официальная, у FEES, HYDR, MTLRP, MVID
последняя сделка (сверка 12.10 по 2023–2024).
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / os.environ.get("ALPHA_ISS_BASE", "data/panel_t1fix")   # откуда дивиденды и прочее
RAW = ROOT / "data" / "raw_iss_full"
CLOSE_COLS = {"legal": "LEGALCLOSEPRICE", "last": "CLOSE"}   # официальная цена закрытия или последняя сделка
KIND = sys.argv[2] if len(sys.argv) > 2 else "legal"
OUT = ROOT / "data" / (f"panel_iss_{KIND}" + ("" if BASE.name == "panel_t1fix" else f"_{BASE.name}"))
FROM = "2012-01-01"
HIST = "https://iss.moex.com/iss/history/engines/stock/markets/shares/securities/{secid}.json"
SPLITS = "https://iss.moex.com/iss/statistics/engines/stock/splits.json"
COLS = "TRADEDATE,BOARDID,TRADINGSESSION,OPEN,LOW,HIGH,CLOSE,LEGALCLOSEPRICE,WAPRICE,VOLUME,VALUE,NUMTRADES"
BOARDS = ("TQBR", "EQBR")                   # приоритет режимов: T+ основной, до него T0
DIV_TAX, RET_CAP = 0.87, 1.0
_HDR = {"User-Agent": "evolve-alpha/1.0"}


def _get(sess: requests.Session, url: str, params: dict, tries: int = 5) -> dict:
    last: Exception | None = None
    for k in range(tries):
        try:
            r = sess.get(url, params={**params, "iss.meta": "off", "iss.json": "extended"}, timeout=60, headers=_HDR)
            r.raise_for_status()
            return r.json()
        except (requests.exceptions.RequestException, ValueError) as exc:
            last = exc
            time.sleep(1.5 * (k + 1))
    raise last  # type: ignore[misc]


def _block(js, name: str) -> list[dict]:
    """extended JSON: список [{charsetinfo}, {block: [rows...], ...}]."""
    for part in js:
        if isinstance(part, dict) and name in part:
            return part[name]
    return []


def secids() -> list[str]:
    return sorted({s for f in ("train", "val", "test")
                   for s in pd.read_parquet(BASE / f"{f}.parquet", columns=["close"]).index.get_level_values("secid")})


def till() -> str:
    """Последняя дата панели t1fix (конец её test.parquet)."""
    d = pd.read_parquet(BASE / "test.parquet", columns=["close"]).index.get_level_values("begin")
    return str(d.max().date())


def fetch() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    meta_f = RAW / "_meta.json"
    have = json.loads(meta_f.read_text())["till"] if meta_f.is_file() else "2024-12-31"   # первая загрузка 12.10
    need = till()
    sess = requests.Session()
    names = secids()
    for i, s in enumerate(names, 1):
        f = RAW / f"{s}.parquet"
        if f.is_file() and have >= need:
            continue
        lo = (pd.Timestamp(have) + pd.DateOffset(days=1)).strftime("%Y-%m-%d") if f.is_file() else FROM
        rows, start = [], 0
        while True:
            js = _get(sess, HIST.format(secid=s), {"from": lo, "till": need, "start": start, "history.columns": COLS})
            got = _block(js, "history")
            rows += got
            cur = _block(js, "history.cursor")
            total = cur[0]["TOTAL"] if cur else len(rows)
            start += len(got)
            if not got or start >= total:
                break
        df = pd.DataFrame(rows)
        if f.is_file():
            df = pd.concat([pd.read_parquet(f), df], ignore_index=True)
        df.to_parquet(f)
        print(f"[{i}/{len(names)}] {s}: +{len(rows)} строк ({lo}…{need})", flush=True)
    meta_f.write_text(json.dumps({"till": need}))
    f = RAW / "splits.parquet"
    if not f.is_file():
        js = _get(sess, SPLITS, {})
        pd.DataFrame(_block(js, "splits")).to_parquet(f)
    print("кэш:", RAW)


def _pick_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Одна строка на дату: режим по BOARDS, сессия 3 (итог), если сессии есть."""
    df = df[df["BOARDID"].isin(BOARDS)].copy()
    df["board_rank"] = df["BOARDID"].map({b: i for i, b in enumerate(BOARDS)})
    if "TRADINGSESSION" in df and df["TRADINGSESSION"].notna().any():
        sess = pd.to_numeric(df["TRADINGSESSION"], errors="coerce")
        df["sess_rank"] = np.where(sess == 3, 0, np.where(sess.isna(), 1, 2))   # 3, потом без сессии, потом прочие
    else:
        df["sess_rank"] = 0
    df = df.sort_values(["TRADEDATE", "board_rank", "sess_rank"]).drop_duplicates("TRADEDATE")
    return df


def split_factor(splits: pd.DataFrame, secid: str, dates: pd.DatetimeIndex) -> pd.Series:
    """F(t) = произведение after/before по сплитам с датой ≤ t; до первого сплита 1."""
    s = splits[splits["secid"] == secid]
    f = pd.Series(1.0, index=dates)
    for _, r in s.iterrows():
        f[dates >= pd.Timestamp(r["tradedate"])] *= float(r["after"]) / float(r["before"])
    return f


def build() -> None:
    splits = pd.read_parquet(RAW / "splits.parquet")
    OUT.mkdir(parents=True, exist_ok=True)
    report = {}
    meta_f = RAW / "_meta.json"
    have = json.loads(meta_f.read_text())["till"] if meta_f.is_file() else "2024-12-31"
    parts = ("train", "val", "test") if have >= till() else ("train", "val")   # тест — когда докачан хвост
    frames = {part: pd.read_parquet(BASE / f"{part}.parquet") for part in parts}
    base = pd.concat(frames.values())          # одна история на бумагу: ret первого дня части берёт прошлую цену
    assert not base.index.duplicated().any()
    out = []
    for s, b in base.groupby(level="secid", sort=False):
        b = b.droplevel("secid").sort_index()
        d = b.index
        raw = _pick_rows(pd.read_parquet(RAW / f"{s}.parquet"))
        raw.index = pd.to_datetime(raw["TRADEDATE"])
        raw = raw.reindex(d)
        F = split_factor(splits, s, d)
        vol_raw = pd.to_numeric(raw["VOLUME"], errors="coerce").fillna(0.0)
        val = pd.to_numeric(raw["VALUE"], errors="coerce").fillna(0.0)
        traded = (vol_raw > 0) & (val > 0)
        px = {c.lower(): pd.to_numeric(raw[c], errors="coerce").where(traded) * F for c in ("OPEN", "HIGH", "LOW")}
        px["close"] = pd.to_numeric(raw[CLOSE_COLS[KIND]], errors="coerce").where(traded) * F
        close = px["close"].ffill()                                # день без сделок: прошлая цена
        close = close.where(b["close"].notna())                    # где в нашей панели бумаги нет, нет и здесь
        div = b["dividend"].fillna(0.0)
        ret = ((close + DIV_TAX * div) / close.shift(1) - 1).clip(-RET_CAP, RET_CAP)
        ret = ret.where(close.notna() & close.shift(1).notna())
        n = b.copy()
        n["open"], n["high"], n["low"], n["close"] = px["open"], px["high"], px["low"], close
        n["volume"] = (vol_raw / F).where(close.notna())
        n["value"] = val.where(close.notna())
        n["vwap"] = (val / vol_raw * F).where(traded)              # VWAP: оборот / количество в непрерывных единицах
        ratio = close / b["close"]
        n["adj_close"] = b["adj_close"] * ratio
        n["cap"] = b["cap"] * ratio
        n["turnover"] = b["turnover"] * (n["volume"] / b["volume"]).replace([np.inf, -np.inf], np.nan)
        n["div_yield"] = b["div_yield"] / ratio
        n["ret"] = ret
        n["iss_split_factor"] = F
        n["secid"] = s
        out.append(n.set_index("secid", append=True))
        report[s] = {"rows": int(len(d)), "iss_rows": int(raw["TRADEDATE"].notna().sum()),
                                 "no_trade_days": int((~traded & b["close"].notna()).sum())}
    df = pd.concat(out).sort_index()
    from foundation.data_schema import derive_price_features
    from foundation.panel_contract import harmonize_legacy_iss, check_units
    df = derive_price_features(harmonize_legacy_iss(df))
    check_units(df)
    df = df[[c for c in base.columns] + ["iss_split_factor"]]
    for part, f in frames.items():
        df.loc[f.index].sort_index().to_parquet(OUT / f"{part}.parquet")
        print(part, len(f))
    if "test" not in frames:
        print("тест не собран: хвост ISS после", have, "не скачан; test.parquet не тронут")
    (OUT / "BUILD.json").write_text(json.dumps({"base": str(BASE.relative_to(ROOT)), "from": FROM, "till": till(),
                                                "boards": BOARDS, "session": 3, "close": CLOSE_COLS[KIND],
                                                "rows": report}, ensure_ascii=False, indent=1))
    print("панель:", OUT)


def diff() -> None:
    a = pd.read_parquet(BASE / "val.parquet")
    b = pd.read_parquet(OUT / "val.parquet")
    a, b = a.align(b, join="inner", axis=0)
    rows = {}
    for c in ("close", "vwap", "value", "volume", "ret"):
        x, y = a[c], b[c]
        both = x.notna() & y.notna()
        rel = ((y - x).abs() / x.abs().replace(0, np.nan))[both]
        rows[c] = {"пары": int(both.sum()), "только у нас": int((x.notna() & y.isna()).sum()),
                   "только ISS": int((x.isna() & y.notna()).sum()), "отн. разница > 1e-3": int((rel > 1e-3).sum()),
                   "медиана отн. разницы": float(rel.median())}
    print(pd.DataFrame(rows).T.to_string())
    rel = ((b["value"] - a["value"]).abs() / a["value"].replace(0, np.nan)).unstack("secid")
    print("\nбумаги с наибольшей долей дней, где value расходится > 1 %:")
    print((rel > 0.01).mean().sort_values(ascending=False).head(10).round(3).to_string())
    sf = (a["shares_factor"] / b["iss_split_factor"]).unstack("secid")
    bad = (sf.sub(sf.iloc[0]).abs() > 1e-9).any()
    print("\nсплиты, где shares_factor нашей панели и сплиты ISS расходятся по датам:", sorted(bad[bad].index))


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "diff": diff}[sys.argv[1]]()
