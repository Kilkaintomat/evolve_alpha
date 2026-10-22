"""Cross-sectional daily panel loader for the single-stock MOEX universe.

Reads data/panel/{train,val,test}.parquet built by scripts/build_panel.py and returns a long
DataFrame indexed by (begin, secid) with the factor-facing columns. It keeps the partition,
test-lock, warmup, and no-forward-fill discipline. Realized forward returns never reach a
candidate. Mirrors data_loader.py for pairs, adapted to one panel over all names.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from foundation.splits import CAMPAIGN_TEST_ENV, Partition, campaign_test_from_env

# Исправленная рабочая панель с 22.10.2026: data/panel_ready_v2 (close = последняя сделка, configs/canon/02_data.yaml).
# Старая панель data/panel остаётся в git для воспроизведения exp_22 и фолдов 909–916: ALPHA_PANEL_DIR=data/panel.
_PANEL_DIR = Path(os.environ.get("ALPHA_PANEL_DIR", "data/panel_ready_v2"))

# How many prior-partition trading days to prepend when include_warmup=True. Large enough to
# fill the beta window (250) and the 12-month momentum lookback (252) at the partition edge.
_WARMUP_DATES = int(os.environ.get("ALPHA_WARMUP_DATES", "300"))

# Columns a factor candidate may read. Realized forward returns are never included; the
# total-return benchmark (mcftrr) is held out of the factor view and loaded separately for
# the champion report. `cap` (close x as-of shares) and `sector` (MOEX sector-index
# membership, string; empty where a name has no sector) are exposed for the Alpha101
# formulas that need market cap / IndNeutralize; both carry no forward information.
_EXPOSED_COLUMNS: tuple[str, ...] = (
    "close", "adj_close", "ret", "dividend", "div_yield", "shares_factor",
    "open", "high", "low", "volume", "value", "vwap", "turnover", "cap", "sector",
    "imoex", "mkt_ret", "usdrub", "ruonia", "brent",
    # флаг восстановимости полной доходности: по нему вселенная оценивания исключает
    # бары, где дивидендный ряд имени ещё не начался (foundation.universe.liquid_mask)
    "div_covered",
)
_REALIZED_COLUMNS: tuple[str, ...] = ("fwd_ret", "fwd_resid", "target", "future_ret")
# Дополнительные столбцы по префиксу (например nhf_ — фичи NHFData) видны, только если прогон
# включил их явно (run_alpha.sh --extra-columns). Без переменной набор ровно _EXPOSED_COLUMNS.
_EXTRA_PREFIX = os.environ.get("ALPHA_PANEL_EXTRA_PREFIX", "").strip()

# Уведомление о вырезанном тестовом окне кампании печатается один раз на процесс.
_CAMPAIGN_NOTICE_SHOWN = False


def _resolve_partition(requested: Partition) -> Partition:
    """Allow test only when ALPHA_PARTITION=test (champion eval). Mirrors data_loader."""
    allowed = os.environ.get("ALPHA_PARTITION", "train_val")
    if requested in ("test", "train_val_test") and allowed != "test":
        raise PermissionError(
            f"partition {requested!r} is locked during evolution "
            f"(ALPHA_PARTITION={allowed!r}); evaluate the champion in a separate run."
        )
    return requested


def _apply_campaign_lock(df: pd.DataFrame, partition: str, *,
                         campaign_test: bool) -> pd.DataFrame:
    """Замок на тестовое окно кампании (ALPHA_CAMPAIGN_TEST, foundation.splits).

    Окно 2023-2024 в кампании розыгрышей — тест, а не окно допуска; ALPHA_PARTITION при
    этом закрывает только 2025+. Здесь: без campaign_test бары окна физически вырезаются
    из любого возвращаемого среза (случайно прочитать нельзя: в памяти их нет), а
    партиция, целиком лежащая в окне, не отдаётся вовсе; campaign_test=True требует
    ALPHA_CAMPAIGN_TEST_OK (holdout_lock.sanction_campaign_test_open) и отдаёт всё —
    разовое чтение теста кампании (exp907_cv_cutout_evolution.md §4.3, п.12).
    Без объявленного окна — тождественное преобразование.
    """
    global _CAMPAIGN_NOTICE_SHOWN
    window = campaign_test_from_env()
    if window is None:
        return df
    lo, hi = window
    if campaign_test:
        from foundation.holdout_lock import sanction_campaign_test_open
        sanction_campaign_test_open(f"load_panel({partition!r})")
        return df
    begins = df.index.get_level_values("begin")
    inside = (begins >= lo) & (begins <= hi)
    if len(df) and bool(inside.all()):
        raise PermissionError(
            f"partition {partition!r} lies entirely inside the campaign test window "
            f"{lo.date()}..{hi.date()} ({CAMPAIGN_TEST_ENV}); pass campaign_test=True "
            f"with ALPHA_CAMPAIGN_TEST_OK=1 for the sanctioned one-time read.")
    if inside.any():
        if not _CAMPAIGN_NOTICE_SHOWN:
            print(f"[campaign_test] тестовое окно кампании {lo.date()}..{hi.date()} "
                  f"вырезано из партиции {partition!r}: {int(inside.sum())} строк не отдано")
            _CAMPAIGN_NOTICE_SHOWN = True
        df = df[~inside]
    return df


def _read_clean(path: Path, *, columns: tuple[str, ...] = _EXPOSED_COLUMNS) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found; run make prepare-data, or set data.panel_dir in the run config")
    df = pd.read_parquet(path)
    from foundation.data_schema import validate_panel
    validate_panel(df, required=columns, source=str(path))
    from foundation.panel_contract import check_units
    contour = "intraday_hour" if os.getenv("ALPHA_EVAL_RESAMPLE", "1d") == "1h" else "daily"
    check_units(df, contour=contour)
    df = df.drop(columns=[c for c in _REALIZED_COLUMNS if c in df.columns], errors="ignore")
    keep = [c for c in columns if c in df.columns]
    if _EXTRA_PREFIX and columns is _EXPOSED_COLUMNS:
        keep += [c for c in df.columns if c.startswith(_EXTRA_PREFIX) and c not in keep]
    return df[keep].sort_index()


def _unique_begins(df: pd.DataFrame) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(df.index.get_level_values("begin").unique()).sort_values()


def resample_daily(panel: pd.DataFrame) -> pd.DataFrame:
    """Validate the daily grid and return a sorted panel. No-op besides ordering because the
    data is already daily (satisfies EVAL_PROTOCOL.resample)."""
    from foundation.data_schema import validate_panel
    validate_panel(panel)
    return panel.sort_index()


def load_panel(partition: Partition = "train_val", *, include_warmup: bool = False,
               campaign_test: bool = False) -> pd.DataFrame:
    """Return the universe panel for *partition* as a (begin, secid) frame.

    Warmup prepends the last _WARMUP_DATES trading days of the prior partition (all names on
    those days) so rolling operators start hot, without ever exposing future bars.

    campaign_test=True is the sanctioned one-time read of the declared campaign test
    window (ALPHA_CAMPAIGN_TEST); see _apply_campaign_lock. Without a declared window
    the flag changes nothing.
    """
    return _apply_campaign_lock(_fix_units(_load_panel_raw(partition, include_warmup=include_warmup)),
                                partition, campaign_test=campaign_test)


def _fix_units(df: pd.DataFrame) -> pd.DataFrame:
    """Канон data.usdrub_gap и data.price_units, без пересборки parquet.

    ALPHA_USDRUB_GAP=ffill (по умолчанию): курс в пустые дни (январские каникулы) берётся с
    последнего торгового дня; только прошлое. leave_nan — как было до 12.10.2026.
    ALPHA_PRICE_UNITS=adj: open/high/low/close/vwap умножаются на adj_close/close, то есть
    переводятся в единицы полной доходности. Тогда сравнение adj_close с vwap или open не несёт
    накопленных с начала ряда дивидендов. raw (по умолчанию) — котировки как есть.
    """
    if os.environ.get("ALPHA_USDRUB_GAP", "ffill") == "ffill" and "usdrub" in df.columns:
        per_day = df["usdrub"].groupby(level="begin").first().ffill()
        df = df.assign(usdrub=per_day.reindex(df.index.get_level_values("begin")).to_numpy())
    if os.environ.get("ALPHA_PRICE_UNITS", "raw") == "adj":
        f = df["adj_close"] / df["close"]
        df = df.assign(**{c: df[c] * f for c in ("open", "high", "low", "close", "vwap") if c in df.columns})
        df.attrs["price_view"] = "total_return_adjusted"
    return df


def _load_panel_raw(partition: Partition, *, include_warmup: bool) -> pd.DataFrame:
    partition = _resolve_partition(partition)

    if partition == "train_val":
        return resample_daily(pd.concat([_read_clean(_PANEL_DIR / "train.parquet"),
                                         _read_clean(_PANEL_DIR / "val.parquet")]))
    if partition == "train_val_test":
        return resample_daily(pd.concat([_read_clean(_PANEL_DIR / "train.parquet"),
                                         _read_clean(_PANEL_DIR / "val.parquet"),
                                         _read_clean(_PANEL_DIR / "test.parquet")]))

    main = _read_clean(_PANEL_DIR / f"{partition}.parquet")
    if not include_warmup or partition == "train":
        return resample_daily(main)

    prior_name = "train" if partition == "val" else "val"
    prior_path = _PANEL_DIR / f"{prior_name}.parquet"
    if not prior_path.exists():
        return resample_daily(main)
    prior = _read_clean(prior_path)
    warm_dates = _unique_begins(prior)[-_WARMUP_DATES:]
    warm = prior[prior.index.get_level_values("begin").isin(warm_dates)]
    return resample_daily(pd.concat([warm, main]))


def load_benchmark(partition: Partition = "train_val") -> pd.Series:
    """Return the per-bar MCFTRR total-return index level for the champion report."""
    partition = _resolve_partition(partition)
    parts = {"train_val": ("train", "val"), "train_val_test": ("train", "val", "test")}.get(
        partition, (partition,))
    frames = [_read_clean(_PANEL_DIR / f"{p}.parquet", columns=("mcftrr",)) for p in parts]
    mcftrr = pd.concat(frames)["mcftrr"]
    out = mcftrr.groupby(level="begin").first().sort_index()
    window = campaign_test_from_env()
    if window is not None:
        # тот же замок, что у load_panel: тест кампании не отдаётся и бенчмарком
        lo, hi = window
        out = out[(out.index < lo) | (out.index > hi)]
    return out
