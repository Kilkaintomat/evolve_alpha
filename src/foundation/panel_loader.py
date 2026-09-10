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

from foundation.splits import Partition

_PANEL_DIR = Path(os.environ.get("ALPHA_PANEL_DIR", "data/panel"))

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


def _resolve_partition(requested: Partition) -> Partition:
    """Allow test only when ALPHA_PARTITION=test (champion eval). Mirrors data_loader."""
    allowed = os.environ.get("ALPHA_PARTITION", "train_val")
    if requested in ("test", "train_val_test") and allowed != "test":
        raise PermissionError(
            f"partition {requested!r} is locked during evolution "
            f"(ALPHA_PARTITION={allowed!r}); evaluate the champion in a separate run."
        )
    return requested


def _read_clean(path: Path, *, columns: tuple[str, ...] = _EXPOSED_COLUMNS) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found; build it with scripts/build_panel.py")
    robust = os.environ.get("ALPHA_ROBUST_PROTOCOL") == "1"
    phase = os.environ.get("ALPHA_ROBUST_PHASE", "evolution")
    if robust and path.name in ("val.parquet", "test.parquet"):
        if path.name == "test.parquet" or phase != "test":
            raise PermissionError("Robust protocol: evaluation partition is locked")
    df = pd.read_parquet(path)
    if robust:
        from foundation.development_protocol import load_manifest
        spec = load_manifest()
        if phase != "test":
            df = df[df.index.get_level_values("begin") < pd.Timestamp(spec["development_end_exclusive"])]
        if {"vwap", "low", "high"} <= set(df.columns):
            bad = (df["vwap"] <= 0) | (df["vwap"] < df["low"] * .98) | (df["vwap"] > df["high"] * 1.02)
            df.loc[bad, "vwap"] = float("nan")
            df.attrs["robust_masked_vwap_rows"] = int(bad.sum())
    df = df.drop(columns=[c for c in _REALIZED_COLUMNS if c in df.columns], errors="ignore")
    keep = [c for c in columns if c in df.columns]
    return df[keep].sort_index()


def _unique_begins(df: pd.DataFrame) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(df.index.get_level_values("begin").unique()).sort_values()


def resample_daily(panel: pd.DataFrame) -> pd.DataFrame:
    """Validate the daily grid and return a sorted panel. No-op besides ordering because the
    data is already daily (satisfies EVAL_PROTOCOL.resample)."""
    return panel.sort_index()


def load_panel(partition: Partition = "train_val", *, include_warmup: bool = False) -> pd.DataFrame:
    """Return the universe panel for *partition* as a (begin, secid) frame.

    Warmup prepends the last _WARMUP_DATES trading days of the prior partition (all names on
    those days) so rolling operators start hot, without ever exposing future bars.
    """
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
    return mcftrr.groupby(level="begin").first().sort_index()
