"""
open_study.py — проверка фундаментальных альф (alphas_fund) на ОТКРЫТЫХ данных MOEX и замена
неработающих. Разработка и отбор — только данные до 2025-12-31 включительно; 2026 — тест.

Данные
------
Отчётность: экспорт ЦКИ (МСФО-показатели и РСБУ), point-in-time сборка fund_pit.py.
Цены и всё прочее — публичные зеркала ISS MOEX на GitHub (сам iss.moex.com из среды недоступен):

  XCemaXX/moex-momentum   ef08101d  data/prices_iss/*.csv  дневные OHLCV+value (все режимы, вкл. делистинг)
                                    data/dividends/*.csv   дивиденды (дата закрытия реестра)
                                    data/splits/*.csv      сплиты; data/indices/MCFTRR.csv
  quantviews/moexutils    06c0ec8e  metadata/sectors.csv, key_rate.csv, stock-index-base.xlsx
                                    (число выпущенных акций в базах индексов, ежеквартально с 2012)
  davidovaevgeshua-cloud/imoex-dashboard  eda7ee8d  data/usdrub_daily.csv, data/imoex_daily.csv
  foykes/moex-dataset     e7800add  datasets/ticker_lists/moex_stocks.csv (ISSUE_AMOUNT на 11.05.2026)

Скачать (только чтение, git):
  git clone --filter=blob:none --no-checkout https://github.com/XCemaXX/moex-momentum && \
      git -C moex-momentum checkout ef08101d -- data
  (аналогично для остальных; пути задаются аргументами --momentum, --moexutils, --dash, --foykes)

Конвенция исполнения (как в основной библиотеке): решение по данным на закрытие дня t, сделка по
открытию t+1, доходность open(t+1)->open(t+2) с дивидендами на экс-дату. Отчёт виден со следующей
сессии после даты публикации ЦКИ.

Запуск:
  python open_study.py --ifrs <МСФО показатели> --rsbu <РСБУ> --momentum <...> --moexutils <...> \
      --dash <...> --foykes <...> --out open_out           # этап 1: разработка (<= 2025)
  python open_study.py ... --test                           # этап 2: тест 2026 замороженного списка
  python open_study.py ... --check                          # причинность кода всех сигналов
Результаты: dev_results.csv, dev_by_year_pct.csv, frozen.json (этап 1); test_results.csv, combo_metrics.json,
combo_daily_net.parquet (этап 2); report_tables(out) -> tables.md.
Зависимости: numpy, pandas>=2.1, pyarrow, openpyxl; fund_pit.py (с convert_usd) рядом.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

import fund_pit as F

warnings.filterwarnings("ignore")

TRAIN = ("2016-01-01", "2021-12-31")
VALID = ("2022-01-01", "2025-12-31")
DEV = ("2016-01-01", "2025-12-31")
TEST = ("2026-01-01", "2026-12-31")
T1_SWITCH = pd.Timestamp("2023-07-31")       # переход MOEX на T+1 (экс-дата = дата реестра)
CLASSES = {"SBER": ["SBERP"], "TATN": ["TATNP"], "SNGS": ["SNGSP"], "LSNG": ["LSNGP"],
           "RTKM": ["RTKMP"], "MTLR": ["MTLRP"], "BANE": ["BANEP"], "KZOS": ["KZOSP"],
           "NKNC": ["NKNCP"], "TRNF": ["TRNFP"], "BSPB": ["BSPBP"], "MGTS": ["MGTSP"]}


# =============================================================================
# 1. РЫНОЧНЫЕ ДАННЫЕ ИЗ ОТКРЫТЫХ ЗЕРКАЛ
# =============================================================================

def _read_prices(path: str) -> pd.DataFrame:
    """Одна строка на дату: режим с наибольшим оборотом (основной), сплиты применяются позже."""
    df = pd.read_csv(path, parse_dates=["date"])
    df = df[(df["close"] > 0) & df["open"].notna()]
    df = df.sort_values(["date", "value"]).drop_duplicates("date", keep="last")
    return df.set_index("date")[["open", "high", "low", "close", "volume", "value"]]


def _split_factor(dates: pd.DatetimeIndex, splits: pd.DataFrame) -> np.ndarray:
    """Множитель для приведения цены к последним единицам: цена до сплита / (after/before)."""
    f = np.ones(len(dates))
    for r in splits.itertuples():
        f[dates < pd.Timestamp(r.date)] *= r.after / r.before
    return f


def load_market(momentum: str, dash: str, tickers: list, start="2014-01-01") -> dict:
    P = Path(momentum) / "data"
    frames, divs = {}, {}
    usd = pd.read_csv(Path(dash) / "data" / "usdrub_daily.csv", parse_dates=["date"]).set_index("date")["usdrub"]
    for t in tickers:
        f = P / "prices_iss" / f"{t}.csv"
        if not f.exists():
            continue
        px = _read_prices(str(f))
        px = px[px.index >= start]
        if len(px) < 60:
            continue
        sp = P / "splits" / f"{t}.csv"
        if sp.exists():
            k = _split_factor(px.index, pd.read_csv(sp))
            for c in ("open", "high", "low", "close"):
                px[c] = px[c] / k
            px["volume"] = px["volume"] * k
        frames[t] = px
        dv = P / "dividends" / f"{t}.csv"
        if dv.exists():
            d = pd.read_csv(dv, parse_dates=["registry_close"])
            d = d[d["amount"] > 0].copy()
            if sp.exists():          # дивиденды до сплита -> последние единицы (часть строк уже приведена)
                spl = pd.read_csv(sp)
                need = _split_factor(pd.DatetimeIndex(d["registry_close"]), spl)
                done = pd.to_numeric(d["split_adjusted_back_by"], errors="coerce").fillna(1.0).to_numpy()
                d["amount"] = d["amount"] / (need / done)
            fx = np.where(d["currency"].eq("USD"), usd.reindex(d["registry_close"], method="ffill").to_numpy(), 1.0)
            fx = np.where(d["currency"].isin(["RUB", "USD"]), fx, np.nan)
            divs[t] = pd.Series(d["amount"].to_numpy() * fx, index=d["registry_close"]).dropna()
    days = sorted(set().union(*[set(v.index) for v in frames.values()]))
    idx = pd.DatetimeIndex(days)
    W = {c: pd.DataFrame({t: v[c] for t, v in frames.items()}).reindex(idx) for c in
         ("open", "high", "low", "close", "volume", "value")}
    # дивиденды на экс-дату: T+2 -> экс-дата за одну сессию до реестра, T+1 -> в день реестра
    div = pd.DataFrame(0.0, index=idx, columns=W["close"].columns)
    for t, s in divs.items():
        own = W["close"][t].dropna().index
        for R, a in s.items():
            i = own.searchsorted(R, side="right") - 1
            if i < 0:
                continue
            i -= 1 if R < T1_SWITCH else 0
            if 0 <= i < len(own) and own[i] >= idx[0]:
                div.loc[own[i], t] += a
    o = W["open"]
    prev = o.ffill().shift(1)
    ret = ((o + div) / prev - 1).where(o.notna())
    W["div"] = div
    W["ret"] = ret.clip(-0.6, 1.5)          # open(t-1)->open(t) с дивидендом; хвосты = ошибки данных
    W["usdrub"] = usd.reindex(idx, method="ffill")
    return W


def load_reference(moexutils: str, momentum: str, dash: str, foykes: str, idx, tickers) -> dict:
    M = Path(moexutils) / "metadata"
    sec = pd.read_csv(M / "sectors.csv").set_index("ticker")["sector"].to_dict()
    kr = pd.read_csv(M / "key_rate.csv", parse_dates=["date"]).set_index("date")["rate"]
    key_rate = kr.reindex(kr.index.union(idx)).ffill().reindex(idx)
    mcft = pd.read_csv(Path(momentum) / "data" / "indices" / "MCFTRR.csv", parse_dates=["date"]).set_index("date")["close"]
    imoex = pd.read_csv(Path(dash) / "data" / "imoex_daily.csv", parse_dates=["date"]).set_index("date")["imoex"]
    # число акций: базы индексов (PIT, по дате начала базы) + ISSUE_AMOUNT (снимок 11.05.2026) как запас
    x = pd.ExcelFile(M / "stock-index-base.xlsx")
    rows = []
    for sh in x.sheet_names[1:]:
        df = x.parse(sh, header=None)
        first = pd.to_datetime(sh.strip()[:10], format="%d.%m.%Y")      # имя листа = дата начала базы
        h = df.index[df.iloc[:, 1].astype(str).eq("Code")][0]
        cols = list(df.iloc[h])
        body = df.iloc[h + 1:]
        ci, cn = cols.index("Code"), cols.index("Number of issued shares")
        for r in body.itertuples(index=False):
            c, n = r[ci], r[cn]
            if isinstance(c, str) and c.isalnum() and pd.notna(n):
                try:
                    rows.append((first, c, float(n)))
                except (TypeError, ValueError):
                    pass
    base = pd.DataFrame(rows, columns=["date", "ticker", "shares"])
    st = pd.read_csv(Path(foykes) / "datasets" / "ticker_lists" / "moex_stocks.csv", low_memory=False)
    st = st[st["SUPERTYPE"].astype(str).str.contains("Акции")]
    amt = pd.to_numeric(st["ISSUE_AMOUNT"].astype(str).str.replace(" ", "").str.replace(",", "."), errors="coerce")
    issue = pd.Series(amt.to_numpy(), index=st["TRADE_CODE"]).dropna()
    issue = issue[~issue.index.duplicated()].to_dict()
    return {"sector": sec, "key_rate": key_rate, "mcftrr": mcft.reindex(idx, method="ffill"),
            "imoex": imoex.reindex(idx, method="ffill"), "index_base": base, "issue": issue}


def shares_matrix(ref: dict, idx, tickers, momentum: str) -> pd.DataFrame:
    """Число акций в ПОСЛЕДНИХ единицах (с учётом сплитов после даты базы): база индекса, если бумага
    в неё входила (последняя база с датой начала <= t; до первой базы — первая база),
    иначе ISSUE_AMOUNT снимка 2026 (известное упрощение, см. отчёт)."""
    out = pd.DataFrame(np.nan, index=idx, columns=tickers)
    b = ref["index_base"]
    P = Path(momentum) / "data" / "splits"
    for t in tickers:
        g = b[b.ticker == t].sort_values("date")
        sp = pd.read_csv(P / f"{t}.csv") if (P / f"{t}.csv").exists() else None
        if len(g):
            s = pd.Series(g["shares"].to_numpy(), index=pd.DatetimeIndex(g["date"]))
            s = s[~s.index.duplicated(keep="last")]
            if sp is not None:
                s = s * _split_factor(s.index, sp)
            out[t] = s.reindex(s.index.union(idx)).ffill().bfill().reindex(idx)
        elif t in ref["issue"]:
            out[t] = ref["issue"][t]
    return out


# Секторы бумаг, которых нет в moexutils/metadata/sectors.csv (по названиям эмитентов из tickers.json)
SECTOR_EXTRA = {
    "ABIO": "Здравоохранение", "GECO": "Здравоохранение", "GEMC": "Здравоохранение", "LIFE": "Здравоохранение",
    "ABRD": "Потребительский сектор", "AQUA": "Потребительский сектор", "BELU": "Потребительский сектор",
    "KROT": "Потребительский сектор", "APTK": "Ритейл", "LENT": "Ритейл", "HNFG": "Ритейл", "EUTR": "Ритейл",
    "AMEZ": "Металлы и добыча", "BLNG": "Металлы и добыча", "CHMK": "Металлы и добыча", "LNZL": "Металлы и добыча",
    "ROLO": "Металлы и добыча", "UNKL": "Металлы и добыча",
    "BSPBP": "Банки и финансы", "CARM": "Банки и финансы",
    "CNTL": "Телеком", "MGTSP": "Телеком", "NSVZ": "Телеком", "TTLK": "Телеком",
    "DVEC": "Электроэнергетика", "ELFV": "Электроэнергетика", "KLSB": "Электроэнергетика",
    "LSNG": "Электроэнергетика", "LSNGP": "Электроэнергетика", "MRKC": "Электроэнергетика",
    "MRKP": "Электроэнергетика", "MRKS": "Электроэнергетика", "MRKU": "Электроэнергетика",
    "MRKV": "Электроэнергетика", "MRKY": "Электроэнергетика", "MRKZ": "Электроэнергетика",
    "PMSB": "Электроэнергетика", "TGKA": "Электроэнергетика", "TGKB": "Электроэнергетика",
    "TGKN": "Электроэнергетика", "VRSB": "Электроэнергетика",
    "EELT": "Промышленность", "IRKT": "Промышленность", "RKKE": "Промышленность", "UNAC": "Промышленность",
    "SVET": "Промышленность",
    "ETLN": "Строительство", "KFBA": "Строительство", "PRFN": "Строительство",
    "FESH": "Транспорт", "GTRK": "Транспорт", "NKHP": "Транспорт", "WUSH": "Транспорт",
    "KAZT": "Химия и удобрения", "KZOS": "Химия и удобрения", "KZOSP": "Химия и удобрения",
    "NKNCP": "Химия и удобрения",
    "RBCM": "IT", "SOFL": "IT",
    "SIBN": "Нефть и газ", "YAKG": "Нефть и газ",
    # второй проход (бумаги, попавшие в юниверс без сектора)
    "ASSB": "Электроэнергетика", "KBSB": "Электроэнергетика", "KCHE": "Электроэнергетика",
    "KRSB": "Электроэнергетика", "KTSB": "Электроэнергетика", "LPSB": "Электроэнергетика",
    "MAGE": "Электроэнергетика", "MISB": "Электроэнергетика", "MRKK": "Электроэнергетика",
    "MRSB": "Электроэнергетика", "NNSB": "Электроэнергетика", "RTSB": "Электроэнергетика",
    "RZSB": "Электроэнергетика", "SAGO": "Электроэнергетика", "SARE": "Электроэнергетика",
    "SLEN": "Электроэнергетика", "STSB": "Электроэнергетика", "TASB": "Электроэнергетика",
    "TNSE": "Электроэнергетика", "TORS": "Электроэнергетика", "YKEN": "Электроэнергетика",
    "BRZL": "Металлы и добыча", "CHKZ": "Металлы и добыча", "IGST": "Металлы и добыча",
    "UKUZ": "Металлы и добыча",
    "DATA": "IT", "DIAS": "IT", "IVAT": "IT", "VSEH": "Ритейл",
    "DELI": "Транспорт", "UTAR": "Транспорт",
    "DIOD": "Здравоохранение", "LVHK": "Здравоохранение", "OZPH": "Здравоохранение", "PRMD": "Здравоохранение",
    "DZRD": "Промышленность", "ELMT": "Промышленность", "KMEZ": "Промышленность", "NAUK": "Промышленность",
    "NFAZ": "Промышленность", "NKSH": "Химия и удобрения", "TUZA": "Промышленность", "VSYD": "Промышленность",
    "ZILL": "Промышленность", "ZVEZ": "Промышленность",
    "GEMA": "Здравоохранение", "KLVZ": "Потребительский сектор", "LMBZ": "Потребительский сектор",
    "RAGR": "Потребительский сектор", "ROST": "Потребительский сектор", "X5": "Ритейл",
    "MBNK": "Банки и финансы", "USBN": "Банки и финансы", "ZAYM": "Банки и финансы",
    "MFGS": "Нефть и газ", "VJGZ": "Нефть и газ", "VLHZ": "Химия и удобрения",
    "MGTS": "Телеком", "WTCM": "Строительство",
}


# =============================================================================
# 2. ПАНЕЛЬ: РЫНОК + ОТЧЁТНОСТЬ НА ДНЕВНОЙ СЕТКЕ, ЮНИВЕРС
# =============================================================================

def cost_bps(med_value: pd.DataFrame) -> pd.DataFrame:
    """Издержки на одну сторону по ликвидности (сценарий, не данные брокера): спред + проскальзывание."""
    c = pd.DataFrame(40.0, index=med_value.index, columns=med_value.columns)
    c = c.mask(med_value >= 10e6, 20.0).mask(med_value >= 100e6, 10.0).mask(med_value >= 1e9, 5.0)
    return c


def build_panel(args) -> dict:
    t0 = time.time()
    pol = F.DatePolicy()
    T = F.load_tables(args.ifrs, args.rsbu, pol)
    usd = pd.read_csv(Path(args.dash) / "data" / "usdrub_daily.csv", parse_dates=["date"]).set_index("date")["usdrub"]
    T = F.convert_usd(T, usd)                    # USD-отчёты -> рубли до TTM (см. fund_pit.convert_usd)
    ri = T["rep_i"]
    secids = sorted(set(ri["secid"]))
    W = load_market(args.momentum, args.dash, secids)
    tick = list(W["close"].columns)               # одна бумага на компанию: secid из реестра ЦКИ
    idx = W["close"].index
    ref = load_reference(args.moexutils, args.momentum, args.dash, args.foykes, idx, tick)
    sh = shares_matrix(ref, idx, tick, args.momentum)
    D = {k: W[k] for k in ("open", "close", "value", "ret", "div")}
    D["usdrub"] = pd.DataFrame(np.repeat(W["usdrub"].to_numpy()[:, None], len(tick), 1), index=idx, columns=tick)
    D["cap"] = W["close"] * sh
    D["key_rate"] = ref["key_rate"]
    D["mcftrr"] = ref["mcftrr"]
    sec = {**ref["sector"], **SECTOR_EXTRA}
    D["sector"] = pd.Series({t: sec.get(t, "Прочее") for t in tick})
    # отчётность point-in-time на дневной сетке (виден со следующей сессии после публикации)
    Df = F.build_fund_data(T, idx, tick, classes=None, pol=pol)
    # реестр ЦКИ выгружен по 2025-12-31: после этой даты окна ожидания/пропуска сроков не определены
    for k in ("ft_expect", "ft_missed"):
        if k in Df:
            Df[k].loc[idx > pd.Timestamp("2025-12-31")] = np.nan
    D.update(Df)
    # ликвидность и юниверс (всё — по данным до t включительно, решение на закрытии t)
    med = W["value"].rolling(60, min_periods=40).median()
    hist = W["close"].notna().rolling(250, min_periods=1).sum()
    D["med_value"] = med
    D["cost"] = cost_bps(med)
    has_fund = D["f_ta"].notna() | D.get("fb_eq_p", D["f_ta"]).notna()
    U = (med >= args.min_value) & (hist >= 120) & W["close"].notna() & has_fund
    D["U"] = U
    rk = med.where(U).rank(axis=1, ascending=False)
    D["U_liq"] = U & (rk <= args.n_liq)
    # дивидендная доходность за 12 месяцев (по экс-датам, известна на закрытии экс-даты)
    D["div_yield"] = (W["div"].rolling(250, min_periods=1).sum() / W["close"]).where(W["close"].notna())
    D["T"] = T
    # Prefix replay can end before a diagnostic year; logging must not require
    # observations from the future merely to return an already built panel.
    mean_names = lambda year: (str(int(U.loc[idx.year == year].sum(1).mean()))
                               if (idx.year == year).any() else "—")
    print(f"панель: {len(idx)} дней, {len(tick)} бумаг, {time.time() - t0:.0f} с; "
          f"юниверс 2016/2020/2025: {mean_names(2016)}/{mean_names(2020)}/{mean_names(2025)}")
    return D


# =============================================================================
# 3. ОПЕРАТОРЫ
# =============================================================================

def _mask(x, U):
    return x.where(U)


def cs_rank(x: pd.DataFrame, U) -> pd.DataFrame:
    x = _mask(x, U)
    return x.rank(axis=1, pct=True) - 0.5


def cs_z(x: pd.DataFrame, U, minn=6) -> pd.DataFrame:
    x = _mask(x, U)
    m, s = x.mean(axis=1), x.std(axis=1)
    z = x.sub(m, axis=0).div(s.replace(0, np.nan), axis=0).clip(-3, 3)
    z.loc[x.notna().sum(axis=1) < minn] = np.nan
    return z


def sector_neutral(score: pd.DataFrame, D, U, min_in_sector=3) -> pd.DataFrame:
    """Ранг минус средний ранг сектора (сектора с < min_in_sector бумаг — относительно рынка)."""
    r = cs_rank(score, U)
    sec = D["sector"].reindex(r.columns)
    out = r.copy()
    for s, cols in sec.groupby(sec).groups.items():
        cols = list(cols)
        sub = r[cols]
        n = sub.notna().sum(axis=1)
        out[cols] = sub.sub(sub.mean(axis=1).where(n >= min_in_sector, 0.0), axis=0)
    return out


def to_rub(x: pd.DataFrame, D) -> pd.DataFrame:
    out = x.where(D["f_usd"] != 1, x * D["usdrub"])
    return out.where(D["f_other_cur"] != 1)


def lg(x):
    return np.log(x.where(x > 0))


def mkt_ret(D, U):
    """Равновзвешенная доходность юниверса (open->open), для хеджа и бет."""
    return D["ret"].where(U.shift(1, fill_value=False)).mean(axis=1)


def cc_ret(D):
    c = D["close"]
    return np.log(c / c.ffill().shift(1)).where(c.notna())


def roll_beta_vol(r: pd.DataFrame, m: pd.Series, w=250, minp=120):
    mm = pd.DataFrame(np.repeat(m.to_numpy()[:, None], r.shape[1], 1), index=r.index, columns=r.columns)
    mm = mm.where(r.notna())
    cov = (r * mm).rolling(w, min_periods=minp).mean() - r.rolling(w, min_periods=minp).mean() * mm.rolling(w, min_periods=minp).mean()
    var = mm.rolling(w, min_periods=minp).var(ddof=0)
    beta = (cov / var).clip(-1, 3)
    resid = r - beta.fillna(1.0) * mm
    sd = resid.rolling(w, min_periods=minp).std()
    return beta, sd


# =============================================================================
# 4. СИГНАЛЫ. Оригиналы из alphas_fund (перенос на дневную сетку) + заранее заданные замены
# =============================================================================

SIG: dict = {}


def sig(sid, kind, name, family, origin, **kw):
    """kind: cs (недельная книга), cs_daily (дневная книга), event, window, banks (книга по банкам)."""
    def deco(fn):
        SIG[sid] = dict(id=sid, kind=kind, name=name, family=family, origin=origin, fn=fn, **kw)
        return fn
    return deco


def _ep(D):
    return to_rub(D["f_ni_ttm"], D) / D["cap"].where(D["cap"] > 0)


def _mom(D, w, skip):
    c = D["close"].ffill()
    return np.log(c.shift(skip) / c.shift(skip + w))


def _quality(D, U):
    parts = [cs_z(D["f_roe"].clip(-1, 1), U), cs_z(D["f_gp_ta"], U), cs_z(D["f_cfo_ta"], U),
             cs_z(-D["f_nd_ebitda"].clip(-3, 8), U), cs_z(-lg(D["f_roa_vol"] + 1e-4), U),
             cs_z(D["f_payout"].clip(0, 1), U)]
    arr = np.stack([p.to_numpy() for p in parts])
    n = np.sum(~np.isnan(arr), axis=0)
    with np.errstate(all="ignore"):
        m = np.where(n >= 4, np.nanmean(arr, axis=0), np.nan)
    return pd.DataFrame(m, index=D["close"].index, columns=D["close"].columns)


def _zmean(parts, need):
    arr = np.stack([p.to_numpy() for p in parts])
    n = np.sum(~np.isnan(arr), axis=0)
    with np.errstate(all="ignore"):
        m = np.where(n >= need, np.nanmean(arr, axis=0), np.nan)
    return pd.DataFrame(m, index=parts[0].index, columns=parts[0].columns)


@sig("F01", "cs", "E/P (TTM, акционеры)", "value", "alphas_fund")
def f01(D, U): return _ep(D)
@sig("F02", "cs", "B/M", "value", "alphas_fund")
def f02(D, U): return lg(to_rub(D["f_eq_p"], D) / D["cap"])
@sig("F03", "cs", "EBITDA/EV", "value", "alphas_fund")
def f03(D, U):
    ev = D["cap"] + to_rub(D["f_net_debt"], D)
    return to_rub(D["f_ebitda_ttm"], D) / ev.where(ev > 0)
@sig("F04", "cs", "FCF/капитализация", "value", "alphas_fund")
def f04(D, U): return to_rub(D["f_fcf_ttm"], D) / D["cap"].where(D["cap"] > 0)
@sig("F05", "cs", "GP/TA", "quality", "alphas_fund")
def f05(D, U): return D["f_gp_ta"]
@sig("F06", "cs", "Составное качество", "quality", "alphas_fund")
def f06(D, U): return _quality(D, U)
@sig("F07", "cs", "−Начисления", "quality", "alphas_fund")
def f07(D, U): return -D["f_accruals"]
@sig("F08", "cs", "−Рост активов", "investment", "alphas_fund")
def f08(D, U): return -D["f_asset_g"]
@sig("F09", "cs", "−Эмиссия + выкуп", "issuance", "alphas_fund")
def f09(D, U):
    bb = (to_rub(D["f_buyback_ttm"], D) / D["cap"].where(D["cap"] > 0)).clip(0, 0.2)
    return _zmean([cs_z(-D["f_share_chg"].clip(-0.5, 0.5), U), cs_z(bb, U)], 1)
@sig("F10", "cs", "F-score", "quality", "alphas_fund")
def f10(D, U): return D["f_fscore"]
@sig("F11", "cs", "Покрытие процентов × изменение ключевой ставки", "rates", "alphas_fund (RUONIA -> ключевая ставка)")
def f11(D, U):
    kr = D["key_rate"]
    reg = np.tanh((kr - kr.shift(60)) / 1.0)
    return cs_z(lg(D["f_cov"].clip(0.05, 50)), U).mul(reg, axis=0)
@sig("F12", "cs", "−Модуль неоперационной доли прибыли", "quality", "alphas_fund")
def f12(D, U): return -D["f_nonop_share"].abs()
@sig("F13", "cs", "−Волатильность ROA", "quality", "alphas_fund")
def f13(D, U): return -D["f_roa_vol"]
@sig("F14", "cs", "Изменение маржи г/г", "fundamental momentum", "alphas_fund")
def f14(D, U): return D["f_margin_chg"].clip(-1, 1)
@sig("F15", "cs", "Рост выручки сверх активов", "efficiency", "alphas_fund")
def f15(D, U): return D["f_eff_growth"].clip(-2, 2)
@sig("F16", "cs", "−Аномальный capex", "investment", "alphas_fund")
def f16(D, U): return -D["f_abn_capex"].clip(-1, 5)
@sig("F17", "cs", "−Рост оборотного капитала", "quality", "alphas_fund")
def f17(D, U): return -D["f_wc_build"].clip(-2, 5)
@sig("F18", "cs", "Дивидендная ёмкость", "dividends", "alphas_fund")
def f18(D, U):
    exp_dy = D["f_payout"].clip(0, 1) * _ep(D).clip(lower=0)
    return _zmean([cs_z(exp_dy, U), 0.5 * cs_z(exp_dy - D["div_yield"], U)], 1)
@sig("F19", "cs", "Делеверидж ND/EBITDA", "balance sheet", "alphas_fund")
def f19(D, U): return D["f_delev"]
@sig("F20", "cs", "E/P × моментум 11-1", "value×momentum", "alphas_fund")
def f20(D, U):
    ep, mom = _ep(D), _mom(D, 230, 20)
    return (cs_rank(ep, U) + cs_rank(mom, U)).where(ep.notna() & mom.notna())
@sig("F21", "cs", "−(моментум − улучшение фундамента)", "divergence", "alphas_fund")
def f21(D, U):
    fund = 0.5 * (cs_rank(D["f_roa_chg"], U) + cs_rank(D["f_margin_chg"], U))
    return -(cs_rank(_mom(D, 120, 5), U) - fund)
@sig("F22", "window", "Понижение аудитора / FY без аудита (short)", "governance", "alphas_fund", side=-1)
def f22(D, U):
    flag = (D["f_tier_down"].fillna(0) + D["f_unaudited_fy"].fillna(0)).clip(upper=1)
    return (-flag).where(D["f_tier_down"].notna() | D["f_unaudited_fy"].notna())


@sig("E01", "event", "PEAD: сюрприз прибыли", "event", "alphas_fund", thr=1.0, hold=20)
def e01(D, U): return F.event_z(D["fe_ni_surp"]).clip(-4, 4)
@sig("E02", "event", "Ускорение выручки", "event", "alphas_fund", thr=1.0, hold=20)
def e02(D, U): return F.event_z(D["fe_rev_accel"].clip(-3, 3)).clip(-4, 4)
@sig("E03", "event", "Реакция цены на отчёт (EAR, 2 сессии)", "event", "alphas_fund (дневной аналог)",
     thr=1.5, hold=20)
def e03(D, U):
    r = cc_ret(D)
    m = np.log(D["mcftrr"] / D["mcftrr"].shift(1))
    beta, sd = roll_beta_vol(r, m)
    ar = r - beta.shift(2).fillna(1.0) * pd.DataFrame(np.repeat(m.to_numpy()[:, None], r.shape[1], 1), index=r.index, columns=r.columns)
    ear = (ar + ar.shift(1)) / (sd.shift(2) * np.sqrt(2))
    v = D["value"]
    vz = lg((v + v.shift(1)) / (2 * v.rolling(250, min_periods=60).median().shift(2)))
    s = ear * (1 + 0.5 * np.tanh(vz))
    return s.where(D["fe_event"].notna())
@sig("E05", "window", "Премия за ожидаемую публикацию (long)", "event", "alphas_fund", side=1)
def e05(D, U): return D["ft_expect"]
@sig("E06", "window", "Пропуск срока раскрытия (short)", "event", "alphas_fund", side=-1)
def e06(D, U): return D["ft_missed"]
@sig("E07", "event", "Сдвиг даты публикации", "event", "alphas_fund", thr=1.0, hold=10)
def e07(D, U): return (-F.event_z(D["fte_shift"].clip(-120, 120))).clip(-4, 4)
@sig("E08", "event", "Сюрприз РСБУ", "event", "alphas_fund", thr=1.0, hold=20)
def e08(D, U):
    a = F.event_z(D["fre_ni_surp"], minp=20)
    b = F.event_z(D["fre_rev_g"].clip(-1, 3), minp=20)
    return _zmean([a, 0.5 * b], 1).clip(-4, 4)
@sig("B01", "banks", "Банки: P/B против ROE", "banks", "alphas_fund")
def b01(D, U):
    pb = lg(D["cap"] / D["fb_eq_p"].where(D["fb_eq_p"] > 0))
    roe = D["fb_roe"].clip(-0.5, 0.6)
    m = pb.notna() & roe.notna() & U
    x, y = roe.where(m), pb.where(m)
    xm, ym = x.sub(x.mean(axis=1), axis=0), y.sub(y.mean(axis=1), axis=0)
    b = (xm * ym).sum(axis=1) / (xm ** 2).sum(axis=1).replace(0, np.nan)
    resid = (-(ym - xm.mul(b, axis=0))).where(m)
    resid.loc[m.sum(axis=1) < 4] = np.nan
    return resid
@sig("B02", "event", "Банки: сюрприз CoR/NIM/ROE", "banks", "alphas_fund", thr=1.0, hold=20)
def b02(D, U):
    return _zmean([F.event_z(-D["fbe_cor_chg"], minp=15), F.event_z(D["fbe_nim_chg"], minp=15),
                   F.event_z(D["fbe_roe_chg"], minp=15)], 2).clip(-4, 4)
@sig("C01", "cs_daily", "Дневной остаточный разворот только в качественных", "reversal×quality",
     "alphas_fund (дневной аналог часового C01)")
def c01(D, U):
    r = cc_ret(D)
    m = np.log(D["mcftrr"] / D["mcftrr"].shift(1))
    beta, sd = roll_beta_vol(r, m)
    mm = pd.DataFrame(np.repeat(m.to_numpy()[:, None], r.shape[1], 1), index=r.index, columns=r.columns)
    rev = -(r - beta.shift(1).fillna(1.0) * mm) / sd.shift(1)
    q = cs_rank(_quality(D, U), U)
    return rev.where(q >= 0)


# ---- базовые ценовые факторы (контекст: не замены, а то, с чем сравнивать) ----
@sig("P_MOM", "cs", "Моментум 12-1", "baseline", "price")
def p_mom(D, U): return _mom(D, 230, 21)
@sig("P_STR", "cs", "Разворот за месяц", "baseline", "price")
def p_str(D, U): return -_mom(D, 21, 0)
@sig("P_LVOL", "cs", "Низкая волатильность", "baseline", "price")
def p_lvol(D, U): return -cc_ret(D).rolling(120, min_periods=60).std()
@sig("P_SIZE", "cs", "Малая капитализация", "baseline", "price")
def p_size(D, U): return -lg(D["cap"])
@sig("P_REV1", "cs_daily", "Дневной остаточный разворот (все)", "baseline", "price")
def p_rev1(D, U):
    r = cc_ret(D)
    m = np.log(D["mcftrr"] / D["mcftrr"].shift(1))
    beta, sd = roll_beta_vol(r, m)
    mm = pd.DataFrame(np.repeat(m.to_numpy()[:, None], r.shape[1], 1), index=r.index, columns=r.columns)
    return -(r - beta.shift(1).fillna(1.0) * mm) / sd.shift(1)


# ---- заранее заданные замены и перенос ----
@sig("N_QV", "cs", "Стоимость + качество (E/P, FCF, F06)", "value+quality", "new")
def n_qv(D, U):
    return _zmean([cs_z(_ep(D), U), cs_z(f04(D, U), U), cs_z(_quality(D, U), U)], 2)
@sig("N_DY", "cs", "Дивидендная доходность 12 мес", "dividends", "new (открытые дивиденды)")
def n_dy(D, U): return D["div_yield"].clip(0, 0.4)
@sig("N_TR", "event", "Перенос сюрприза от отчитавшихся аналогов сектора", "transfer", "new",
     thr=0.75, hold=20, exit_on_own=True)
def n_tr(D, U, win=10, quiet=50):
    """Бумаги, ещё не отчитавшиеся в этом сезоне (нет своего события 50 сессий), получают средний
    z сюрприза прибыли аналогов своего сектора, отчитавшихся за последние 10 сессий. Сигнал — в дни
    новых отчётов аналогов; выход по собственному отчёту или через 20 сессий."""
    z = F.event_z(D["fe_ni_surp"]).clip(-4, 4)
    ev = D["fe_event"].notna()
    sec = D["sector"].reindex(z.columns)
    S = pd.DataFrame(0.0, index=z.index, columns=z.columns)
    Nn = pd.DataFrame(0.0, index=z.index, columns=z.columns)
    newp = pd.DataFrame(False, index=z.index, columns=z.columns)
    zs, zn = z.fillna(0.0), z.notna().astype(float)
    for s, cols in sec.groupby(sec).groups.items():
        cols = list(cols)
        if s == "Прочее" or len(cols) < 3:
            continue
        tot_s = zs[cols].sum(axis=1).rolling(win, min_periods=1).sum()
        tot_n = zn[cols].sum(axis=1).rolling(win, min_periods=1).sum()
        today = zn[cols].sum(axis=1) > 0
        own_s = zs[cols].rolling(win, min_periods=1).sum()
        own_n = zn[cols].rolling(win, min_periods=1).sum()
        S[cols] = own_s.rsub(tot_s, axis=0)
        Nn[cols] = own_n.rsub(tot_n, axis=0)
        newp[cols] = np.repeat(today.to_numpy()[:, None], len(cols), 1) & (zn[cols] == 0).to_numpy()
    quiet_ok = ~ev.rolling(quiet, min_periods=1).max().astype(bool)
    known = D["f_ta"].notna()
    s = (S / Nn.where(Nn > 0)).where(newp & quiet_ok & known)
    return s
@sig("N_SEC", "cs", "Сектора: средний сюрприз прибыли за 6 мес (ротация)", "transfer", "new")
def n_sec(D, U):
    z = F.event_z(D["fe_ni_surp"]).clip(-4, 4).ffill(limit=125)
    sec = D["sector"].reindex(z.columns)
    zz = z.where(U)
    out = pd.DataFrame(np.nan, index=z.index, columns=z.columns)
    for s, cols in sec.groupby(sec).groups.items():
        cols = list(cols)
        if s == "Прочее":
            continue
        n = zz[cols].notna().sum(axis=1)
        m = zz[cols].mean(axis=1).where(n >= 3)
        out[cols] = np.repeat(m.to_numpy()[:, None], len(cols), 1)
    return out.where(U)
@sig("N_SECG", "cs", "Сектора: медианный рост выручки (ротация)", "transfer", "new")
def n_secg(D, U):
    g = D["f_rev_g"].clip(-1, 2)
    sec = D["sector"].reindex(g.columns)
    gg = g.where(U)
    out = pd.DataFrame(np.nan, index=g.index, columns=g.columns)
    for s, cols in sec.groupby(sec).groups.items():
        cols = list(cols)
        if s == "Прочее":
            continue
        n = gg[cols].notna().sum(axis=1)
        m = gg[cols].median(axis=1).where(n >= 3)
        out[cols] = np.repeat(m.to_numpy()[:, None], len(cols), 1)
    return out.where(U)


SN_BASE = [f"F{i:02d}" for i in range(1, 22)] + ["N_QV", "N_DY"]
for _b in SN_BASE:
    _o = SIG[_b]
    SIG[_b + "_SN"] = dict(_o, id=_b + "_SN", name=_o["name"] + " — внутри сектора", origin="new (секторная нейтрализация)",
                           sector_neutral=True, base=_b)

UNTESTABLE = {
    "E04": "нужен поток сделок (tr_flow_imbalance_tstat) — в открытых данных его нет",
    "C02": "нужен поток сделок (tr_flow_imbalance_tstat) — в открытых данных его нет",
    "E09": "1–2 события в год (формульные префы по РСБУ 2024–2025) — статистики нет",
}


# =============================================================================
# 5. ПОРТФЕЛИ, PnL, МЕТРИКИ
# =============================================================================

def weekly_rebal(idx) -> np.ndarray:
    """Первая сессия каждой ISO-недели."""
    wk = pd.DatetimeIndex(idx).to_period("W-SUN")
    return np.r_[True, wk[1:] != wk[:-1]]


def ew_universe(U: pd.DataFrame) -> np.ndarray:
    u = U.to_numpy(dtype=float)
    n = u.sum(axis=1, keepdims=True)
    return np.divide(u, n, out=np.zeros_like(u), where=n > 0)


def cs_book(score: pd.DataFrame, U: pd.DataFrame, rebal: np.ndarray, frac=0.3, keep=0.5,
            min_names=10, side_min=3):
    """Long-short книга с гистерезисом: вход в крайние frac, удержание, пока бумага в крайних keep.
    Возвращает (веса LS: +1 long / −1 short, веса long-only: long − равновзвешенный юниверс)."""
    S = score.where(U).to_numpy(dtype=float)
    Tn, N = S.shape
    W = np.zeros((Tn, N))
    LO = np.zeros((Tn, N))
    ew = ew_universe(U)
    lng = np.zeros(N, bool)
    sht = np.zeros(N, bool)
    w = np.zeros(N)
    wl = np.zeros(N)
    for t in range(Tn):
        if rebal[t]:
            s = S[t]
            ok = ~np.isnan(s)
            n = ok.sum()
            if n < min_names:
                lng[:] = False; sht[:] = False; w = np.zeros(N); wl = np.zeros(N)
            else:
                pct = np.full(N, np.nan)
                order = np.argsort(np.argsort(np.where(ok, s, np.inf)))
                pct[ok] = (order[ok] + 0.5) / n
                lng = ok & ((pct >= 1 - frac) | (lng & (pct >= 1 - keep)))
                sht = ok & ((pct <= frac) | (sht & (pct <= keep)))
                w = np.zeros(N)
                if lng.sum() >= side_min and sht.sum() >= side_min:
                    w[lng] = 1.0 / lng.sum()
                    w[sht] = -1.0 / sht.sum()
                wl = np.zeros(N)
                if lng.sum() >= side_min:
                    wl[lng] = 1.0 / lng.sum()
                    wl = wl - ew[t]
        W[t] = w
        LO[t] = wl
    return W, LO


def event_book(sig: pd.DataFrame, U: pd.DataFrame, thr: float, hold: int, nmin=5, exit_mask=None,
               tradable=None, long_only=False):
    """Событийная книга: вход по знаку при |s| >= thr, удержание hold сессий или до нового события
    (новое слабое событие закрывает позицию); равные веса внутри стороны (знаменатель >= nmin),
    остаток нетто-экспозиции хеджируется равновзвешенным юниверсом."""
    S = sig.to_numpy(dtype=float)
    Tn, N = S.shape
    ew = ew_universe(U)
    Uu = U.to_numpy()
    X = np.zeros((Tn, N))
    pos = np.zeros(N)
    age = np.zeros(N)
    ex = exit_mask.to_numpy() if exit_mask is not None else np.zeros((Tn, N), bool)
    tr = tradable.to_numpy() if tradable is not None else np.ones((Tn, N), bool)
    for t in range(Tn):
        age += 1
        pos[(age > hold) | ex[t] | ~tr[t]] = 0.0
        s = S[t]
        new = ~np.isnan(s) & Uu[t]
        strong = new & (np.abs(s) >= thr)
        pos[new & ~strong] = 0.0
        pos[strong] = np.sign(s[strong])
        age[strong] = 0
        if long_only:
            pos[pos < 0] = 0.0
        X[t] = pos
    L = (X > 0).sum(axis=1, keepdims=True)
    Sh = (X < 0).sum(axis=1, keepdims=True)
    W = np.where(X > 0, 1.0 / np.maximum(L, nmin), 0.0) + np.where(X < 0, -1.0 / np.maximum(Sh, nmin), 0.0)
    W = W - W.sum(axis=1, keepdims=True) * ew
    return W, (X != 0).sum(axis=1)


def window_book(win: pd.DataFrame, U: pd.DataFrame, side: int, nmin=5):
    """Позиция side, пока бумага в окне (значение != 0), равные веса, хедж равновзвешенным юниверсом."""
    x = (win.where(U).fillna(0).to_numpy() != 0).astype(float) * side
    n = np.abs(x).sum(axis=1, keepdims=True)
    W = x / np.maximum(n, nmin)
    ew = ew_universe(U)
    return W - W.sum(axis=1, keepdims=True) * ew, n.ravel()


def _shift(X: np.ndarray, k: int) -> np.ndarray:
    out = np.zeros_like(X)
    if k < len(X):
        out[k:] = X[:len(X) - k]
    return out


def pnl(W: np.ndarray, D, cost_mult=1.0, delay=0) -> pd.DataFrame:
    """Решение на закрытии t -> исполнение по открытию t+1+delay -> доходность open->open.
    ret[t] = open(t-1)->open(t) (с дивидендом), значит в день t держится W[t-2-delay],
    а сделка по открытию t — это W[t-1-delay] − W[t-2-delay]."""
    R = np.nan_to_num(D["ret"].to_numpy(dtype=float))
    C = D["cost"].ffill().fillna(40.0).to_numpy(dtype=float) * cost_mult / 1e4
    held = _shift(W, 2 + delay)
    dw = np.abs(_shift(W, 1 + delay) - held)
    gross = (held * R).sum(axis=1)
    cost = (dw * _shift(C, 1 + delay)).sum(axis=1)
    return pd.DataFrame({"gross": gross, "cost": cost, "net": gross - cost, "turn": dw.sum(axis=1),
                         "gmv": np.abs(held).sum(axis=1)}, index=D["ret"].index)


def metrics(df: pd.DataFrame, a, b) -> dict:
    x = df.loc[a:b]
    x = x[x.index.dayofweek < 5]
    if len(x) < 20 or x["gmv"].sum() == 0:
        return {}
    n = x["net"]
    yrs = len(x) / 252
    sd = n.std() * np.sqrt(252)
    sr = n.mean() * 252 / sd if sd > 0 else np.nan
    eq = n.cumsum()
    dd = float((eq - eq.cummax()).min())
    by = n.groupby(n.index.year).sum()
    turn = x["turn"].sum()
    return {"ann_net_%": 100 * n.mean() * 252, "vol_%": 100 * sd, "sharpe": sr,
            "t": sr * np.sqrt(yrs) if sr == sr else np.nan,
            "sharpe_gross": x["gross"].mean() / x["gross"].std() * np.sqrt(252) if x["gross"].std() > 0 else np.nan,
            "turn_per_yr": turn / yrs, "net_bp_per_turn": 1e4 * n.sum() / turn if turn > 0 else np.nan,
            "maxdd_%": 100 * dd, "pos_years": float((by > 0).mean()), "avg_gmv": x["gmv"].mean(),
            "days": len(x)}


def run_signal(spec: dict, D: dict, U: pd.DataFrame, raw_cache: dict) -> dict:
    """Строит score и книги; возвращает дневные ряды PnL (LS, LO-excess, ×2 cost, задержка)."""
    base = spec.get("base", spec["id"])
    if base not in raw_cache:
        raw_cache[base] = SIG[base]["fn"](D, U)
    s = raw_cache[base]
    idx = D["close"].index
    tradable = D["close"].notna()
    out = {}
    if spec.get("sector_neutral"):
        s = sector_neutral(s, D, U)
    k = spec["kind"]
    if k in ("cs", "banks", "cs_daily"):
        Ub = U & D["fb_eq_p"].notna() if k == "banks" else U
        rebal = np.ones(len(idx), bool) if k == "cs_daily" else weekly_rebal(idx)
        frac, keep, mn = ((0.2, 0.45, 10) if k == "cs_daily" else (0.3, 0.5, 4) if k == "banks" else (0.3, 0.5, 10))
        W, LO = cs_book(s, Ub, rebal, frac, keep, min_names=mn, side_min=1 if k == "banks" else 3)
        out["LO"] = pnl(LO, D)
        n_act = (W != 0).sum(axis=1)
    elif k == "event":
        ex = None
        if spec.get("exit_on_own"):
            ex = D["fe_event"].notna()
        W, n_act = event_book(s, U, spec["thr"], spec["hold"], exit_mask=ex, tradable=tradable)
    elif k == "window":
        W, n_act = window_book(s, U, spec["side"])
    out["LS"] = pnl(W, D)
    out["LS2x"] = pnl(W, D, cost_mult=2.0)
    out["LSd1"] = pnl(W, D, delay=1)
    out["n_active"] = pd.Series(n_act, index=idx)
    out["W"] = W
    return out


# =============================================================================
# 6. ПРОВЕРКА ПРИЧИННОСТИ КОДА СИГНАЛОВ (входы после отсечки подменяются шумом)
# =============================================================================

def causality_check(D: dict, ids, cut="2021-06-30", seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    cutp = pd.Timestamp(cut)
    P = {}
    for k, v in D.items():
        if isinstance(v, pd.DataFrame) and v.index.equals(D["close"].index):
            fut = v.index > cutp
            if v.dtypes.iloc[0] == bool:
                x = v.copy()
                x.loc[fut] = rng.random((int(fut.sum()), v.shape[1])) < 0.5
            else:
                x = v.astype(float).copy()
                x.loc[fut] = x.loc[fut] * rng.uniform(0.3, 3.0, (int(fut.sum()), v.shape[1]))
            P[k] = x
        elif isinstance(v, pd.Series) and v.index.equals(D["close"].index):
            x = v.copy()
            x.loc[v.index > cutp] = x.loc[v.index > cutp] * rng.uniform(0.5, 2.0, int((v.index > cutp).sum()))
            P[k] = x
        else:
            P[k] = v
    rows = []
    for sid in ids:
        sp = SIG[sid]
        a = run_signal(sp, D, D["U"], {})["W"]
        b = run_signal(sp, P, P["U"], {})["W"]
        m = D["close"].index <= cutp
        ok = np.allclose(a[m], b[m], atol=1e-12, equal_nan=True)
        rows.append({"id": sid, "causal": bool(ok)})
    return pd.DataFrame(rows)


# =============================================================================
# 7. ЭТАПЫ: РАЗРАБОТКА (<= 2025) И ТЕСТ (2026)
# =============================================================================

RULE = dict(train_min=0.2, valid_min=0.2, dev_t_min=2.0, corr_max=0.6)


def _row(spec, res, periods, prefix=""):
    r = {}
    for pname, (a, b) in periods.items():
        m = metrics(res["LS"], a, b)
        for k in ("sharpe", "sharpe_gross", "ann_net_%", "net_bp_per_turn", "turn_per_yr", "t", "maxdd_%", "pos_years"):
            r[f"{prefix}{pname}_{k}"] = m.get(k, np.nan)
    return r


UNIVERSES = {"all": "U", "liq40": "U_liq"}


def split_key(key: str):
    sid, _, uk = key.partition("@")
    return sid, (uk or "all")


def dev_stage(D, out: Path, ids=None):
    ids = ids or [k for k in SIG]
    keys = [sid if uk == "all" else f"{sid}@{uk}" for uk in UNIVERSES for sid in ids]
    rows, nets = [], {}
    caches = {uk: {} for uk in UNIVERSES}
    for key in keys:
        sid, uk = split_key(key)
        sp = SIG[sid]
        t0 = time.time()
        res = run_signal(sp, D, D[UNIVERSES[uk]], caches[uk])
        r = {"id": key, "signal": sid, "universe": uk, "name": sp["name"], "family": sp["family"],
             "origin": sp["origin"], "kind": sp["kind"]}
        r.update(_row(sp, res, {"train": TRAIN, "valid": VALID, "dev": DEV}))
        r["dev_sharpe_2xcost"] = metrics(res["LS2x"], *DEV).get("sharpe", np.nan)
        r["dev_sharpe_delay1"] = metrics(res["LSd1"], *DEV).get("sharpe", np.nan)
        if "LO" in res:
            for pn, per in {"train": TRAIN, "valid": VALID, "dev": DEV}.items():
                r[f"lo_{pn}_sharpe"] = metrics(res["LO"], *per).get("sharpe", np.nan)
        na = res["n_active"].loc[DEV[0]:DEV[1]]
        r["avg_positions"] = float(na[na > 0].mean()) if (na > 0).any() else 0.0
        r["active_share_days"] = float((na > 0).mean())
        rows.append(r)
        nets[key] = res["LS"]["net"].loc[:DEV[1]]
        print(f"{key:<15} train {r['train_sharpe']:+.2f} valid {r['valid_sharpe']:+.2f} dev {r['dev_sharpe']:+.2f} "
              f"(t {r['dev_t']:+.1f}, ×2 {r['dev_sharpe_2xcost']:+.2f}, bp/turn {r['dev_net_bp_per_turn']:+.1f}) "
              f"{time.time() - t0:.0f}s", flush=True)
    R = pd.DataFrame(rows)
    N = pd.DataFrame(nets)
    # прирост сверх ценового моментума: остаток регрессии дневного net на P_MOM (период разработки)
    if "P_MOM" in N:
        m = N["P_MOM"].loc[DEV[0]:DEV[1]]
        inc = {}
        for sid in N:
            y = N[sid].loc[DEV[0]:DEV[1]]
            ok = y.notna() & m.notna()
            b_ = np.polyfit(m[ok], y[ok], 1)[0] if ok.sum() > 50 and m[ok].std() > 0 else np.nan
            e = y - b_ * m
            inc[sid] = (float(y.corr(m)), float(e.mean() / e.std() * np.sqrt(252)) if e.std() > 0 else np.nan)
        R["corr_mom"] = R["id"].map(lambda k: inc.get(k, (np.nan, np.nan))[0])
        R["sharpe_ex_mom"] = R["id"].map(lambda k: inc.get(k, (np.nan, np.nan))[1])
    by = N.loc[DEV[0]:DEV[1]].groupby(N.loc[DEV[0]:DEV[1]].index.year).sum() * 100
    by.T.round(2).to_csv(out / "dev_by_year_pct.csv")
    from math import erfc, sqrt
    R["p_one_sided"] = R["dev_t"].apply(lambda t: 0.5 * erfc(t / sqrt(2)) if t == t else np.nan)
    m_tr = int((~R["family"].eq("baseline")).sum())
    order = R["p_one_sided"].rank(method="first")
    R["p_holm"] = (R["p_one_sided"] * (m_tr - order + 1)).clip(upper=1.0)
    R["n_trials"] = m_tr
    R["baseline"] = R["family"].eq("baseline")
    R["pass"] = (~R["baseline"] & (R.train_sharpe >= RULE["train_min"]) & (R.valid_sharpe >= RULE["valid_min"])
                 & (R.dev_t >= RULE["dev_t_min"]) & (R.dev_sharpe_2xcost > 0)
                 & (R.dev_net_bp_per_turn > 0))
    # дедупликация среди прошедших: по убыванию dev Sharpe, корреляция дневного net <= corr_max
    kept = []
    for sid in R[R["pass"]].sort_values("dev_sharpe", ascending=False)["id"]:
        dn = N[sid].loc[DEV[0]:DEV[1]]
        if all(abs(dn.corr(N[k].loc[DEV[0]:DEV[1]])) <= RULE["corr_max"] for k in kept):
            kept.append(sid)
    R["kept"] = R["id"].isin(kept)
    R.to_csv(out / "dev_results.csv", index=False)
    N.loc[DEV[0]:DEV[1]].to_parquet(out / "dev_daily_net.parquet")
    frozen = {"frozen_at": pd.Timestamp.now().isoformat(), "rule": RULE, "kept": kept,
              "passed": R[R["pass"]]["id"].tolist(),
              "dev_vol": {k: float(N[k].loc[DEV[0]:DEV[1]].std() * np.sqrt(252)) for k in kept}}
    json.dump(frozen, open(out / "frozen.json", "w"), ensure_ascii=False, indent=1)
    print(f"\nпрошли правило: {frozen['passed']}\nоставлены (без дублей): {kept}")
    return R, frozen


def test_stage(D, out: Path):
    frozen = json.load(open(out / "frozen.json"))
    R = pd.read_csv(out / "dev_results.csv")
    rows, nets = [], {}
    caches = {uk: {} for uk in UNIVERSES}
    for sid in R["id"]:
        sg, uk = split_key(sid)
        res = run_signal(SIG[sg], D, D[UNIVERSES[uk]], caches[uk])
        m = metrics(res["LS"], *TEST)
        m2 = metrics(res["LS2x"], *TEST)
        lo = metrics(res["LO"], *TEST) if "LO" in res else {}
        na = res["n_active"].loc[TEST[0]:TEST[1]]
        rows.append({"id": sid, "test_sharpe": m.get("sharpe", np.nan), "test_ann_net_%": m.get("ann_net_%", np.nan),
                     "test_net_bp_per_turn": m.get("net_bp_per_turn", np.nan), "test_maxdd_%": m.get("maxdd_%", np.nan),
                     "test_sharpe_2xcost": m2.get("sharpe", np.nan), "test_lo_sharpe": lo.get("sharpe", np.nan),
                     "test_days": m.get("days", 0), "test_active_days": int((na > 0).sum())})
        nets[sid] = res["LS"]["net"]
    TR = pd.DataFrame(rows)
    TR.to_csv(out / "test_results.csv", index=False)
    N = pd.DataFrame(nets)
    # комбинация замороженного списка: равный риск по волатильности периода разработки
    comb = None
    if frozen["kept"]:
        w = {k: 0.10 / frozen["dev_vol"][k] for k in frozen["kept"] if frozen["dev_vol"][k] > 0}
        comb = sum(N[k] * v for k, v in w.items()) / len(w)
        comb_df = pd.DataFrame({"net": comb, "gross": comb, "turn": 1.0, "gmv": 1.0})
        cm = {p: metrics(comb_df, *per) for p, per in {"train": TRAIN, "valid": VALID, "dev": DEV, "test": TEST}.items()}
        json.dump({p: {k: float(v) for k, v in m.items()} for p, m in cm.items()},
                  open(out / "combo_metrics.json", "w"), indent=1)
        comb.to_frame("combo_net").to_parquet(out / "combo_daily_net.parquet")
    N.to_parquet(out / "all_daily_net.parquet")
    return TR, comb


def parse(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ifrs", required=True)
    ap.add_argument("--rsbu", required=True)
    ap.add_argument("--momentum", required=True)
    ap.add_argument("--moexutils", required=True)
    ap.add_argument("--dash", required=True)
    ap.add_argument("--foykes", required=True)
    ap.add_argument("--out", default="open_out")
    ap.add_argument("--min-value", type=float, default=3e6, help="мин. медианный дневной оборот, руб")
    ap.add_argument("--n-liq", type=int, default=40)
    ap.add_argument("--test", action="store_true", help="этап 2: тест 2026 по замороженному списку")
    ap.add_argument("--ids", nargs="*", default=None)
    ap.add_argument("--check", action="store_true", help="только проверка причинности кода сигналов")
    return ap.parse_args(argv)


def main(argv=None):
    a = parse(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cache = out / "panel.pkl"
    if cache.exists():
        D = pd.read_pickle(cache)
    else:
        D = build_panel(a)
        pd.to_pickle(D, cache)
    if a.check:
        res = pd.concat([causality_check(D, a.ids or list(SIG), cut) for cut in ("2021-06-30", "2024-09-30")])
        print(res.groupby("id")["causal"].all().value_counts().to_dict())
        return res
    if a.test:
        return test_stage(D, out)
    return dev_stage(D, out, a.ids)


if __name__ == "__main__":
    main()


# =============================================================================
# 8. ТАБЛИЦЫ ДЛЯ ОТЧЁТА (после этапа теста)
# =============================================================================

def _f(x, nd=2):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:+.{nd}f}" if nd else f"{x:.0f}"


def report_tables(out: Path) -> dict:
    """Markdown-таблицы: все варианты (разработка + тест), годовые доходности замороженного списка,
    комбинация. Тестовые столбцы заполняются только после --test."""
    R = pd.read_csv(out / "dev_results.csv")
    TR = pd.read_csv(out / "test_results.csv") if (out / "test_results.csv").exists() else None
    if TR is not None:
        R = R.merge(TR, on="id", how="left")
        thin = R["test_active_days"].fillna(0) < 20       # нет позиций в 2026 (событий нет) -> не оценивается
        for c in [c for c in R.columns if c.startswith("test_") and c != "test_active_days" and c != "test_days"]:
            R.loc[thin, c] = np.nan
    fz = json.load(open(out / "frozen.json"))
    T = {}

    def table(df, cols, heads):
        lines = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
        for _, r in df.iterrows():
            cells = []
            for c, nd in cols:
                v = r.get(c)
                if c.startswith("p_"):
                    cells.append("—" if v != v else f"{v:.3f}")
                elif "turn_per_yr" in c or c.endswith("active_days"):
                    cells.append("—" if v != v else f"{v:.1f}" if "turn" in c else f"{v:.0f}")
                else:
                    cells.append(str(v) if nd is None else _f(v, nd))
            lines.append("| " + " | ".join(cells) + " |")
        return "\n".join(lines)

    R["verdict"] = np.where(R["kept"], "**в итоговом списке**", np.where(R["pass"], "прошла, дубль",
                            np.where(R["baseline"], "база", "нет")))
    cols = [("signal", None), ("universe", None), ("name", None), ("train_sharpe", 2), ("valid_sharpe", 2),
            ("dev_sharpe", 2), ("dev_t", 1), ("dev_net_bp_per_turn", 0), ("dev_turn_per_yr", 1),
            ("test_sharpe", 2), ("verdict", None)]
    heads = ["Сигнал", "Юниверс", "Описание", "Sharpe 16–21", "Sharpe 22–25", "Sharpe 16–25", "t",
             "net bp/оборот", "оборот/год", "Sharpe 2026", "Итог"]
    R["_o"] = R["signal"].str.extract(r"^([A-Z]+)")[0]
    T["all"] = table(R.sort_values(["universe", "signal"]), cols, heads)
    K = R[R["kept"]].copy()
    kc = [("id", None), ("name", None), ("dev_sharpe", 2), ("dev_t", 1), ("p_holm", 3), ("dev_ann_net_%", 1),
          ("dev_maxdd_%", 1), ("dev_sharpe_2xcost", 2), ("dev_sharpe_delay1", 2), ("lo_dev_sharpe", 2),
          ("sharpe_ex_mom", 2), ("test_sharpe", 2), ("test_ann_net_%", 1), ("test_sharpe_2xcost", 2),
          ("test_lo_sharpe", 2), ("test_active_days", 0)]
    kh = ["ID", "Описание", "Sharpe 16–25", "t", "p Холма", "% год 16–25", "макс. просадка %", "×2 изд.",
          "задержка 1 д", "long-only", "сверх моментума", "Sharpe 2026", "% 2026", "2026 ×2 изд.",
          "2026 long-only", "дней с позициями 2026"]
    T["kept"] = table(K.set_index("id").loc[fz["kept"]].reset_index(), kc, kh)
    N = pd.read_parquet(out / "all_daily_net.parquet") if (out / "all_daily_net.parquet").exists() else \
        pd.read_parquet(out / "dev_daily_net.parquet")
    ks = [k for k in fz["kept"] if k in N]
    by = (N[ks].loc["2016":].groupby(N[ks].loc["2016":].index.year).sum() * 100).T
    if (out / "combo_daily_net.parquet").exists():
        c = pd.read_parquet(out / "combo_daily_net.parquet")["combo_net"].loc["2016":]
        k = 0.10 / (c.loc[DEV[0]:DEV[1]].std() * np.sqrt(252))
        by.loc["Комбинация (10% волатильности)"] = (c * k).groupby(c.index.year).sum() * 100
    lines = ["| ID | " + " | ".join(str(y) for y in by.columns) + " |", "|" + "---|" * (len(by.columns) + 1)]
    for k, r in by.iterrows():
        lines.append(f"| {k} | " + " | ".join(f"{v:+.1f}" for v in r) + " |")
    T["by_year"] = "\n".join(lines)
    (out / "tables.md").write_text("\n\n".join(f"## {k}\n\n{v}" for k, v in T.items()), encoding="utf-8")
    return T
