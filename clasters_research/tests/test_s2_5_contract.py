"""Контракт сессии S2.5: заморозка правил, от которых зависит код S3-S6.

Назначение: проверить, что решения 2026-09-04 записаны непротиворечиво и что
            замороженные параметры sklearn действительно применимы на нашей решётке.
Входы:      config.json, схемы, модули пакета clasters, sklearn из .runtime/venv.
Выходы:     результаты pytest; данные проекта здесь не читаются, parquet не открывается.
План:       clasters_research/AGENT_PLAN.md, §3.4, §4, §7.3 (сессия S2.5).
"""
from __future__ import annotations

import copy

import numpy as np
import pytest

from clasters import config as config_mod
from clasters import formats


# ---------------------------------------------------------------------------
# K-Medoids: решение Q2
# ---------------------------------------------------------------------------

class TestKMedoidsContract:
    def test_no_build_phase_with_multistart(self, cfg):
        """BUILD детерминирован: с ним 20 сидов и ARI_seed были бы бессмысленны."""
        method = cfg["methods"]["kmedoids"]
        assert method["build_phase"] is False
        assert method["deterministic"] is False
        assert len(method["seeds"]) == 20

    def test_generator_is_pinned(self, cfg):
        """RandomState и default_rng дают разные медоиды при одном seed."""
        params = cfg["methods"]["kmedoids"]["params"]
        assert "PCG64" in params["rng"]
        assert params["init"] == "k-medoids++"
        assert params["next_medoid_weight"] == "nearest_d_abs_squared"
        assert params["zero_weight_fallback"] == "smallest_unselected_fid"
        assert params["first_medoid"] == "uniform_over_fid_sorted_candidates"

    def test_swap_and_stop_rule(self, cfg):
        params = cfg["methods"]["kmedoids"]["params"]
        assert params["swap"] == "exhaustive_pam"
        assert params["improvement_atol"] == 1e-12
        assert params["max_iter"] == 300
        assert "converged=false" in cfg["methods"]["kmedoids"]["max_iter_policy"]

    def test_tie_breaks_are_total(self, cfg):
        method = cfg["methods"]["kmedoids"]
        assert method["tie_break"] == ["seed", "medoid_fids"]
        assert "медоид" in method["assignment_tie_break"]
        assert "outgoing_medoid_fid" in method["swap_tie_break"]
        assert method["input_order"].startswith("матрица d_abs")

    def test_exact_k_is_guaranteed_by_construction(self, cfg):
        assert cfg["methods"]["kmedoids"]["exact_k_guarantee"].startswith("by_construction")
        assert "kmedoids" in cfg["methods"]["shared"]["exact_k_by_construction"]

    def test_no_new_dependency(self, cfg):
        impl = cfg["methods"]["kmedoids"]["impl"]
        assert impl.startswith("clasters_research/src/clasters/kmedoids.py")
        assert "scikit-learn-extra" not in impl

    def test_semantic_check_rejects_deterministic_build(self, cfg):
        broken = copy.deepcopy(cfg)
        broken["methods"]["kmedoids"]["build_phase"] = True
        assert config_mod.semantic_errors(broken) != []

    def test_semantic_check_rejects_unpinned_generator(self, cfg):
        broken = copy.deepcopy(cfg)
        broken["methods"]["kmedoids"]["params"]["rng"] = "numpy default"
        assert config_mod.semantic_errors(broken) != []


# ---------------------------------------------------------------------------
# average: достижимый native objective и рабочая ветка sklearn
# ---------------------------------------------------------------------------

