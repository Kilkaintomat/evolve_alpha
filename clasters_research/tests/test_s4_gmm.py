"""Синтетические тесты GaussianMixture на координатах E.

Назначение: проверить замороженные параметры, максимизацию `lower_bound_`, формулы
            диагностик, каноническую нумерацию компонент posterior, его long-form
            артефакт и блокировку пары при пустой hard-компоненте.
Входы:      только небольшие float64-координаты в памяти и замороженный config.json.
Выходы:     assertions pytest; данные проекта не читаются.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.8, п.9, п.12 и §7.3 (сессия S4).
"""
from __future__ import annotations

import math
import warnings

import numpy as np
import pandas as pd
import pytest
from sklearn.exceptions import ConvergenceWarning

from clasters import formats, gmm, partition_io, partitions

RUN_ID = "20260904T000000Z__cfg0123abcd"

CENTERS = np.array([[0.0, 0.0], [12.0, 0.0], [0.0, 12.0],
                    [12.0, 12.0], [-12.0, 0.0], [0.0, -12.0]], dtype=np.float64)


def fid(index: int) -> str:
    return f"{index:08x}"


def fids_for(n_points: int) -> list[str]:
    return [fid(index) for index in range(n_points)]


def clouds(sizes: tuple[int, ...], *, spread: float = 0.05,
           dim: int = 2) -> np.ndarray:
    """Очевидно разделённые облака; смещения внутри облака детерминированы."""
    points: list[np.ndarray] = []
    for cloud, size in enumerate(sizes):
        center = np.zeros(dim, dtype=np.float64)
        center[:2] = CENTERS[cloud % len(CENTERS)]
        for position in range(size):
            offset = np.zeros(dim, dtype=np.float64)
            offset[position % dim] = spread * (position + 1)
            points.append(center + offset)
    return np.ascontiguousarray(np.asarray(points, dtype=np.float64))


def permute_rows(x: np.ndarray, fids: list[str],
                 order: list[int]) -> tuple[np.ndarray, list[str]]:
    index = np.asarray(order, dtype=np.intp)
    return np.ascontiguousarray(x[index, :]), [fids[i] for i in order]


def make_run(*, seed, objective, labels):
    return partitions.PartitionRun(
        seed=seed, labels=np.asarray(labels, dtype=np.int64), objective=objective,
        medoids=(), converged=True, n_iter=1, diagnostics={},
    )


@pytest.fixture(scope="module")
def three_clouds():
    return clouds((5, 4, 3)), fids_for(12)


@pytest.fixture(scope="module")
def ensemble(three_clouds):
    x, fids = three_clouds
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        return x, fids, gmm.fit_partition(x, 3, fids=fids)


# ---------------------------------------------------------------------------
# параметры ровно из конфига
# ---------------------------------------------------------------------------

class TestFrozenParams:
    def test_params_match_config_exactly(self, cfg):
        assert gmm.PARAMS == cfg["methods"]["gmm"]["params"]

    def test_seeds_match_config(self, cfg):
        assert list(gmm.SEEDS) == list(cfg["methods"]["gmm"]["seeds"])
        assert len(gmm.SEEDS) == 20

    def test_objective_name_and_direction_match_config(self, cfg):
        method = cfg["methods"]["gmm"]
        assert gmm.NATIVE_OBJECTIVE == method["native_objective"]
        assert gmm.NATIVE_OBJECTIVE == "lower_bound_per_sample"
        assert gmm.OBJECTIVE_DIRECTION == method["objective_direction"] == "max"
        assert method["canonical_rule"] == "max_lower_bound"

    def test_hard_labels_and_entropy_units_match_config(self, cfg):
        posterior = cfg["methods"]["gmm"]["posterior"]
        assert gmm.HARD_LABELS == cfg["methods"]["gmm"]["hard_labels"]
        assert gmm.ENTROPY_UNITS == posterior["entropy_units"] == "nats"

    def test_covariance_type_is_diag_with_frozen_floor(self, cfg):
        assert gmm.PARAMS["covariance_type"] == "diag"
        assert gmm.PARAMS["reg_covar"] == cfg["methods"]["gmm"]["params"]["reg_covar"]

    def test_params_are_passed_to_sklearn_untouched(self, three_clouds):
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        assert run.diagnostics["params"] == gmm.PARAMS
        assert run.diagnostics["random_state"] == 0
        assert run.diagnostics["reg_covar"] == gmm.PARAMS["reg_covar"]


