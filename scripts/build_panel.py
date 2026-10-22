"""Build the daily cross-sectional MOEX panel from data/1_day_ticker_data.zip into data/panel.

Input (strict): data/1_day_ticker_data.zip. Each stock .xlsx carries
``date, ticker, price, dividend, split_ratio, return, adj_price`` (daily, close-only, no
OHLCV). The zip also holds reference series USD/BRENT/RUONIA (date, value). IMOEX (market,
for beta) and MCFTRR (benchmark) come from data/raw/{imoex,mcftrr}.csv, fetched by
scripts/fetch_market_indices.py from the MOEX ISS API.

Output: data/panel/{train,val,test}.parquet, MultiIndex (begin, secid), daily, columns:
    close, adj_close, ret, dividend, div_yield, imoex, mkt_ret, mcftrr, usdrub, ruonia, brent,
    plus (see _add_ohlcv): open/high/low/volume/value/vwap/num_trades, turnover, cap, sector
``ret`` is the total return from the split/dividend-adjusted price. Ragged histories stay NaN
before each listing and across halts (no forward-fill of stock prices). Realized forward
returns are never written.
"""
from __future__ import annotations

import io
import math
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from foundation.splits import (
    TRAIN_START, TRAIN_END, VAL_START, VAL_END, TEST_START, TEST_END,
)

RAW_ZIP = Path(os.environ.get("ALPHA_RAW_ZIP", "data/1_day_ticker_data.zip"))
RAW_DIR = Path(os.environ.get("ALPHA_RAW_DIR", "data/raw"))
PANEL_DIR = Path(os.environ.get("ALPHA_PANEL_DIR", "data/panel"))
REF_FFILL = int(os.environ.get("ALPHA_REF_FFILL", "3"))  # ffill limit for exogenous context
RET_CAP = float(os.environ.get("ALPHA_RET_CAP", "1.0"))  # clip |daily return| to bound corporate-action data glitches

REFERENCE_TICKERS = {"USD", "BRENT", "RUONIA"}
DIV_YIELD_WINDOW = 252

# Первая дата закрытия реестра, к которой акции MOEX уже рассчитывались по T+1. Биржа
# перешла на T+1 31.07.2023: сделка этого дня рассчитывается 01.08, поэтому с реестра
# 01.08.2023 экс-днём становится сам день реестра, а до него (T+2) экс-день на торговый
# день раньше.
T1_REGISTRY_START = pd.Timestamp("2023-08-01")


def ex_dividend_day(calendar: pd.DatetimeIndex, registry_date) -> pd.Timestamp | None:
    """Экс-дивидендный день бумаги по дате закрытия реестра, на её собственном календаре.

    Доходность дня t строится как (P_t + 0.87 * div_t) / P_{t-1} - 1, поэтому дивиденд
    обязан лежать в первом дне без права на выплату, иначе в ряду появляется ложная пара:
    плюс дивиденд накануне и падение цены на следующий день. При T+2 экс-день это торговый
    день перед реестром, при T+1 это сам день реестра (или ближайший торговый день до него,
    если в день реестра бумага не торговалась). До 29.09.2026 правило T+2 применялось и
    после перехода, и дивиденды бумаг с ISS с августа 2023 года стояли на день раньше.
    """
    reg = pd.Timestamp(registry_date)
    if reg >= T1_REGISTRY_START:
        prior = calendar[calendar <= reg]
    else:
        prior = calendar[calendar < reg]
    return prior[-1] if len(prior) else None

# Колонки, которые пересчитываются в непрерывные единицы через shares_factor
# (см. _to_continuous_units). Всё, что измеряется в рублях оборота, штуках акций или долях
# (value, turnover, cap, num_trades), остаётся в своих единицах.
_PRICE_COLS = ("close", "open", "high", "low", "vwap", "dividend")

_RANGES = {
    "train": (TRAIN_START, TRAIN_END),
    "val": (VAL_START, VAL_END),
    "test": (TEST_START, TEST_END),
}

_STOCK_ALIASES = {
    "date": "date", "ticker": "ticker", "secid": "ticker",
    "price": "close", "close": "close",
    "adj_price": "adj_close", "adj_close": "adj_close", "adjclose": "adj_close",
    "dividend": "dividend", "div": "dividend",
    "split_ratio": "split_ratio", "split": "split_ratio",
    "return": "ret", "ret": "ret",
}


def _excel_serial_to_ts(s: pd.Series) -> pd.Series:
    return pd.Timestamp("1899-12-30") + pd.to_timedelta(s.astype("float").round().astype("int64"), unit="D")


def _parse_dates(s: pd.Series) -> pd.Series:
    """Stocks use Excel serial ints; reference series use ISO date strings."""
    if pd.api.types.is_numeric_dtype(s):
        return _excel_serial_to_ts(s)
    return pd.to_datetime(s, errors="coerce")


def _iter_members(zf: zipfile.ZipFile):
    for name in zf.namelist():
        base = os.path.basename(name)
        if (name.endswith("/") or name.startswith("__MACOSX")
                or base.startswith("~$") or not base.lower().endswith(".xlsx")):
            continue
        yield name, base


def _read_xlsx(zf: zipfile.ZipFile, name: str) -> pd.DataFrame:
    return pd.read_excel(io.BytesIO(zf.read(name)), engine="openpyxl")


def _norm_cols(df: pd.DataFrame, aliases: dict) -> pd.DataFrame:
    return df.rename(columns={c: aliases.get(str(c).strip().lower(), str(c).strip().lower()) for c in df.columns})


def _stack(wide: pd.DataFrame, name: str) -> pd.Series:
    """Wide (begin x secid) -> long (begin, secid) Series, keeping NaN cells."""
    wide = wide.rename_axis(index="begin", columns="secid")
    try:
        s = wide.stack(future_stack=True)      # pandas >= 2.1 keeps NaN
    except TypeError:
        s = wide.stack(dropna=False)           # pandas < 2.1
    return s.rename(name)


