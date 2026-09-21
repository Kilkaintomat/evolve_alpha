"""Контракт сессии S4.5: перенос решения Q14 в machine-readable источник.

Назначение: зафиксировать пакет решений пользователя перед S5 — отдельный контракт
            k_abs, единственность прогона при objective_direction = none, владельца
            гейта equal_rank_parity и замороженные edge cases трёх методов S5.
Входы:      config.json, схемы, документы каталога, модули пакета clasters.
Выходы:     assertions pytest; данные проекта не читаются, кластеризация не считается.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.12, §3.5, §5.11 и §7.3 (S4.5).
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from clasters import (affinity_propagation, average, config as config_mod, discovery,
                      hdbscan, partitions, spectral)

Q14_KEYS = (
    "methods.shared.input_contracts.k_abs",
    "methods.shared.canonical_selection_none",
    "methods.spectral.convergence",
    "methods.spectral.exact_k_guarantee",
    "checks.equal_rank_parity.owner",
    "discovery.shared",
    "discovery.hdbscan.params.copy",
    "discovery.affinity_propagation.preference_formula",
    "discovery.affinity_propagation.params.copy",
    "discovery.affinity_propagation.convergence_rule",
    "discovery.affinity_propagation.persistence_na_reason",
)


# ---------------------------------------------------------------------------
# штамп заморозки и решение Q14
# ---------------------------------------------------------------------------

class TestFreeze:
    def test_schema_version_and_stamp(self, cfg):
        assert cfg["schema_version"] == "1.5.0"
        assert cfg["frozen_by_session"] == "S7"
        assert cfg["frozen_at"] == "2026-09-04"

    def test_config_still_validates(self, cfg):
        assert config_mod.validate_config(cfg) == []

    def test_s4_5_questions_stay_closed(self, cfg):
        assert "Q14" not in {question["id"] for question in cfg["open_questions"]}

    def test_q14_is_in_the_register(self, cfg):
        decision = {d["id"]: d for d in cfg["decisions"]}["Q14"]
        assert decision["decided_by"] == "пользователь"
        assert decision["decided_at"] == "2026-09-04"
        assert "k_abs" in decision["consequences"]

    def test_decision_ids_stay_unique(self, cfg):
        ids = [d["id"] for d in cfg["decisions"]]
        assert len(ids) == len(set(ids)), ids

    def test_every_new_rule_has_provenance(self, cfg):
        for key in Q14_KEYS:
            meta = cfg["provenance"].get(key)
            assert meta is not None, key
            assert meta["source"] == "protocol", key
            assert meta.get("question") == "Q14", key
            assert meta["decided_at"] == "2026-09-04", key

    def test_no_agent_default_appeared(self, cfg):
        assert {key for key, meta in cfg["provenance"].items()
                if meta["source"] == "agent_default"} == set()


# ---------------------------------------------------------------------------
# контракт k_abs
# ---------------------------------------------------------------------------

class TestSimilarityContract:
    def test_three_inputs_have_three_contracts(self, cfg):
        contracts = cfg["methods"]["shared"]["input_contracts"]
        assert set(contracts) == {"d_abs", "E", "k_abs"}
        assert isinstance(contracts["k_abs"], dict), "пробел закрыт объектом, не текстом"

    def test_contract_fields_are_frozen(self, cfg):
        contract = cfg["methods"]["shared"]["input_contracts"]["k_abs"]
        assert contract["applies_to"] == ["spectral", "affinity_propagation"]
        assert contract["dtype"] == "float64"
        assert contract["min"] == 0.0
        assert contract["max"] == 1.0
        assert contract["max_atol"] == 1e-12
        assert contract["symmetry_atol"] == 1e-12
        assert contract["diagonal"] == 1.0
        assert contract["diagonal_atol"] == 1e-12
        assert "обе оси" in contract["sorting"]

    def test_module_constants_mirror_the_contract(self, cfg):
        contract = cfg["methods"]["shared"]["input_contracts"]["k_abs"]
        assert partitions.SIMILARITY_MIN == contract["min"]
        assert partitions.SIMILARITY_MAX == contract["max"]
        assert partitions.SIMILARITY_MAX_ATOL == contract["max_atol"]
        assert partitions.SIMILARITY_SYMMETRY_ATOL == contract["symmetry_atol"]
        assert partitions.SIMILARITY_DIAGONAL == contract["diagonal"]
        assert partitions.SIMILARITY_DIAGONAL_ATOL == contract["diagonal_atol"]

    def test_validator_is_named_and_exists(self, cfg):
        contract = cfg["methods"]["shared"]["input_contracts"]["k_abs"]
        assert "check_similarity_matrix" in contract["implemented_in"]
        assert "check_similarity_inputs" in contract["implemented_in"]
        assert callable(partitions.check_similarity_matrix)
        assert callable(partitions.check_similarity_inputs)

    def test_repair_is_forbidden_by_the_contract(self, cfg):
        contract = cfg["methods"]["shared"]["input_contracts"]["k_abs"]
        assert "запрещён" in contract["repair"]
        for token in ("симметриз", "диагональ"):
            assert token in contract["repair"], token

    def test_psd_is_not_rechecked_here(self, cfg):
        contract = cfg["methods"]["shared"]["input_contracts"]["k_abs"]
        assert "embedding_negative_mass" in contract["psd"]
        assert cfg["checks"]["embedding_negative_mass"]["pass"]["rule"]

    def test_both_similarity_methods_declare_this_input(self, cfg):
        assert cfg["methods"]["spectral"]["input"] == "k_abs"
        assert cfg["discovery"]["affinity_propagation"]["input"] == "k_abs"
        assert cfg["discovery"]["hdbscan"]["input"] == "d_abs"


# ---------------------------------------------------------------------------
# детерминированное направление objective
# ---------------------------------------------------------------------------

class TestNoneDirection:
    def test_direction_is_declared_for_both_methods(self, cfg):
        rule = cfg["methods"]["shared"]["canonical_selection_none"]
        assert rule["applies_to"] == ["average", "spectral"]
        for name in rule["applies_to"]:
            assert cfg["methods"][name]["objective_direction"] == "none"

    def test_modules_use_the_explicit_path(self):
        assert average.OBJECTIVE_DIRECTION == partitions.NO_OBJECTIVE_DIRECTION
        assert spectral.OBJECTIVE_DIRECTION == partitions.NO_OBJECTIVE_DIRECTION
        assert partitions.NO_OBJECTIVE_DIRECTION in partitions.OBJECTIVE_DIRECTIONS

    def test_two_runs_are_a_contract_error(self, cfg):
        assert "ошибка контракта" in cfg["methods"]["shared"][
            "canonical_selection_none"]["violation"]

    def test_deviation_from_the_letter_of_q14_is_recorded(self, cfg):
        """Требование «objective = null» несовместимо с native_objective average."""
        rule = cfg["methods"]["shared"]["canonical_selection_none"]
        note = rule["deviation_from_q14_note"]
        assert "average" in note and "last_included_merge_height" in note
        assert cfg["methods"]["average"]["native_objective"] == "last_included_merge_height"
        assert "objective" in rule["objective_is_not_read"]


# ---------------------------------------------------------------------------
# владелец equal_rank_parity
# ---------------------------------------------------------------------------

class TestParityOwner:
    def test_owner_is_s7(self, cfg):
        check = cfg["checks"]["equal_rank_parity"]
        assert check["owner"] == "S7"
        assert check["blocking_for"] == "base_K347_equal_rank"
        assert check["non_blocking_for"] == "strong_K263_equal_rank"

    def test_tolerances_of_the_gate(self, cfg):
        band = cfg["checks"]["equal_rank_parity"]["pass"]
        assert band["score_grid_max_abs_delta"] == 1e-12
        assert band["rank_order_parity_min"] == 1.0
        assert band["rankic_daily_max_abs_delta"] == cfg["tolerances"][
            "rankic_daily_max_abs_delta"]
        assert band["mean_rankic_max_abs_delta"] == cfg["tolerances"][
            "mean_rankic_max_abs_delta"]

    def test_strong_benchmark_has_no_external_reference(self, cfg):
        control = cfg["reference_controls"]["equal_rank_strong_k263"]
        assert control["published_reference"] is None
        assert control["gate"] == "non_blocking"
        assert cfg["reference_controls"]["equal_rank_full_k347"]["gate"] == "blocking"


# ---------------------------------------------------------------------------
# edge cases discovery
# ---------------------------------------------------------------------------

class TestDiscoveryContract:
    def test_result_is_declared_and_matches_the_dataclass(self, cfg):
        shared = cfg["discovery"]["shared"]
        assert shared["result"] == "clasters.discovery.DiscoveryResult"
        fields = {field.name for field in dataclasses.fields(discovery.DiscoveryResult)}
        assert set(shared["fields"]) == fields

    def test_exact_k_does_not_apply(self, cfg):
        assert cfg["discovery"]["shared"]["exact_k_applies"] is False
        assert set(cfg["checks"]["exact_k"]["not_applicable_to"]) == {
            "hdbscan", "affinity_propagation"}

    def test_status_priority_is_frozen_and_mirrored(self, cfg):
        shared = cfg["discovery"]["shared"]
        assert shared["na_reason_priority"] == ["not_converged", "n_clustered_lt_2",
                                                "single_cluster"]
        assert list(discovery.NA_REASON_PRIORITY) == shared["na_reason_priority"]
        assert shared["status_values"] == ["PASS", "WARN"]
        assert [discovery.STATUS_PASS, discovery.STATUS_WARN] == shared["status_values"]

    def test_every_reason_is_in_the_frozen_dictionary(self, cfg):
        reasons = set(cfg["metrics"]["na_reasons"])
        assert set(discovery.NA_REASON_PRIORITY) <= reasons
        assert cfg["discovery"]["hdbscan"]["persistence_na_reason"] in reasons
        assert cfg["discovery"]["affinity_propagation"]["persistence_na_reason"] in reasons

    def test_noise_stays_a_label_not_a_cluster(self, cfg):
        assert cfg["discovery"]["hdbscan"]["noise_label"] == discovery.NOISE_LABEL
        assert "-1" in cfg["discovery"]["shared"]["label_canonicalization"]
        assert "singleton" in cfg["discovery"]["hdbscan"]["noise_policy"]

    def test_hdbscan_params_are_frozen_with_copy(self, cfg):
        params = cfg["discovery"]["hdbscan"]["params"]
        assert params["copy"] is True
        assert params["metric"] == "precomputed"
        assert params["cluster_selection_method"] == "eom"
        assert params["allow_single_cluster"] is False
        assert hdbscan.PARAMS == params
        assert hdbscan.IMPL == cfg["discovery"]["hdbscan"]["impl"] == "sklearn.cluster.HDBSCAN"

    def test_hdbscan_persistence_stays_na(self, cfg):
        spec = cfg["discovery"]["hdbscan"]
        assert spec["persistence_na_reason"] == "dependency_missing"
        assert "private" in spec["persistence_forbidden"]
        assert hdbscan.PERSISTENCE_NA_REASON == spec["persistence_na_reason"]
        assert spec["convergence_kind"] == hdbscan.CONVERGENCE_KIND == "not_applicable"

    def test_affinity_propagation_params_are_frozen_with_copy(self, cfg):
        params = cfg["discovery"]["affinity_propagation"]["params"]
        assert params["copy"] is True
        assert params["max_iter"] == 1000
        assert params["convergence_iter"] == 25
        assert params["random_state"] == 0
        assert affinity_propagation.PARAMS == params

    def test_affinity_propagation_preference_formula(self, cfg):
        spec = cfg["discovery"]["affinity_propagation"]
        assert spec["preference_formula"] == (
            "np.quantile(k_abs[~np.eye(n, dtype=bool)], q, method='linear')")
        assert "обе симметричные копии" in spec["preference_sample"]
        assert "Верхний треугольник" in spec["preference_sample"]
        assert affinity_propagation.QUANTILE_METHOD == "linear"

    def test_affinity_propagation_has_no_membership_probabilities(self, cfg):
        spec = cfg["discovery"]["affinity_propagation"]
        assert spec["membership_probabilities"] is None
        assert "не создаются" in spec["membership_probabilities_why"]

    def test_convergence_rule_is_the_implemented_one(self, cfg):
        rule = cfg["discovery"]["affinity_propagation"]["convergence_rule"]
        assert rule == ("converged = (n_iter_ < max_iter and "
                        "len(cluster_centers_indices_) > 0)")
        max_iter = int(affinity_propagation.PARAMS["max_iter"])
        assert affinity_propagation.converged_of(max_iter - 1, 3) is True
        assert affinity_propagation.converged_of(max_iter, 3) is False
        assert affinity_propagation.converged_of(1, 0) is False

    def test_grids_still_give_24_and_15_cells(self, cfg):
        assert len(hdbscan.param_cells()) == cfg["discovery"]["hdbscan"][
            "expected_param_cells"] == 24
        assert len(affinity_propagation.param_cells()) == cfg["discovery"][
            "affinity_propagation"]["expected_param_cells"] == 15


# ---------------------------------------------------------------------------
# spectral как метод основной решётки
# ---------------------------------------------------------------------------

class TestSpectralContract:
    def test_params_mirror_config(self, cfg):
        assert spectral.PARAMS == cfg["methods"]["spectral"]["params"]
        assert spectral.PARAMS["random_state"] == 0
        assert list(spectral.SEEDS) == list(cfg["methods"]["spectral"]["seeds"]) == [0]

    def test_single_run_rule_is_declared(self, cfg):
        rule = cfg["methods"]["spectral"]["single_run_rule"]
        assert "ровно один прогон" in rule
        assert "fallback" in rule

    def test_convergence_api_absence_is_recorded(self, cfg):
        assert cfg["methods"]["spectral"]["convergence"].startswith("not_applicable")
        assert spectral.CONVERGENCE_KIND == "not_applicable"

    def test_exact_k_is_a_runtime_gate(self, cfg):
        guarantee = cfg["methods"]["spectral"]["exact_k_guarantee"]
        assert guarantee.startswith("runtime_gate")
        assert "empty_cluster" in guarantee
        assert "spectral" in cfg["methods"]["shared"]["exact_k_runtime_gate"]
        assert "spectral" not in cfg["methods"]["shared"]["exact_k_by_construction"]


# ---------------------------------------------------------------------------
# устаревшие формулировки убраны, исторические записи сохранены
# ---------------------------------------------------------------------------

class TestStaleWordingRemoved:
    def test_config_no_longer_calls_the_k_abs_contract_missing(self, research_root):
        text = (research_root / "config.json").read_text(encoding="utf-8")
        assert "контракт пока не задан" not in text
        assert "вопрос Q6 ещё открыт" not in text

    def test_open_questions_file_records_q14(self, research_root):
        text = (research_root / "OPEN_QUESTIONS.md").read_text(encoding="utf-8")
        assert "Q14" in text
        assert "Контракт входа `k_abs` не задан" not in text

    def test_optional_requirements_header_is_updated(self, research_root):
        text = (research_root / "requirements-optional.txt").read_text(encoding="utf-8")
        assert "НЕ ставить без решения по Q2 и Q3" not in text
        assert "решение ещё не принято" not in text
        assert "Q2 и Q3 закрыты" in text

    def test_optional_requirements_install_nothing(self, research_root):
        """Ни одной раскомментированной строки: пакеты именно не ставятся."""
        text = (research_root / "requirements-optional.txt").read_text(encoding="utf-8")
        active = [line for line in text.splitlines()
                  if line.strip() and not line.lstrip().startswith("#")]
        assert active == []

    def test_history_of_partial_decisions_is_not_rewritten(self, cfg):
        """Записи о том, что вопрос был открыт на свою дату, остаются как были."""
        register = {d["id"]: d for d in cfg["decisions"]}
        assert "Q6-partial" in register and "Q8-partial" in register
        assert register["Q8-partial"]["decided_at"] == "2026-09-03"
        assert "остаётся открытым" in register["Q8-partial"]["consequences"]
        assert register["Q8"]["decision"] == "0.8127966302220127"


# ---------------------------------------------------------------------------
# валидатор ведёт себя ровно по контракту
# ---------------------------------------------------------------------------

class TestValidatorMatchesTheContract:
    FIDS = ("aa", "bb", "cc")

    def matrix(self) -> np.ndarray:
        return np.array([[1.0, 0.4, 0.1],
                         [0.4, 1.0, 0.2],
                         [0.1, 0.2, 1.0]], dtype=np.float64)

    def test_valid_matrix_passes(self):
        matrix = self.matrix()
        assert partitions.check_similarity_matrix(matrix, self.FIDS) is matrix

    def test_distance_validator_rejects_similarity(self):
        with pytest.raises(partitions.PartitionError):
            partitions.check_matrix(self.matrix(), self.FIDS)

    def test_similarity_validator_rejects_distance(self):
        distance = 1.0 - np.abs(self.matrix())
        with pytest.raises(partitions.PartitionError, match="диагональ"):
            partitions.check_similarity_matrix(distance, self.FIDS)
