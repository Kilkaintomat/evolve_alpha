"""Train / validation / test partition boundaries.

These constants are fixed for the entire project. Strategy code MUST NOT
import this module — partition boundaries are invisible to the LLM by
contract (rule 9 of the AST guard). All slicing is done by the foundation
itself before data is handed to the strategy callbacks.
"""
from __future__ import annotations

import os
from typing import Literal

import pandas as pd


def _date(env: str, default: str) -> pd.Timestamp:
    """Resolve a partition boundary from environment or default."""
    return pd.Timestamp(os.environ.get(env, default))

# Partition boundaries per ТЗ.txt (2026-07-02):
#   п.2  данные после 2024-01-01 — отложенная выборка, не используем в исследовании
#   п.3  данные до 2014-01-01 — только обучение (warmup/lookback), сам бэктест
#        скользящим окном идёт с 2014-01-01 до 2024-01-01
#
# Scheme (user decision 2026-07-23): FIT 2014-2021 / VAL 2022-2023 / TEST 2024+.
# The fitness span is pushed forward to 2021 so the gates then sit on years the
# fitness never saw (recency-RankICIR through 2021 predicts 2022-2023 at rho +0.585
# vs +0.14 through 2019; exp_9 recency_span_preflight). The frozen parquet files still
# split at 2019/2020 physically; the windows below re-carve them, and the evolution
# loads train_val capped at 2021-12-31 (context.py) for the FIT span.
#   TRAIN  data start → 2021-12-31 — warmup (2013) + fitness span (FIT), minitests
#          from SIM_START = 2014-01-01 through 2021-12-31
#   VAL    2022-01-01 → 2023-12-31 — selection/confirmation, held out of the fitness;
#          V1 (2022) feeds the stage-2 gates, V2 (2023) the combiner race
#   TEST   2024-01-01 → data end   — the ТЗ deferred sample, locked behind ALPHA_PARTITION
#
# Architectural invariants (preserved):
#   • Strategy code MUST NOT import this module (AST guard rule 9)
#   • Test parquet access requires ALPHA_PARTITION=test
#   • Helper defaults to train_val for evolution and train_val_test for
#     explicit external full-period evaluation
TRAIN_START = pd.Timestamp("2013-03-01")
TRAIN_END   = _date("ALPHA_TRAIN_END",   "2021-12-31")
VAL_START   = _date("ALPHA_VAL_START",   "2022-01-01")
VAL_END     = _date("ALPHA_VAL_END",     "2023-12-31")
TEST_START  = pd.Timestamp("2024-01-01")
TEST_END    = pd.Timestamp("2026-12-31")

# Anti-reuse split of VAL (registered deviation from report _2, 2026-07-02): the val
# bars must not absorb the same argmax three times (stage-2 gates -> library
# ordering/corr-gate -> combiner race -> champion). Under the 2026-07-23 scheme VAL is
# 2022-2023, entirely out of the FIT span: V1 (2022, the crash-and-halt regime) feeds
# the gates and the library formation; V2 (2023) is touched once by the combiner race
# and the final champion ordering. ТЗ.txt is silent on selection partitioning.
V1_END   = _date("ALPHA_V1_END",   "2022-12-31")
V2_START = _date("ALPHA_V2_START",  "2023-01-01")

# Registered deviation 2026-07-09 (exp_11 contour): the SELECTION (gate) window of
# stage 2/3 is configurable, decoupled from the fixed parquet partition boundaries.
# Motivation, measured on the exp_9 archive (diagnostics/recency_span_preflight.json):
# recency-RankICIR computed through 2019 predicts the next two years at rho +0.14,
# through 2021 at rho +0.585 — the fitness span must move forward, and the gates then
# move to the years the fitness has NOT seen. Defaults reproduce the old V1 window.
# exp_11: ALPHA_FITNESS_END=2021-12-31 (context.py), ALPHA_GATE_START=2022-01-01,
# ALPHA_GATE_END=2023-12-31; the combiner race is dropped (pre-registered default).
GATE_START = pd.Timestamp(os.environ.get("ALPHA_GATE_START", "2022-01-01"))
GATE_END = pd.Timestamp(os.environ.get("ALPHA_GATE_END", "2022-12-31"))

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
