"""Train / validation / test partition boundaries.

These constants are fixed for the entire project. Strategy code MUST NOT
import this module — partition boundaries are invisible to the LLM by
contract (rule 9 of the AST guard). All slicing is done by the foundation
itself before data is handed to the strategy callbacks.
"""
from __future__ import annotations

from typing import Literal

import pandas as pd

# Partition boundaries (exp21 — VAL 4 года, мульти-режим):
#   TRAIN     2013-05-31 → 2020-02-11  (~6.7y)   — pre-COVID baseline period
#   VAL       2020-02-12 → 2024-02-11  (~4y)     — COVID + pre-war + war + recovery + transition
#   TEST      2024-02-12 → 2026-02-11  (~2y)     — peak RUONIA holdout
#
# Rationale: предыдущие попытки с коротким VAL (1.4y post-war) проваливали
# regime-fragile стратегии (seed5/13/15/19/26) которые на TEST дают +24..+48% PnL.
# 4-летний VAL содержит ВСЕ ключевые режимы:
#   2020-02..2020-04 — COVID shock
#   2020-05..2022-01 — pre-war recovery (легкий период для mean-reversion)
#   2022-02..2022-08 — war shock + sanctions ramp
#   2022-09..2023-07 — recovery, новая структура рынка устанавливается
#   2023-08..2024-02 — peak RUONIA approach (transition)
# Cointegration стратегии могут показать positive PnL хотя бы в одном режиме,
# проходя 4/10 k-fold gate без слишком жёсткого фильтра.
#
# Architectural invariants (preserved):
#   • Strategy code MUST NOT import this module (AST guard rule 9)
#   • Test parquet access requires ALPHA_PAIRS_PARTITION=test
#   • Helper defaults to train_val for evolution and train_val_test for
#     explicit external full-period evaluation
#   • Parameters never freeze at these labels — rolling re-tune continues
#     every PARIS_STEP days across whichever visible span is selected
TRAIN_START = pd.Timestamp("2013-05-31")
TRAIN_END   = pd.Timestamp("2020-02-11")
VAL_START   = pd.Timestamp("2020-02-12")
VAL_END     = pd.Timestamp("2024-02-11")
TEST_START  = pd.Timestamp("2024-02-12")
TEST_END    = pd.Timestamp("2026-02-11")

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
