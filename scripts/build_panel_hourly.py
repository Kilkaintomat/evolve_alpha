"""Сборка часовой панели контура intraday_hour: data/panel_hourly/{train,val,test}.parquet.

Схема и индекс (begin, secid) совпадают с дневной панелью (scripts/build_panel.py), кроме:
  * бары часовые, только основная сессия (begin.hour в HOURS, по умолчанию 9..18);
  * ret = TOTAL-RETURN ОТКРЫТИЕ-К-ОТКРЫТИЮ: ret[i] = (open[i] + 0.87*div[i]) / open[i-1] - 1.
    Вместе с конвенцией симуляторов (score = factor.shift(1), первый заработанный бар t+2)
    это даёт тайминг контура: сигнал по закрытию часа h, исполнение по открытию часа h+1,
    результат по открытию часа h+2 (= закрытию h+1 внутри дня без разрыва);
  * shares_factor = 1.0: эндпоинт свечей ISS отдаёт всю историю в текущих пост-сплитовых
    единицах (data/README.md), непрерывность уже есть;
  * дивиденды берутся из дневных панелей (объединение data/panel и holdout-панели) и
    ДЕЛЯТСЯ на последний shares_factor имени (перевод из до-сплитовых рублей в текущие),
    дата — первый часовой бар ТОГО ЖЕ дня, где дивиденд стоит в дневной панели (это
    экс-день: ценовой разрыв лежит между close(d-1) и open(d), в open-to-open
    пространстве он попадает в первый бар дня d);
  * mkt_ret[i] = pct_change часового IMOEX на баре i-1 (open(i) ~= close(i-1), поэтому
    open-to-open доходность бара i выравнена с close-to-close рынка бара i-1);
  * дневные экзогенные ряды: usdrub/ruonia/brent берутся значением дня d-1 на все бары
    дня d (значение дня известно только к его концу); mcftrr (только для отчётных
    графиков), div_covered и sector берутся значением дня d;
  * num_trades нет (эндпоинт свечей его не отдаёт; _EXPOSED_COLUMNS его и не выставляет).

Панель обрезается справа последним днём дивидендного покрытия дневных панелей: часовой
бар без дивидендных данных занижал бы total-return.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

RAW_DIR = Path(os.environ.get("ALPHA_RAW_DIR", "data/raw"))
OUT_DIR = Path(os.environ.get("ALPHA_HOURLY_PANEL_DIR", "data/panel_hourly"))
DAILY_DIRS = [Path("data/panel"), Path("data/panel_holdout_202603_202607")]

HOURS = tuple(int(h) for h in os.environ.get("ALPHA_HOURS", "9,10,11,12,13,14,15,16,17,18").split(","))
RET_CAP = float(os.environ.get("ALPHA_RET_CAP", "1.0"))
DIV_TAX = 0.87  # net of 13% tax, как в build_panel.py
# div_yield: скользящая сумма часовых дивидендных доходностей за ~год (252 дня * 10 баров)
DIV_YIELD_WINDOW = int(os.environ.get("ALPHA_HOURLY_DIVYIELD_WINDOW", "2520"))

TRAIN_START = pd.Timestamp("2013-01-01")
TRAIN_END = pd.Timestamp(os.environ.get("ALPHA_TRAIN_END", "2022-12-31"))
VAL_START = pd.Timestamp(os.environ.get("ALPHA_VAL_START", "2023-01-01"))
VAL_END = pd.Timestamp(os.environ.get("ALPHA_VAL_END", "2024-12-31"))
TEST_START = pd.Timestamp("2025-01-01")

# Предшественники: history до переезда листинга торговалась под другим тикером
PREDECESSORS = {"FIVE": "X5", "AGRO": "RAGR"}


def load_daily() -> pd.DataFrame:
    """Объединённая дневная панель: базовая + holdout (holdout побеждает на пересечении)."""
    frames = []
    for d in DAILY_DIRS:
        parts = [pd.read_parquet(d / f"{p}.parquet") for p in ("train", "val", "test")
                 if (d / f"{p}.parquet").exists()]
        if parts:
            frames.append(pd.concat(parts))
    daily = pd.concat(frames)
    daily = daily[~daily.index.duplicated(keep="last")].sort_index()
    return daily


def splice_predecessors(h: pd.DataFrame) -> pd.DataFrame:
    """FIVE->X5, AGRO->RAGR: бары предшественника строго раньше первого бара приёмника."""
    for old, new in PREDECESSORS.items():
        if old not in set(h["secid"].unique()):
            continue
        recv = h.loc[h["secid"] == new, "begin"]
        first_new = recv.min() if len(recv) else pd.Timestamp.max
        take = (h["secid"] == old) & (h["begin"] < first_new)
        h.loc[take, "secid"] = new
        h = h[h["secid"] != old]
    h = h.drop_duplicates(["secid", "begin"], keep="last")
    return h


def hourly_dividends(daily: pd.DataFrame, bars: pd.DataFrame) -> pd.Series:
    """Дивиденды дневной панели -> текущие единицы -> первый часовой бар ЭКС-ДНЯ.

    Дневная панель ставит дивиденд на сам экс-день d: ценовой разрыв лежит между close(d-1)
    и open(d), то есть внутри close-to-close доходности дня d (проверено на SBER 2024-07-11:
    дневной ret = (close(d) + 0.87*div)/close(d-1) - 1 = +2.8% при падении цены на величину
    дивиденда). В open-to-open пространстве этот разрыв попадает в ПЕРВЫЙ бар дня d
    (open(d-1, последний бар) -> open(d, первый бар)), туда и кладётся дивиденд.

    daily["dividend"] уже умножен на shares_factor(d) (до-сплитовые непрерывные рубли);
    деление на sf_last имени даёт рубли на текущую (пост-сплитовую) акцию.
    """
    sf_last = daily["shares_factor"].groupby(level="secid").last()
    div = daily["dividend"]
    div = div[div > 0]
    if div.empty:
        return pd.Series(dtype=float)
    div = div / sf_last.reindex(div.index.get_level_values("secid")).to_numpy()

    # первый бар каждого (secid, день) в часовой сетке
    first_bar = (bars.sort_values("begin").groupby(["secid", "date"], sort=True)["begin"].first())
    # торговые дни каждого имени в часовой панели
    out = {}
    lost = []
    for (day, secid), value in div.items():
        try:
            days = first_bar.xs(secid, level="secid")
        except KeyError:
            lost.append((day, secid, value))
            continue
        nxt = days.index[days.index >= day.normalize()]
        if len(nxt) == 0:
            lost.append((day, secid, value))
            continue
        # первый бар экс-дня; если имя в этот день не торговалось в часовой сетке,
        # дивиденд едет на его первый бар после (разрыв всё равно лежит в этом баре)
        key = (days.loc[nxt[0]], secid)
        out[key] = out.get(key, 0.0) + float(value)
    if lost:
        total = sum(v for _, _, v in lost)
        print(f"  дивиденды без часового бара-приёмника: {len(lost)} записей, сумма {total:.2f} "
              f"(имена вне часовой панели или после её конца)")
    s = pd.Series(out, dtype=float)
    s.index = pd.MultiIndex.from_tuples(s.index, names=["begin", "secid"])
    return s.sort_index()


def daily_broadcast(daily_col: pd.Series, dates: pd.Series, *, lag_days: int) -> pd.Series:
    """Значение дня d-lag_days (последнее известное) на каждый календарный день из dates."""
    per_day = daily_col.groupby(level="begin").first().sort_index()
    if lag_days:
        per_day = per_day.shift(lag_days)
    per_day = per_day.ffill()
    idx = pd.DatetimeIndex(pd.unique(dates))
    aligned = per_day.reindex(per_day.index.union(idx)).ffill().reindex(idx)
    return pd.Series(aligned.to_numpy(), index=idx)


def main() -> None:
    print("читаю часовики...")
    h = pd.read_parquet(RAW_DIR / "ohlcv_hourly.parquet")
    h["begin"] = pd.to_datetime(h["begin"])
    h = h[h["begin"].dt.hour.isin(HOURS)].copy()
    h = splice_predecessors(h)

    daily = load_daily()
    div_cover_end = daily.index.get_level_values("begin").max()
    h = h[h["begin"] <= div_cover_end + pd.Timedelta(hours=23)]
    h = h[h["begin"] >= TRAIN_START]
    print(f"  {len(h)} баров, {h['secid'].nunique()} имён, "
          f"{h['begin'].min()} .. {h['begin'].max()} (правый край дневного покрытия {div_cover_end.date()})")

    # закрытые сессии: бар календаря без единого рубля оборота по всей кросс-секции
    total_val = h.groupby("begin")["value"].sum()
    dead = total_val[total_val <= 0].index
    if len(dead):
        h = h[~h["begin"].isin(dead)]
        print(f"  удалено пустых баров календаря: {len(dead)}")

    h["date"] = h["begin"].dt.normalize()

    # дивиденды: дневная панель -> текущие единицы -> бар разрыва
    print("дивиденды...")
    div_h = hourly_dividends(daily, h[["secid", "begin", "date"]])

    h = h.set_index(["begin", "secid"]).sort_index()
    h["dividend"] = div_h.reindex(h.index).fillna(0.0)

    # total-return открытие-к-открытию по имени
    print("доходности...")
    open_w = h["open"].unstack("secid")
    div_w = h["dividend"].unstack("secid")
    prev_open = open_w.apply(lambda s: s.dropna().shift(1).reindex(s.index))
    ret_w = ((open_w + DIV_TAX * div_w.fillna(0.0)) / prev_open - 1.0).clip(-RET_CAP, RET_CAP)
    first_open = open_w.apply(lambda s: s.dropna().iloc[0] if s.notna().any() else np.nan)
    adj_w = (1.0 + ret_w.fillna(0.0)).cumprod().where(open_w.notna()) * first_open
    h["ret"] = ret_w.stack(future_stack=True).reindex(h.index)
    h["adj_close"] = adj_w.stack(future_stack=True).reindex(h.index)

    # трейлинг дивидендная доходность (скользящая сумма по барам имени)
    dy = (DIV_TAX * h["dividend"] / h["close"]).unstack("secid")
    dy = dy.rolling(DIV_YIELD_WINDOW, min_periods=600).sum()
    h["div_yield"] = dy.stack(future_stack=True).reindex(h.index)

    h["shares_factor"] = 1.0

    # рынок: часовой IMOEX; mkt_ret выравнен с open-to-open (сдвиг +1)
    print("рынок и экзогенные ряды...")
    imoex = pd.read_csv(RAW_DIR / "imoex_hourly.csv", parse_dates=["begin"]).set_index("begin")["close"]
    imoex = imoex[imoex.index.hour.isin(HOURS)].sort_index()
    cal = pd.DatetimeIndex(h.index.get_level_values("begin").unique()).sort_values()
    imoex_cal = imoex.reindex(imoex.index.union(cal)).ffill(limit=30).reindex(cal)
    mkt_ret = imoex_cal.pct_change().shift(1)
    begin_lvl = h.index.get_level_values("begin")
    h["imoex"] = imoex_cal.reindex(begin_lvl).to_numpy()
    h["mkt_ret"] = mkt_ret.reindex(begin_lvl).to_numpy()

    dates_lvl = pd.DatetimeIndex(begin_lvl.normalize())
    for col, lag in (("usdrub", 1), ("ruonia", 1), ("brent", 1), ("mcftrr", 0)):
        m = daily_broadcast(daily[col], dates_lvl, lag_days=lag)
        h[col] = m.reindex(dates_lvl).to_numpy()

    # по-именные дневные признаки: div_covered, sector
    dd = daily[["div_covered", "sector"]].copy()
    dd.index = pd.MultiIndex.from_arrays(
        [dd.index.get_level_values("begin").normalize(), dd.index.get_level_values("secid")],
        names=["date", "secid"])
    dd = dd[~dd.index.duplicated(keep="last")]
    key = pd.MultiIndex.from_arrays([dates_lvl, h.index.get_level_values("secid")],
                                    names=["date", "secid"])
    h["div_covered"] = dd["div_covered"].reindex(key).fillna(False).to_numpy()
    h["sector"] = dd["sector"].reindex(key).fillna("").to_numpy()

    # оборот и капитализация в текущих единицах (снапшот ISSUESIZE, как в дневной панели)
    shares = pd.read_csv(RAW_DIR / "shares.csv").set_index("secid")["shares_out"]
    sh = shares.reindex(h.index.get_level_values("secid")).to_numpy()
    h["turnover"] = h["volume"] / sh
    h["cap"] = h["close"] * sh

    h = h.drop(columns=["date"])
    h = h[h["close"].notna() | h["adj_close"].notna()]

    cols = ["close", "adj_close", "ret", "dividend", "div_yield", "shares_factor",
            "div_covered", "imoex", "mkt_ret", "mcftrr", "usdrub", "ruonia", "brent",
            "open", "high", "low", "volume", "value", "vwap", "turnover", "cap", "sector"]
    h = h[cols].sort_index()
    assert not any(c.startswith(("fwd_", "target", "future")) for c in h.columns)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    day = h.index.get_level_values("begin").normalize()
    parts = {
        "train": h[(day >= TRAIN_START) & (day <= TRAIN_END)],
        "val": h[(day >= VAL_START) & (day <= VAL_END)],
        "test": h[day >= TEST_START],
    }
    fit_mask = (day >= pd.Timestamp("2014-01-01")) & (day <= TRAIN_END)
    fit_bars = h[fit_mask].index.get_level_values("begin").nunique()
    fit_years = (TRAIN_END - pd.Timestamp("2014-01-01")).days / 365.25
    print(f"баров в год на FIT-спане 2014-2022: {fit_bars / fit_years:.0f} (для ALPHA_ANNUAL_BARS)")
    for name, part in parts.items():
        part.to_parquet(OUT_DIR / f"{name}.parquet")
        b = part.index.get_level_values("begin")
        print(f"  {name}: {len(part)} строк, {part.index.get_level_values('secid').nunique()} имён, "
              f"{b.nunique()} баров, {b.min()} .. {b.max()}")

    # сверки
    print("сверка с дневной панелью (последний close дня, текущие единицы):")
    sf_last = daily["shares_factor"].groupby(level="secid").last()
    for secid in ("SBER", "LKOH", "PLZL", "VTBR"):
        try:
            hc = h.xs(secid, level="secid")["close"]
        except KeyError:
            continue
        hd = hc.groupby(hc.index.normalize()).last()
        dc = daily.xs(secid, level="secid")["close"]
        dc_cur = (dc / sf_last[secid]).groupby(dc.index.normalize() if False else dc.index).last()
        dc_cur.index = pd.DatetimeIndex(dc_cur.index).normalize()
        both = pd.concat([hd, dc_cur], axis=1, keys=["h", "d"]).dropna()
        rel = ((both["h"] - both["d"]).abs() / both["d"]).median()
        print(f"  {secid}: медианное |расхождение| close {rel:.5%} на {len(both)} днях")
    for secid in ("SBER", "LKOH"):
        dv_h = h.xs(secid, level="secid")["dividend"].sum()
        dv_d = (daily.xs(secid, level="secid")["dividend"] / sf_last[secid]).sum()
        print(f"  {secid}: дивиденды часовой панели {dv_h:.2f} против дневных/sf_last {dv_d:.2f}")


if __name__ == "__main__":
    main()