# ---------------------------------------------------------------------------
# один прогон
# ---------------------------------------------------------------------------

class TestSingleRun:
    def test_same_seed_reproduces_the_same_run(self, three_clouds):
        x, fids = three_clouds
        first = gmm.fit_once(x, 3, fids=fids, seed=11)
        second = gmm.fit_once(x, 3, fids=fids, seed=11)
        assert np.array_equal(first.labels, second.labels)
        assert first.objective == second.objective
        assert np.array_equal(first.posterior, second.posterior)

    def test_objective_is_the_raw_lower_bound(self, three_clouds):
        """Знак не инвертируется: objective численно равен lower_bound_per_sample."""
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        assert run.objective == run.diagnostics["lower_bound_per_sample"]
        assert run.diagnostics["native_objective_name"] == "lower_bound_per_sample"

    def test_recovers_obvious_clouds(self, three_clouds):
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        labels = run.labels.tolist()
        assert labels[:5] == [labels[0]] * 5
        assert labels[5:9] == [labels[5]] * 4
        assert labels[9:] == [labels[9]] * 3
        assert len({labels[0], labels[5], labels[9]}) == 3

    def test_labels_are_canonical(self, three_clouds):
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=2)
        assert run.labels[0] == 0
        assert sorted(set(run.labels.tolist())) == [0, 1, 2]

    def test_gmm_has_no_medoids(self, three_clouds):
        x, fids = three_clouds
        assert gmm.fit_once(x, 3, fids=fids, seed=0).medoids == ()

    def test_convergence_follows_the_frozen_check(self, cfg, three_clouds):
        """PASS `checks.gmm_convergence`: converged_ и n_iter_ < max_iter."""
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        rule = cfg["checks"]["gmm_convergence"]["pass"]["rule"]
        assert rule == "converged_ == True and n_iter_ < max_iter"
        assert run.converged == (run.diagnostics["sklearn_converged"]
                                 and run.n_iter < gmm.PARAMS["max_iter"])
        assert run.converged is True, "на разделённых облаках EM обязан сойтись"


# ---------------------------------------------------------------------------
# диагностика: формулы, а не пересказ
# ---------------------------------------------------------------------------

