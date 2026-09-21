"""Контракт сессии S3.5: закрытие открытых вопросов и три исправления перед S4.

Назначение: зафиксировать решения пользователя 2026-09-04 и убедиться, что противоречия,
            из-за которых код S4 выбрал бы поведение неявно, в конфигурации сняты.
Входы:      config.json, схемы, модули пакета clasters.
Выходы:     результаты pytest; данные проекта не читаются, parquet не открывается.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.8, п.9, п.12, §5.11, §11.
"""
from __future__ import annotations

import inspect

import numpy as np
import pytest

from clasters import config as config_mod
from clasters import kmedoids, partitions


METHODS = ("average", "kmeans", "kmedoids", "spectral", "gmm")


# ---------------------------------------------------------------------------
# вопросы старых стадий закрыты; новые отложенные ветки видны контракту
# ---------------------------------------------------------------------------

class TestQuestionsClosed:
    def test_only_deferred_questions_are_open(self, cfg):
        assert {question["id"] for question in cfg["open_questions"]} == {"Q16", "Q17"}

    def test_no_agent_default_left(self, cfg):
        left = {key for key, meta in cfg["provenance"].items()
                if meta["source"] == "agent_default"}
        assert left == set()

    def test_every_closed_question_is_in_journal(self, cfg):
        ids = {d["id"] for d in cfg["decisions"]}
        for question in ("Q3", "Q4", "Q5", "Q6", "Q8", "Q9", "Q11", "Q12", "Q13"):
            assert question in ids, question

    def test_decision_ids_are_unique(self, cfg):
        ids = [d["id"] for d in cfg["decisions"]]
        assert len(ids) == len(set(ids)), ids

    def test_config_still_validates(self, cfg):
        assert config_mod.validate_config(cfg) == []


# ---------------------------------------------------------------------------
# противоречие 1: направление objective
# ---------------------------------------------------------------------------

class TestObjectiveDirection:
    def test_every_method_declares_direction(self, cfg):
        for name in METHODS:
            direction = cfg["methods"][name].get("objective_direction")
            assert direction in {"min", "max", "none"}, name

    def test_directions_match_canonical_rules(self, cfg):
        methods = cfg["methods"]
        assert methods["kmeans"]["objective_direction"] == "min"
        assert methods["kmedoids"]["objective_direction"] == "min"
        assert methods["gmm"]["objective_direction"] == "max"
        assert methods["average"]["objective_direction"] == "none"
        assert methods["spectral"]["objective_direction"] == "none"

    def test_deterministic_methods_do_not_rank_by_objective(self, cfg):
        """У average и spectral прогон один, выбирать по objective нечего."""
        for name in ("average", "spectral"):
            method = cfg["methods"][name]
            assert method["deterministic"] is True
            assert method["objective_direction"] == "none"
            assert len(method["seeds"]) <= 1

    def test_shared_selector_minimises_and_needs_the_field(self, cfg):
        """Общий выбор канонического прогона — минимум, поэтому у GMM он неприменим.

        Тест фиксирует именно то противоречие, ради которого поле и появилось:
        canonical_run_index берёт меньший objective, а объявленная величина GMM
        максимизируется.
        """
        def run(seed: int, objective: float) -> partitions.PartitionRun:
            return partitions.PartitionRun(seed=seed,
                                           labels=np.array([0, 1], dtype=np.int64),
                                           objective=objective, medoids=(),
                                           converged=True, n_iter=1)

        runs = [run(0, -5.0), run(1, -1.0)]
        assert partitions.canonical_run_index(runs) == 0
        assert cfg["methods"]["gmm"]["objective_direction"] == "max"
        assert "objective_direction" in cfg["methods"]["shared"]["canonical_selection"]

    def test_gmm_objective_is_the_named_quantity(self, cfg):
        """Поле objective хранит lower_bound_, а не инвертированный log-likelihood."""
        gmm = cfg["methods"]["gmm"]
        assert gmm["native_objective"] == "lower_bound_per_sample"
        assert "lower_bound_" in gmm["native_objective_definition"]
        assert "log_likelihood_total" in gmm["diagnostics"]
        assert "lower_bound_per_sample" in gmm["diagnostics"]


# ---------------------------------------------------------------------------
# противоречие 2: пустая hard-компонента GMM
# ---------------------------------------------------------------------------