def _split_share_factor(close: pd.Series, ratio: pd.Series) -> pd.Series:
    """Cumulative share multiplier from split events, anchored to the ACTUAL price rebase day.

    The provider's split_ratio column is unreliable in two ways (verified on the data):
    the price series may rebase days AFTER the marked date (VTBR: marker 2024-07-11, the
    5000:1 price jump lands 2024-07-15), or never (GMKN 2024-04-05: ratio=100 recorded but
    the whole history is already in post-split units). For each marked event this scans a
    +-6-bar window for the day whose price move matches ~1/ratio and applies the share
    multiplier THERE; when no such jump exists the event is ignored. Returns the cumprod
    factor F_t such that close_t * F_t is a continuous (value-preserving) price series.
    """
    events = ratio[(ratio.notna()) & (ratio != 1.0) & (ratio > 0)]
    daily = pd.Series(1.0, index=close.index)
    logp = np.log(close.where(close > 0))
    step = logp.diff()
    for d, r in events.items():
        if d not in close.index:
            continue
        i = close.index.get_loc(d)
        lo, hi = max(1, i - 6), min(len(close) - 1, i + 6)
        window = step.iloc[lo:hi + 1]
        target = -math.log(r)              # classic split: price jumps by ~1/ratio
        err = (window - target).abs()
        if err.min() < math.log(2.5):      # jump within 2.5x of the expected magnitude
            daily.loc[err.idxmin()] *= r   # shares multiply where the price actually rebases
        # else: series already unit-consistent (GMKN-style), nothing to adjust
    return daily.cumprod()


# Пороги сверки цен на перекрытии двух источников. Медиана расхождения проверяет ОСНОВУ
# цены: если источники берут разные доски, она отличается от нуля на всех барах сразу
# (МТС 0.07%, Магнит 0.16%, Т-Технологии 0.56%), и такое имя клеить нельзя. Хвостовые пороги
# ловят отдельные бары, где выгрузка на уровне рынка взяла другую доску: у ISS на каждую дату
# остаётся строка с наибольшим оборотом, и в редкие дни это не та доска, из которой собран
# архив. Такие бары в префиксе несут ошибку меньше половины процента, и это несопоставимо
# меньше, чем отсутствие имени во вселенной первого года окна обучения.
PREFIX_MEDIAN_TOL = float(os.environ.get("ALPHA_PREFIX_MEDIAN_TOL", "1e-6"))
PREFIX_Q90_TOL = float(os.environ.get("ALPHA_PREFIX_Q90_TOL", "0.005"))
PREFIX_MAX_TOL = float(os.environ.get("ALPHA_PREFIX_MAX_TOL", "0.02"))
PREFIX_MIN_OVERLAP = int(os.environ.get("ALPHA_PREFIX_MIN_OVERLAP", "10"))


def load_prefix_history() -> dict[str, pd.DataFrame]:
    """История до начала курированного архива (scripts/fetch_prefix_history.py)."""
    path = RAW_DIR / "prefix_ohlcv.parquet"
    if not path.exists():
        return {}
    hist = pd.read_parquet(path)
    hist["begin"] = pd.to_datetime(hist["begin"])
    hist["secid"] = hist["secid"].astype(str).str.upper()
    return {s: g.sort_values("begin").drop_duplicates("begin", keep="last").set_index("begin")
            for s, g in hist.groupby("secid")}


def _splice_prefix(secid: str, close: pd.Series, prefix: pd.DataFrame) -> pd.Series | None:
    """Приклеить бары до начала архива, сверив цены двух источников на перекрытии.

    Архив собран с доски TQBR, у которой история начинается 2014-06-09; ISS на уровне рынка
    отдаёт те же бумаги с января 2013 года. Прежде чем брать ранние бары, цены сверяются на
    отрезке, где источники пересекаются: расхождение означало бы разные доски или разные
    единицы, и склейка испортила бы доходность на стыке. Имя без достаточного перекрытия или
    с расхождением не клеится вовсе, а не клеится «на всякий случай».
    """
    first_archive = close.index.min()
    px = prefix["close"].astype(float)
    over = px.index.intersection(close.index)
    if len(over) < PREFIX_MIN_OVERLAP:
        print(f"  префикс {secid}: перекрытие {len(over)} баров, нужно "
              f"{PREFIX_MIN_OVERLAP}: не клеится")
        return None
    rel = (px.loc[over] / close.loc[over] - 1.0).abs()
    med, q90, worst = float(rel.median()), float(rel.quantile(0.9)), float(rel.max())
    stats = f"медиана {med:.2%}, 90-й перцентиль {q90:.2%}, макс {worst:.2%}"
    if not np.isfinite(worst):
        print(f"  префикс {secid}: цены не сравнимы: не клеится")
        return None
    if med > PREFIX_MEDIAN_TOL:
        print(f"  префикс {secid}: другая основа цены ({stats}): не клеится")
        return None
    if q90 > PREFIX_Q90_TOL or worst > PREFIX_MAX_TOL:
        print(f"  префикс {secid}: слишком много баров с другой доски ({stats}): не клеится")
        return None
    early = px[px.index < first_archive].dropna()
    if not len(early):
        return None
    print(f"  префикс {secid}: +{len(early)} баров "
          f"{early.index.min().date()}..{early.index.max().date()} "
          f"(перекрытие {len(over)} баров, {stats})")
    return pd.concat([early, close]).sort_index()