class TestDiagnosticFormulas:
    def test_every_declared_diagnostic_is_present(self, cfg, three_clouds):
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        for name in cfg["methods"]["gmm"]["diagnostics"]:
            assert name in run.diagnostics, name

    def test_bic_and_aic_agree_with_the_total_log_likelihood(self, three_clouds):
        """bic = -2·ll + p·log(n), aic = -2·ll + 2p, p = 2·K·d + K - 1 при diag."""
        x, fids = three_clouds
        k, n_points = 3, len(fids)
        run = gmm.fit_once(x, k, fids=fids, seed=0)
        diagnostics = run.diagnostics
        n_features = diagnostics["n_features"]
        n_params = 2 * k * n_features + k - 1
        likelihood = diagnostics["log_likelihood_total"]
        assert diagnostics["aic"] == pytest.approx(-2.0 * likelihood + 2 * n_params,
                                                   rel=1e-12)
        assert diagnostics["bic"] == pytest.approx(
            -2.0 * likelihood + n_params * math.log(n_points), rel=1e-12)

    def test_log_likelihood_total_scales_the_per_sample_bound(self, three_clouds):
        """После сходимости средняя log-likelihood и lower_bound_ совпадают."""
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        per_sample = run.diagnostics["log_likelihood_total"] / len(fids)
        assert per_sample == pytest.approx(run.diagnostics["lower_bound_per_sample"],
                                           rel=1e-06)

    def test_min_cov_eigenvalue_never_drops_below_the_floor(self, three_clouds):
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        floor = gmm.PARAMS["reg_covar"]
        assert run.diagnostics["min_cov_eigenvalue"] >= floor
        assert run.diagnostics["cov_at_reg_floor"] == \
            (run.diagnostics["min_cov_eigenvalue"] <= floor)
        assert run.diagnostics["cov_regularizer_dominates"] == \
            (run.diagnostics["min_cov_excess"] <= floor)
        assert run.diagnostics["min_cov_excess"] == pytest.approx(
            run.diagnostics["min_cov_eigenvalue"] - floor, abs=1e-15
        )

    def test_entropy_of_hard_assignment_is_zero(self):
        one_hot = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
        assert gmm.posterior_entropy(one_hot).tolist() == [0.0, 0.0]

    def test_entropy_of_uniform_is_log_k(self):
        uniform = np.full((2, 4), 0.25, dtype=np.float64)
        assert gmm.posterior_entropy(uniform) == pytest.approx([math.log(4)] * 2)

    def test_zero_times_log_zero_is_zero(self):
        """Слагаемое 0·log 0 = 0 по соглашению контракта, а не NaN."""
        mixed = np.array([[0.5, 0.5, 0.0]], dtype=np.float64)
        value = gmm.posterior_entropy(mixed)
        assert np.isfinite(value).all()
        assert value[0] == pytest.approx(math.log(2))

    def test_mean_entropy_is_the_row_average(self, three_clouds):
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        expected = float(gmm.posterior_entropy(run.posterior).mean())
        assert run.diagnostics["mean_posterior_entropy"] == pytest.approx(expected)
        assert run.diagnostics["mean_posterior_entropy"] >= 0.0

    def test_empty_component_count_matches_cluster_sizes(self, three_clouds):
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        sizes = run.diagnostics["cluster_sizes"]
        assert len(sizes) == 3
        assert run.diagnostics["n_empty_hard_components"] == \
            sum(1 for size in sizes if size == 0)
        assert run.diagnostics["n_empty_hard_components"] == 0

    def test_component_map_is_recorded(self, three_clouds):
        """Какая исходная компонента sklearn стала каким каноническим кластером."""
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        mapping = run.diagnostics["component_id_by_cluster"]
        assert sorted(mapping) == [0, 1, 2]
        assert sorted(mapping.values()) == [0, 1, 2]


# ---------------------------------------------------------------------------
# posterior
# ---------------------------------------------------------------------------

class TestPosterior:
    def test_shape_and_normalisation(self, three_clouds):
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        assert run.posterior.shape == (len(fids), 3)
        assert run.posterior.dtype == np.float64
        assert np.allclose(run.posterior.sum(axis=1), 1.0, atol=1e-12, rtol=0.0)

    def test_hard_label_is_the_argmax_column(self, three_clouds):
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        assigned = run.posterior[np.arange(len(fids)), run.labels]
        assert np.array_equal(assigned, run.posterior.max(axis=1))

    def test_posterior_is_read_only(self, three_clouds):
        x, fids = three_clouds
        run = gmm.fit_once(x, 3, fids=fids, seed=0)
        with pytest.raises(ValueError):
            run.posterior[0, 0] = 0.5

    def test_posterior_rows_follow_the_input_order(self, three_clouds):
        """Строки posterior возвращаются в том же порядке, в каком пришли fid."""
        x, fids = three_clouds
        order = [7, 2, 9, 0, 5, 1, 8, 3, 6, 4, 11, 10]
        direct = gmm.fit_once(x, 3, fids=fids, seed=6)
        shuffled_x, shuffled_fids = permute_rows(x, fids, order)
        shuffled = gmm.fit_once(shuffled_x, 3, fids=shuffled_fids, seed=6)
        by_fid = {value: shuffled.posterior[index].tolist()
                  for index, value in enumerate(shuffled_fids)}
        for index, value in enumerate(fids):
            assert by_fid[value] == pytest.approx(direct.posterior[index].tolist()), value

    def test_labels_follow_fids(self, three_clouds):
        x, fids = three_clouds
        order = [7, 2, 9, 0, 5, 1, 8, 3, 6, 4, 11, 10]
        direct = gmm.fit_once(x, 3, fids=fids, seed=6)
        shuffled_x, shuffled_fids = permute_rows(x, fids, order)
        shuffled = gmm.fit_once(shuffled_x, 3, fids=shuffled_fids, seed=6)
        assert dict(zip(shuffled_fids, shuffled.labels.tolist())) == \
            dict(zip(fids, direct.labels.tolist()))


