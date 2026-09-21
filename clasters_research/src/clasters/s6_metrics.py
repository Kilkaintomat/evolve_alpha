"""Common structural metrics and stability for fixed-K partitions.

Purpose: compute S6 partition metrics and both ARI families without rebuilding
         factors or mixing representative-dependent S7 diagnostics into them.
Inputs:  validated full-FIT/bootstrapped geometry and PartitionResult objects.
Outputs: pure dictionaries/rows ready for the frozen S6 tables and check report.
Plan:    clasters_research/AGENT_PLAN.md, sections 4 and 7.3 (S6).

Only the time-limited main contour is implemented here: average, spectral, kmeans
and gmm.  K-Medoids and discovery remain guarded by Q17 and Q16 respectively.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from itertools import combinations
from typing import Any, Sequence

import numpy as np
from sklearn.metrics import (adjusted_rand_score, calinski_harabasz_score,
                             davies_bouldin_score, silhouette_score)

from . import config as config_mod, grid, partitions


S6_FIXED_CHECK_NAMES = (
    "exact_k",
    "ari_data_completeness",
    "kmeans_convergence",
    "gmm_convergence",
    "gmm_degeneracy",
)


class S6MetricsError(RuntimeError):
    """An S6 input contradicts the frozen fixed-K metric contract."""


@dataclass(frozen=True)
class ReplicaGeometry:
    """The three mutually consistent inputs derived from one correlation matrix."""

    corr: np.ndarray
    d_abs: np.ndarray
    k_abs: np.ndarray
    embedding: np.ndarray


@dataclass(frozen=True)
class AriFamilyResult:
    """One ARI family: aggregate fields plus its auditable long-form rows."""

    mean: float | None
    p10: float | None
    minimum: float | None
    n_valid: int
    n_total: int
    na_reason: str
    rows: tuple[dict[str, Any], ...]
    kind: str = ""


def geometry_from_correlation(cfg: dict[str, Any], corr: np.ndarray) -> ReplicaGeometry:
    """Derive D_abs, K_abs and E using the same eigensystem rule as S2."""
    matrix = np.asarray(corr)
    n_points = int(cfg["similarity"]["n_points"])
    if matrix.dtype != np.float64:
        raise S6MetricsError(f"bootstrap corr должна быть float64, получено {matrix.dtype}")
    if matrix.shape != (n_points, n_points):
        raise S6MetricsError(
            f"bootstrap corr shape={matrix.shape}, ожидалось {(n_points, n_points)}"
        )
    if not np.isfinite(matrix).all():
        raise S6MetricsError("bootstrap corr содержит NaN/inf")
    if float(matrix.min()) < -1.0 or float(matrix.max()) > 1.0:
        raise S6MetricsError("bootstrap corr содержит значение вне [-1, 1]")
    sym_delta = float(np.max(np.abs(matrix - matrix.T)))
    diag_delta = float(np.max(np.abs(np.diag(matrix) - 1.0)))
    if sym_delta > float(cfg["tolerances"]["corr_symmetry_atol"]):
        raise S6MetricsError(f"bootstrap corr несимметрична: max delta={sym_delta}")
    if diag_delta > float(cfg["tolerances"]["corr_diag_atol"]):
        raise S6MetricsError(f"bootstrap corr имеет неединичную диагональ: {diag_delta}")

    d_abs = np.asarray(1.0 - np.abs(matrix), dtype=np.float64)
    np.fill_diagonal(d_abs, 0.0)
    k_abs = np.asarray(np.square(matrix), dtype=np.float64)
    eigenvalues_ascending, eigenvectors_ascending = np.linalg.eigh(k_abs)
    order = np.argsort(eigenvalues_ascending, kind="stable")[::-1]
    eigenvalues = np.asarray(eigenvalues_ascending[order], dtype=np.float64)
    eigenvectors = np.asarray(eigenvectors_ascending[:, order], dtype=np.float64)
    relative_tol = config_mod.eigen_rel_tol(n_points)
    absolute_tol = relative_tol * max(float(eigenvalues[0]), 0.0)
    kept = eigenvalues > absolute_tol
    embedding = eigenvectors[:, kept] * np.sqrt(
        np.clip(eigenvalues[kept], 0.0, None),
    )[None, :]
    return ReplicaGeometry(
        corr=np.asarray(matrix, dtype=np.float64),
        d_abs=d_abs,
        k_abs=k_abs,
        embedding=np.asarray(embedding, dtype=np.float64),
    )


def output_feature_structure(corr: np.ndarray) -> dict[str, float]:
    """S7-callable diagnostics for K output features in pct-rank space."""
    matrix = np.asarray(corr, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1] or len(matrix) < 2:
        raise S6MetricsError(f"corr выходных фич должна быть квадратной >=2: {matrix.shape}")
    if not np.isfinite(matrix).all():
        raise S6MetricsError("corr выходных фич содержит NaN/inf")
    off_diagonal = np.abs(matrix[~np.eye(len(matrix), dtype=bool)])
    eigenvalues = np.linalg.eigvalsh(matrix)
    denominator = float(np.square(eigenvalues).sum())
    effective_rank = float(eigenvalues.sum() ** 2 / denominator) \
        if denominator > 0.0 else float("nan")
    return {
        "effective_rank": effective_rank,
        "mean_abs_offdiag_corr": float(off_diagonal.mean()),
        "p90_abs_offdiag_corr": float(np.quantile(off_diagonal, 0.9)),
    }


def _labels(result: partitions.PartitionResult) -> np.ndarray:
    if result.is_blocked or result.labels_canonical is None:
        raise S6MetricsError(
            f"{result.algorithm} K={result.k}: partition BLOCKED ({result.na_reason})"
        )
    labels = np.asarray(result.labels_canonical, dtype=np.int64)
    if not partitions.is_exact_k(labels, result.k):
        raise S6MetricsError(
            f"{result.algorithm} K={result.k}: canonical labels нарушают exact-K"
        )
    return labels


def cluster_size_metrics(labels: np.ndarray, k: int) -> dict[str, Any]:
    """Frozen size distribution, including singletons and a JSON-ready vector."""
    sizes = np.asarray(partitions.cluster_sizes(labels, k), dtype=np.int64)
    return {
        "size_min": int(sizes.min()),
        "size_median": float(np.median(sizes)),
        "size_p90": float(np.quantile(sizes, 0.9)),
        "size_max": int(sizes.max()),
        "n_singleton": int(np.count_nonzero(sizes == 1)),
        "singleton_share": float(np.count_nonzero(sizes == 1) / len(sizes)),
        "sizes_json": json.dumps([int(value) for value in sizes], separators=(",", ":")),
    }


def wss_metrics(embedding: np.ndarray, labels: np.ndarray, k: int) -> dict[str, float]:
    """Common Euclidean WSS/TSS, independent of every method's native objective."""
    x = np.asarray(embedding, dtype=np.float64)
    y = np.asarray(labels, dtype=np.int64)
    if x.ndim != 2 or x.shape[0] != y.size or x.shape[1] < 1:
        raise S6MetricsError(f"E shape={x.shape} несовместим с labels={y.shape}")
    if not np.isfinite(x).all():
        raise S6MetricsError("E содержит NaN/inf")
    if not partitions.is_exact_k(y, k):
        raise S6MetricsError("WSS требует exact-K разбиение")
    within = 0.0
    for cluster in range(int(k)):
        points = x[y == cluster]
        center = points.mean(axis=0)
        within += float(np.square(points - center).sum())
    global_center = x.mean(axis=0)
    total = float(np.square(x - global_center).sum())
    explained = float(1.0 - within / total) if total > 0.0 else float("nan")
    return {
        "wss_common": float(within),
        "wss_per_factor": float(within / len(x)),
        "one_minus_wss_over_tss": explained,
    }