def load_stocks(zf: zipfile.ZipFile) -> dict[str, pd.DataFrame]:
    prefixes = load_prefix_history()
    divs, depth, rejected_paid = load_dividends()
    out: dict[str, pd.DataFrame] = {}
    for name, base in _iter_members(zf):
        secid = os.path.splitext(base)[0].upper()
        if secid in REFERENCE_TICKERS:
            continue
        df = _norm_cols(_read_xlsx(zf, name), _STOCK_ALIASES)
        if "date" not in df.columns or "close" not in df.columns:
            raise ValueError(f"{base}: expected date+price columns, got {list(df.columns)}")
        df["begin"] = _parse_dates(df["date"])
        df = df.dropna(subset=["begin"]).sort_values("begin").drop_duplicates("begin", keep="last")
        keep = df.set_index("begin")
        close = keep["close"].astype(float)
        div = (keep["dividend"] if "dividend" in keep.columns
               else pd.Series(0.0, index=keep.index)).astype(float).fillna(0.0)
        ratio = (keep["split_ratio"] if "split_ratio" in keep.columns
                 else pd.Series(1.0, index=keep.index)).astype(float)

        # Приклеенные ранние бары идут ДО архива, поэтому дивиденды и коэффициенты сплита на
        # них архив не содержит: дивиденды берутся из общего источника (load_dividends), а
        # коэффициента сплита на этом отрезке ни у одной из бумаг нет (все четыре события
        # панели приходятся на 2024-2026 годы).
        archive_start = close.index.min()
        covered = pd.Series(True, index=close.index)
        if secid in prefixes:
            spliced = _splice_prefix(secid, close, prefixes[secid])
            if spliced is not None:
                close = spliced
                ratio = ratio.reindex(close.index).fillna(1.0)
                div = div.reindex(close.index).fillna(0.0)
                early_cal = close.index[close.index < archive_start]
                # Только отсечки ДО начала архива. Запись более поздней датой архив уже
                # несёт своей колонкой dividend, и повторная простановка на последний ранний
                # бар посчитала бы её дважды.
                d = divs[(divs["secid"] == secid)
                         & (divs["registry_date"] <= archive_start)]
                for _, r in d.iterrows():
                    if str(r.get("currency", "RUB")).upper() not in ("RUB", "SUR", "NAN", ""):
                        continue
                    day = ex_dividend_day(early_cal, r["registry_date"])
                    if day is not None:
                        div.loc[day] += float(r["value"])
                # Ранние бары входят во вселенную оценивания только там, где дивидендный ряд
                # источника их покрывает. Непокрытые бары из панели не выбрасываются: они
                # набирают требуемые 250 баров истории, а в ранжировании не участвуют.
                covered = coverage_mask(close.index, secid, depth, rejected_paid,
                                        floor=archive_start)
        shares_factor = _split_share_factor(close, ratio)
        # Rebuild the total-return series per ТЗ п.13 on split-continuous prices:
        # P*_t = close_t * F_t, div*_t = div_t * F_t (per-share values scale with the factor),
        # r_t = (P*_t + 0.87 * div*_t) / P*_{t-1} - 1. Verified to reproduce the provider's
        # adj_price returns exactly on split-free names (SBER ex-dates match to the bp) and
        # to remove the VTBR -99.98%/+4650% rebase artifacts.
        p_star = close * shares_factor
        div_star = div * shares_factor
        tot_ret = (p_star + 0.87 * div_star) / p_star.shift(1) - 1.0
        adj = (1.0 + tot_ret.fillna(0.0)).cumprod() * float(p_star.dropna().iloc[0])
        adj[p_star.isna()] = float("nan")
        out[secid] = pd.DataFrame({
            "close": close,
            "adj_close": adj,
            "dividend": div,
            "shares_factor": shares_factor,
            # У архивной части покрытие полное: дивиденды выверены поставщиком. У
            # приклеенного префикса оно начинается там, где начинается ряд источника.
            "div_covered": covered.reindex(close.index).fillna(False).astype(bool),
        })
    if not out:
        raise RuntimeError(f"no stock series found in {RAW_ZIP}")
    return out


# Сетка коэффициентов сплита: одна значащая цифра и степень десяти (2, 5, 10, 100, 1000 и
# так далее) плюс обратные величины для обратных сплитов. Раньше коэффициент округлялся до
# ближайшего ЦЕЛОГО, и это давало неверный ответ на баре после простоя: TRNFP не торговался
# с 2024-02-14 по 2024-02-21, весь ход цены за неделю (минус 5.1%) попал в оценку, отношение
# вышло 105.4, а round() честно вернул 105 вместо биржевых 100. Сетка из круглых чисел таких
# значений просто не содержит, поэтому ближайшим кандидатом остаётся 100.
_SPLIT_GRID = tuple(sorted(
    {float(m) * 10.0 ** k for m in range(1, 10) for k in range(0, 5)} - {1.0}
))
_SPLIT_CANDIDATES = tuple(sorted(_SPLIT_GRID + tuple(1.0 / r for r in _SPLIT_GRID)))
_SPLIT_SNAP_TOL = math.log(1.15)      # базовый допуск на снап к круглому числу
_SPLIT_GAP_TOL = math.log(1.02)       # добавка к допуску за каждый день простоя торгов
_SPLIT_GAP_TOL_MAX = math.log(1.5)    # потолок добавки: дальше оценка уже ничего не значит
_SPLIT_VOLUME_WINDOW = 20             # баров до и после для медианного объёма
# Насколько устойчивый сдвиг объёма должен соответствовать ценовому, в логарифмах: не меньше
# половины и не больше двух ценовых. Всплеск объёма на день (обвал на новостях) даёт сдвиг
# около нуля и через нижнюю границу не проходит.
_SPLIT_VOLUME_MIN = 0.5
_SPLIT_VOLUME_MAX = 2.0


def _snap_split_ratio(ratio: float, gap_days: int = 0) -> float:
    """Ближайшее круглое значение коэффициента, если оно в пределах допуска.

    Допуск расширяется на длину простоя: за дни без торгов цена успевает уйти, и эта часть
    хода целиком садится в оценку коэффициента. Когда ни один кандидат не подходит, ратио
    остаётся сырым: биржа изредка делает некруглые сплиты, и подменять реальное значение
    круглым только ради красоты нельзя.
    """
    if not np.isfinite(ratio) or ratio <= 0:
        return float(ratio)
    tol = _SPLIT_SNAP_TOL + min(max(gap_days, 0) * _SPLIT_GAP_TOL, _SPLIT_GAP_TOL_MAX)
    best, best_err = float(ratio), tol
    for cand in _SPLIT_CANDIDATES:
        err = abs(math.log(ratio / cand))
        if err < best_err:
            best, best_err = float(cand), err
    return best


