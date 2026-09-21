"""S7 daily RankIC, shared moving-block inference and comparison primitives."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from factor_research import exp_stats


class S7RankICError(RuntimeError):
    """RankIC inputs or shared bootstrap indices violate the S7 contract."""


class InsufficientBarsError(S7RankICError):
    """Blocking S7 outcome mandated for anything other than 508 finite bars."""

    status = "BLOCKED"
    na_reason = "insufficient_bars"


@dataclass(frozen=True)
class RankICResult:
    """One S7 cell, including the auditable daily table and blocking state."""

    daily: pd.DataFrame
    mean_rankic: float | None
    rankic_ir: float | None
    pos_rankic_days: float | None
    n_bars_rankic: int
    rankic_ci_lo: float | None
    rankic_ci_hi: float | None
    status: str
    na_reason: str

    def metrics(self) -> dict[str, Any]:
        return {
            "mean_rankic": self.mean_rankic,
            "rankic_ir": self.rankic_ir,
            "pos_rankic_days": self.pos_rankic_days,
            "n_bars_rankic": self.n_bars_rankic,
            "rankic_ci_lo": self.rankic_ci_lo,
            "rankic_ci_hi": self.rankic_ci_hi,
            "status": self.status,
            "na_reason": self.na_reason,
        }


def shared_block_indices(n_bars: int, *, block: int = 20,
                         n_boot: int = 10_000, seed: int = 34_001) -> np.ndarray:
    """Create the one index matrix reused by all cells and paired contrasts."""
    if n_bars < 1 or block < 1 or block > n_bars or n_boot < 1:
        raise S7RankICError(
            f"invalid bootstrap dimensions n={n_bars}, block={block}, n_boot={n_boot}"
        )
    return np.asarray(exp_stats.block_index_matrix(
        int(n_bars), block=int(block), n_boot=int(n_boot), seed=int(seed),
    ), dtype=np.int64)


def validate_block_indices(indices: np.ndarray, *, n_bars: int,
                           n_boot: int | None = None) -> np.ndarray:
    """Validate an already shared draw without changing or recreating it."""
    idx = np.asarray(indices)
    if idx.ndim != 2 or idx.shape[1] != int(n_bars):
        raise S7RankICError(
            f"bootstrap index shape {idx.shape}, expected (*, {int(n_bars)})"
        )
    if n_boot is not None and idx.shape[0] != int(n_boot):
        raise S7RankICError(
            f"bootstrap has {idx.shape[0]} draws, expected {int(n_boot)}"
        )
    if not np.issubdtype(idx.dtype, np.integer):
        raise S7RankICError("bootstrap indices must be integers")
    if idx.size and (int(idx.min()) < 0 or int(idx.max()) >= int(n_bars)):
        raise S7RankICError("bootstrap index lies outside the RankIC series")
    return idx.astype(np.int64, copy=False)


def daily_rankic(score: pd.DataFrame, target: pd.DataFrame,
                 dates: Sequence[object], *, config_id: str = "") -> pd.DataFrame:
    """Call the frozen exp33 implementation and retain per-day valid-name counts."""
    date_index = pd.DatetimeIndex(dates, name="begin")
    if date_index.has_duplicates:
        raise S7RankICError("RankIC dates contain duplicates")
    if not isinstance(score, pd.DataFrame) or not isinstance(target, pd.DataFrame):
        raise S7RankICError("score and target must be DataFrames")
    missing_score = date_index.difference(score.index)
    missing_target = date_index.difference(target.index)
    if len(missing_score) or len(missing_target):
        raise S7RankICError(
            f"RankIC axes miss score={len(missing_score)} target={len(missing_target)} dates"
        )
    values = exp_stats.daily_rankic(score, target, date_index)
    counts = []
    for date in date_index:
        pair = pd.concat([
            score.loc[date].rename("s"), target.loc[date].rename("y"),
        ], axis=1).dropna()
        counts.append(int(len(pair)))
    return pd.DataFrame({
        "config_id": str(config_id),
        "begin": date_index,
        "rankic": values.reindex(date_index).to_numpy(dtype=np.float64),
        "n_names": np.asarray(counts, dtype=np.int64),
    })


def _finite_daily(daily: pd.DataFrame, *, expected_bars: int) -> np.ndarray:
    if "rankic" not in daily.columns:
        raise S7RankICError("daily RankIC table misses rankic")
    values = pd.to_numeric(daily["rankic"], errors="coerce").to_numpy(dtype=np.float64)
    n_finite = int(np.isfinite(values).sum())
    if len(values) != int(expected_bars) or n_finite != int(expected_bars):
        raise InsufficientBarsError(
            f"finite RankIC bars={n_finite}/{len(values)}, expected {int(expected_bars)}"
        )
    return values


def summarize_rankic(daily: pd.DataFrame, block_indices: np.ndarray, *,
                     expected_bars: int = 508) -> dict[str, float | int]:
    """Summarise exactly 508 finite daily values with the common bootstrap draw."""
    values = _finite_daily(daily, expected_bars=expected_bars)
    idx = validate_block_indices(block_indices, n_bars=expected_bars)
    bootstrap = exp_stats.block_bootstrap_mean(values, idx)
    std = float(values.std(ddof=1))
    return {
        "mean_rankic": float(values.mean()),
        "rankic_ir": float(values.mean() / std) if std > 0.0 else float("nan"),
        "pos_rankic_days": float(np.mean(values > 0.0)),
        "n_bars_rankic": int(values.size),
        "rankic_ci_lo": float(bootstrap["ci95_low"]),
        "rankic_ci_hi": float(bootstrap["ci95_high"]),
    }


def evaluate_rankic(score: pd.DataFrame, target: pd.DataFrame,
                    dates: Sequence[object], block_indices: np.ndarray, *,
                    config_id: str = "", expected_bars: int = 508) -> RankICResult:
    """Stable S9-facing API: invalid/incomplete series becomes a BLOCKED cell."""
    daily = daily_rankic(score, target, dates, config_id=config_id)
    try:
        metrics = summarize_rankic(
            daily, block_indices, expected_bars=expected_bars,
        )
    except InsufficientBarsError:
        n_valid = int(np.isfinite(daily["rankic"].to_numpy(dtype=np.float64)).sum())
        return RankICResult(
            daily=daily, mean_rankic=None, rankic_ir=None, pos_rankic_days=None,
            n_bars_rankic=n_valid, rankic_ci_lo=None, rankic_ci_hi=None,
            status="BLOCKED", na_reason="insufficient_bars",
        )
    return RankICResult(daily=daily, status="PASS", na_reason="", **metrics)


def score_max_abs_delta(left: pd.DataFrame, right: pd.DataFrame) -> float:
    """Maximum score delta on identical axes; mismatched grids are not comparable."""
    if not left.index.equals(right.index) or not left.columns.equals(right.columns):
        raise S7RankICError("composite grids have different axes/order")
    a = left.to_numpy(dtype=np.float64, copy=False)
    b = right.to_numpy(dtype=np.float64, copy=False)
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise S7RankICError("composite grid contains NaN/inf")
    return float(np.max(np.abs(a - b))) if a.size else 0.0


def _score_lattice(frame: pd.DataFrame, step: float) -> pd.DataFrame:
    """Snap a score grid onto the shared integer lattice of the given step."""
    return pd.DataFrame(
        np.round(frame.to_numpy(dtype=np.float64) / step),
        index=frame.index, columns=frame.columns,
    )


def rank_order_parity(left: pd.DataFrame, right: pd.DataFrame, *, tol: float) -> float:
    """Share of dates whose average-rank vectors coincide on the tol-lattice.

    Ranking raw float64 scores compares them with ``==``, so one ulp between two
    otherwise identical composites flips a tie and costs a whole date.  Both grids
    are snapped onto the same lattice of step ``tol`` before ranking, so score
    differences the grid gate already treats as equal cannot break rank parity.
    See amendment П-1 of 2026-09-04 in ``clasters_research/AGENT_PLAN.md``.
    """
    if not left.index.equals(right.index) or not left.columns.equals(right.columns):
        raise S7RankICError("composite grids have different axes/order")
    if not float(tol) > 0.0:
        raise S7RankICError("rank-order parity needs a positive lattice step")
    a = _score_lattice(left, float(tol)).rank(axis=1, method="average")
    b = _score_lattice(right, float(tol)).rank(axis=1, method="average")
    matches = np.all(a.to_numpy() == b.to_numpy(), axis=1)
    return float(matches.mean()) if len(matches) else float("nan")


def compare_composites(scores: Mapping[str, pd.DataFrame], *, tol: float = 1e-12
                       ) -> dict[str, str | None]:
    """Find true numeric duplicates, deterministically choosing the first config id."""
    ids = sorted(map(str, scores))
    duplicate_of: dict[str, str | None] = {config_id: None for config_id in ids}
    for position, config_id in enumerate(ids):
        for prior in ids[:position]:
            root = duplicate_of[prior] or prior
            if score_max_abs_delta(scores[config_id], scores[prior]) <= float(tol):
                duplicate_of[config_id] = root
                break
    return duplicate_of


def metric_tie(left: float, right: float, *, tol: float = 1e-12) -> bool:
    """Metric equality only; this deliberately says nothing about score identity."""
    return bool(np.isfinite(left) and np.isfinite(right)
                and abs(float(left) - float(right)) <= float(tol))


def paired_bootstrap_difference(left: Sequence[float], right: Sequence[float],
                                block_indices: np.ndarray) -> dict[str, float | int]:
    """Paired CI and two-sided null p-value using exactly the supplied shared indices."""
    a = np.asarray(left, dtype=np.float64)
    b = np.asarray(right, dtype=np.float64)
    if a.ndim != 1 or b.ndim != 1 or a.shape != b.shape or a.size == 0:
        raise S7RankICError(f"paired RankIC shapes differ: {a.shape} vs {b.shape}")
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise S7RankICError("paired RankIC requires finite values")
    idx = validate_block_indices(block_indices, n_bars=a.size)
    diff = a - b
    summary = exp_stats.block_bootstrap_mean(diff, idx)
    return {
        "rankic_diff_mean": float(summary["mean"]),
        "rankic_diff_ci_lo": float(summary["ci95_low"]),
        "rankic_diff_ci_hi": float(summary["ci95_high"]),
        "rankic_diff_p_two_sided": float(exp_stats.block_bootstrap_null_p(diff, idx)),
        "n_bars_rankic": int(diff.size),
    }


def bootstrap_p_two_sided(values: Sequence[float], block_indices: np.ndarray) -> float:
    """Public pure helper retained for S11 aggregation."""
    vector = np.asarray(values, dtype=np.float64)
    if vector.ndim != 1 or vector.size == 0 or not np.isfinite(vector).all():
        raise S7RankICError("bootstrap p-value requires a finite non-empty vector")
    idx = validate_block_indices(block_indices, n_bars=vector.size)
    return float(exp_stats.block_bootstrap_null_p(vector, idx))
