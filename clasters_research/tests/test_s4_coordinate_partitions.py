"""Синтетические тесты координатного слоя разбиений S4.

Назначение: проверить отдельный контракт входа `E`, сортировку только по оси строк,
            направление objective, каноническую нумерацию компонент posterior и
            блокировку всей пары (algorithm, K) при единственном нарушении exact-K.
Входы:      только небольшие float64-массивы в памяти и замороженный config.json.
Выходы:     assertions pytest; данные проекта не читаются, parquet exp33 не открывается.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.9, п.11, п.12 и §7.3 (сессия S4).
"""
from __future__ import annotations

import inspect

import numpy as np
import pandas as pd
import pytest

from clasters import average, formats, gmm, kmeans, kmedoids, partition_io, partitions

RUN_ID = "20260904T000000Z__cfg0123abcd"

#: центры облаков, среди них есть отрицательные координаты
CENTERS = np.array([[0.0, 0.0], [12.0, 0.0], [0.0, 12.0],
                    [12.0, 12.0], [-12.0, 0.0], [0.0, -12.0]], dtype=np.float64)


def fid(index: int) -> str:
    """Тот же вид идентификатора, что у реальных факторов: восемь hex-символов."""
    return f"{index:08x}"


def fids_for(n_points: int) -> list[str]:
    return [fid(index) for index in range(n_points)]


def clouds(sizes: tuple[int, ...], *, spread: float = 0.01,
           dim: int = 2) -> np.ndarray:
    """Очевидно разделённые облака в `E`: внутри облака близко, между — далеко.

    Смещения внутри облака детерминированы и не используют генератор случайных
    чисел: тест обязан быть воспроизводимым сам по себе, а не через чужой seed.
    """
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
    """Переставить строки координат и fid одной и той же перестановкой."""
    index = np.asarray(order, dtype=np.intp)
    return np.ascontiguousarray(x[index, :]), [fids[i] for i in order]


def make_run(*, seed, objective, labels, medoids=()):
    """Прогон «в лоб»: канонизацию и exact-K проверяют вызывающие тесты."""
    return partitions.PartitionRun(
        seed=seed, labels=np.asarray(labels, dtype=np.int64), objective=objective,
        medoids=tuple(medoids), converged=True, n_iter=1, diagnostics={},
    )


# ---------------------------------------------------------------------------
# общий интерфейс координатных методов
# ---------------------------------------------------------------------------

class TestInterface:
    @pytest.mark.parametrize("module", [kmeans, gmm])
    def test_fit_once_signature_is_shared(self, module):
        """fit_once(x, k, *, fids, seed) — тот же контракт, что у S3."""
        parameters = inspect.signature(module.fit_once).parameters
        positional = [name for name, spec in parameters.items()
                      if spec.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD]
        assert positional == ["x", "k"]
        for name in ("fids", "seed"):
            assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY, name

    @pytest.mark.parametrize("module", [kmeans, gmm])
    def test_fit_partition_signature_is_shared(self, module):
        parameters = inspect.signature(module.fit_partition).parameters
        positional = [name for name, spec in parameters.items()
                      if spec.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD]
        assert positional == ["x", "k"]
        for name in ("fids", "seeds"):
            assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY, name

    @pytest.mark.parametrize("module", [kmeans, gmm])
    def test_four_methods_share_one_interface(self, module):
        """Координатные методы описаны теми же именами, что и distance-based."""
        for name in ("ALGORITHM", "PARAMS", "SEEDS", "NATIVE_OBJECTIVE",
                     "OBJECTIVE_DIRECTION", "fit_once", "fit_partition"):
            assert hasattr(module, name), name
        assert set(module.SEEDS) == set(kmedoids.SEEDS)

    @pytest.mark.parametrize("module", [kmeans, gmm])
    def test_seed_is_required(self, module):
        with pytest.raises(partitions.PartitionError, match="seed"):
            module.fit_once(clouds((2, 2)), 2, fids=fids_for(4), seed=None)

    @pytest.mark.parametrize("module", [kmeans, gmm])
    def test_empty_seed_list_is_rejected(self, module):
        with pytest.raises(partitions.PartitionError, match="сидов пуст"):
            module.fit_partition(clouds((2, 2)), 2, fids=fids_for(4), seeds=[])