def partition_structure(result: partitions.PartitionResult, *, d_abs: np.ndarray,
                        embedding: np.ndarray) -> dict[str, Any]:
    """All representative-independent S6 metrics for one valid main partition."""
    labels = _labels(result)
    n_points = len(result.fids)
    distances = partitions.check_matrix(np.asarray(d_abs), result.fids)
    x = partitions.check_coordinates(np.asarray(embedding), result.fids)
    if not 1 < result.k < n_points:
        raise S6MetricsError(
            f"internal indices неприменимы при K={result.k}, n={n_points}"
        )
    row: dict[str, Any] = {
        "n_factors": n_points,
        "n_clusters": int(np.unique(labels).size),
        "exact_k_ok": True,
        "silhouette": float(silhouette_score(distances, labels, metric="precomputed")),
        "calinski_harabasz": float(calinski_harabasz_score(x, labels)),
        "davies_bouldin": float(davies_bouldin_score(x, labels)),
        "n_clustered": n_points,
        "noise_frac": 0.0,
    }
    row.update(cluster_size_metrics(labels, result.k))
    row.update(wss_metrics(x, labels, result.k))
    return row


def _ari_summary(values: Sequence[float], *, n_total: int,
                 empty_reason: str = "no_valid_ari_repeats",
                 kind: str = "") -> AriFamilyResult:
    clean = np.asarray(tuple(float(value) for value in values), dtype=np.float64)
    if clean.size == 0:
        return AriFamilyResult(None, None, None, 0, int(n_total), empty_reason, (), kind)
    if not np.isfinite(clean).all():
        raise S6MetricsError("ARI содержит NaN/inf")
    return AriFamilyResult(
        mean=float(clean.mean()),
        p10=float(np.quantile(clean, 0.1)),
        minimum=float(clean.min()),
        n_valid=int(clean.size),
        n_total=int(n_total),
        na_reason="",
        rows=(),
        kind=kind,
    )


