"""Реестр армов — единственный источник гиперпараметров исследовательских контуров.

Тесты держат три вещи:

  * эталонные значения закреплены буквально — молчаливый дрейф падает здесь;
  * замороженный манифест `research/walkforward/manifests/model_specs.json`
    (его sha записан в `manifests/experiment.json`) совпадает с реестром;
  * расхождение линии exp33 перечислено явно и не растёт незаметно.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from factor_lab import arms

REPO = Path(__file__).resolve().parents[1]

# Эталон: набор, на котором посчитаны контуры features_k и walkforward.
# Значения выписаны буквально, а не импортированы, — тест обязан ловить правку реестра.
REFERENCE = {
    "ridge": {"alpha": 1.0, "fit_intercept": False},
    "elasticnet": {"alpha": 1e-3, "l1_ratio": 0.5, "fit_intercept": False, "max_iter": 2000},
    "logreg": {"C": 1.0, "penalty": "l2", "solver": "lbfgs",
               "max_iter": 1000, "fit_intercept": False},
    "lightgbm": {"objective": "regression", "num_leaves": 15, "learning_rate": 0.05,
                 "n_estimators": 100, "reg_alpha": 1.0, "reg_lambda": 5.0,
                 "min_child_samples": 30, "subsample": 0.8, "colsample_bytree": 0.8,
                 "verbose": -1},
    "xgboost": {"objective": "reg:squarederror", "max_depth": 3, "learning_rate": 0.05,
                "n_estimators": 200, "reg_alpha": 1.0, "reg_lambda": 5.0,
                "min_child_weight": 30, "subsample": 0.8, "colsample_bytree": 0.8,
                "verbosity": 0},
    "catboost": {"loss_function": "RMSE", "iterations": 200, "depth": 4,
                 "learning_rate": 0.05, "l2_leaf_reg": 5.0, "verbose": 0,
                 "allow_writing_files": False},
    "lambdarank": {"objective": "lambdarank", "num_leaves": 15, "learning_rate": 0.05,
                   "n_estimators": 100, "reg_alpha": 1.0, "reg_lambda": 5.0,
                   "min_child_samples": 30, "verbose": -1},
    "yetirank": {"loss_function": "YetiRank", "iterations": 200, "depth": 4,
                 "learning_rate": 0.05, "l2_leaf_reg": 5.0, "verbose": 0,
                 "allow_writing_files": False},
}


class TestReference:
    @pytest.mark.parametrize("name", sorted(REFERENCE))
    def test_params_match_reference(self, name):
        assert arms.ARMS[name]["params"] == REFERENCE[name]

    def test_roster_is_complete(self):
        assert set(arms.ARM_NAMES) == set(REFERENCE) | {"equal_rank", "ic_blend"}

    def test_no_fit_arms_carry_no_params(self):
        for name in ("equal_rank", "ic_blend"):
            assert arms.ARMS[name]["params"] == {}
            assert arms.kind(name) == "no_fit"


class TestSeedAndThreads:
    """Сид и потоки — параметры вызова; ключ зависит от библиотеки."""

    def test_lightgbm_keys(self):
        got = arms.params("lightgbm", seed=7, n_jobs=4)
        assert got["random_state"] == 7 and got["n_jobs"] == 4

    def test_catboost_keys(self):
        got = arms.params("catboost", seed=7, n_jobs=4)
        assert got["random_seed"] == 7 and got["thread_count"] == 4

    def test_sklearn_arms_take_no_seed(self):
        assert "random_state" not in arms.params("ridge", seed=7)
        assert "n_jobs" not in arms.params("ridge", n_jobs=4)

    def test_defaults_are_single_threaded_seed_zero(self):
        assert arms.params("lightgbm")["random_state"] == 0
        assert arms.params("lightgbm")["n_jobs"] == 1

    def test_params_are_copies(self):
        arms.params("lightgbm")["num_leaves"] = 999
        assert arms.ARMS["lightgbm"]["params"]["num_leaves"] == 15


class TestCombinerDialect:
    """`Combiner` говорит `n_estimators`/`min_child_samples` вместо родных ключей."""

    def test_catboost_iterations_becomes_n_estimators(self):
        got = arms.params_for_combiner("catboost")
        assert got["n_estimators"] == 200 and "iterations" not in got

    def test_xgboost_keeps_native_n_estimators(self):
        assert arms.params_for_combiner("xgboost")["n_estimators"] == 200

    def test_seed_survives_translation(self):
        assert arms.params_for_combiner("yetirank", seed=5)["random_seed"] == 5


class TestFrozenWalkforwardManifest:
    """Замороженный манифест walk-forward обязан совпадать с реестром."""

    SPECS = REPO / "research" / "walkforward" / "manifests" / "model_specs.json"

    @pytest.mark.parametrize("name", sorted(REFERENCE))
    def test_manifest_matches_registry(self, name):
        if not self.SPECS.is_file():
            pytest.skip("манифест walk-forward недоступен")
        frozen = json.loads(self.SPECS.read_text())["models"][name]["params"]
        ours = arms.params(name, seed=0, n_jobs=1)
        assert ours == frozen, f"арм {name}: реестр разошёлся с замороженным манифестом"


class TestExp33Unified:
    """После поправки А-2 exp33 берёт гиперпараметры из реестра, а не из своей копии."""

    @staticmethod
    def _exp33():
        import sys
        sys.path.insert(0, str(REPO / "scripts"))
        import exp33_feature_sets as fs
        return fs

    @pytest.mark.parametrize("name", sorted(REFERENCE))
    def test_exp33_params_come_from_the_registry(self, name):
        fs = self._exp33()
        assert fs.ARMS[name]["params"] == arms.params_for_combiner(name)

    def test_exp33_roster_matches_the_registry(self):
        assert set(self._exp33().ARM_NAMES) == set(arms.ARM_NAMES)

    def test_exp33_keeps_its_own_metadata(self):
        """Роль арма и способ считать вклад фичи — поля exp33, реестр их не знает."""
        fs = self._exp33()
        assert fs.ARMS["equal_rank"]["influence"] == "sign_over_k"
        assert fs.ARMS["catboost"]["influence"] == "pvc"


class TestArchivedExp33:
    """Опубликованные артефакты exp33 посчитаны до унификации — это надо помнить."""

    ARCHIVED = REPO / "experiments" / "exp33_feature_pruning" / "arms.json"

    def test_divergence_record_names_three_arms(self):
        assert set(arms.ARCHIVED_EXP33_DIVERGENCE) == {"lightgbm", "catboost", "yetirank"}

    def test_recorded_values_really_differ_from_the_reference(self):
        for name, overrides in arms.ARCHIVED_EXP33_DIVERGENCE.items():
            canonical = arms.ARMS[name]["params"]
            for key, value in overrides.items():
                assert canonical.get(key) != value, (
                    f"{name}.{key}: расхождение исчезло — уберите его из записи")

    def test_archived_artifact_is_either_stale_or_recomputed(self):
        """Артефакт на диске либо ещё старый — ровно на записанное расхождение, — либо пересчитан.

        Сравниваются только ключи, которые артефакт задавал явно: там, где он ключ не
        ставил, модель собирал `Combiner` своим умолчанием, и оно совпадало с эталоном.
        """
        if not self.ARCHIVED.is_file():
            pytest.skip("артефакт exp33 недоступен")
        archived = json.loads(self.ARCHIVED.read_text())["arms"]
        stale = {}
        for name in arms.ARM_NAMES:
            want = arms.params_for_combiner(name)
            got = archived[name]["params"]
            differing = {k: (got[k], want[k]) for k in set(got) & set(want) if got[k] != want[k]}
            if differing:
                stale[name] = differing
        if not stale:
            return  # артефакт пересчитан на эталоне
        assert set(stale) == set(arms.ARCHIVED_EXP33_DIVERGENCE), (
            f"артефакт разошёлся с реестром не так, как записано: {stale}")

    def test_archived_extras_are_only_the_inert_random_state(self):
        """Лишние ключи артефакта не меняют модель: sklearn игнорирует random_state
        у Ridge/ElasticNet с решателями по умолчанию."""
        if not self.ARCHIVED.is_file():
            pytest.skip("артефакт exp33 недоступен")
        archived = json.loads(self.ARCHIVED.read_text())["arms"]
        for name in arms.ARM_NAMES:
            extras = set(archived[name]["params"]) - set(arms.params_for_combiner(name))
            assert extras <= {"random_state"}, f"{name}: неожиданные лишние ключи {extras}"