# ---------------------------------------------------------------------------
# контракт координатного входа (§3.4 п.12)
# ---------------------------------------------------------------------------

class TestCoordinateContract:
    def test_rectangular_negative_coordinates_pass(self):
        """Прямоугольный `E` с отрицательными координатами законен."""
        x = np.array([[-1.0, 0.5, 3.0],
                      [2.0, -7.5, 0.0],
                      [0.0, 1.0, -2.0],
                      [4.0, 4.0, 4.0]], dtype=np.float64)
        checked = partitions.check_coordinates(x, tuple(fids_for(4)))
        assert checked.shape == (4, 3)
        assert float(checked.min()) < 0.0

    def test_single_column_is_enough(self):
        x = np.array([[0.0], [1.0], [5.0]], dtype=np.float64)
        assert partitions.check_coordinates(x, tuple(fids_for(3))).shape == (3, 1)

    def test_float32_is_rejected(self):
        x = clouds((2, 2)).astype(np.float32)
        with pytest.raises(partitions.PartitionError, match="float64"):
            partitions.check_coordinates(x, tuple(fids_for(4)))

    def test_one_dimensional_input_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="двумерными"):
            partitions.check_coordinates(np.zeros(4, dtype=np.float64),
                                         tuple(fids_for(4)))

    def test_zero_columns_are_rejected(self):
        with pytest.raises(partitions.PartitionError, match="столбец"):
            partitions.check_coordinates(np.zeros((4, 0), dtype=np.float64),
                                         tuple(fids_for(4)))

    def test_row_count_must_match_fids(self):
        with pytest.raises(partitions.PartitionError, match="не совпадают"):
            partitions.check_coordinates(clouds((2, 2)), tuple(fids_for(5)))

    @pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
    def test_non_finite_is_rejected(self, value):
        x = clouds((2, 2))
        x[1, 0] = value
        with pytest.raises(partitions.PartitionError, match="NaN"):
            partitions.check_coordinates(x, tuple(fids_for(4)))

    def test_duplicate_fid_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="уникальны"):
            partitions.check_coordinate_inputs(clouds((2, 2)), 2,
                                               fids=[fid(0), fid(1), fid(2), fid(1)])

    @pytest.mark.parametrize("k", [0, -1, 5])
    def test_k_out_of_range_is_rejected(self, k):
        with pytest.raises(partitions.PartitionError, match="вне диапазона"):
            partitions.check_coordinate_inputs(clouds((2, 2)), k, fids=fids_for(4))

    def test_check_matrix_is_not_used_for_coordinates(self):
        """Матричный валидатор те же координаты обязан отвергнуть (§3.4 п.12)."""
        x = np.array([[-1.0, 0.5, 3.0],
                      [2.0, -7.5, 0.0],
                      [0.0, 1.0, -2.0]], dtype=np.float64)
        partitions.check_coordinates(x, tuple(fids_for(3)))
        with pytest.raises(partitions.PartitionError):
            partitions.check_matrix(x, tuple(fids_for(3)))

    @pytest.mark.parametrize("module", [kmeans, gmm])
    def test_methods_reject_row_count_mismatch(self, module):
        with pytest.raises(partitions.PartitionError, match="не совпадают"):
            module.fit_once(clouds((3, 3)), 2, fids=fids_for(5), seed=0)

    @pytest.mark.parametrize("module", [kmeans, gmm])
    def test_methods_reject_float32(self, module):
        with pytest.raises(partitions.PartitionError, match="float64"):
            module.fit_once(clouds((3, 3)).astype(np.float32), 2,
                            fids=fids_for(6), seed=0)


# ---------------------------------------------------------------------------
# сортируется только ось строк
# ---------------------------------------------------------------------------

