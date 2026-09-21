"""Stable rankic-first S7 API for one ready canonical ``(algorithm, K)`` partition.

S7 never clusters, simulates B2 or orchestrates runs.  S9 hands it labels and FIT
geometry; S7 returns membership plus all three representative cells.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from . import grid, s6_metrics
from .s7_composite import (build_composite, composite_score_sha256,
                           output_feature_correlation, validate_score_grid)
from .s7_context import S7Context
from .s7_rankic import RankICResult, evaluate_rankic
from .s7_representatives import REPRESENTATIVES, build_cluster_membership


@dataclass(frozen=True)
class S7CellResult:
    config_id: str
    algorithm: str
    k: int
    representative: str
    score: pd.DataFrame
    composite_score_sha256: str
    structural_metrics: dict[str, float]
    rankic: RankICResult
    state: str

    def rankic_metrics_row(self, *, run_id: str = "", membership_path: str = "",
                           rankic_daily_path: str = "") -> dict[str, Any]:
        row: dict[str, Any] = {
            "run_id": str(run_id), "config_id": self.config_id,
            "algorithm": self.algorithm, "representative": self.representative,
            "k": self.k,
            "effective_rank": self.structural_metrics["effective_rank"],
            "mean_abs_offdiag_corr": self.structural_metrics["mean_abs_offdiag_corr"],
            "p90_abs_offdiag_corr": self.structural_metrics["p90_abs_offdiag_corr"],
            "mean_rankic": self.rankic.mean_rankic,
            "rankic_ir": self.rankic.rankic_ir,
            "pos_rankic_days": self.rankic.pos_rankic_days,
            "rankic_ci_lo": self.rankic.rankic_ci_lo,
            "rankic_ci_hi": self.rankic.rankic_ci_hi,
            "n_bars_rankic": self.rankic.n_bars_rankic,
            "composite_score_sha256": self.composite_score_sha256,
            "membership_path": str(membership_path),
            "rankic_daily_path": str(rankic_daily_path),
            "state": self.state,
            "status": self.rankic.status,
            "na_reason": self.rankic.na_reason,
        }
        return row


@dataclass(frozen=True)
class S7PartitionResult:
    algorithm: str
    k: int
    membership: pd.DataFrame
    cells: dict[str, S7CellResult]


def _selected_representatives(representatives: Sequence[str] | None) -> tuple[str, ...]:
    """Which representatives one call must evaluate; the default stays all three."""
    if representatives is None:
        return REPRESENTATIVES
    selected = tuple(str(value) for value in representatives)
    unknown = [value for value in selected if value not in REPRESENTATIVES]
    if unknown or not selected:
        raise ValueError(f"unknown representatives {unknown or selected}")
    return tuple(value for value in REPRESENTATIVES if value in set(selected))


def evaluate_cell(context: S7Context, membership: pd.DataFrame, *, algorithm: str,
                  k: int, representative: str) -> S7CellResult:
    """Evaluate exactly one cell from a ready membership table, with no B2 call.

    S9 keeps membership in the partition atom and resumes one missing cell at a
    time; the arithmetic is the loop body ``evaluate_partition`` has always run.
    """
    dates = context.windows.val_rankic_dates
    secids = context.windows.columns
    expected_bars = 508
    config_id = grid.config_id(algorithm, representative, int(k))
    score = build_composite(
        context.centered_ranks, membership, representative,
        dates=dates, secids=secids,
    )
    validate_score_grid(
        score, dates=dates, secids=secids, expected_bars=expected_bars,
        expected_secids=76,
    )
    corr = output_feature_correlation(
        context.centered_ranks, membership, representative,
        fit_dates=context.windows.fit_dates,
    )
    structural = s6_metrics.output_feature_structure(corr)
    rankic = evaluate_rankic(
        score, context.target, dates, context.block_indices,
        config_id=config_id, expected_bars=expected_bars,
    )
    state = "rankic_complete" if rankic.status != "BLOCKED" else "blocked"
    return S7CellResult(
        config_id=config_id, algorithm=str(algorithm), k=int(k),
        representative=str(representative), score=score,
        composite_score_sha256=composite_score_sha256(score),
        structural_metrics=structural, rankic=rankic, state=state,
    )


def build_membership(context: S7Context, *, algorithm: str, k: int,
                     fids: tuple[str, ...], labels: np.ndarray,
                     d_abs: np.ndarray, run_id: str = "") -> pd.DataFrame:
    """The frozen membership table of one canonical partition, shared by all cells."""
    if int(k) < 2:
        raise ValueError("S7 structural metrics require K >= 2")
    return build_cluster_membership(
        labels, fids, d_abs, context.factor_stats,
        run_id=run_id, algorithm=algorithm, k=int(k),
    )


def evaluate_partition(context: S7Context, *, algorithm: str, k: int,
                       fids: tuple[str, ...], labels: np.ndarray,
                       d_abs: np.ndarray, run_id: str = "",
                       representatives: Sequence[str] | None = None) -> S7PartitionResult:
    """Evaluate the requested representatives of a canonical partition, no B2 call."""
    membership = build_membership(
        context, algorithm=algorithm, k=k, fids=fids, labels=labels, d_abs=d_abs,
        run_id=run_id,
    )
    cells = {
        representative: evaluate_cell(
            context, membership, algorithm=algorithm, k=int(k),
            representative=representative,
        )
        for representative in _selected_representatives(representatives)
    }
    return S7PartitionResult(str(algorithm), int(k), membership, cells)


def evaluate_partition_result(context: S7Context, partition: Any, *,
                              d_abs: np.ndarray, run_id: str = "",
                              representatives: Sequence[str] | None = None
                              ) -> S7PartitionResult:
    """Adapter for the existing ``partitions.PartitionResult`` interface used by S9."""
    if getattr(partition, "is_blocked", False) or partition.labels_canonical is None:
        raise ValueError(
            f"cannot evaluate BLOCKED partition: {getattr(partition, 'na_reason', '')}"
        )
    return evaluate_partition(
        context, algorithm=partition.algorithm, k=partition.k,
        fids=tuple(partition.fids), labels=np.asarray(partition.labels_canonical),
        d_abs=d_abs, run_id=run_id, representatives=representatives,
    )