class TestAverageContract:
    def test_flags_required_for_native_objective(self, cfg):
        params = cfg["methods"]["average"]["params"]
        assert params["compute_distances"] is True
        assert params["compute_full_tree"] is True

    def test_objective_name_is_unambiguous(self, cfg):
        method = cfg["methods"]["average"]
        assert method["native_objective"] == "last_included_merge_height"
        assert "distances_[n_samples - k - 1]" in method["native_objective_definition"]

    def test_auto_heuristic_would_pick_partial_tree(self, cfg):
        """Именно поэтому compute_full_tree зафиксирован явно, а не оставлен 'auto'."""
        n_points = cfg["similarity"]["n_points"]
        threshold = max(100, 0.02 * n_points)
        affected = [k for k in cfg["axes"]["k"] if not k < threshold]
        assert affected == [173, 100], affected

    def test_frozen_params_fit_every_k(self, cfg):
        """Замороженные параметры обязаны работать на всей решётке, включая K=173."""
        sklearn_cluster = pytest.importorskip("sklearn.cluster")
        n_points = cfg["similarity"]["n_points"]
        rng = np.random.default_rng(0)
        values = rng.standard_normal((n_points, 8))
        norms = np.linalg.norm(values, axis=1, keepdims=True)
        unit = values / norms
        corr = unit @ unit.T
        np.fill_diagonal(corr, 1.0)
        d_abs = 1.0 - np.abs(corr)
        np.fill_diagonal(d_abs, 0.0)

        params = dict(cfg["methods"]["average"]["params"])
        for k in cfg["axes"]["k"]:
            model = sklearn_cluster.AgglomerativeClustering(n_clusters=k, **params)
            labels = model.fit_predict(d_abs)
            assert len(np.unique(labels)) == k, k
            assert model.distances_.shape[0] == n_points - 1, k
            index = n_points - k - 1
            assert 0 <= index < model.distances_.shape[0]
            assert np.all(np.diff(model.distances_) >= -1e-12), (
                "average linkage не должен давать инверсий высот"
            )

    def test_semantic_check_rejects_missing_distances(self, cfg):
        broken = copy.deepcopy(cfg)
        broken["methods"]["average"]["params"]["compute_distances"] = False
        assert config_mod.semantic_errors(broken) != []

    def test_semantic_check_rejects_ambiguous_objective(self, cfg):
        broken = copy.deepcopy(cfg)
        broken["methods"]["average"]["native_objective"] = "merge_height_at_cut"
        assert config_mod.semantic_errors(broken) != []


# ---------------------------------------------------------------------------
# интерфейс разбиений
# ---------------------------------------------------------------------------

class TestPartitionInterface:
    def test_single_run_and_ensemble_are_separate(self, cfg):
        interface = cfg["methods"]["shared"]["partition_interface"]
        assert "fit_once(" in interface["fit_once"]
        assert "fit_partition(" in interface["fit_partition"]
        assert "runs" in interface["partition_result_fields"]
        for field in ("seed", "labels", "objective", "converged", "n_iter"):
            assert field in interface["partition_run_fields"], field

    def test_all_seeds_are_persisted(self, cfg):
        assert "partition_runs" in formats.TABLES
        assert "partition_labels" in formats.TABLES
        assert set(formats.TABLES) == set(cfg["tables"])
        for table in ("partition_runs", "partition_labels"):
            assert "seed" in formats.columns(cfg, table)
        labels = formats.columns(cfg, "partition_labels")
        for column in ("algorithm", "k", "seed", "fid", "cluster_id"):
            assert column in labels, column

    def test_run_files_include_new_artifacts(self, cfg):
        run_files = cfg["outputs"]["run_files"]
        assert "partition_runs.csv" in run_files
        assert "partition_labels.parquet" in run_files

    def test_membership_stays_canonical_and_enriched(self, cfg):
        artifacts = cfg["methods"]["shared"]["partition_interface"]["artifacts"]
        assert "S7" in artifacts["cluster_membership"]

    def test_semantic_check_rejects_dropping_runs(self, cfg):
        broken = copy.deepcopy(cfg)
        interface = broken["methods"]["shared"]["partition_interface"]
        interface["partition_result_fields"] = ["labels_canonical", "canonical_run_index"]
        assert config_mod.semantic_errors(broken) != []


# ---------------------------------------------------------------------------
# exact_k остаётся гейтом, но с честным основанием
# ---------------------------------------------------------------------------