class TestSortedRows:
    def test_rows_follow_fid_order_and_columns_stay(self):
        x = np.array([[1.0, 2.0, 3.0],
                      [4.0, 5.0, 6.0],
                      [7.0, 8.0, 9.0]], dtype=np.float64)
        fids = [fid(2), fid(0), fid(1)]
        matrix, sorted_fids, order, inverse = partitions.sorted_rows(x, fids)
        assert list(sorted_fids) == sorted(fids)
        assert matrix.tolist() == [[4.0, 5.0, 6.0], [7.0, 8.0, 9.0], [1.0, 2.0, 3.0]]
        assert matrix[inverse].tolist() == x.tolist(), "inverse возвращает исходный порядок"
        assert order.tolist() == [1, 2, 0]

    def test_column_order_is_never_permuted(self):
        """Ось столбцов `E` — координаты; переставить её значило бы изменить точки."""
        x = np.array([[0.0, 1.0], [2.0, 3.0]], dtype=np.float64)
        matrix, _fids, _order, _inverse = partitions.sorted_rows(x, [fid(1), fid(0)])
        assert matrix.tolist() == [[2.0, 3.0], [0.0, 1.0]]

    def test_rectangular_input_survives_sorting(self):
        x = clouds((2, 2), dim=5)
        matrix, _fids, _order, _inverse = partitions.sorted_rows(x, fids_for(4))
        assert matrix.shape == (4, 5)


# ---------------------------------------------------------------------------
# направление objective (§3.4 п.12)
# ---------------------------------------------------------------------------

class TestObjectiveDirection:
    LABELS = (0, 0, 1)

    def runs(self):
        return [make_run(seed=0, objective=1.0, labels=self.LABELS),
                make_run(seed=1, objective=5.0, labels=self.LABELS),
                make_run(seed=2, objective=3.0, labels=self.LABELS)]

    def test_default_direction_is_min(self):
        assert partitions.canonical_run_index(self.runs()) == 0

    def test_max_direction_takes_the_largest(self):
        assert partitions.canonical_run_index(self.runs(), direction="max") == 1

    def test_tie_falls_back_to_seed_in_both_directions(self):
        runs = [make_run(seed=7, objective=2.0, labels=self.LABELS),
                make_run(seed=3, objective=2.0, labels=self.LABELS)]
        assert partitions.canonical_run_index(runs, direction="min") == 1
        assert partitions.canonical_run_index(runs, direction="max") == 1

    def test_tie_then_falls_back_to_medoid_fids(self):
        runs = [make_run(seed=1, objective=2.0, labels=self.LABELS, medoids=("b", "c")),
                make_run(seed=1, objective=2.0, labels=self.LABELS, medoids=("a", "d"))]
        assert partitions.canonical_run_index(runs, direction="max") == 1

    def test_negative_objectives_are_not_inverted(self):
        """У GMM lower_bound_ отрицателен: максимум это ближайшее к нулю значение."""
        runs = [make_run(seed=0, objective=-5.0, labels=self.LABELS),
                make_run(seed=1, objective=-1.0, labels=self.LABELS),
                make_run(seed=2, objective=-9.0, labels=self.LABELS)]
        assert partitions.canonical_run_index(runs, direction="max") == 1
        assert partitions.canonical_run_index(runs, direction="min") == 2

    def test_unknown_direction_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="objective_direction"):
            partitions.canonical_run_index(self.runs(), direction="minimum")

    def test_none_direction_needs_a_single_run(self):
        """S4.5 сделала none законным, но только для одного прогона.

        До неё направление принимало лишь min и max, а детерминированные методы шли
        через умолчание min. Ансамбль из трёх прогонов при none остаётся ошибкой
        контракта: молчаливого перехода к минимуму нет.
        """
        with pytest.raises(partitions.PartitionError, match="objective_direction"):
            partitions.canonical_run_index(self.runs(), direction="none")
        single = [make_run(seed=0, objective=None, labels=self.LABELS)]
        assert partitions.canonical_run_index(single, direction="none") == 0

    def test_module_directions_mirror_config(self, cfg):
        assert kmeans.OBJECTIVE_DIRECTION == cfg["methods"]["kmeans"]["objective_direction"]
        assert gmm.OBJECTIVE_DIRECTION == cfg["methods"]["gmm"]["objective_direction"]
        assert kmeans.OBJECTIVE_DIRECTION == "min"
        assert gmm.OBJECTIVE_DIRECTION == "max"


# ---------------------------------------------------------------------------
# каноническая нумерация компонент
# ---------------------------------------------------------------------------

