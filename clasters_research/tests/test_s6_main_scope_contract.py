"""Contract and synthetic tests for the time-limited main S6 contour.

These tests do not read project parquet data.  They protect only the paths selected
by the user: prepare-ari-data plus average/spectral/kmeans/gmm.  Real calculations
remain user-only under AGENT_PLAN.md section 2.11.
"""
from __future__ import annotations

import copy
from pathlib import Path

import numpy as np
import pytest

from clasters import config as config_mod, data, paths, s2, s6_ari_cache, s6_metrics


class TestExecutionScope:
    def test_only_selected_main_algorithms_are_enabled(self, cfg):
        scope = cfg["execution_scope"]
        assert scope["enabled_main_algorithms"] == ["average", "spectral", "kmeans", "gmm"]
        assert scope["deferred_main_algorithms"] == ["kmedoids"]
        assert scope["discovery_enabled"] is False

    def test_deferred_work_is_machine_visible(self, cfg):
        assert {question["id"] for question in cfg["open_questions"]} == {"Q16", "Q17"}


class TestLevelOneScopes:
    def test_representative_metrics_belong_to_s7_pct_rank(self, cfg):
        level1 = cfg["metrics"]["level1"]
        assert level1["partition_scope"]["owner"] == "S6"
        representative = level1["representative_scope"]
        assert representative["owner"] == "S7"
        assert representative["space"] == "centered_cross_sectional_pct_rank"
        assert set(representative["fields"]) == {
            "effective_rank", "mean_abs_offdiag_corr", "p90_abs_offdiag_corr",
        }

    def test_partition_table_has_no_representative_metrics(self, cfg):
        columns = set(cfg["tables"]["partition_metrics"]["columns"])
        assert not columns & {
            "effective_rank", "mean_abs_offdiag_corr", "p90_abs_offdiag_corr",
        }
        assert {"ari_data_n_valid", "ari_data_n_total"} <= columns


class TestAriContract:
    def test_every_fixed_s6_check_name_is_registered(self, cfg):
        assert set(s6_metrics.S6_FIXED_CHECK_NAMES) <= set(cfg["checks"])

    def test_ari_manifest_schema_is_registered(self):
        assert "ari_data_manifest" in config_mod.SCHEMAS

    def test_every_cache_check_name_is_registered(self, cfg):
        assert set(s6_ari_cache.S6_ARI_CACHE_CHECK_NAMES) <= set(cfg["checks"])

    def test_cache_evaluator_emits_each_registered_name_once(self, cfg):
        repeat = cfg["bootstrap"]["ari_data"]["n_repeat"]
        n_points = cfg["similarity"]["n_points"]
        n_dates = cfg["windows"]["fit"]["expected_bars"]
        checks = s6_ari_cache.evaluate_checks(
            cfg,
            np.repeat(np.eye(n_points)[None, :, :], repeat, axis=0),
            np.tile(np.arange(n_dates, dtype=np.int64), (repeat, 1)),
        )
        assert tuple(item["name"] for item in checks) == \
            s6_ari_cache.S6_ARI_CACHE_CHECK_NAMES

    def test_repeat_rows_are_identifiable_and_typed(self, cfg):
        table = cfg["tables"]["ari_repeats"]
        assert table["ari_family_values"] == ["seed", "data"]
        assert {"partition_id", "ari_family", "n_compared", "na_reason"} <= set(
            table["columns"]
        )

    def test_blocked_policies_are_frozen(self, cfg):
        spec = cfg["bootstrap"]["ari_data"]
        assert "ari=null" in spec["blocked_replica_policy"]["row"]
        assert spec["blocked_reference_policy"]["na_reason"] == "blocked_reference"

    def test_semantic_validation_rejects_missing_valid_count(self, cfg):
        broken = copy.deepcopy(cfg)
        broken["tables"]["partition_metrics"]["columns"].remove("ari_data_n_valid")
        assert config_mod.semantic_errors(broken)


class TestS2ChecksAndEnvironment:
    def _valid_environment(self, monkeypatch, cfg):
        monkeypatch.setattr(s2.sys, "prefix", str(paths.REPO_ROOT / cfg["environment"]["venv"]["path"]))
        for name, value in cfg["environment"]["threads"].items():
            monkeypatch.setenv(name, value)
        monkeypatch.setenv("ALPHA_PARTITION", cfg["environment"]["alpha_vars"]["ALPHA_PARTITION"])
        monkeypatch.setenv(
            "ALPHA_PANEL_DIR",
            str(paths.REPO_ROOT / cfg["environment"]["alpha_vars"]["ALPHA_PANEL_DIR"]),
        )

    def test_every_s2_emitted_name_exists_in_config(self, cfg):
        assert set(s2.S2_CHECK_NAMES) <= set(cfg["checks"])

    def test_wrong_partition_is_blocked_before_io(self, monkeypatch, cfg):
        self._valid_environment(monkeypatch, cfg)
        monkeypatch.setenv("ALPHA_PARTITION", "test")
        with pytest.raises(data.DataContractError, match="ALPHA_PARTITION"):
            s2.validate_process_environment(cfg)

    def test_wrong_panel_is_blocked_before_io(self, monkeypatch, cfg):
        self._valid_environment(monkeypatch, cfg)
        monkeypatch.setenv("ALPHA_PANEL_DIR", str(Path("data/panel")))
        with pytest.raises(data.DataContractError, match="ALPHA_PANEL_DIR"):
            s2.validate_process_environment(cfg)


class TestAriDataCacheMath:
    def test_sufficient_statistics_match_materialized_resamples(self):
        normalized = np.array([
            [1.0, 2.0, 4.0, 3.0, 2.0, 5.0, 0.0, 1.0, 3.0, 2.0, 4.0, 6.0],
            [2.0, 0.0, 1.0, 4.0, 3.0, 1.0, 5.0, 2.0, 2.0, 5.0, 1.0, 0.0],
            [0.0, 1.0, 2.0, 5.0, 4.0, 3.0, 1.0, 6.0, 3.0, 0.0, 2.0, 4.0],
        ], dtype=np.float64)
        date_index = np.array([[0, 1, 2], [2, 2, 0]], dtype=np.int64)
        actual = s6_ari_cache.bootstrap_correlations(
            normalized, n_dates=3, n_secids=4, date_index=date_index, date_chunk=2,
        )
        cube = normalized.reshape(3, 3, 4)
        expected = np.stack([
            np.corrcoef(cube[:, indices, :].reshape(3, -1))
            for indices in date_index
        ])
        assert np.allclose(actual, expected, atol=1e-12, rtol=1e-12)

    def test_cache_key_changes_with_bootstrap_contract(self, cfg):
        first = s6_ari_cache.ari_data_cache_key(
            cfg, geometry_cache_key="a" * 24, fit_dates_sha256="b" * 64,
        )
        changed = copy.deepcopy(cfg)
        changed["bootstrap"]["ari_data"]["seed"] += 1
        second = s6_ari_cache.ari_data_cache_key(
            changed, geometry_cache_key="a" * 24, fit_dates_sha256="b" * 64,
        )
        assert first != second

    def test_synthetic_geometry_is_internally_consistent(self, synthetic_geometry):
        built = synthetic_geometry((3, 2))
        embedding = built["embedding"]
        squared = np.square(embedding).sum(axis=1)
        distances = squared[:, None] + squared[None, :] - 2.0 * embedding @ embedding.T
        assert np.allclose(distances, 2.0 - 2.0 * built["k_abs"], atol=1e-12)