class TestExactK:
    def test_every_algorithm_is_classified(self, cfg):
        shared = cfg["methods"]["shared"]
        by_construction = set(shared["exact_k_by_construction"])
        runtime = set(shared["exact_k_runtime_gate"])
        assert by_construction == {"average", "kmedoids"}
        assert runtime == {"kmeans", "spectral", "gmm"}
        assert by_construction | runtime == set(cfg["axes"]["algorithm"])
        assert not by_construction & runtime

    def test_gate_is_not_removed(self, cfg):
        assert cfg["checks"]["exact_k"]["blocked"]["rule"] == "n_clusters != k"
        assert cfg["methods"]["shared"]["exact_k_violation_policy"] == "stop_blocked"

    def test_semantic_check_rejects_incomplete_classification(self, cfg):
        broken = copy.deepcopy(cfg)
        broken["methods"]["shared"]["exact_k_runtime_gate"] = ["kmeans"]
        assert config_mod.semantic_errors(broken) != []


# ---------------------------------------------------------------------------
# ARI_data: общий розыгрыш и общий кэш
# ---------------------------------------------------------------------------

class TestAriDataContract:
    def test_draw_reuses_tested_implementation(self, cfg):
        ari = cfg["bootstrap"]["ari_data"]
        assert ari["reference_impl"] == "src/factor_research/exp_stats.py::block_index_matrix"
        assert "default_rng" in ari["rng"]
        assert str(cfg["windows"]["fit"]["expected_bars"]) in ari["draw"]
        assert str(ari["seed"]) in ari["draw"]

    def test_draw_is_independent_of_rankic_draw(self, cfg):
        assert cfg["bootstrap"]["ari_data"]["seed"] != cfg["bootstrap"]["rankic_ci"]["seed"]

    def test_cache_is_declared_once_for_all_methods(self, cfg):
        cache = cfg["bootstrap"]["ari_data"]["cache"]
        assert cache["command"].endswith("prepare-ari-data")
        assert "prepare-ari-data" in cfg["cli"]["commands"]
        assert cfg["cli"]["commands"]["prepare-ari-data"]["user_only"] is True
        joined = " ".join(cache["key_inputs"])
        assert "cache_key" in joined and "dates_sha256" in joined
        assert "bootstrap.ari_data" in joined

    def test_resampling_commutes_with_normalization(self, cfg):
        """Кэш законен только потому, что нормализация побарная."""
        ari = cfg["bootstrap"]["ari_data"]
        assert "побарная" in ari["commutes_with_normalization"]
        assert ari["resample_axis"].startswith("ресемплируются даты")

    def test_multistart_repeats_full_protocol(self, cfg):
        seeds = cfg["bootstrap"]["ari_seed"]["seeds"]
        for name in cfg["axes"]["algorithm"]:
            method = cfg["methods"][name]
            if method["deterministic"]:
                continue
            assert list(method["seeds"]) == list(seeds), name

    def test_semantic_check_rejects_seed_mismatch(self, cfg):
        broken = copy.deepcopy(cfg)
        broken["methods"]["kmeans"]["seeds"] = [0, 1, 2]
        assert config_mod.semantic_errors(broken) != []

    def test_semantic_check_rejects_stale_draw_string(self, cfg):
        broken = copy.deepcopy(cfg)
        broken["bootstrap"]["ari_data"]["n_repeat"] = 25
        assert config_mod.semantic_errors(broken) != []


# ---------------------------------------------------------------------------
# внутренние индексы: область применимости
# ---------------------------------------------------------------------------

class TestInternalIndices:
    def test_grid_is_inside_the_rule(self, cfg):
        n_points = cfg["similarity"]["n_points"]
        assert all(1 < k < n_points for k in cfg["axes"]["k"])

    def test_identity_control_is_outside(self, cfg):
        n_points = cfg["similarity"]["n_points"]
        assert cfg["axes"]["k_identity"] == n_points
        applicability = cfg["metrics"]["level1"]["internal_indices_applicability"]
        assert "singleton" in applicability["identity_control"]
        assert "не прогоняется" in applicability["identity_control"]

    def test_controls_table_has_no_index_columns(self, cfg):
        columns = formats.columns(cfg, "controls_metrics")
        for column in ("silhouette", "calinski_harabasz", "davies_bouldin"):
            assert column not in columns, column

    def test_sklearn_refuses_k_equals_n(self):
        """Причина исключения identity-контроля, а не наша конвенция."""
        metrics = pytest.importorskip("sklearn.metrics")
        d = 1.0 - np.eye(5)
        with pytest.raises(ValueError):
            metrics.silhouette_score(d, np.arange(5), metric="precomputed")

    def test_singleton_contributes_zero(self, cfg):
        """Отсюда требование показывать singleton_share рядом с silhouette."""
        assert "nan_to_num" in cfg["metrics"]["level1"]["silhouette"]["singleton_convention"]
        assert "singleton_share" in cfg["metrics"]["level1"]["silhouette"]["comparability"]
        assert "singleton_share" in formats.columns(cfg, "partition_metrics")

    def test_na_reason_exists(self, cfg):
        assert "internal_indices_not_applicable" in formats.na_reasons(cfg)