# ---------------------------------------------------------------------------
# ансамбль из 20 сидов
# ---------------------------------------------------------------------------

class TestEnsemble:
    def test_every_seed_is_stored(self, ensemble):
        _x, _fids, result = ensemble
        assert len(result.runs) == 20
        assert list(result.seeds) == list(range(20))

    def test_canonical_run_has_the_maximal_lower_bound(self, ensemble):
        _x, _fids, result = ensemble
        objectives = [run.objective for run in result.runs]
        assert result.canonical_run.objective == pytest.approx(max(objectives))

    def test_maximum_is_not_a_disguised_minimum(self, ensemble):
        """Прямая защита от инверсии знака: минимум брать нельзя."""
        _x, _fids, result = ensemble
        objectives = [run.objective for run in result.runs]
        if max(objectives) != min(objectives):
            assert result.canonical_run.objective != pytest.approx(min(objectives))

    def test_ties_are_broken_by_the_smaller_seed(self, ensemble):
        _x, _fids, result = ensemble
        canonical = result.canonical_run
        tied = [run.seed for run in result.runs if run.objective == canonical.objective]
        assert canonical.seed == min(tied)

    def test_canonical_labels_come_from_the_canonical_run(self, ensemble):
        _x, _fids, result = ensemble
        assert np.array_equal(result.labels_canonical, result.canonical_run.labels)

    def test_every_run_returns_exact_k(self, ensemble):
        _x, _fids, result = ensemble
        assert all(run.n_clusters == 3 for run in result.runs)
        assert result.status == "PASS"

    def test_custom_seed_list_is_respected(self, three_clouds):
        x, fids = three_clouds
        result = gmm.fit_partition(x, 3, fids=fids, seeds=[4, 8])
        assert list(result.seeds) == [4, 8]


# ---------------------------------------------------------------------------
# вырожденные данные, большое K и блокировка пары
# ---------------------------------------------------------------------------