def _detect_splits(close: pd.Series, volume: pd.Series) -> pd.Series:
    """Коэффициенты сплита по самим данным: у догруженных с ISS имён их взять неоткуда.

    Сплит виден по паре признаков на одном баре: цена падает (или растёт при обратном
    сплите) в разы, а объём в штуках меняется противоположно и примерно в той же мере.
    Обычное падение цены на новостях объём в штуках так не двигает, поэтому пара условий
    отделяет корпоративное действие от рыночного движения. Оценка отношения цен садится на
    сетку круглых значений (см. _snap_split_ratio): биржевые сплиты идут круглыми числами.
    Возвращается ряд для _split_share_factor, то есть отметка события на том баре, где цена
    фактически перебазировалась.
    """
    out = pd.Series(1.0, index=close.index)
    lp = np.log(close.where(close > 0))
    lv = np.log(volume.where(volume > 0)) if volume is not None else None
    dlp, dlv = lp.diff(), (lv.diff() if lv is not None else None)
    idx = close.index
    vol = volume.astype(float) if volume is not None else None
    for i in range(1, len(close)):
        d = dlp.iloc[i]
        if not np.isfinite(d) or abs(d) < math.log(2.0):
            continue
        if dlv is not None:
            dv = dlv.iloc[i]
            # объём обязан двинуться в противоход цене и хотя бы вдвое
            if not (np.isfinite(dv) and dv * d < 0 and abs(dv) > math.log(2.0)):
                continue
            # Сдвиг объёма обязан УДЕРЖАТЬСЯ. Сплит меняет число бумаг навсегда, поэтому
            # типичный дневной объём после него отличается от прежнего примерно в то же
            # число раз. Обвал на новостях тоже роняет цену в разы и тоже сопровождается
            # всплеском объёма, но всплеск проходит за несколько дней, а цена остаётся
            # внизу: без этой проверки такой бар не отличить от корпоративного действия.
            w = _SPLIT_VOLUME_WINDOW
            before = float(vol.iloc[max(0, i - w):i].median())
            after = float(vol.iloc[i:i + w].median())
            if not (np.isfinite(before) and np.isfinite(after) and before > 0 and after > 0):
                continue
            shift = math.log(after / before)
            if not (shift * d < 0
                    and _SPLIT_VOLUME_MIN * abs(d) <= abs(shift) <= _SPLIT_VOLUME_MAX * abs(d)):
                continue
        # Дней простоя между предыдущей сделкой и баром перебазировки: календарная разница
        # минус один день, то есть у непрерывного ряда это ноль.
        gap = 0
        try:
            gap = max(int((idx[i] - idx[i - 1]).days) - 1, 0)
        except (TypeError, AttributeError):
            gap = 0
        out.iloc[i] = _snap_split_ratio(math.exp(-d), gap_days=gap)
    return out