def _ari_row(*, run_id: str, result: partitions.PartitionResult, family: str,
             repeat_index: int, seed_a: int | None, seed_b: int | None,
             block_bars: int | None, ari: float | None, n_compared: int,
             n_clustered_a: int, n_clustered_b: int, na_reason: str) -> dict[str, Any]:
    return {
        "run_id": str(run_id),
        "algorithm": result.algorithm,
        "k": int(result.k),
        "partition_id": grid.partition_id(result.algorithm, result.k),
        "ari_family": family,
        "repeat_index": int(repeat_index),
        "seed_a": seed_a,
        "seed_b": seed_b,
        "block_bars": block_bars,
        "ari": ari,
        "n_compared": int(n_compared),
        "n_clustered_a": int(n_clustered_a),
        "n_clustered_b": int(n_clustered_b),
        "na_reason": na_reason,
    }


def ari_seed_stability(cfg: dict[str, Any], result: partitions.PartitionResult, *,
                       run_id: str) -> AriFamilyResult:
    """Pairwise ARI over saved seeds, or the frozen deterministic value with no rows."""
    deterministic = bool(cfg["methods"][result.algorithm]["deterministic"])
    if deterministic:
        if result.is_blocked:
            return AriFamilyResult(
                None, None, None, 0, 0, result.na_reason, (), "deterministic",
            )
        return AriFamilyResult(1.0, 1.0, 1.0, 0, 0, "", (), "deterministic")
    if result.is_blocked:
        return AriFamilyResult(None, None, None, 0, 0, result.na_reason, (), "empirical")
    expected_seeds = tuple(cfg["bootstrap"]["ari_seed"]["seeds"])
    if result.seeds != expected_seeds:
        raise S6MetricsError(
            f"{result.algorithm}: seeds={result.seeds}, ожидалось {expected_seeds}"
        )
    rows: list[dict[str, Any]] = []
    values: list[float] = []
    for repeat_index, (run_a, run_b) in enumerate(combinations(result.runs, 2)):
        value = float(adjusted_rand_score(run_a.labels, run_b.labels))
        values.append(value)
        rows.append(_ari_row(
            run_id=run_id, result=result, family="seed", repeat_index=repeat_index,
            seed_a=run_a.seed, seed_b=run_b.seed, block_bars=None, ari=value,
            n_compared=len(result.fids), n_clustered_a=run_a.n_clusters,
            n_clustered_b=run_b.n_clusters, na_reason="",
        ))
    summary = _ari_summary(values, n_total=len(rows), kind="empirical")
    return AriFamilyResult(summary.mean, summary.p10, summary.minimum,
                           summary.n_valid, summary.n_total, summary.na_reason,
                           tuple(rows), summary.kind)


def _reported_cluster_count(result: partitions.PartitionResult) -> int:
    if result.canonical_run is not None:
        return result.canonical_run.n_clusters
    return min((run.n_clusters for run in result.runs), default=0)


