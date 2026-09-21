"""Синтетические тесты KMeans на координатах E.

Назначение: проверить точное соответствие параметров конфигу, воспроизводимость
            сида, независимость от порядка факторов, выбор канонического прогона по
            минимальной inertia, сохранение всех 20 сидов и поведение на вырожденных
            данных и при большом K.
Входы:      только небольшие float64-координаты в памяти и замороженный config.json.
Выходы:     assertions pytest; данные проекта не читаются.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.5, п.9, п.12 и §7.3 (сессия S4).
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest
from sklearn.exceptions import ConvergenceWarning

from clasters import formats, kmeans, partition_io, partitions

RUN_ID = "20260904T000000Z__cfg0123abcd"

CENTERS = np.array([[0.0, 0.0], [12.0, 0.0], [0.0, 12.0],
                    [12.0, 12.0], [-12.0, 0.0], [0.0, -12.0]], dtype=np.float64)


def fid(index: int) -> str:
    return f"{index:08x}"


def fids_for(n_points: int) -> list[str]:
    return [fid(index) for index in range(n_points)]


def clouds(sizes: tuple[int, ...], *, spread: float = 0.01,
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


@pytest.fixture(scope="module")
def three_clouds():
    return clouds((5, 4, 3)), fids_for(12)


@pytest.fixture(scope="module")
def ensemble(three_clouds):
    x, fids = three_clouds
    return x, fids, kmeans.fit_partition(x, 3, fids=fids)


# ---------------------------------------------------------------------------
# параметры ровно из конфига
# ---------------------------------------------------------------------------

class TestFrozenParams:
    def test_params_match_config_exactly(self, cfg):
        assert kmeans.PARAMS == cfg["methods"]["kmeans"]["params"]

    def test_seeds_match_config(self, cfg):
        assert list(kmeans.SEEDS) == list(cfg["methods"]["kmeans"]["seeds"])
        assert len(kmeans.SEEDS) == 20

    def test_objective_name_and_direction_match_config(self, cfg):
        method = cfg["methods"]["kmeans"]
        assert kmeans.NATIVE_OBJECTIVE == method["native_objective"]
        assert kmeans.OBJECTIVE_DIRECTION == method["objective_direction"]
        assert method["canonical_rule"] == "min_inertia"

    def test_algorithm_name_is_on_the_axis(self, cfg):
        assert kmeans.ALGORITHM in cfg["axes"]["algorithm"]
        assert cfg["methods"]["kmeans"]["input"] == "E"

    def test_single_init_per_run(self, cfg):
        """20 сохранённых прогонов, а не один прогон с n_init=20 внутри sklearn."""
        assert kmeans.PARAMS["n_init"] == 1
        assert len(cfg["methods"]["kmeans"]["seeds"]) == 20

    def test_params_are_passed_to_sklearn_untouched(self, three_clouds):
        x, fids = three_clouds
        run = kmeans.fit_once(x, 3, fids=fids, seed=0)
        assert run.diagnostics["params"] == kmeans.PARAMS
        assert run.diagnostics["random_state"] == 0
        assert run.diagnostics["max_iter"] == kmeans.PARAMS["max_iter"]


# ---------------------------------------------------------------------------
# один прогон
# ---------------------------------------------------------------------------

class TestSingleRun:
    def test_same_seed_reproduces_the_same_run(self, three_clouds):
        x, fids = three_clouds
        first = kmeans.fit_once(x, 3, fids=fids, seed=7)
        second = kmeans.fit_once(x, 3, fids=fids, seed=7)
        assert np.array_equal(first.labels, second.labels)
        assert first.objective == second.objective
        assert first.n_iter == second.n_iter

    def test_objective_is_the_sklearn_inertia(self, three_clouds):
        x, fids = three_clouds
        run = kmeans.fit_once(x, 3, fids=fids, seed=0)
        assert run.objective == run.diagnostics["inertia"]
        assert run.objective > 0.0

    def test_objective_matches_the_manual_sum_of_squares(self, three_clouds):
        """inertia — сумма квадратов расстояний до центроида своего кластера."""
        x, fids = three_clouds
        run = kmeans.fit_once(x, 3, fids=fids, seed=0)
        labels = run.labels
        manual = 0.0
        for cluster in range(3):
            members = x[labels == cluster]
            manual += float(np.square(members - members.mean(axis=0)).sum())
        assert run.objective == pytest.approx(manual, rel=1e-9, abs=1e-12)

    def test_recovers_obvious_clouds(self, three_clouds):
        x, fids = three_clouds
        run = kmeans.fit_once(x, 3, fids=fids, seed=0)
        labels = run.labels.tolist()
        assert labels[:5] == [labels[0]] * 5
        assert labels[5:9] == [labels[5]] * 4
        assert labels[9:] == [labels[9]] * 3
        assert len({labels[0], labels[5], labels[9]}) == 3

    def test_labels_are_canonical(self, three_clouds):
        """Первый по fid фактор всегда попадает в кластер 0."""
        x, fids = three_clouds
        run = kmeans.fit_once(x, 3, fids=fids, seed=3)
        assert run.labels[0] == 0
        assert sorted(set(run.labels.tolist())) == [0, 1, 2]

    def test_labels_are_read_only(self, three_clouds):
        x, fids = three_clouds
        run = kmeans.fit_once(x, 3, fids=fids, seed=0)
        with pytest.raises(ValueError):
            run.labels[0] = 5

    def test_kmeans_has_no_medoids(self, three_clouds):
        """Центроид — не реальный фактор, колонка medoid_fids у kmeans пуста."""
        x, fids = three_clouds
        assert kmeans.fit_once(x, 3, fids=fids, seed=0).medoids == ()

    def test_kmeans_has_no_posterior(self, three_clouds):
        x, fids = three_clouds
        assert kmeans.fit_once(x, 3, fids=fids, seed=0).posterior is None

    def test_convergence_is_derived_from_n_iter(self, three_clouds):
        """У sklearn.KMeans нет converged_, признак выводится из n_iter_ < max_iter."""
        x, fids = three_clouds
        run = kmeans.fit_once(x, 3, fids=fids, seed=0)
        assert run.converged == (run.n_iter < kmeans.PARAMS["max_iter"])
        assert run.converged is True, "на разделённых облаках метод обязан сойтись"
        assert kmeans._converged(300, 300) is False
        assert kmeans._converged(299, 300) is True


# ---------------------------------------------------------------------------
# независимость от порядка факторов
# ---------------------------------------------------------------------------

class TestPermutationInvariance:
    ORDER = [7, 2, 9, 0, 5, 1, 8, 3, 6, 4, 11, 10]

    def test_labels_follow_fids(self, three_clouds):
        x, fids = three_clouds
        direct = kmeans.fit_once(x, 3, fids=fids, seed=4)
        shuffled_x, shuffled_fids = permute_rows(x, fids, self.ORDER)
        shuffled = kmeans.fit_once(shuffled_x, 3, fids=shuffled_fids, seed=4)
        assert dict(zip(shuffled_fids, shuffled.labels.tolist())) == \
            dict(zip(fids, direct.labels.tolist()))

    def test_objective_is_order_independent(self, three_clouds):
        x, fids = three_clouds
        direct = kmeans.fit_once(x, 3, fids=fids, seed=4)
        shuffled_x, shuffled_fids = permute_rows(x, fids, self.ORDER)
        shuffled = kmeans.fit_once(shuffled_x, 3, fids=shuffled_fids, seed=4)
        assert shuffled.objective == pytest.approx(direct.objective)

    def test_labels_sha256_is_order_independent(self, three_clouds):
        x, fids = three_clouds
        direct = kmeans.fit_once(x, 3, fids=fids, seed=4)
        shuffled_x, shuffled_fids = permute_rows(x, fids, self.ORDER)
        shuffled = kmeans.fit_once(shuffled_x, 3, fids=shuffled_fids, seed=4)
        assert partitions.labels_sha256(fids, direct.labels) == \
            partitions.labels_sha256(shuffled_fids, shuffled.labels)


# ---------------------------------------------------------------------------
# ансамбль из 20 сидов
# ---------------------------------------------------------------------------

class TestEnsemble:
    def test_every_seed_is_stored(self, ensemble):
        _x, _fids, result = ensemble
        assert len(result.runs) == 20
        assert list(result.seeds) == list(range(20))

    def test_custom_seed_list_is_respected(self, three_clouds):
        x, fids = three_clouds
        result = kmeans.fit_partition(x, 3, fids=fids, seeds=[5, 9])
        assert list(result.seeds) == [5, 9]

    def test_canonical_run_has_the_minimal_inertia(self, ensemble):
        _x, _fids, result = ensemble
        objectives = [run.objective for run in result.runs]
        assert result.canonical_run.objective == pytest.approx(min(objectives))

    def test_ties_are_broken_by_the_smaller_seed(self, ensemble):
        """На разделённых облаках все сиды дают одно решение — выигрывает seed 0."""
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


# ---------------------------------------------------------------------------
# вырожденные данные и большое K
# ---------------------------------------------------------------------------

class TestDegenerateAndLargeK:
    #: четыре фактора в двух точках: различных координат меньше, чем K
    DUPLICATES = np.array([[0.0, 0.0], [0.0, 0.0], [5.0, 5.0], [5.0, 5.0]],
                          dtype=np.float64)

    def test_duplicate_points_never_raise(self):
        """Вырожденный вход обязан вернуть прогон, а не исключение (§3.4 п.9)."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            run = kmeans.fit_once(self.DUPLICATES, 3, fids=fids_for(4), seed=0)
        assert run.seed == 0
        assert run.diagnostics["cluster_sizes"] is not None

    def test_degenerate_pair_is_either_exact_or_blocked(self):
        """Контракт, а не поведение sklearn: ремонта разбиения нет ни в каком случае.

        sklearn при пустом кластере переселяет центр (`_relocate_empty_clusters`),
        поэтому меньше K меток он отдаёт не всегда. Тест фиксирует инвариант: либо
        exact-K выполнен у всех сидов, либо пара заблокирована целиком, а все
        прогоны сохранены.
        """
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            result = kmeans.fit_partition(self.DUPLICATES, 3, fids=fids_for(4),
                                          seeds=range(5))
        assert len(result.runs) == 5, "прогоны сохраняются в любом случае"
        if result.is_blocked:
            assert result.canonical_run is None
            assert result.labels_canonical is None
            assert result.na_reason == "empty_cluster"
            assert any(not flag for flag in result.exact_k_flags)
        else:
            assert all(run.n_clusters == 3 for run in result.runs)

    def test_empty_cluster_count_is_recorded(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            run = kmeans.fit_once(self.DUPLICATES, 3, fids=fids_for(4), seed=0)
        sizes = run.diagnostics["cluster_sizes"]
        assert len(sizes) == 3
        assert run.diagnostics["n_empty_clusters"] == sum(1 for s in sizes if s == 0)
        assert run.diagnostics["exact_k_ok"] == (run.diagnostics["n_empty_clusters"] == 0)

    def test_k_equal_to_n_gives_singletons(self, three_clouds):
        """Крайняя точка сетки: K = n, каждый фактор — свой кластер."""
        x, fids = three_clouds
        run = kmeans.fit_once(x, len(fids), fids=fids, seed=0)
        assert run.n_clusters == len(fids)
        assert run.labels.tolist() == list(range(len(fids)))
        assert run.objective == pytest.approx(0.0, abs=1e-12)

    def test_k_one_puts_everything_in_a_single_cluster(self, three_clouds):
        x, fids = three_clouds
        run = kmeans.fit_once(x, 1, fids=fids, seed=0)
        assert run.n_clusters == 1
        assert set(run.labels.tolist()) == {0}

    @pytest.mark.parametrize("k", [2, 3, 5, 9, 12])
    def test_large_k_still_returns_exact_k_on_separable_data(self, three_clouds, k):
        x, fids = three_clouds
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            run = kmeans.fit_once(x, k, fids=fids, seed=0)
        assert run.n_clusters == k, "12 различных точек допускают любое K <= 12"


# ---------------------------------------------------------------------------
# артефакты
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
        assert frame["medoid_fids"].isna().all(), "у kmeans медоидов нет"
        canonical = frame.loc[frame["is_canonical"], "objective"].iloc[0]
        assert canonical == pytest.approx(frame["objective"].min())

    def test_no_posterior_file_for_kmeans(self, cfg, ensemble, research_tmp_dir):
        """gmm_posteriors.parquet принадлежит только GMM."""
        _x, _fids, result = ensemble
        written = partition_io.write_partitions(cfg, [result], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        assert set(written) == {"partition_runs", "partition_labels"}
        assert not (research_tmp_dir / "gmm_posteriors.parquet").exists()

    def test_labels_parquet_holds_every_run(self, cfg, ensemble, research_tmp_dir):
        _x, _fids, result = ensemble
        written = partition_io.write_partitions(cfg, [result], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_parquet(written["partition_labels"])
        assert len(frame) == len(result.runs) * len(result.fids)
        assert sorted(frame["seed"].unique().tolist()) == list(range(20))
        for seed, part in frame.groupby("seed"):
            assert part["cluster_id"].nunique() == result.k, seed