class TestEmptyGmmComponent:
    def test_policy_is_blocking(self, cfg):
        gmm = cfg["methods"]["gmm"]
        assert gmm["empty_component_policy"] == "stop_blocked"
        assert "gmm" in cfg["methods"]["shared"]["exact_k_runtime_gate"]

    def test_degeneracy_check_no_longer_covers_it(self, cfg):
        """Прежняя редакция объявляла пустую компоненту WARN и противоречила политике."""
        check = cfg["checks"]["gmm_degeneracy"]
        assert check["blocked"] is None
        assert "без точек" not in check["warn"]["rule"]
        assert "без назначенных точек" not in check["statistic"]
        assert "ковариац" in check["statistic"]
        assert check["pass"]["rule"] == "min_cov_excess > reg_covar"

    def test_exact_k_owns_the_blocked_status(self, cfg):
        check = cfg["checks"]["exact_k"]
        assert check["warn"] is None
        assert check["blocked"]["rule"] == "n_clusters != k"
        assert "gmm_empty_component" in check

    def test_blocked_scope_is_the_whole_pair(self, cfg):
        """Контракт требует все 20 прогонов, поэтому блокируется пара, а не сид."""
        scope = cfg["methods"]["gmm"]["empty_component_scope"]
        assert "(gmm, K)" in scope
        assert "20" in scope
        assert "запрещено" in scope

    def test_convergence_stays_warn(self, cfg):
        check = cfg["checks"]["gmm_convergence"]
        assert check["blocked"] is None
        assert check["warn"] is not None


# ---------------------------------------------------------------------------
# противоречие 3: контракт входа
# ---------------------------------------------------------------------------

class TestInputContracts:
    def test_contracts_are_declared(self, cfg):
        contracts = cfg["methods"]["shared"]["input_contracts"]
        assert set(contracts) == {"d_abs", "E", "k_abs"}
        assert contracts["E"]["applies_to"] == ["kmeans", "gmm"]
        assert contracts["E"]["dtype"] == "float64"

    def test_coordinate_methods_read_e(self, cfg):
        for name in cfg["methods"]["shared"]["input_contracts"]["E"]["applies_to"]:
            assert cfg["methods"][name]["input"] == "E"

    def test_check_matrix_rejects_coordinates(self):
        """Ровно поэтому координатам нужен отдельный валидатор, а не check_matrix."""
        fids = ("a", "b", "c")
        rectangular = np.zeros((3, 2), dtype=np.float64)
        with pytest.raises(partitions.PartitionError):
            partitions.check_matrix(rectangular, fids)

        negative = np.array([[0.0, -1.0, 2.0],
                             [-1.0, 0.0, 1.0],
                             [2.0, 1.0, 0.0]], dtype=np.float64)
        with pytest.raises(partitions.PartitionError):
            partitions.check_matrix(negative, fids)

        nonzero_diagonal = np.ones((3, 3), dtype=np.float64)
        with pytest.raises(partitions.PartitionError):
            partitions.check_matrix(nonzero_diagonal, fids)

    def test_k_abs_needed_its_own_validator(self, cfg):
        """Матрица сходства с единичной диагональю под check_matrix тоже не проходит.

        S3.5 зафиксировала этот пробел как задачу S5; S4.5 его закрыла отдельным
        контрактом. Тест проверяет исходную причину — непригодность `check_matrix` —
        и то, что контракт стал объектом, а не остался текстовой заметкой. Требовать
        вечной незакрытости пробела он не имеет права.
        """
        contract = cfg["methods"]["shared"]["input_contracts"]["k_abs"]
        assert isinstance(contract, dict)
        assert contract["applies_to"] == ["spectral", "affinity_propagation"]

        unit_diagonal = np.array([[1.0, 0.4, 0.1],
                                  [0.4, 1.0, 0.2],
                                  [0.1, 0.2, 1.0]], dtype=np.float64)
        with pytest.raises(partitions.PartitionError):
            partitions.check_matrix(unit_diagonal, ("a", "b", "c"))
        assert partitions.check_similarity_matrix(unit_diagonal,
                                                  ("a", "b", "c")) is unit_diagonal


# ---------------------------------------------------------------------------
# posterior GMM
# ---------------------------------------------------------------------------

