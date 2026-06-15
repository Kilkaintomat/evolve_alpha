"""Partition-aware data loader.

Disk layout — strictly 3 files per pair and 3 files for RUONIA:
  data/partitioned/<sym1>_<sym2>/{train,val,test}.parquet
  data/partitioned/_ruonia/{train,val,test}.parquet

Each pair file holds these columns (created by preprocess_partitioned_data.py):
  price1, price2, adj1, adj2, log_ratio, imoex, usdrub
Each RUONIA file holds: value (annualised %), daily_rate.

Lag policy (ЕДИНЫЙ ПРИНЦИП — applied at scoring time, not at load):
  • adj1, adj2, log_ratio, price1, price2, imoex, usdrub:
        синхронны с EOD дня t (no extra lag в препроцессе). Foundation
        применяет signal_prev (shift 1) при scoring: signal[t] → return[t+1].
        Итоговый execution lag = 1 trading day.
  • ruonia value/daily_rate:
        ИСКЛЮЧЕНИЕ — лагается через RUONIA_LAG_DAYS в препроцессе (default 1)
        потому что ЦБ публикует RUONIA с задержкой 1 день. Без этого лага был
        бы look-ahead.

Combined partition policy:
  Physical combined files are retired, but the public loader still accepts
  `train_val` and `train_val_test`. It builds those frames in memory from
  train/val/test parquet files so existing strategy runners keep their single
  chronological walk-forward contour.

Warmup policy:
  When `include_warmup=True` is requested for val or test, the loader
  builds an in-memory concatenation: last 100 rows of the prior partition
  + the requested partition. This gives rolling/expanding statistics a
  hot start without ever exposing future rows.

  • val with warmup:  last 100 train rows + full val
  • test with warmup: last 100 val rows + full test (only champion eval)

Architectural barriers preserved:
  • test partition raises PermissionError unless ALPHA_PAIRS_PARTITION=test
  • Realized return columns never enter the loader's output
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from foundation.splits import Partition

_PAIR_TRADING_DIR = Path(__file__).resolve().parents[1] / "pair_trading"
_PARTITIONED_DIR = Path(os.environ.get(
    "ALPHA_PAIRS_PARTITIONED_DIR",
    _PAIR_TRADING_DIR / "data" / "partitioned",
))

# How many rows of the prior partition to prepend when include_warmup=True.
# Matches PARIS_INITIAL_WINDOW so rolling(N≤100) operators have a full
# window on the first scored row of the new partition.
_WARMUP_ROWS = 100

# Columns that must NEVER reach the strategy — realized returns leak
# the answer (used in unit tests as a safety guard).
_REALIZED_COLUMNS: tuple[str, ...] = (
    "return", "return_1", "return_2", "ret1", "ret2", "ret_pair", "pair_return",
)

# Pair-frame columns exposed to strategy callbacks.
_EXPOSED_COLUMNS: tuple[str, ...] = (
    "price1", "price2", "adj1", "adj2", "log_ratio",
    "imoex", "usdrub",
)


def _resolve_partition(requested: Partition) -> Partition:
    """Test partition can be loaded only when ALPHA_PAIRS_PARTITION=test.

    Evolution launcher and gigaevo_core never set that flag — only the
    external champion-eval script does. So during evolution any attempt
    to read test.parquet via this loader raises PermissionError.
    """
    allowed = os.environ.get("ALPHA_PAIRS_PARTITION", "train_val")
    if requested in ("test", "train_val_test") and allowed != "test":
        raise PermissionError(
            f"partition {requested!r} is unavailable in this process "
            f"(ALPHA_PAIRS_PARTITION={allowed!r}); evaluate the champion via "
            "scripts/evaluate_champion.py in a separate run."
        )
    return requested


def _pair_partition_path(sym1: str, sym2: str, partition: Partition) -> Path:
    return _PARTITIONED_DIR / f"{sym1}_{sym2}" / f"{partition}.parquet"


def _ruonia_partition_path(partition: Partition) -> Path:
    return _PARTITIONED_DIR / "_ruonia" / f"{partition}.parquet"


def _read_clean_pair_frame(path: Path) -> pd.DataFrame:
    """Read partitioned parquet, drop any realized-return columns,
    keep only exposed columns in canonical order.
    """
    df = pd.read_parquet(path)
    df = df.drop(columns=[c for c in _REALIZED_COLUMNS if c in df.columns], errors="ignore")
    available = [c for c in _EXPOSED_COLUMNS if c in df.columns]
    return df[available].copy()


def _read_pair_partition(sym1: str, sym2: str, partition: Partition) -> pd.DataFrame:
    path = _pair_partition_path(sym1, sym2, partition)
    if not path.exists():
        raise FileNotFoundError(
            f"Partition file not found: {path}. Run "
            "scripts/preprocess_partitioned_data.py to regenerate."
        )
    return _read_clean_pair_frame(path)


def _read_existing_pair_partitions(
    sym1: str,
    sym2: str,
    partitions: tuple[Partition, ...],
) -> list[pd.DataFrame]:
    frames: list[pd.DataFrame] = []
    for part in partitions:
        path = _pair_partition_path(sym1, sym2, part)
        if path.exists():
            frames.append(_read_clean_pair_frame(path))
    if not frames:
        wanted = ", ".join(f"{p}.parquet" for p in partitions)
        base = _PARTITIONED_DIR / f"{sym1}_{sym2}"
        raise FileNotFoundError(
            f"No partition files found for {sym1}_{sym2} in {base} "
            f"(wanted: {wanted}). Run scripts/preprocess_partitioned_data.py "
            "to regenerate."
        )
    return frames


def _concat_frames(frames: list[pd.DataFrame]) -> pd.DataFrame:
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, axis=0)


def load_partition(
    sym1: str,
    sym2: str,
    partition: Partition = "train_val",
    *,
    include_warmup: bool = False,
) -> pd.DataFrame:
    """Load a pair frame for *partition*.

    Returns DataFrame indexed by date with columns:
        price1, price2, adj1, adj2, log_ratio, imoex, usdrub

    When include_warmup=True:
      • partition='val'  → last 100 train rows + full val   (in-memory concat)
      • partition='test' → last 100 val rows   + full test  (champion eval only)
      • partition='train' → no warmup needed, returns train as-is

    The combined frame is never written to disk. It exists only during
    the call. Files on disk remain strictly partitioned (train/val/test).

    Combined partitions are assembled in memory and never written to disk.
    """
    partition = _resolve_partition(partition)
    if partition == "train_val":
        return _concat_frames(_read_existing_pair_partitions(
            sym1, sym2, ("train", "val")
        ))
    if partition == "train_val_test":
        return _concat_frames(_read_existing_pair_partitions(
            sym1, sym2, ("train", "val", "test")
        ))

    main = _read_pair_partition(sym1, sym2, partition)

    if not include_warmup or partition == "train":
        return main

    # Build in-memory warmup: last _WARMUP_ROWS of the prior partition.
    if partition == "val":
        prior_partition: Partition = "train"
    else:  # partition == "test"
        # Test warmup uses val tail — accessing val from an
        # ALPHA_PAIRS_PARTITION=test context is always allowed.
        prior_partition = "val"

    prior_path = _pair_partition_path(sym1, sym2, prior_partition)
    if not prior_path.exists():
        # Prior partition empty/missing — return main without warmup
        return main
    prior = _read_clean_pair_frame(prior_path)
    if len(prior) == 0:
        return main
    warmup = prior.iloc[-_WARMUP_ROWS:]
    return pd.concat([warmup, main], axis=0)


def load_ruonia_partition(
    partition: Partition = "train_val",
    *,
    include_warmup: bool = False,
) -> pd.DataFrame:
    """Load RUONIA frame for *partition* — same 3-file layout as pairs.

    Returns DataFrame with columns `value` and `daily_rate`.
    Warmup logic mirrors load_partition (last 100 rows of prior partition).
    """
    partition = _resolve_partition(partition)
    if partition == "train_val":
        return _concat_frames([
            load_ruonia_partition("train", include_warmup=False),
            load_ruonia_partition("val", include_warmup=False),
        ])
    if partition == "train_val_test":
        return _concat_frames([
            load_ruonia_partition("train", include_warmup=False),
            load_ruonia_partition("val", include_warmup=False),
            load_ruonia_partition("test", include_warmup=False),
        ])
    main_path = _ruonia_partition_path(partition)
    if not main_path.exists():
        raise FileNotFoundError(
            f"RUONIA partition file not found: {main_path}. Run "
            "scripts/preprocess_partitioned_data.py to regenerate."
        )
    main = pd.read_parquet(main_path).copy()

    if not include_warmup or partition == "train":
        return main

    prior_partition: Partition = "train" if partition == "val" else "val"
    prior_path = _ruonia_partition_path(prior_partition)
    if not prior_path.exists():
        return main
    prior = pd.read_parquet(prior_path)
    if len(prior) == 0:
        return main
    warmup = prior.iloc[-_WARMUP_ROWS:]
    return pd.concat([warmup, main], axis=0)


def reconstruct_pair_returns(df: pd.DataFrame) -> pd.Series:
    """Compute realized pair returns from adjusted prices.

    Used by backtest engine and evaluate_signals after a signal has been
    generated. NEVER called from inside a strategy callback.
    """
    ret1 = df["adj1"].pct_change().fillna(0.0)
    ret2 = df["adj2"].pct_change().fillna(0.0)
    return (ret1 - ret2).astype(float)