class TestCanonicalComponents:
    def test_map_numbers_components_by_smallest_fid(self):
        fids = [fid(11), fid(2), fid(9), fid(1)]
        mapping = partitions.canonical_label_map([7, 7, 3, 3], fids)
        # кластер {0b, 02} имеет минимальный fid 02, кластер {09, 01} — 01
        assert mapping == {3: 0, 7: 1}

    def test_map_agrees_with_canonical_labels(self):
        fids = fids_for(6)
        labels = [4, 4, 1, 1, 9, 9]
        mapping = partitions.canonical_label_map(labels, fids)
        assert [mapping[value] for value in labels] == \
            partitions.canonical_labels(labels, fids).tolist()

    def test_posterior_columns_follow_the_same_map(self):
        """Столбец канонического кластера — это столбец исходной компоненты."""
        fids = [fid(1), fid(3), fid(2)]
        raw_labels = [2, 0, 1]
        mapping = partitions.canonical_label_map(raw_labels, fids)
        # компоненту 2 нашли у наименьшего fid 00000001, поэтому она каноническая 0
        assert mapping == {2: 0, 1: 1, 0: 2}
        posterior = np.array([[0.1, 0.2, 0.7],
                              [0.6, 0.3, 0.1],
                              [0.2, 0.5, 0.3]], dtype=np.float64)
        ordered = partitions.canonical_posterior(posterior, mapping, k=3)
        assert ordered.tolist() == [[0.7, 0.2, 0.1],
                                    [0.1, 0.3, 0.6],
                                    [0.3, 0.5, 0.2]]
        canonical = [mapping[value] for value in raw_labels]
        for row, cluster in enumerate(canonical):
            assert ordered[row, cluster] == ordered[row].max(), row

    def test_incomplete_coverage_is_rejected(self):
        """Пустая компонента не имеет канонического номера — перестановка невозможна."""
        fids = fids_for(3)
        mapping = partitions.canonical_label_map([0, 0, 1], fids)
        posterior = np.full((3, 3), 1.0 / 3.0, dtype=np.float64)
        with pytest.raises(partitions.PartitionError, match="неполна"):
            partitions.canonical_posterior(posterior, mapping, k=3)

    def test_wrong_shape_is_rejected(self):
        fids = fids_for(3)
        mapping = partitions.canonical_label_map([0, 1, 2], fids)
        with pytest.raises(partitions.PartitionError, match="posterior"):
            partitions.canonical_posterior(np.zeros((3, 2), dtype=np.float64),
                                           mapping, k=3)


# ---------------------------------------------------------------------------
# exact-K: диагностика сохраняется, блокируется вся пара
# ---------------------------------------------------------------------------

class TestExactKBlocking:
    def test_is_exact_k_predicate(self):
        assert partitions.is_exact_k(np.array([0, 0, 1, 2]), 3)
        assert not partitions.is_exact_k(np.array([0, 0, 1, 1]), 3)
        assert not partitions.is_exact_k(np.array([0, 0, 2, 2]), 2)

    def test_make_run_keeps_the_offending_seed(self):
        """Прогон с дырой обязан вернуться, а не исчезнуть в исключении."""
        fids = tuple(fids_for(4))
        inverse = np.arange(4, dtype=np.intp)
        run = partitions.make_run(
            np.array([0, 0, 1, 1], dtype=np.int64), algorithm="test", k=3,
            fids_sorted=fids, inverse=inverse, seed=5, objective=1.5,
            diagnostics={"n_empty_hard_components": 1}, enforce_exact_k=False,
        )
        assert run.seed == 5
        assert run.n_clusters == 2
        assert run.diagnostics["n_empty_hard_components"] == 1

    def test_make_run_still_raises_for_by_construction_methods(self):
        fids = tuple(fids_for(4))
        with pytest.raises(partitions.PartitionError, match="exact-K"):
            partitions.make_run(np.array([0, 0, 1, 1], dtype=np.int64),
                                algorithm="test", k=3, fids_sorted=fids,
                                inverse=np.arange(4, dtype=np.intp), seed=None,
                                objective=None)

    def test_one_violation_blocks_the_whole_pair(self):
        runs = [make_run(seed=0, objective=1.0, labels=(0, 1, 2)),
                make_run(seed=1, objective=0.5, labels=(0, 0, 1)),
                make_run(seed=2, objective=2.0, labels=(0, 1, 2))]
        result = partitions.build_result(algorithm="test", k=3, fids=fids_for(3),
                                         runs=runs, enforce_exact_k=False)
        assert result.is_blocked
        assert result.status == "BLOCKED"
        assert result.na_reason == "empty_cluster"
        assert result.canonical_run_index is None
        assert result.canonical_run is None
        assert result.labels_canonical is None
        assert len(result.runs) == 3, "прогоны сохраняются целиком"
        assert result.exact_k_flags == (True, False, True)

    def test_valid_ensemble_is_not_blocked(self):
        runs = [make_run(seed=0, objective=1.0, labels=(0, 1, 2)),
                make_run(seed=1, objective=0.5, labels=(0, 1, 2))]
        result = partitions.build_result(algorithm="test", k=3, fids=fids_for(3),
                                         runs=runs, enforce_exact_k=False)
        assert not result.is_blocked
        assert result.status == "PASS"
        assert result.canonical_run_index == 1

    def test_strict_mode_still_raises(self):
        """Регрессия S3: у average и kmedoids exact-K по построению, дыра — это баг."""
        runs = [make_run(seed=0, objective=1.0, labels=(0, 0, 1))]
        with pytest.raises(partitions.PartitionError, match="exact-K"):
            partitions.build_result(algorithm="test", k=3, fids=fids_for(3), runs=runs)

    def test_na_reason_is_from_the_frozen_dictionary(self, cfg):
        assert partitions.EXACT_K_NA_REASON in formats.na_reasons(cfg)


