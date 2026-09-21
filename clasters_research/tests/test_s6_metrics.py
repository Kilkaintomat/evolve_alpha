"""Synthetic tests for fixed-K structural metrics and both ARI families.

No project parquet is read and no experiment is launched.  The cases pin the S6
rules needed by average, spectral, kmeans and gmm, including explicit null rows for
blocked ARI-data replicas.
"""
from __future__ import annotations

import copy

import numpy as np
import pytest

from clasters import config as config_mod, partitions, s6_metrics


def _run(seed, labels, *, converged=True, diagnostics=None):
    values = np.asarray(labels, dtype=np.int64)
    values.flags.writeable = False
    return partitions.PartitionRun(
        seed=seed,
        labels=values,
        objective=None if seed is None else float(seed),
        medoids=(),
        converged=converged,
        n_iter=1,
        diagnostics={} if diagnostics is None else diagnostics,
    )


def _result(algorithm, labels, *, seeds=(None,), status="PASS", na_reason=""):
    fids = tuple(f"{index:08x}" for index in range(len(labels)))
    runs = tuple(_run(seed, labels) for seed in seeds)
    canonical = None if status == "BLOCKED" else runs[0].labels
    return partitions.PartitionResult(
        algorithm=algorithm,
        k=int(np.unique(labels).size) if status != "BLOCKED" else 2,
        fids=fids,
        labels_canonical=canonical,
        canonical_run_index=None if canonical is None else 0,
        runs=runs,
        status=status,
        na_reason=na_reason,
    )


class TestPartitionMetrics:
    def test_wss_tss_small_example(self):
        embedding = np.array([[0.0], [2.0], [10.0], [12.0]], dtype=np.float64)
        labels = np.array([0, 0, 1, 1], dtype=np.int64)
        metrics = s6_metrics.wss_metrics(embedding, labels, 2)
        assert metrics["wss_common"] == pytest.approx(4.0)
        assert metrics["wss_per_factor"] == pytest.approx(1.0)
        assert metrics["one_minus_wss_over_tss"] == pytest.approx(1.0 - 4.0 / 104.0)

    def test_partition_structure_uses_consistent_spaces(self, synthetic_geometry):
        built = synthetic_geometry((3, 2))
        result = _result("average", built["labels"])
        metrics = s6_metrics.partition_structure(
            result, d_abs=built["d_abs"], embedding=built["embedding"],
        )
        assert metrics["n_clusters"] == 2
        assert metrics["n_singleton"] == 0
        assert metrics["silhouette"] > 0.0
        assert metrics["calinski_harabasz"] > 0.0
        assert metrics["davies_bouldin"] >= 0.0

    def test_output_feature_metrics_use_full_off_diagonal_sample(self):
        corr = np.array([
            [1.0, 0.1, -0.4],
            [0.1, 1.0, 0.7],
            [-0.4, 0.7, 1.0],
        ], dtype=np.float64)
        metrics = s6_metrics.output_feature_structure(corr)
        full = np.abs(corr[~np.eye(3, dtype=bool)])
        assert metrics["mean_abs_offdiag_corr"] == pytest.approx(full.mean())
        assert metrics["p90_abs_offdiag_corr"] == pytest.approx(
            np.quantile(full, 0.9)
        )

    def test_partition_row_matches_frozen_columns(self, cfg, synthetic_geometry):
        built = synthetic_geometry((3, 2))
        result = _result("average", built["labels"])
        seed_ari = s6_metrics.ari_seed_stability(cfg, result, run_id="run")
        replicas = [_result("average", built["labels"]) for _ in range(20)]
        data_ari = s6_metrics.ari_data_stability(
            cfg, result, replicas, run_id="run",
        )
        row = s6_metrics.partition_metrics_row(
            cfg, result, d_abs=built["d_abs"], embedding=built["embedding"],
            ari_seed=seed_ari, ari_data=data_ari, run_id="run",
        )
        assert list(row) == cfg["tables"]["partition_metrics"]["columns"]
        assert row["ari_seed_kind"] == "deterministic"
        assert row["ari_data_n_valid"] == 20


class TestAriSeed:
    def test_deterministic_method_has_unit_aggregates_and_no_fake_rows(self, cfg):
        result = _result("average", [0, 0, 1, 1])
        ari = s6_metrics.ari_seed_stability(cfg, result, run_id="run")
        assert (ari.mean, ari.p10, ari.minimum) == (1.0, 1.0, 1.0)
        assert ari.kind == "deterministic"
        assert ari.na_reason == ""
        assert ari.rows == ()

    def test_empirical_method_writes_all_190_seed_pairs(self, cfg):
        base = np.array([0, 0, 1, 1], dtype=np.int64)
        result = _result("kmeans", base, seeds=tuple(range(20)))
        ari = s6_metrics.ari_seed_stability(cfg, result, run_id="run")
        assert ari.n_valid == ari.n_total == 190
        assert len(ari.rows) == 190
        assert {row["ari_family"] for row in ari.rows} == {"seed"}
        assert {row["ari"] for row in ari.rows} == {1.0}
        assert ari.rows[0]["repeat_index"] == 0
        assert ari.rows[-1]["repeat_index"] == 189