class TestGmmPosterior:
    def test_artifact_exists(self, cfg):
        table = cfg["tables"]["gmm_posteriors"]
        assert table["columns"] == ["run_id", "k", "seed", "fid", "cluster_id", "probability"]
        assert "gmm_posteriors.parquet" in cfg["outputs"]["run_files"]

    def test_posterior_contract(self, cfg):
        posterior = cfg["methods"]["gmm"]["posterior"]
        assert posterior["entropy_units"] == "nats"
        assert "0*log(0) = 0" in posterior["entropy_formula"]
        assert "канонич" in posterior["component_ids"]
        assert "membership_prob" in posterior

    def test_hard_labels_of_all_seeds_are_still_stored(self, cfg):
        """Полный posterior — только у канонического прогона, labels — у всех сидов."""
        assert cfg["methods"]["gmm"]["posterior"]["stored_for"] == "только канонический прогон"
        assert "seed" in cfg["tables"]["partition_labels"]["columns"]


# ---------------------------------------------------------------------------
# остальные закрытые вопросы
# ---------------------------------------------------------------------------

class TestClosedNumbers:
    def test_q8_pnl_reference(self, cfg):
        reference = cfg["reference_controls"]["equal_rank_full_k347"]
        assert reference["net_pnl"] == 0.8127966302220127
        assert "0.8712139903778735" in reference["note"]
        assert cfg["provenance"]["reference_controls.equal_rank_full_k347.net_pnl"][
            "source"] == "protocol"

    def test_q12_first_medoid_matches_implementation(self, cfg):
        params = cfg["methods"]["kmedoids"]["params"]
        assert params["first_medoid"] == "uniform_over_fid_sorted_candidates"
        assert cfg["provenance"]["methods.kmedoids.params.first_medoid"]["source"] == "protocol"
        source = inspect.getsource(kmedoids.initial_medoids)
        assert "rng.integers(n_points)" in source

    def test_q3_hdbscan_stays_on_sklearn(self, cfg):
        hdbscan = cfg["discovery"]["hdbscan"]
        assert hdbscan["impl"] == "sklearn.cluster.HDBSCAN"
        assert hdbscan["persistence_na_reason"] in cfg["metrics"]["na_reasons"]

    def test_q4_trade_definition_and_gates(self, cfg):
        book = cfg["book"]
        definition = book["trade_definition"]
        assert "одного знака" in definition["episode"]
        assert "не закрывает" in definition["resize"]
        assert "не начисляется" in definition["window_edge"]
        assert book["external_code_policy"] == "боевой симулятор не менять"
        gates = definition["gates"]
        assert "book_net_daily_max_abs_delta" in gates["sum_contributions_vs_daily_net"]
        assert "book_scalar_rel_tol" in gates["n0_parity"]
        assert cfg["tolerances"]["book_net_daily_max_abs_delta"] == 1e-12
        assert cfg["tolerances"]["book_scalar_rel_tol"] == 1e-09

    def test_q5_and_q11_thresholds_unchanged(self, cfg):
        assert cfg["tolerances"]["struct_control_rel_tol"] == 1e-06
        assert cfg["checks"]["corr_symmetry"]["warn"]["value"] == 1e-12
        assert cfg["checks"]["embedding_row_norm"]["warn"]["value"] == 1e-08
        assert cfg["checks"]["embedding_negative_mass"]["warn"]["value"] == 1e-10

    def test_q6_remaining_numbers(self, cfg):
        tolerances = cfg["tolerances"]
        assert tolerances["rankic_daily_max_abs_delta"] == 1e-10
        assert tolerances["mean_rankic_max_abs_delta"] == 1e-10
        assert tolerances["cross_platform"] == {
            "labels_ari_min": 0.99,
            "structural_abs_tol": 1e-06,
            "mean_rankic_abs_tol": 1e-08,
            "book_scalar_rel_tol": 1e-06,
        }

    def test_frozen_stamp_moved_on_but_the_decisions_stand(self, cfg):
        """Штамп принадлежит последней сессии, менявшей контракт, — теперь S7.

        Решения самой S3.5 проверяют остальные тесты этого файла: они не зависят от
        того, какая сессия правила контракт последней.
        """
        assert cfg["frozen_by_session"] == "S7"
        assert cfg["schema_version"] == "1.5.0"
        assert "S5.5" in cfg["frozen_note"]