# ---------------------------------------------------------------------------
# как заблокированная пара выглядит в артефактах
# ---------------------------------------------------------------------------

class TestBlockedArtifacts:
    @pytest.fixture()
    def blocked(self):
        runs = [make_run(seed=0, objective=1.0, labels=(0, 1, 2)),
                make_run(seed=1, objective=0.5, labels=(0, 0, 1))]
        return partitions.build_result(algorithm="kmeans", k=3, fids=fids_for(3),
                                       runs=runs, enforce_exact_k=False)

    def test_every_row_of_the_pair_is_blocked(self, cfg, blocked):
        frame = partition_io.runs_frame(cfg, [blocked], run_id=RUN_ID)
        assert len(frame) == 2
        assert (frame["status"] == "BLOCKED").all()
        assert (frame["na_reason"] == "empty_cluster").all()
        assert frame["exact_k_ok"].tolist() == [True, False], \
            "собственное нарушение сида остаётся видимым отдельно от статуса пары"

    def test_no_row_is_marked_canonical(self, cfg, blocked):
        frame = partition_io.runs_frame(cfg, [blocked], run_id=RUN_ID)
        assert not frame["is_canonical"].any()

    def test_labels_of_every_seed_are_still_written(self, cfg, blocked,
                                                    research_tmp_dir):
        written = partition_io.write_partitions(cfg, [blocked], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_parquet(written["partition_labels"])
        assert sorted(frame["seed"].unique().tolist()) == [0, 1]
        assert len(frame) == 2 * len(blocked.fids)

    def test_status_uses_the_frozen_vocabulary(self, cfg, blocked):
        frame = partition_io.runs_frame(cfg, [blocked], run_id=RUN_ID)
        assert set(frame["status"]) <= set(cfg["checks"]["status_values"])
        for reason in frame["na_reason"]:
            assert formats.check_na_reason(cfg, reason) == []


# ---------------------------------------------------------------------------
# регрессия: distance-based методы контракт не поменяли
# ---------------------------------------------------------------------------

class TestDistanceMethodsUnchanged:
    DISTANCE = np.array([
        [0.0, 0.05, 0.9, 0.9],
        [0.05, 0.0, 0.9, 0.9],
        [0.9, 0.9, 0.0, 0.05],
        [0.9, 0.9, 0.05, 0.0],
    ], dtype=np.float64)

    def test_average_still_returns_a_canonical_run(self):
        result = average.fit_partition(self.DISTANCE, 2, fids=fids_for(4))
        assert result.canonical_run_index == 0
        assert result.status == "PASS"
        assert result.labels_canonical is not None

    def test_kmedoids_still_minimises_objective(self):
        result = kmedoids.fit_partition(self.DISTANCE, 2, fids=fids_for(4),
                                        seeds=range(5))
        objectives = [run.objective for run in result.runs]
        assert result.canonical_run.objective == pytest.approx(min(objectives))
        assert result.status == "PASS"

    def test_distance_methods_have_no_posterior(self):
        result = average.fit_partition(self.DISTANCE, 2, fids=fids_for(4))
        assert all(run.posterior is None for run in result.runs)