def _read_dividend_csv(path: Path) -> pd.DataFrame:
    cols = ["secid", "registry_date", "value", "currency"]
    if not path.exists():
        out = pd.DataFrame(columns=cols)
        out["registry_date"] = pd.to_datetime(out["registry_date"])
        out["value"] = pd.to_numeric(out["value"])
        return out
    df = pd.read_csv(path)
    df["secid"] = df["secid"].astype(str).str.upper()
    df["registry_date"] = pd.to_datetime(df["registry_date"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    if "currency" not in df.columns:
        df["currency"] = "RUB"
    keep = cols + [c for c in ("source", "verified") if c in df.columns]
    return df.dropna(subset=["registry_date", "value"])[keep]


def load_dividends() -> tuple[pd.DataFrame, dict[str, pd.Timestamp]]:
    """Дивиденды двух источников плюс глубина ряда по каждому имени.

    Ряд ISS (data/raw/extra_dividends.csv, scripts/fetch_extra_stocks.py) начинается в
    2018-2019 годах у большинства имён, и без второго источника всё, что раньше, выпадает из
    вселенной оценивания по флагу div_covered. Догрузка лежит в data/raw/dividends_backfill.csv
    (scripts/fetch_dividends_backfill.py) и берётся ТОЛЬКО по именам, прошедшим сверку с ISS
    на пересечении периодов: колонка verified. Имя, не прошедшее сверку, остаётся на данных
    ISS, то есть ведёт себя как до правки.

    Второе возвращаемое значение это дата, с которой ряд считается полным: начало
    календарного года самой ранней ЗАПИСИ источника, а не самой ранней выплаты, попавшей на
    календарь бумаги. Разница существенна для имён с паузой в выплатах. Распадская платила
    до 2011 года и снова с 2019, и по прежнему правилу вся её история 2013-2018 годов
    считалась невосстановимой, хотя источник эти годы покрывает: компания в них просто не
    платила. Российские эмитенты платят по итогам года, поэтому граница берётся началом года
    первой записи, а не её датой.
    """
    iss = _read_dividend_csv(RAW_DIR / "extra_dividends.csv")
    back = _read_dividend_csv(RAW_DIR / "dividends_backfill.csv")
    rejected_paid: dict[str, pd.Timestamp] = {}
    if "verified" in back.columns:
        flag = back["verified"].astype(str).str.lower().isin(("true", "1", "yes"))
        rejected = sorted(set(back.loc[~flag, "secid"]))
        # Отвергнутый источник величинам не годится, но факт выплат он показывает. Имя, по
        # которому у принятых источников нет ни одной записи, а у отвергнутого они есть, не
        # платившим считать нельзя: его ценовая доходность заведомо ниже полной. Такие бары
        # выводятся из вселенной оценивания, а не проходят с заниженной целью.
        for secid, g in back.loc[~flag].groupby("secid"):
            rejected_paid[str(secid)] = pd.Timestamp(g["registry_date"].min())
        back = back[flag]
        if rejected:
            print(f"  дивиденды: сверку с ISS не прошли и не взяты: {', '.join(rejected)}")
    if len(back):
        from fetch_dividends_backfill import merge_dividend_sources
        merged = merge_dividend_sources(iss, back)
        added = merged[merged["source"] != "iss"] if "source" in merged.columns else merged
        if len(added):
            print(f"  дивиденды: догружено {len(added)} записей по "
                  f"{added['secid'].nunique()} именам (вторым источником)")
    else:
        merged = iss
    depth: dict[str, pd.Timestamp] = {}
    for secid, g in merged.groupby("secid"):
        first = pd.Timestamp(g["registry_date"].min())
        depth[str(secid)] = pd.Timestamp(year=int(first.year), month=1, day=1)
    unknown = sorted(s for s in rejected_paid if s not in depth)
    for secid in unknown:
        # Записей нет вовсе: покрытие обрывается перед первой известной выплатой и больше
        # не возобновляется, потому что величин у нас нет.
        depth[secid] = pd.NaT
    if unknown:
        print(f"  дивиденды: выплаты известны, а величины нет, бары выведены из вселенной: "
              f"{', '.join(f'{s} с {rejected_paid[s].date()}' for s in unknown)}")
    return merged, depth, rejected_paid


def coverage_mask(cal: pd.DatetimeIndex, secid: str, depth: dict, rejected_paid: dict,
                  *, floor: pd.Timestamp | None = None) -> pd.Series:
    """Бары, на которых полная доходность бумаги восстановима.

    Три случая. Ряд источника есть: покрытие с начала года первой записи (или с ``floor``,
    если часть истории заведомо выверена, как архивная часть курированного имени). Записей
    нет ни у одного источника: бумага не платила, полной доходностью служит ценовая, покрыт
    весь ряд. Записи есть только у источника, не прошедшего сверку: величины неизвестны, и
    покрытие обрывается перед первой такой выплатой.
    """
    start = depth.get(secid)
    stop = None
    if start is None or pd.isna(start):
        start = cal[0] if len(cal) else pd.NaT
        if secid in rejected_paid:
            stop = pd.Timestamp(year=int(rejected_paid[secid].year), month=1, day=1)
    if floor is not None:
        start = min(start, floor) if pd.notna(start) else floor
    if pd.isna(start):
        return pd.Series(False, index=cal)
    mask = cal >= start
    if stop is not None:
        mask = mask & (cal < stop)
    return pd.Series(mask, index=cal)


def load_extra_stocks() -> dict[str, pd.DataFrame]:
    """Бумаги, догруженные с ISS (scripts/fetch_extra_stocks.py), в схеме load_stocks.

    Отличий от курированного архива три, и все три обрабатываются здесь:

      * дивиденды приходят датой закрытия реестра, а архив ставит их в экс-день: при T+2
        торговым днём ранее (проверено на GAZP и LKOH), с реестра 01.08.2023 (T+1) в сам
        день реестра (проверено на SBER, ROSN, TATN 2024). Дата переводится в экс-день по
        календарю самой бумаги функцией ex_dividend_day;
      * коэффициента сплита в выгрузке нет, он определяется по цене и объёму;
      * глубина дивидендного ряда у ISS разная, поэтому рядом пишется дата, с которой
        полная доходность бумаги вообще восстановима: до неё имя не входит во вселенную
        оценивания (колонка div_covered), а не участвует с заниженной доходностью.
    """
    path = RAW_DIR / "extra_ohlcv.parquet"
    if not path.exists():
        return {}
    hist = pd.read_parquet(path)
    hist["begin"] = pd.to_datetime(hist["begin"])
    hist["secid"] = hist["secid"].astype(str).str.upper()

    divs, depth, rejected_paid = load_dividends()

    out: dict[str, pd.DataFrame] = {}
    for secid, g in hist.groupby("secid"):
        g = g.sort_values("begin").drop_duplicates("begin", keep="last").set_index("begin")
        close = g["close"].astype(float)
        volume = g["volume"].astype(float) if "volume" in g.columns else None
        cal = close.index

        div = pd.Series(0.0, index=cal)
        d = divs[divs["secid"] == secid]
        for _, r in d.iterrows():
            cur = str(r.get("currency", "RUB")).upper()
            if cur not in ("RUB", "SUR", "NAN", ""):
                continue                       # пересчёт валюты внёс бы свою ошибку
            day = ex_dividend_day(cal, r["registry_date"])
            if day is not None:
                div.loc[day] += float(r["value"])
        # Покрытие полной доходности: с начала года САМОЙ РАННЕЙ записи источника
        # (load_dividends, depth), а не с первой выплаты, попавшей на календарь бумаги.
        # Пауза в выплатах это решение эмитента, а не дыра в данных: Распадская платила до
        # 2011 года и снова с 2019, и годы между ними источник покрывает.
        covered = coverage_mask(cal, secid, depth, rejected_paid)

        ratio = _detect_splits(close, volume)
        shares_factor = _split_share_factor(close, ratio)
        p_star = close * shares_factor
        div_star = div * shares_factor
        tot_ret = (p_star + 0.87 * div_star) / p_star.shift(1) - 1.0
        adj = (1.0 + tot_ret.fillna(0.0)).cumprod() * float(p_star.dropna().iloc[0])
        adj[p_star.isna()] = float("nan")
        out[secid] = pd.DataFrame({
            "close": close,
            "adj_close": adj,
            "dividend": div,
            "shares_factor": shares_factor,
            "div_covered": covered,
        })
    return out


def load_reference(zf: zipfile.ZipFile, secid: str) -> pd.Series:
    for name, base in _iter_members(zf):
        if os.path.splitext(base)[0].upper() == secid:
            df = _norm_cols(_read_xlsx(zf, name), {"date": "date", "value": "value"})
            df["begin"] = _parse_dates(df["date"])
            s = df.dropna(subset=["begin"]).set_index("begin")["value"].astype(float).sort_index()
            return s[~s.index.duplicated(keep="last")]
    return pd.Series(dtype=float)


def load_index_csv(name: str) -> pd.Series:
    path = RAW_DIR / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing; run scripts/fetch_market_indices.py first")
    df = pd.read_csv(path, parse_dates=["date"])
    return df.set_index("date")["close"].astype(float).sort_index()


_OHLCV_COLS = ("open", "high", "low", "volume", "value", "vwap", "num_trades")


def _add_ohlcv(panel: pd.DataFrame) -> pd.DataFrame:
    """Join raw ISS OHLCV (open/high/low/volume/value/vwap) and a turnover ratio.

    OHLCV comes from scripts/fetch_ohlcv.py (data/raw/ohlcv.parquet), left-joined on
    (begin, secid); turnover = volume / shares_out (data/raw/shares.csv). Columns are created
    even when the files are absent (all-NaN) so the panel schema stays stable.
    """
    oh = load_ohlcv_frame()
    if oh is not None:
        panel = panel.join(oh[[c for c in _OHLCV_COLS if c in oh.columns]], how="left")
    for c in _OHLCV_COLS:
        if c not in panel.columns:
            panel[c] = float("nan")
    shares_path = RAW_DIR / "shares.csv"
    shares: dict = {}
    if shares_path.exists():
        sdf = pd.read_csv(shares_path)
        shares = dict(zip(sdf["secid"].astype(str).str.upper(),
                          pd.to_numeric(sdf["shares_out"], errors="coerce")))
    denom = pd.to_numeric(
        pd.Series(panel.index.get_level_values("secid").map(shares), index=panel.index),
        errors="coerce")
    # 2026-07-09 (leak audit M4): shares.csv is a CURRENT (2026) ISSUESIZE snapshot;
    # dividing historical volume by it misstates turnover by the split factor for any
    # name that split (VTBR ~5000x). Rescale to the shares outstanding AT THE BAR via
    # the panel's own shares_factor (share count at t = current count * sf_t / sf_last).
    # SPOs/buybacks between snapshots remain unmodeled (documented residual).
    if "shares_factor" in panel.columns:
        sf = pd.to_numeric(panel["shares_factor"], errors="coerce")
        sf_last = sf.groupby(level="secid").transform("last")
        scale = (sf / sf_last.where(sf_last > 0)).fillna(1.0)
        denom = denom * scale
    panel["turnover"] = panel["volume"] / denom.where(denom > 0)
    # market cap = traded price * as-of shares outstanding (same split-consistent share
    # count used for turnover, per the M4 leak-audit note above); used by Alpha101 #56.
    # Same-bar close, so no forward leak; SPO/buyback between ISSUESIZE snapshots is the
    # same documented residual as turnover.
    panel["cap"] = panel["close"] * denom.where(denom > 0)
    # sector: MOEX sector-index membership (scripts/fetch_sector.py). TIME-AWARE (FROM-gated):
    # the label applies only from the membership start date `sector_from` onward; bars before
    # it fall back to whole-market ("" -> INDNEUTRALIZE treats it as one group), so a young
    # sector index (e.g. MOEXRE, ~2020) never back-classifies a long-history name and there is
    # no forward leak. Empty where a name is in no sector index. `sector_till` is recorded in
    # the csv but not upper-gated: leaving a sector index reflects size/liquidity, not a sector
    # change, so we keep the label after TILL.
    sector_path = RAW_DIR / "sector.csv"
    begins_s = pd.Series(panel.index.get_level_values("begin"), index=panel.index)
    secids_ix = panel.index.get_level_values("secid")
    sector = pd.Series("", index=panel.index, dtype=object)
    if sector_path.exists():
        sdf = pd.read_csv(sector_path)
        key = sdf["secid"].astype(str).str.upper()
        lab = dict(zip(key, sdf["sector"].fillna("").astype(str)))
        frm = (dict(zip(key, pd.to_datetime(sdf["sector_from"], errors="coerce")))
               if "sector_from" in sdf.columns else {})
        base = pd.Series(secids_ix.map(lab), index=panel.index).fillna("").astype(str)
        from_ts = pd.Series(secids_ix.map(frm), index=panel.index)
        in_window = from_ts.isna() | (begins_s >= from_ts)
        sector = base.where(in_window, "")
        first_bar = begins_s.groupby(secids_ix).min()
        gated = []
        for sec, fb in first_bar.items():
            f = frm.get(str(sec))
            if lab.get(str(sec), "") and pd.notna(f) and pd.Timestamp(f) > fb:
                lost = int(((secids_ix == sec) & (begins_s < pd.Timestamp(f)).to_numpy()).sum())
                gated.append((str(sec), lab[str(sec)], str(pd.Timestamp(f).date()),
                              str(fb.date()), lost))
        if gated:
            print("  sector FROM-gated (whole-market before index membership):")
            for sc, lb, ff, fbb, lost in sorted(gated):
                print(f"    {sc} [{lb}] FROM {ff} > first bar {fbb}: "
                      f"{lost} early bars -> whole-market")
        # Имя панели, которого нет в sector.csv, молча уходит в одну корзину со всеми
        # прочими: IndNeutralize перестаёт быть отраслевой нейтрализацией и становится
        # общерыночной. Раньше это было незаметно (файл собран под прежний состав из
        # пятидесяти имён), поэтому состав сверяется здесь и расхождение печатается.
        missing = sorted(set(map(str, secids_ix.unique())) - set(key))
        if missing:
            print(f"  ВНИМАНИЕ: sector.csv не знает {len(missing)} имён панели: "
                  f"{', '.join(missing)}")
            print("    сектор у них пуст, фактор увидит их одной группой; "
                  "обновите файл: PYTHONPATH=src .venv/bin/python scripts/fetch_sector.py")
    else:
        print(f"  ВНИМАНИЕ: {sector_path} нет, сектор пуст у всех имён")
    panel["sector"] = sector.astype(str)
    n_named = int((panel["sector"].astype(str) != "").sum())
    print(f"  sector: {n_named:,} из {len(panel):,} баров с отраслевой меткой "
          f"({panel.loc[panel['sector'].astype(str) != '', :].index.get_level_values('secid').nunique()} имён)")
    return panel


def load_ohlcv_frame() -> pd.DataFrame | None:
    """Свести все выгрузки OHLCV в один кадр (begin, secid); None когда файлов нет.

    Курированные имена берут OHLCV из своей выгрузки, догруженные из своей; при пересечении
    по (бар, имя) остаётся первая, то есть основная выгрузка. Кадр нужен дважды: под join в
    _add_ohlcv и под определение нерабочих сессий до расчёта доходности.
    """
    frames = []
    for name in ("ohlcv.parquet", "extra_ohlcv.parquet", "prefix_ohlcv.parquet"):
        path = RAW_DIR / name
        if not path.exists():
            continue
        oh = pd.read_parquet(path)
        oh["begin"] = pd.to_datetime(oh["begin"])
        oh["secid"] = oh["secid"].astype(str).str.upper()
        frames.append(oh)
    if not frames:
        return None
    return (pd.concat(frames, ignore_index=True)
            .drop_duplicates(["begin", "secid"], keep="first")
            .set_index(["begin", "secid"]).sort_index())


def closed_session_dates(calendar: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Даты календаря, в которые на бирже не прошло ни одной сделки.

    Считается по выгрузке OHLCV: суммарный рублёвый оборот всех имён за бар. Ноль означает
    праздник или остановку торгов, и такой день из календаря убирается ДО расчёта
    доходности: иначе ход цены за простой распадается на нулевые бары, а окно памяти в
    двести баров начинает считать несуществующие сессии. Дата, которой в выгрузке нет
    вовсе, нерабочей не считается: об этом дне мы просто ничего не знаем.
    """
    oh = load_ohlcv_frame()
    if oh is None or "value" not in oh.columns:
        return pd.DatetimeIndex([])
    val = pd.to_numeric(oh["value"], errors="coerce").fillna(0.0).abs()
    per_bar = val.groupby(level="begin").sum()
    per_bar = per_bar.reindex(calendar)
    return pd.DatetimeIndex(per_bar.index[per_bar.notna() & (per_bar <= 0)])


def _drop_closed_sessions(panel: pd.DataFrame) -> pd.DataFrame:
    """Снять бары, в которые биржа не торговала ни одной бумагой.

    Курированный архив переносит цену на нерабочий день, поэтому в календаре стояли
    праздники (2022-01-07, 2022-02-23) и вся остановка торгов 2022-02-28..2022-03-23:
    цена та же, объём нулевой, доходность нулевая. Такой бар занижает волатильность,
    растягивает окна памяти на недели простоя и даёт бесконечность там, где формула делит
    на объём. Признак нерабочей сессии однозначен: суммарный рублёвый оборот по всем именам
    равен нулю. Достаточно одной сделки одной бумаги, чтобы бар остался.
    """
    if "value" not in panel.columns and "volume" not in panel.columns:
        return panel
    traded = pd.Series(0.0, index=panel.index)
    for col in ("value", "volume"):
        if col in panel.columns:
            traded = traded.add(pd.to_numeric(panel[col], errors="coerce").fillna(0.0).abs(),
                                fill_value=0.0)
    per_bar = traded.groupby(level="begin").sum()
    dead = per_bar.index[per_bar <= 0]
    if not len(dead):
        return panel
    begins = panel.index.get_level_values("begin")
    kept = panel[~begins.isin(dead)]
    span = f"{dead.min().date()}..{dead.max().date()}"
    print(f"  снято {len(dead)} баров без единой сделки на рынке ({span}), "
          f"{len(panel) - len(kept):,} строк")
    return kept


def _to_continuous_units(panel: pd.DataFrame) -> pd.DataFrame:
    """Перевести цены и объём в штуках в непрерывные единицы через shares_factor.

    Сплит перебазирует котировку: у GMKN 2024-04-08 сырая цена падает на 98.98% при
    фактическом ходе +1.63%, у VTBR 2024-07-15 растёт в 4650 раз при фактическом ходе
    −6.98%. Обе даты лежат в окне допуска, а ``close`` читают 315 файлов пула сидов, и
    доходность они считают сами через pct_change. Оригиналы, откуда пул перенесён,
    определены на скорректированных ценах: и qlib, и WorldQuant получают adjusted-данные.

    Множитель тот же, что уже стоит в полной доходности (p_star = close * shares_factor):
    произведение коэффициентов сплита ДО текущего бара, поэтому единицы бара зависят только
    от прошлого и переоценки задним числом при новом сплите не происходит. Цена растёт в
    sf раз, объём в штуках делится на sf, поэтому рублёвый оборот close * volume сохраняется
    и тождество value = vwap * volume не ломается. Дивиденд на акцию идёт по цене, иначе
    dividend / close перестало бы быть доходностью выплаты.

    Величины в собственных единицах не трогаются: value (рубли), turnover (доля выпуска),
    cap (рубли) и num_trades (счётчик) считаются в _add_ohlcv по сырым котировкам и по
    числу акций на баре, то есть уже свободны от сплита.
    """
    if "shares_factor" not in panel.columns:
        return panel
    sf = pd.to_numeric(panel["shares_factor"], errors="coerce")
    sf = sf.where(sf > 0).fillna(1.0)
    for col in _PRICE_COLS:
        if col in panel.columns:
            panel[col] = pd.to_numeric(panel[col], errors="coerce") * sf
    if "volume" in panel.columns:
        panel["volume"] = pd.to_numeric(panel["volume"], errors="coerce") / sf
    n_scaled = int((sf != 1.0).sum())
    if n_scaled:
        names = sorted(set(panel.index.get_level_values("secid")[(sf != 1.0).to_numpy()]))
        print(f"  цены и объём переведены в непрерывные единицы: {n_scaled:,} строк "
              f"с коэффициентом сплита ({', '.join(names)})")
    return panel


def _trim_ragged_tail(panel: pd.DataFrame, primary_last: pd.Timestamp) -> pd.DataFrame:
    """Обрезать хвост, где кросс-секция держится на одном источнике.

    Курированный архив и выгрузка ISS обновляются вразнобой: на 2026-07-27 архив кончался
    2026-06-01, а догруженные имена шли дальше. Последние 38 баров панели несли 21 имя из
    семидесяти, и все они были из второй половины списка по обороту. Кросс-секция такой
    формы не сравнима ни с одним предыдущим баром: не выборка рынка, а один его угол.
    Поэтому панель кончается там, где кончается основной источник.
    """
    begins = panel.index.get_level_values("begin")
    if pd.isna(primary_last) or begins.max() <= primary_last:
        return panel
    dropped = panel[begins > primary_last]
    n_bars = dropped.index.get_level_values("begin").nunique()
    kept = panel[begins <= primary_last]
    print(f"  хвост обрезан по последнему бару основного источника {primary_last.date()}: "
          f"снято {n_bars} баров и {len(dropped):,} строк "
          f"({dropped.index.get_level_values('secid').nunique()} имён держали кросс-секцию)")
    return kept


def assemble_panel() -> pd.DataFrame:
    with zipfile.ZipFile(RAW_ZIP) as zf:
        stocks = load_stocks(zf)
        usd = load_reference(zf, "USD")
        brent = load_reference(zf, "BRENT")
        ruonia = load_reference(zf, "RUONIA")
    # Последний бар основного источника: по нему кончается панель, иначе хвост держат
    # только догруженные имена (см. _trim_ragged_tail).
    primary_last = max((df.index.max() for df in stocks.values() if len(df)),
                       default=pd.NaT)
    extra = load_extra_stocks()
    # Курированный архив главнее: если имя есть и там, и в выгрузке ISS, берётся архивное
    # (у него дивиденды и сплиты выверены поставщиком).
    added = {k: v for k, v in extra.items() if k not in stocks}
    if added:
        print(f"догружено с ISS: {len(added)} имён ({', '.join(sorted(added))})")
    stocks = {**stocks, **added}

    imoex = load_index_csv("imoex")
    mcftrr = load_index_csv("mcftrr")

    calendar = pd.DatetimeIndex(sorted(set().union(*[df.index for df in stocks.values()])))
    # Нерабочие сессии снимаются здесь, до доходности и до скользящих окон: ход цены за
    # простой достаётся первому рабочему бару после него, а не размазывается по нулям.
    closed = closed_session_dates(calendar)
    if len(closed):
        print(f"нерабочих сессий в календаре: {len(closed)} "
              f"({closed.min().date()}..{closed.max().date()}), сняты до расчёта доходности")
        calendar = calendar.difference(closed)

    close = pd.DataFrame({s: df["close"] for s, df in stocks.items()}).reindex(calendar)
    adj = pd.DataFrame({s: df["adj_close"] for s, df in stocks.items()}).reindex(calendar)
    div = pd.DataFrame({s: df["dividend"] for s, df in stocks.items()}).reindex(calendar)
    shares_factor = pd.DataFrame({s: df["shares_factor"] for s, df in stocks.items()}) \
        .reindex(calendar).ffill().fillna(1.0)   # step function; safe to fill across gaps
    # Полная доходность восстановима только там, где известны дивиденды. У курированных
    # имён это вся история, у догруженных с ISS — с первой записи дивидендного ряда:
    # глубина ряда у ISS разная (у SBER записи начинаются с 2019 года). Бар без покрытия
    # не выбрасывается из панели, но и не попадает во вселенную оценивания (universe.py),
    # иначе фактор учился бы на заниженной доходности.
    div_covered = pd.DataFrame(
        {s: (df["div_covered"] if "div_covered" in df.columns
             else pd.Series(True, index=df.index)) for s, df in stocks.items()}
    ).reindex(calendar).fillna(False).astype(bool)

    ret = adj.pct_change(fill_method=None).clip(-RET_CAP, RET_CAP)  # total return; clip residual glitches
    # Trailing yield as a rolling sum of DAILY yields (dividend_t / close_t): each term uses
    # same-day per-share values, so a split (T 10:1, VTBR 5000:1 reverse) cannot mix pre-split
    # dividends with post-split prices the way sum(div, 252) / close_today did.
    div_yield = (div.fillna(0.0) / close).rolling(DIV_YIELD_WINDOW, min_periods=60).sum()

    def align(s: pd.Series) -> pd.Series:
        return s.reindex(calendar).ffill(limit=REF_FFILL)

    ctx = pd.DataFrame(index=calendar)
    ctx["imoex"] = align(imoex)
    ctx["mkt_ret"] = ctx["imoex"].pct_change(fill_method=None)
    ctx["mcftrr"] = align(mcftrr)
    ctx["usdrub"] = align(usd)
    ctx["ruonia"] = align(ruonia)
    ctx["brent"] = align(brent)

    long = pd.concat(
        [_stack(close, "close"), _stack(adj, "adj_close"), _stack(ret, "ret"),
         _stack(div, "dividend"), _stack(div_yield, "div_yield"),
         _stack(shares_factor, "shares_factor"), _stack(div_covered, "div_covered")],
        axis=1,
    )
    panel = long.join(ctx, on="begin")

    # Keep only rows where the stock is listed (a price exists), so the cross-section per bar
    # is the live universe. Ragged history is handled by this notna filter, not by ffill.
    panel = panel[panel["close"].notna() | panel["adj_close"].notna()]
    panel = _trim_ragged_tail(panel, primary_last)
    panel = _add_ohlcv(panel)  # join ISS OHLCV + turnover (NaN where not fetched)
    # Порядок важен: turnover и cap считаются в _add_ohlcv по сырым котировкам и по числу
    # акций на баре, поэтому перевод цен в непрерывные единицы идёт после них.
    panel = _drop_closed_sessions(panel)
    panel = _to_continuous_units(panel)
    assert not any(str(c).startswith(("fwd_", "target", "future")) for c in panel.columns), \
        "realized forward columns must not be written to the panel"
    return panel.sort_index()


def _slice(panel: pd.DataFrame, part: str) -> pd.DataFrame:
    lo, hi = _RANGES[part]
    begins = panel.index.get_level_values("begin")
    return panel[(begins >= lo) & (begins <= hi)].copy()


def main() -> None:
    PANEL_DIR.mkdir(parents=True, exist_ok=True)
    # Какие части писать. По умолчанию все три; "train,val" собирает панель, не создавая
    # файла теста, когда холдаут ещё не открыт.
    parts = [p.strip() for p in os.environ.get("ALPHA_PANEL_PARTS", "train,val,test").split(",")
             if p.strip()]
    unknown = sorted(set(parts) - set(_RANGES))
    if unknown:
        raise ValueError(f"ALPHA_PANEL_PARTS: неизвестные части {unknown}")
    panel = assemble_panel()
    print(f"panel: {len(panel):,} rows, {panel.index.get_level_values('secid').nunique()} names, "
          f"{panel.index.get_level_values('begin').min().date()}..{panel.index.get_level_values('begin').max().date()}")
    for part in parts:
        sub = _slice(panel, part)
        sub.to_parquet(PANEL_DIR / f"{part}.parquet")
        dates = sub.index.get_level_values("begin")
        names_per_bar = sub.groupby(level="begin").size()
        print(f"  {part:5s}: {len(sub):>8,} rows | {dates.nunique():>4} bars | "
              f"mean {names_per_bar.mean():.1f} names/bar | "
              f"{dates.min().date()}..{dates.max().date()}")


if __name__ == "__main__":
    main()