def ari_data_stability(cfg: dict[str, Any], reference: partitions.PartitionResult,
                       replicas: Sequence[partitions.PartitionResult], *,
                       run_id: str) -> AriFamilyResult:
    """ARI of each bootstrap canonical partition against canonical full FIT.

    BLOCKED replicas remain explicit null rows.  A BLOCKED full-FIT reference makes
    every row null with ``blocked_reference``; valid-count aggregates never conceal
    either case.
    """
    spec = cfg["bootstrap"]["ari_data"]
    expected = int(spec["n_repeat"])
    if len(replicas) != expected:
        raise S6MetricsError(f"ARI_data replicas={len(replicas)}, ожидалось {expected}")
    deterministic = bool(cfg["methods"][reference.algorithm]["deterministic"])
    rows: list[dict[str, Any]] = []
    values: list[float] = []
    for repeat_index, replica in enumerate(replicas):
        if (replica.algorithm, replica.k, replica.fids) != \
                (reference.algorithm, reference.k, reference.fids):
            raise S6MetricsError(
                f"ARI_data repeat {repeat_index} не соответствует full-FIT partition"
            )
        reason = ""
        value: float | None = None
        n_compared = 0
        if reference.is_blocked or reference.labels_canonical is None:
            reason = "blocked_reference"
        elif replica.is_blocked or replica.labels_canonical is None:
            reason = "empty_cluster"
        else:
            n_compared = len(reference.fids)
            value = float(adjusted_rand_score(
                replica.labels_canonical, reference.labels_canonical,
            ))
            values.append(value)
        seed_a = None if deterministic or replica.canonical_run is None \
            else replica.canonical_run.seed
        seed_b = None if deterministic or reference.canonical_run is None \
            else reference.canonical_run.seed
        rows.append(_ari_row(
            run_id=run_id, result=reference, family="data", repeat_index=repeat_index,
            seed_a=seed_a, seed_b=seed_b, block_bars=int(spec["block_bars"]),
            ari=value, n_compared=n_compared,
            n_clustered_a=_reported_cluster_count(replica),
            n_clustered_b=_reported_cluster_count(reference), na_reason=reason,
        ))
    summary = _ari_summary(values, n_total=expected, kind="data")
    reason = "blocked_reference" if reference.is_blocked else summary.na_reason
    return AriFamilyResult(summary.mean, summary.p10, summary.minimum,
                           summary.n_valid, summary.n_total, reason, tuple(rows),
                           summary.kind)


def partition_metrics_row(cfg: dict[str, Any], result: partitions.PartitionResult, *,
                          d_abs: np.ndarray, embedding: np.ndarray,
                          ari_seed: AriFamilyResult, ari_data: AriFamilyResult,
                          run_id: str) -> dict[str, Any]:
    """Assemble one row with exactly the frozen ``partition_metrics`` columns."""
    row = {column: None for column in cfg["tables"]["partition_metrics"]["columns"]}
    row.update({
        "run_id": str(run_id),
        "algorithm": result.algorithm,
        "k": int(result.k),
        "partition_id": grid.partition_id(result.algorithm, result.k),
        "n_factors": len(result.fids),
        "n_clusters": _reported_cluster_count(result),
        "exact_k_ok": not result.is_blocked,
        "n_seeds": len(result.runs),
        "converged": bool(all(run.converged for run in result.runs)),
        "ari_seed_kind": ari_seed.kind,
        "ari_seed_mean": ari_seed.mean,
        "ari_seed_p10": ari_seed.p10,
        "ari_seed_min": ari_seed.minimum,
        "ari_data_mean": ari_data.mean,
        "ari_data_p10": ari_data.p10,
        "ari_data_min": ari_data.minimum,
        "ari_data_n_valid": ari_data.n_valid,
        "ari_data_n_total": ari_data.n_total,
        "n_clustered": len(result.fids),
        "noise_frac": 0.0,
        "status": result.status,
        "na_reason": result.na_reason,
    })
    canonical = result.canonical_run
    if canonical is not None:
        row.update(partition_structure(result, d_abs=d_abs, embedding=embedding))
        row["native_objective_name"] = canonical.diagnostics.get(
            "native_objective_name", cfg["methods"][result.algorithm]["native_objective"],
        )
        row["native_objective"] = canonical.objective
        row["seed_canonical"] = canonical.seed
    checks = evaluate_partition_checks(cfg, result)
    checks.append(evaluate_ari_data_check(cfg, ari_data))
    if any(item["status"] == "BLOCKED" for item in checks):
        row["status"] = "BLOCKED"
    elif any(item["status"] == "WARN" for item in checks):
        row["status"] = "WARN"
    if ari_data.n_valid == 0 and not result.is_blocked:
        row["na_reason"] = ari_data.na_reason
    if list(row) != cfg["tables"]["partition_metrics"]["columns"]:
        raise S6MetricsError("partition_metrics row разошлась с порядком колонок config")
    return row


