"""Тесты exp33: общие статистические функции, наборы фич и детерминизм армов.

Проверяется дисциплина, а не качество моделей: перенесённые из ноутбука функции не
поменяли поведение, блочные индексы общие и воспроизводимые, наборы `random-K`
вложены и восстанавливаются из сохранённой перестановки (§15), состав манифеста
совпадает с §9, а замороженные конфигурации §6 дают побитово один и тот же скор
при повторном обучении и не уходят в фолбэк.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import exp33_feature_sets as fs  # noqa: E402
import exp33_internals as internals  # noqa: E402
import exp33_run as run  # noqa: E402
from factor_portfolio.combiner import Combiner  # noqa: E402
from factor_research import exp_stats  # noqa: E402


# ---------------------------------------------------------------------------
# общие статистические функции
# ---------------------------------------------------------------------------

class TestExpStats:
    def test_block_index_matrix_matches_notebook_construction(self):
        """Матрица индексов повторяет построчный розыгрыш ноутбука."""
        n, block, n_boot, seed = 97, 20, 50, 33001
        idx = exp_stats.block_index_matrix(n, block=block, n_boot=n_boot, seed=seed)
        rng = np.random.default_rng(seed)
        starts = rng.integers(0, n - block + 1, size=(n_boot, math.ceil(n / block)))
        offsets = np.arange(block)
        expected = np.vstack([(row[:, None] + offsets).ravel()[:n] for row in starts])
        assert idx.shape == (n_boot, n)
        assert np.array_equal(idx, expected)

    def test_block_index_matrix_is_deterministic(self):
        a = exp_stats.block_index_matrix(120, block=20, n_boot=10, seed=7)
        b = exp_stats.block_index_matrix(120, block=20, n_boot=10, seed=7)
        assert np.array_equal(a, b)

    def test_block_bootstrap_mean_brackets_a_clear_positive_shift(self):
        rng = np.random.default_rng(0)
        x = rng.normal(0.5, 0.1, 508)
        idx = exp_stats.block_index_matrix(508, block=20, n_boot=500, seed=33001)
        out = exp_stats.block_bootstrap_mean(x, idx)
        assert out["ci95_low"] > 0 and out["ci95_high"] > out["ci95_low"]
        assert out["mean"] == pytest.approx(float(x.mean()))
        assert out["n_days"] == 508

    def test_null_p_is_large_for_a_zero_mean_series(self):
        rng = np.random.default_rng(1)
        idx = exp_stats.block_index_matrix(508, block=20, n_boot=500, seed=33001)
        assert exp_stats.block_bootstrap_null_p(rng.normal(0, 1, 508), idx) > 0.05

    def test_null_p_is_small_for_a_strong_shift(self):
        rng = np.random.default_rng(2)
        idx = exp_stats.block_index_matrix(508, block=20, n_boot=500, seed=33001)
        assert exp_stats.block_bootstrap_null_p(rng.normal(1.0, 0.1, 508), idx) < 0.01

    def test_daily_rankic_needs_six_names(self):
        """Порог ноутбука: бар с пятью именами даёт NaN, с шестью — число."""
        dates = pd.to_datetime(["2023-01-03", "2023-01-04"])
        cols = list("abcdef")
        score = pd.DataFrame([[1, 2, 3, 4, 5, np.nan], [1, 2, 3, 4, 5, 6]],
                             index=dates, columns=cols, dtype=float)
        target = pd.DataFrame([[1, 2, 3, 4, 5, np.nan], [1, 2, 3, 4, 5, 6]],
                              index=dates, columns=cols, dtype=float)
        out = exp_stats.daily_rankic(score, target, dates)
        assert np.isnan(out.iloc[0])
        assert out.iloc[1] == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# наборы фич
# ---------------------------------------------------------------------------

class TestFeatureSets:
    def test_permutation_is_reproducible_and_complete(self):
        perm = fs.permutation(17, 347)
        assert sorted(perm) == list(range(347))
        assert perm == fs.permutation(17, 347)

    def test_random_sets_are_nested_within_a_seed(self):
        fids = [f"f{i:03d}" for i in range(347)]
        perm = fs.permutation(3, len(fids))
        sets = {k: fs.random_set(fids, perm, k) for k in fs.K_LEVELS}
        for small, large in zip(sorted(fs.K_LEVELS), sorted(fs.K_LEVELS)[1:]):
            assert set(sets[small]) <= set(sets[large])

    def test_random_30_is_the_first_30_of_the_saved_permutation(self):
        """§15: иначе прогон невалиден."""
        fids = [f"f{i:03d}" for i in range(347)]
        perm = fs.permutation(0, len(fids))
        assert fs.random_set(fids, perm, 30) == [fids[i] for i in perm[:30]]

    def test_primary_manifest_has_the_counts_of_section_9(self):
        fids = [f"f{i:03d}" for i in range(347)]
        stats = {fid: {"abs_icir": i, "sharpe_b2": -i, "calmar_b2": i % 7}
                 for i, fid in enumerate(fids)}
        records, perms = fs.primary_sets(fids, stats)
        rules = pd.Series([r["rule"] for r in records]).value_counts()
        assert rules["random"] == 679
        assert sum(rules[r] for r in fs.SELECTORS) == 21
        assert rules["full"] == 1
        assert len(records) == 701
        assert len(perms) == fs.PRIMARY_SEEDS
        assert len({r["set_id"] for r in records}) == 701

    def test_selector_order_breaks_ties_by_fid(self):
        stats = {"bbb": {"abs_icir": 1.0}, "aaa": {"abs_icir": 1.0}, "ccc": {"abs_icir": 2.0}}
        assert fs.selector_order(stats, "icir") == ["ccc", "aaa", "bbb"]

    def test_set_id_scheme(self):
        assert fs.set_id("random", 30, 7) == "random_K30_s007"
        assert fs.set_id("icir", 30) == "icir_K30"
        assert fs.set_id("full", 347) == "full_K347"

    def test_arms_manifest_covers_the_ten_frozen_arms(self):
        arms = fs.build_arms()
        assert len(arms["arms"]) == 10
        assert arms["book"] == {"name": "B2", "top_k": 3, "n_drop": 2, "fee_bps": 3.0,
                                "window": [fs.VAL_START, fs.VAL_END]}
        assert arms["model_seed"] == 0 and arms["recency_halflife"] == 252
        # поля, которые combiner.py проставляет сам, в params не дублируются:
        # иначе обучение падает с дублирующимся именованным аргументом
        assert "fit_intercept" not in arms["arms"]["ridge"]["params"]
        assert "max_iter" not in arms["arms"]["elasticnet"]["params"]


# ---------------------------------------------------------------------------
# план стадий и журнал
# ---------------------------------------------------------------------------

def _fake_sets():
    sets = {fs.set_id("full", fs.K_FULL): {"rule": "full", "K": fs.K_FULL, "seed": None}}
    for k in fs.K_LEVELS:
        for rule in fs.SELECTORS + ("importance",):
            sets[fs.set_id(rule, k)] = {"rule": rule, "K": k, "seed": None}
        for seed in range(fs.PRIMARY_SEEDS if k == fs.PRIMARY_K else fs.CURVE_SEEDS):
            sets[fs.set_id("random", k, seed)] = {"rule": "random", "K": k, "seed": seed}
    return sets


class TestPlan:
    def test_atom_counts_match_section_10(self):
        sets = _fake_sets()
        counts = {name: len(run.plan(name, sets)) for name in ("z1", "z2", "z3", "z4", "z5")}
        assert counts["z1"] == 11          # десять армов плюс повтор LightGBM
        assert counts["z2"] == 700
        assert counts["z3"] == 70
        assert counts["z4"] == 270
        assert counts["z5"] == 21
        # 1064 уникальных атома: повтор LightGBM и семь equal_rank x icir-K не новые
        assert 10 + 700 + (70 - 7) + 270 + 21 == 1064

    def test_z3_reuses_the_equal_rank_icir_atoms_of_z2(self):
        sets = _fake_sets()
        z2 = set(run.plan("z2", sets))
        z3 = set(run.plan("z3", sets))
        shared = z2 & z3
        assert shared == {("equal_rank", fs.set_id("icir", k)) for k in fs.K_LEVELS}

    def test_importance_hash_only_binds_importance_atoms(self):
        """§20: появление importance-хеша не инвалидирует З-1…З-4."""
        want = {"panel": "p", "library": "l", "primary_sets_sha256": "a",
                "importance_sets_sha256": "new", "arms_sha256": "b",
                "protocol_sha256": "c", "eval_protocol": "e"}
        rec = {"fp": {**want, "importance_sets_sha256": None}}
        assert run.fp_matches(rec, want, importance=False)
        assert not run.fp_matches(rec, want, importance=True)

    def test_cost_model_of_section_10(self):
        table = {"equal_rank": 11.0}
        assert run.predict_seconds("equal_rank", 347, table) == pytest.approx(11.0)
        assert run.predict_seconds("equal_rank", 0, table) == pytest.approx(3.3)


# ---------------------------------------------------------------------------
# армы: детерминизм, отсутствие фолбэка, векторы влияния
# ---------------------------------------------------------------------------

def _synthetic_xy(n_bars: int = 120, n_names: int = 20, n_feat: int = 6):
    rng = np.random.default_rng(0)
    bars = pd.date_range("2020-01-01", periods=n_bars, freq="B")
    names = [f"S{i:02d}" for i in range(n_names)]
    index = pd.MultiIndex.from_product([bars, names], names=["begin", "secid"])
    x = pd.DataFrame(rng.normal(size=(len(index), n_feat)), index=index,
                     columns=[f"f{i}" for i in range(n_feat)])
    y = pd.Series(x["f0"].to_numpy() * 0.01 + rng.normal(0, 0.01, len(index)), index=index)
    return x, y


@pytest.mark.parametrize("arm", [a for a in fs.ARM_NAMES if a != "equal_rank"])
def test_frozen_arm_is_deterministic_and_never_falls_back(arm):
    """§6: замороженная конфигурация, обученная дважды, даёт тот же скор до бита."""
    x, y = _synthetic_xy()
    scores = []
    for _ in range(2):
        cmb = Combiner(mode=arm, params=fs.ARMS[arm]["params"], seed=fs.MODEL_SEED,
                       feature_norm=fs.FEATURE_NORM)
        cmb.fit(x, y, recency_halflife=fs.RECENCY_HALFLIFE)
        assert cmb.mode == arm, f"{arm} ушёл в фолбэк {cmb.mode}"
        scores.append(cmb.predict(x).to_numpy())
    assert np.array_equal(scores[0], scores[1])


@pytest.mark.parametrize("arm", [a for a in fs.ARM_NAMES if a != "equal_rank"])
def test_influence_vector_has_one_entry_per_feature(arm):
    x, y = _synthetic_xy()
    cmb = Combiner(mode=arm, params=fs.ARMS[arm]["params"], seed=fs.MODEL_SEED,
                   feature_norm=fs.FEATURE_NORM).fit(x, y,
                                                     recency_halflife=fs.RECENCY_HALFLIFE)
    fids = list(x.columns)
    xy = (x, y) if arm == "elasticnet" else None
    record = internals.influence_record(arm, cmb, fids, xy=xy)
    assert len(record["native"]) == len(fids)
    assert record["n_used"] <= len(fids)
    assert 0.0 <= record["hhi"] <= 1.0
    assert record["top1_share"] <= record["top5_share"] <= record["top10_share"]
    if arm == "elasticnet":
        assert 0.0 < record["model_fields"]["alpha_over_alpha_max"]


def test_equal_rank_influence_is_sign_over_k_and_has_no_top10():
    fids = ["a", "b", "c"]
    signs = {"a": 1.0, "b": -1.0, "c": 1.0}
    record = internals.influence_record("equal_rank", None, fids, signs=signs)
    assert record["native"] == [1 / 3, -1 / 3, 1 / 3]
    assert record["n_eff"] == pytest.approx(3.0)
    assert record["top10_fids"] is None


def test_frozen_combiner_assertions_hold():
    """§6: lambdarank и yetirank не принимают recency sample weights."""
    run.assert_frozen_combiner()