class TestAriData:
    def test_blocked_replica_is_null_but_other_repeats_aggregate(self, cfg):
        reference = _result("average", [0, 0, 1, 1])
        good = [_result("average", [0, 0, 1, 1]) for _ in range(19)]
        blocked = _result(
            "average", [0, 0, 0, 0], status="BLOCKED", na_reason="empty_cluster",
        )
        ari = s6_metrics.ari_data_stability(
            cfg, reference, [blocked, *good], run_id="run",
        )
        assert ari.n_total == 20
        assert ari.n_valid == 19
        assert ari.mean == pytest.approx(1.0)
        assert ari.rows[0]["ari"] is None
        assert ari.rows[0]["na_reason"] == "empty_cluster"
        assert ari.rows[0]["n_compared"] == 0
        assert all(row["seed_a"] is None and row["seed_b"] is None for row in ari.rows)
        check = s6_metrics.evaluate_ari_data_check(cfg, ari)
        assert check["status"] == "WARN"

    def test_blocked_reference_nulls_every_repeat(self, cfg):
        reference = _result(
            "average", [0, 0, 0, 0], status="BLOCKED", na_reason="empty_cluster",
        )
        replicas = [_result("average", [0, 0, 1, 1]) for _ in range(20)]
        ari = s6_metrics.ari_data_stability(
            cfg, reference, replicas, run_id="run",
        )
        assert ari.n_valid == 0
        assert ari.na_reason == "blocked_reference"
        assert all(row["ari"] is None for row in ari.rows)
        assert {row["na_reason"] for row in ari.rows} == {"blocked_reference"}

    def test_canonical_seed_meaning_is_preserved(self, cfg):
        reference = _result("kmeans", [0, 0, 1, 1], seeds=(7,))
        replicas = [_result("kmeans", [0, 0, 1, 1], seeds=(index,))
                    for index in range(20)]
        ari = s6_metrics.ari_data_stability(
            cfg, reference, replicas, run_id="run",
        )
        assert [row["seed_a"] for row in ari.rows] == list(range(20))
        assert {row["seed_b"] for row in ari.rows} == {7}


class TestChecks:
    def test_kmeans_nonconvergence_is_a_registered_warn(self, cfg):
        result = _result("kmeans", [0, 0, 1, 1], seeds=tuple(range(20)))
        runs = list(result.runs)
        runs[-1] = _run(19, [0, 0, 1, 1], converged=False)
        result = partitions.PartitionResult(
            algorithm=result.algorithm, k=result.k, fids=result.fids,
            labels_canonical=result.labels_canonical, canonical_run_index=0,
            runs=tuple(runs),
        )
        checks = s6_metrics.evaluate_partition_checks(cfg, result)
        by_name = {item["name"]: item for item in checks}
        assert by_name["kmeans_convergence"]["status"] == "WARN"
        assert set(by_name) <= set(cfg["checks"])

    def test_gmm_regularizer_dominance_is_a_registered_warn(self, cfg):
        result = _result("gmm", [0, 0, 1, 1], seeds=tuple(range(20)))
        runs = [
            _run(seed, [0, 0, 1, 1], diagnostics={
                "min_cov_excess": 1e-5,
                "cov_regularizer_dominates": False,
            })
            for seed in range(20)
        ]
        runs[3] = _run(3, [0, 0, 1, 1], diagnostics={
            "min_cov_excess": 1e-8,
            "cov_regularizer_dominates": True,
        })
        result = partitions.PartitionResult(
            algorithm=result.algorithm, k=result.k, fids=result.fids,
            labels_canonical=result.labels_canonical, canonical_run_index=0,
            runs=tuple(runs),
        )
        checks = s6_metrics.evaluate_partition_checks(cfg, result)
        by_name = {item["name"]: item for item in checks}
        assert by_name["gmm_degeneracy"]["status"] == "WARN"
        assert set(by_name) <= set(cfg["checks"])

    def test_deferred_method_cannot_use_replica_dispatcher(self, cfg):
        with pytest.raises(s6_metrics.S6MetricsError, match="execution_scope"):
            s6_metrics.fit_replica_partition(
                cfg, algorithm="kmedoids", k=5,
                fids=tuple(f"{index:08x}" for index in range(263)),
                corr=np.eye(263, dtype=np.float64),
            )


def test_cache_checks_must_be_registered(cfg):
    broken = copy.deepcopy(cfg)
    broken["bootstrap"]["ari_data"]["cache"]["checks"].append("unknown")
    assert any("незарегистрированные" in error for error in config_mod.semantic_errors(broken))