def evaluate_partition_checks(cfg: dict[str, Any],
                              result: partitions.PartitionResult) -> list[dict[str, Any]]:
    """Emit the complete applicable fixed-K check set using registered names."""
    exact_flags = list(result.exact_k_flags)
    exact_ok = bool(exact_flags) and all(exact_flags) and not result.is_blocked
    checks: list[dict[str, Any]] = [{
        "name": "exact_k",
        "status": "PASS" if exact_ok else "BLOCKED",
        "observed": exact_flags,
        "expected": "all true",
    }]
    if result.algorithm == "kmeans":
        converged = [bool(run.converged) for run in result.runs]
        checks.append({
            "name": "kmeans_convergence",
            "status": "PASS" if all(converged) else "WARN",
            "observed": converged,
            "expected": cfg["checks"]["kmeans_convergence"]["pass"],
        })
    elif result.algorithm == "gmm":
        converged = [bool(run.converged) for run in result.runs]
        missing_diagnostics = [run.seed for run in result.runs
                               if "cov_regularizer_dominates" not in run.diagnostics
                               or "min_cov_excess" not in run.diagnostics]
        if missing_diagnostics:
            raise S6MetricsError(
                "GMM runs без диагностики вырождения: "
                f"seeds={missing_diagnostics}"
            )
        dominates = [bool(run.diagnostics["cov_regularizer_dominates"])
                     for run in result.runs]
        checks.extend((
            {
                "name": "gmm_convergence",
                "status": "PASS" if all(converged) else "WARN",
                "observed": converged,
                "expected": cfg["checks"]["gmm_convergence"]["pass"],
            },
            {
                "name": "gmm_degeneracy",
                "status": "WARN" if any(dominates) else "PASS",
                "observed": {
                    "cov_regularizer_dominates": dominates,
                    "min_cov_excess": [run.diagnostics["min_cov_excess"]
                                       for run in result.runs],
                },
                "expected": cfg["checks"]["gmm_degeneracy"]["pass"],
            },
        ))
    emitted = {item["name"] for item in checks}
    missing = emitted - set(cfg["checks"])
    if missing:
        raise S6MetricsError(f"S6 emitted незарегистрированные checks: {sorted(missing)}")
    return checks


def evaluate_ari_data_check(cfg: dict[str, Any],
                            result: AriFamilyResult) -> dict[str, Any]:
    """Expose partial or wholly missing ARI-data repeats as a registered WARN."""
    expected_total = int(cfg["bootstrap"]["ari_data"]["n_repeat"])
    if result.n_total != expected_total or not 0 <= result.n_valid <= result.n_total:
        raise S6MetricsError(
            f"ARI_data counts invalid: {result.n_valid}/{result.n_total}, "
            f"ожидалось total={expected_total}"
        )
    check = {
        "name": "ari_data_completeness",
        "status": "PASS" if result.n_valid == result.n_total else "WARN",
        "observed": {"n_valid": result.n_valid, "n_total": result.n_total},
        "expected": cfg["checks"]["ari_data_completeness"]["pass"],
    }
    if check["name"] not in cfg["checks"]:
        raise S6MetricsError("ari_data_completeness не зарегистрирован в config.checks")
    return check


def fit_replica_partition(cfg: dict[str, Any], *, algorithm: str, k: int,
                          fids: Sequence[str], corr: np.ndarray) \
        -> partitions.PartitionResult:
    """Fit one cached ARI-data correlation with only an enabled main algorithm."""
    enabled = tuple(cfg["execution_scope"]["enabled_main_algorithms"])
    if algorithm not in enabled:
        raise S6MetricsError(
            f"algorithm={algorithm!r} вне текущего execution_scope {enabled}"
        )
    built = geometry_from_correlation(cfg, corr)
    if algorithm == "average":
        from . import average  # noqa: PLC0415
        return average.fit_partition(built.d_abs, k, fids=fids)
    if algorithm == "spectral":
        from . import spectral  # noqa: PLC0415
        return spectral.fit_partition(built.k_abs, k, fids=fids)
    if algorithm == "kmeans":
        from . import kmeans  # noqa: PLC0415
        return kmeans.fit_partition(built.embedding, k, fids=fids)
    if algorithm == "gmm":
        from . import gmm  # noqa: PLC0415
        return gmm.fit_partition(built.embedding, k, fids=fids)
    raise S6MetricsError(f"для {algorithm!r} нет S6 replica dispatcher")
