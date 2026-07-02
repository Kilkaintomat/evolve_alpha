"""Train / validation / test partition boundaries.

These constants are fixed for the entire project. Strategy code MUST NOT
import this module — partition boundaries are invisible to the LLM by
contract (rule 9 of the AST guard). All slicing is done by the foundation
itself before data is handed to the strategy callbacks.
"""
from __future__ import annotations

from typing import Literal

import pandas as pd

# Partition boundaries per ТЗ.txt (2026-07-02):
#   п.2  данные после 2024-01-01 — отложенная выборка, не используем в исследовании
#   п.3  данные до 2014-01-01 — только обучение (warmup/lookback), сам бэктест
#        скользящим окном идёт с 2014-01-01 до 2024-01-01
#
#   TRAIN  data start → 2019-12-31 — warmup (2013) + fitness span of the evolution;
#          the ТЗ walk-forward reports minitests from SIM_START = 2014-01-01
#   VAL    2020-01-01 → 2023-12-31 — selection span (stage 2 gates, library admission);
#          the walk-forward keeps stepping through it
#   TEST   2024-01-01 → data end   — the ТЗ deferred sample, locked behind ALPHA_PARTITION
#
# Architectural invariants (preserved):
#   • Strategy code MUST NOT import this module (AST guard rule 9)
#   • Test parquet access requires ALPHA_PARTITION=test
#   • Helper defaults to train_val for evolution and train_val_test for
#     explicit external full-period evaluation
TRAIN_START = pd.Timestamp("2013-03-01")
TRAIN_END   = pd.Timestamp("2019-12-31")
VAL_START   = pd.Timestamp("2020-01-01")
VAL_END     = pd.Timestamp("2023-12-31")
TEST_START  = pd.Timestamp("2024-01-01")
TEST_END    = pd.Timestamp("2026-12-31")

# Anti-reuse split of VAL (registered deviation from report _2, 2026-07-02): the same
# 1011 val bars used to absorb three sequential argmaxes (stage-2 gates -> library
# ordering/corr-gate -> combiner race -> champion). V1 (2020..2022: covers the COVID and
# the 2022 crash regimes; the 2022 trading halt sits strictly inside) feeds the gates and
# the library formation; V2 (2023) is touched once by the combiner race and the final
# champion ordering. ТЗ.txt is silent on selection partitioning — this is report-_2 land.
V2_START = pd.Timestamp("2023-01-01")
V1_END = pd.Timestamp("2022-12-31")

# ТЗ walk-forward: первый minitest-день бэктеста (окна mini-train/val лежат левее и могут
# заходить в 2013 — «до 2014-01-01 только обучение»).
SIM_START = pd.Timestamp("2014-01-01")

Partition = Literal["train", "val", "test", "train_val", "train_val_test"]

_RANGES = {
    "train":          (TRAIN_START, TRAIN_END),
    "val":            (VAL_START,   VAL_END),
    "test":           (TEST_START,  TEST_END),
    "train_val":      (TRAIN_START, VAL_END),
    "train_val_test": (TRAIN_START, TEST_END),
}


def slice_partition(df: pd.DataFrame, partition: Partition) -> pd.DataFrame:
    """Return rows of *df* whose DatetimeIndex falls inside *partition*."""
    if partition not in _RANGES:
        raise ValueError(f"unknown partition: {partition!r}")
    lo, hi = _RANGES[partition]
    return df.loc[(df.index >= lo) & (df.index <= hi)].copy()


def partition_of(date: pd.Timestamp) -> Partition | None:
    """Return the partition containing *date*, or None if outside."""
    for name, (lo, hi) in _RANGES.items():
        if name == "train_val":
            continue
        if lo <= date <= hi:
            return name  # type: ignore[return-value]
    return None