class TestDegenerateAndBlocking:
    #: шесть факторов в двух точках: компонент заведомо больше, чем различных мест
    DUPLICATES = np.array([[0.0, 0.0], [0.0, 0.0], [0.0, 0.0],
                           [7.0, 7.0], [7.0, 7.0], [7.0, 7.0]], dtype=np.float64)

    def test_degenerate_input_never_raises(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            run = gmm.fit_once(self.DUPLICATES, 4, fids=fids_for(6), seed=0)
        assert run.seed == 0
        assert "n_empty_hard_components" in run.diagnostics

    def test_degenerate_pair_is_either_exact_or_blocked(self):
        """Контракт §3.4 п.9: ремонта разбиения нет, есть либо exact-K, либо BLOCKED."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            result = gmm.fit_partition(self.DUPLICATES, 4, fids=fids_for(6),
                                       seeds=range(4))
        assert len(result.runs) == 4, "диагностика проблемных сидов сохраняется"
        if result.is_blocked:
            assert result.na_reason == "empty_cluster"
            assert result.canonical_run is None
            assert any(not flag for flag in result.exact_k_flags)
        else:
            assert all(run.n_clusters == 4 for run in result.runs)

    def test_run_without_exact_k_carries_no_posterior(self):
        """У пустой hard-компоненты нет канонического номера, значит нет и posterior."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            runs = [gmm.fit_once(self.DUPLICATES, 4, fids=fids_for(6), seed=seed)
                    for seed in range(4)]
        for run in runs:
            if run.n_clusters != 4:
                assert run.posterior is None, run.seed
            else:
                assert run.posterior is not None, run.seed

    def test_blocked_pair_produces_no_posterior_rows(self, cfg):
        """Заблокированная пара строится вручную: у неё нет канонического прогона."""
        blocked = partitions.build_result(
            algorithm="gmm", k=3, fids=fids_for(3), enforce_exact_k=False,
            direction=gmm.OBJECTIVE_DIRECTION,
            runs=[make_run(seed=0, objective=-1.0, labels=(0, 1, 2)),
                  make_run(seed=1, objective=-0.5, labels=(0, 0, 1))],
        )
        assert blocked.is_blocked
        assert partition_io.posteriors_frame(cfg, [blocked], run_id=RUN_ID).empty

    def test_blocked_pair_writes_no_posterior_file(self, cfg, research_tmp_dir):
        blocked = partitions.build_result(
            algorithm="gmm", k=3, fids=fids_for(3), enforce_exact_k=False,
            direction=gmm.OBJECTIVE_DIRECTION,
            runs=[make_run(seed=0, objective=-1.0, labels=(0, 0, 1))],
        )
        written = partition_io.write_partitions(cfg, [blocked], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        assert "gmm_posteriors" not in written
        assert not (research_tmp_dir / "gmm_posteriors.parquet").exists()
        assert (research_tmp_dir / "partition_runs.csv").exists()

    def test_k_close_to_n_still_obeys_the_contract(self, three_clouds):
        x, fids = three_clouds
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            result = gmm.fit_partition(x, 10, fids=fids, seeds=range(3))
        assert len(result.runs) == 3
        assert result.status in {"PASS", "BLOCKED"}
        if not result.is_blocked:
            assert all(run.n_clusters == 10 for run in result.runs)


# ---------------------------------------------------------------------------
# артефакты, включая gmm_posteriors.parquet
# ---------------------------------------------------------------------------

class TestArtifacts:
    def test_runs_columns_are_frozen(self, cfg, ensemble):
        _x, _fids, result = ensemble
        frame = partition_io.runs_frame(cfg, [result], run_id=RUN_ID)
        assert list(frame.columns) == formats.columns(cfg, "partition_runs")

    def test_all_twenty_seeds_reach_the_csv(self, cfg, ensemble, research_tmp_dir):
        _x, _fids, result = ensemble
        written = partition_io.write_partitions(cfg, [result], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_csv(written["partition_runs"])
        assert len(frame) == 20
        assert sorted(frame["seed"].tolist()) == list(range(20))
        assert int(frame["is_canonical"].sum()) == 1
        canonical = frame.loc[frame["is_canonical"], "objective"].iloc[0]
        assert canonical == pytest.approx(frame["objective"].max())

    def test_posterior_columns_are_frozen(self, cfg, ensemble):
        _x, _fids, result = ensemble
        frame = partition_io.posteriors_frame(cfg, [result], run_id=RUN_ID)
        assert list(frame.columns) == formats.columns(cfg, "gmm_posteriors")

    def test_posterior_is_long_form_and_complete(self, cfg, ensemble,
                                                 research_tmp_dir):
        _x, fids, result = ensemble
        written = partition_io.write_partitions(cfg, [result], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_parquet(written["gmm_posteriors"])
        assert len(frame) == len(fids) * result.k
        assert sorted(frame["cluster_id"].unique().tolist()) == [0, 1, 2]
        assert sorted(frame["fid"].unique().tolist()) == sorted(fids)
        assert (frame["run_id"] == RUN_ID).all()

    def test_posterior_belongs_to_the_canonical_seed_only(self, cfg, ensemble,
                                                          research_tmp_dir):
        _x, _fids, result = ensemble
        written = partition_io.write_partitions(cfg, [result], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_parquet(written["gmm_posteriors"])
        assert frame["seed"].unique().tolist() == [result.canonical_run.seed]

    def test_posterior_rows_are_canonically_ordered(self, cfg, ensemble,
                                                    research_tmp_dir):
        """Строки по fid, столбцы компонентов по cluster_id — обе оси канонизированы."""
        _x, fids, result = ensemble
        written = partition_io.write_partitions(cfg, [result], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_parquet(written["gmm_posteriors"])
        assert frame["fid"].tolist() == \
            [value for value in sorted(fids) for _ in range(result.k)]
        assert frame["cluster_id"].tolist() == list(range(result.k)) * len(fids)

    def test_probabilities_sum_to_one_per_factor(self, cfg, ensemble,
                                                 research_tmp_dir):
        _x, _fids, result = ensemble
        written = partition_io.write_partitions(cfg, [result], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_parquet(written["gmm_posteriors"])
        sums = frame.groupby("fid")["probability"].sum()
        assert np.allclose(sums.to_numpy(), 1.0,
                           atol=partition_io.POSTERIOR_SUM_ATOL, rtol=0.0)

    def test_argmax_of_the_stored_posterior_is_the_hard_label(self, cfg, ensemble,
                                                              research_tmp_dir):
        _x, _fids, result = ensemble
        written = partition_io.write_partitions(cfg, [result], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        posterior = pd.read_parquet(written["gmm_posteriors"])
        labels = pd.read_parquet(written["partition_labels"])
        canonical_seed = result.canonical_run.seed
        hard = labels[labels["seed"] == canonical_seed].set_index("fid")["cluster_id"]
        best = posterior.loc[posterior.groupby("fid")["probability"].idxmax()]
        assert best.set_index("fid")["cluster_id"].to_dict() == hard.to_dict()

    def test_posterior_matches_the_in_memory_canonical_run(self, cfg, ensemble,
                                                           research_tmp_dir):
        _x, fids, result = ensemble
        written = partition_io.write_partitions(cfg, [result], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_parquet(written["gmm_posteriors"])
        wide = frame.pivot(index="fid", columns="cluster_id", values="probability")
        expected = pd.DataFrame(result.canonical_run.posterior, index=list(fids))
        assert np.allclose(wide.to_numpy(),
                           expected.loc[wide.index].to_numpy(), atol=0.0, rtol=0.0)

    def test_posterior_is_written_only_for_gmm(self, cfg, ensemble):
        _x, _fids, result = ensemble
        renamed = partitions.PartitionResult(
            algorithm="kmeans", k=result.k, fids=result.fids,
            labels_canonical=result.labels_canonical,
            canonical_run_index=result.canonical_run_index, runs=result.runs,
        )
        with pytest.raises(partitions.PartitionError, match="posterior есть только"):
            partition_io.posteriors_frame(cfg, [renamed], run_id=RUN_ID)

    def test_broken_posterior_is_rejected_before_writing(self, cfg, ensemble):
        """Нормировка и согласие с hard labels проверяются, а не предполагаются."""
        _x, fids, result = ensemble
        run = result.canonical_run
        broken = np.array(run.posterior, dtype=np.float64, copy=True)
        broken[0, :] = broken[0, :] * 0.5
        damaged = partitions.PartitionRun(
            seed=run.seed, labels=run.labels, objective=run.objective, medoids=(),
            converged=run.converged, n_iter=run.n_iter, diagnostics={},
            posterior=broken,
        )
        with pytest.raises(partitions.PartitionError, match="не нормирован"):
            partition_io.check_posterior(result, damaged)