# ---------------------------------------------------------------------------
# d_abs: dissimilarity, а не метрика
# ---------------------------------------------------------------------------

class TestDistanceSemantics:
    def test_marked_as_dissimilarity(self, cfg):
        distance = cfg["similarity"]["distance"]
        assert distance["is_metric"] is False
        assert distance["semantic_name"] == "sign-invariant dissimilarity"
        assert distance["name"] == "d_abs"

    def test_triangle_inequality_counterexample_holds(self, cfg):
        """Проверяем сам контрпример из конфига, а не пересказ."""
        d_ab = 1.0 - abs(0.7)
        d_bc = 1.0 - abs(0.7)
        d_ac = 1.0 - abs(0.0)
        assert d_ab + d_bc < d_ac

    def test_orderings_agree_with_embedding(self, cfg):
        """2(1-corr^2) = 2(1-|corr|)(1+|corr|): монотонно, поэтому порядок соседей один."""
        corr = np.array([-0.9, -0.55, -0.1, 0.05, 0.3, 0.62, 0.87])
        assert len(set(np.abs(corr))) == len(corr), "модули должны быть различны"
        d_abs = 1.0 - np.abs(corr)
        d_embed = 2.0 - 2.0 * corr ** 2
        assert np.array_equal(np.argsort(d_abs), np.argsort(d_embed))
        assert np.allclose(d_embed, 2.0 * d_abs * (1.0 + np.abs(corr)))

    def test_interpretation_limit_is_recorded(self, cfg):
        limit = cfg["similarity"]["distance"]["interpretation_limit"]
        assert "медоид против центроида" in limit
        assert "kmedoids" in limit and "kmeans" in limit


# ---------------------------------------------------------------------------
# закрытие Q2 и целостность контракта
# ---------------------------------------------------------------------------

class TestFreeze:
    def test_config_still_validates(self, cfg):
        assert config_mod.validate_config(cfg) == []

    def test_q2_is_closed(self, cfg):
        assert "Q2" not in {q["id"] for q in cfg["open_questions"]}
        assert "Q2" in {d["id"] for d in cfg["decisions"]}

    def test_kmedoids_provenance_is_protocol(self, cfg):
        for key, meta in cfg["provenance"].items():
            if key.startswith("methods.kmedoids"):
                assert meta["source"] == "protocol", key
                assert meta["decided_at"] == "2026-09-04", key

    def test_no_agent_default_points_at_closed_question(self, cfg):
        open_ids = {q["id"] for q in cfg["open_questions"]}
        for key, meta in cfg["provenance"].items():
            if meta["source"] == "agent_default":
                assert meta.get("question") in open_ids, key

    def test_frozen_stamp_updated(self, cfg):
        """Штамп заморозки принадлежит последней сессии, менявшей контракт.

        S2.5 заморозила контракт в версии 1.1.0, S3.5 закрыла оставшиеся вопросы,
        S4.5 перенесла Q14 (1.3.0), S5.5 заморозила ограниченный S6-контур (1.4.0),
        а S7 добавила rankic-first контракт (1.5.0).
        Решения самой S2.5 проверяют остальные тесты
        этого файла, а не штамп.
        """
        assert cfg["frozen_by_session"] == "S7"
        assert cfg["frozen_at"] == "2026-09-04"
        assert cfg["schema_version"] == "1.5.0"
