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


def load_stocks(zf: zipfile.ZipFile) -> dict[str, pd.DataFrame]:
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
        })
    if not out:
        raise RuntimeError(f"no stock series found in {RAW_ZIP}")
    return out


def _detect_splits(close: pd.Series, volume: pd.Series) -> pd.Series:
    """Коэффициенты сплита по самим данным: у догруженных с ISS имён их взять неоткуда.

    Сплит виден по паре признаков на одном баре: цена падает (или растёт при обратном
    сплите) в разы, а объём в штуках меняется противоположно и примерно в той же мере.
    Обычное падение цены на новостях объём в штуках так не двигает, поэтому пара условий
    отделяет корпоративное действие от рыночного движения. Коэффициент округляется до
    целого, если он рядом с целым: биржевые сплиты идут круглыми числами (100:1 у TRNFP
    в феврале 2024). Возвращается ряд для _split_share_factor, то есть отметка события на
    том баре, где цена фактически перебазировалась.
    """
    out = pd.Series(1.0, index=close.index)
    lp = np.log(close.where(close > 0))
    lv = np.log(volume.where(volume > 0)) if volume is not None else None
    dlp, dlv = lp.diff(), (lv.diff() if lv is not None else None)
    for i in range(1, len(close)):
        d = dlp.iloc[i]
        if not np.isfinite(d) or abs(d) < math.log(2.0):
            continue
        if dlv is not None:
            dv = dlv.iloc[i]
            # объём обязан двинуться в противоход цене и хотя бы вдвое
            if not (np.isfinite(dv) and dv * d < 0 and abs(dv) > math.log(2.0)):
                continue
        ratio = math.exp(-d)
        nearest = round(ratio) if ratio >= 2 else 1.0 / round(1.0 / ratio)
        if nearest > 0 and abs(math.log(ratio / nearest)) < math.log(1.15):
            ratio = float(nearest)
        out.iloc[i] = ratio
    return out


def load_extra_stocks() -> dict[str, pd.DataFrame]:
    """Бумаги, догруженные с ISS (scripts/fetch_extra_stocks.py), в схеме load_stocks.

    Отличий от курированного архива три, и все три обрабатываются здесь:

      * дивиденды приходят датой закрытия реестра, а архив ставит их торговым днём ранее
        (проверено на GAZP и LKOH), поэтому дата сдвигается по календарю самой бумаги;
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

    div_path = RAW_DIR / "extra_dividends.csv"
    divs = pd.DataFrame(columns=["secid", "registry_date", "value", "currency"])
    if div_path.exists():
        divs = pd.read_csv(div_path)
        divs["secid"] = divs["secid"].astype(str).str.upper()
        divs["registry_date"] = pd.to_datetime(divs["registry_date"], errors="coerce")
        divs["value"] = pd.to_numeric(divs["value"], errors="coerce")
        divs = divs.dropna(subset=["registry_date", "value"])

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
            prior = cal[cal < r["registry_date"]]
            if len(prior):
                div.loc[prior[-1]] += float(r["value"])
        # Покрытие полной доходности. Записи есть: доходность восстановима с первой из
        # них (раньше ISS дивиденды по многим бумагам просто не отдаёт). Записей нет
        # вообще: бумага дивидендов не платила (проверено на YNDX), и её ценовая
        # доходность и есть полная, поэтому покрытие начинается с первого бара.
        paid = div[div > 0]
        if len(paid):
            # Покрытие начинается с НАЧАЛА КАЛЕНДАРНОГО ГОДА первой известной выплаты.
            # Российские эмитенты платят раз в год, летом, по итогам предыдущего года:
            # если первая запись это июль 2014, то за 2014 год выплата известна целиком, и
            # обрезать первое полугодие незачем. Остаточный риск это промежуточная выплата
            # в первом полугодии того же года, она редка и названа в отчёте.
            first = paid.index[0]
            covered_from = pd.Timestamp(year=int(first.year), month=1, day=1)
        else:
            covered_from = cal[0] if len(cal) else pd.NaT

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
            "div_covered": pd.Series(
                (cal >= covered_from) if pd.notna(covered_from) else False, index=cal),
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
    frames = []
    for name in ("ohlcv.parquet", "extra_ohlcv.parquet"):
        path = RAW_DIR / name
        if not path.exists():
            continue
        oh = pd.read_parquet(path)
        oh["begin"] = pd.to_datetime(oh["begin"])
        oh["secid"] = oh["secid"].astype(str).str.upper()
        frames.append(oh)
    if frames:
        # Курированные имена берут OHLCV из своей выгрузки, догруженные из своей; при
        # пересечении по (бар, имя) остаётся первая, то есть основная выгрузка.
        oh = (pd.concat(frames, ignore_index=True)
              .drop_duplicates(["begin", "secid"], keep="first")
              .set_index(["begin", "secid"]).sort_index())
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
    panel["sector"] = sector.astype(str)
    return panel


def assemble_panel() -> pd.DataFrame:
    with zipfile.ZipFile(RAW_ZIP) as zf:
        stocks = load_stocks(zf)
        usd = load_reference(zf, "USD")
        brent = load_reference(zf, "BRENT")
        ruonia = load_reference(zf, "RUONIA")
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
    panel = _add_ohlcv(panel)  # join ISS OHLCV + turnover (NaN where not fetched)
    assert not any(str(c).startswith(("fwd_", "target", "future")) for c in panel.columns), \
        "realized forward columns must not be written to the panel"
    return panel.sort_index()


def _slice(panel: pd.DataFrame, part: str) -> pd.DataFrame:
    lo, hi = _RANGES[part]
    begins = panel.index.get_level_values("begin")
    return panel[(begins >= lo) & (begins <= hi)].copy()


def main() -> None:
    PANEL_DIR.mkdir(parents=True, exist_ok=True)
    panel = assemble_panel()
    print(f"panel: {len(panel):,} rows, {panel.index.get_level_values('secid').nunique()} names, "
          f"{panel.index.get_level_values('begin').min().date()}..{panel.index.get_level_values('begin').max().date()}")
    for part in ("train", "val", "test"):
        sub = _slice(panel, part)
        sub.to_parquet(PANEL_DIR / f"{part}.parquet")
        dates = sub.index.get_level_values("begin")
        names_per_bar = sub.groupby(level="begin").size()
        print(f"  {part:5s}: {len(sub):>8,} rows | {dates.nunique():>4} bars | "
              f"mean {names_per_bar.mean():.1f} names/bar | "
              f"{dates.min().date()}..{dates.max().date()}")


if __name__ == "__main__":
    main()
