"""Синтетические тесты общего слоя S5: контракт k_abs и направление none.

Назначение: проверить третий валидатор входа (dtype, форма, fid, конечность,
            диапазон, симметрия, единичная диагональ), запрет автоматического
            ремонта, перестановку обеих осей и единственность прогона при
            objective_direction = none, включая регрессию average.
Входы:      только небольшие float64-матрицы в памяти и замороженный config.json.
Выходы:     assertions pytest; данные проекта не читаются.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.12 и §7.3 (сессии S4.5 и S5).
"""
from __future__ import annotations

import numpy as np
import pytest

from clasters import average, partitions

FIDS = ("f01", "f02", "f03", "f04")


def similarity(values: tuple[tuple[float, ...], ...] | None = None) -> np.ndarray:
    """Маленькая законная матрица сходства с единичной диагональю."""
    if values is None:
        values = ((1.00, 0.81, 0.04, 0.09),
                  (0.81, 1.00, 0.16, 0.01),
                  (0.04, 0.16, 1.00, 0.64),
                  (0.09, 0.01, 0.64, 1.00))
    return np.array(values, dtype=np.float64)


def block_similarity(sizes: tuple[int, ...], *, inside: float = 0.9,
                     outside: float = 0.05) -> np.ndarray:
    """Блочная матрица сходства: очевидные группы плюс слабая связь между ними."""
    n_points = sum(sizes)
    matrix = np.full((n_points, n_points), outside, dtype=np.float64)
    start = 0
    for size in sizes:
        matrix[start:start + size, start:start + size] = inside
        start += size
    np.fill_diagonal(matrix, 1.0)
    return matrix


def distance(matrix: np.ndarray) -> np.ndarray:
    """Матрица расстояний из той же геометрии: d = 1 - k."""
    out = 1.0 - np.asarray(matrix, dtype=np.float64)
    np.fill_diagonal(out, 0.0)
    return out


# ---------------------------------------------------------------------------
# контракт входа
# ---------------------------------------------------------------------------

class TestSimilarityContract:
    def test_valid_matrix_passes_unchanged(self):
        matrix = similarity()
        before = matrix.copy()
        checked = partitions.check_similarity_matrix(matrix, FIDS)
        assert checked is matrix
        assert np.array_equal(matrix, before), "валидатор не имеет права менять вход"

    def test_float32_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="float64"):
            partitions.check_similarity_matrix(similarity().astype(np.float32), FIDS)

    def test_rectangular_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="квадратной"):
            partitions.check_similarity_matrix(similarity()[:, :3], FIDS)

    def test_one_dimensional_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="квадратной"):
            partitions.check_similarity_matrix(np.ones(4, dtype=np.float64), FIDS)

    def test_shape_must_match_fids(self):
        with pytest.raises(partitions.PartitionError, match="числом fid"):
            partitions.check_similarity_matrix(similarity(), FIDS[:3])

    @pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
    def test_non_finite_is_rejected(self, value):
        matrix = similarity()
        matrix[0, 1] = matrix[1, 0] = value
        with pytest.raises(partitions.PartitionError, match="NaN"):
            partitions.check_similarity_matrix(matrix, FIDS)

    def test_negative_similarity_is_rejected(self):
        matrix = similarity()
        matrix[0, 2] = matrix[2, 0] = -1e-9
        with pytest.raises(partitions.PartitionError, match="отрицательно"):
            partitions.check_similarity_matrix(matrix, FIDS)

    def test_similarity_above_one_is_rejected(self):
        matrix = similarity()
        matrix[0, 1] = matrix[1, 0] = 1.0 + 1e-9
        with pytest.raises(partitions.PartitionError, match="больше единицы"):
            partitions.check_similarity_matrix(matrix, FIDS)

    def test_rounding_above_one_is_inside_the_tolerance(self):
        """Граница именно 1 + max_atol, а не жёсткая единица."""
        matrix = similarity()
        matrix[0, 1] = matrix[1, 0] = 1.0 + partitions.SIMILARITY_MAX_ATOL / 2
        assert partitions.check_similarity_matrix(matrix, FIDS) is matrix

    def test_asymmetry_is_rejected(self):
        matrix = similarity()
        matrix[0, 1] = matrix[1, 0] + 1e-9
        with pytest.raises(partitions.PartitionError, match="несимметрична"):
            partitions.check_similarity_matrix(matrix, FIDS)

    def test_asymmetry_inside_the_tolerance_passes(self):
        matrix = similarity()
        matrix[0, 1] = matrix[1, 0] + partitions.SIMILARITY_SYMMETRY_ATOL / 2
        assert partitions.check_similarity_matrix(matrix, FIDS) is matrix

    def test_non_unit_diagonal_is_rejected(self):
        matrix = similarity()
        matrix[2, 2] = 0.99
        with pytest.raises(partitions.PartitionError, match="единичной"):
            partitions.check_similarity_matrix(matrix, FIDS)

    def test_zero_diagonal_of_a_distance_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="единичной"):
            partitions.check_similarity_matrix(distance(similarity()), FIDS)

    def test_similarity_is_not_accepted_by_the_distance_validator(self):
        with pytest.raises(partitions.PartitionError):
            partitions.check_matrix(similarity(), FIDS)

    def test_duplicate_fid_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="уникальны"):
            partitions.check_similarity_inputs(similarity(), 2,
                                               fids=("a", "b", "b", "c"))

    @pytest.mark.parametrize("k", [0, 5, -1])
    def test_k_out_of_range_is_rejected(self, k):
        with pytest.raises(partitions.PartitionError, match="вне диапазона"):
            partitions.check_similarity_inputs(similarity(), k, fids=FIDS)

    def test_k_is_optional_for_discovery(self):
        """У discovery-методов K на входе не существует, подставлять его нельзя."""
        matrix, k, fids = partitions.check_similarity_inputs(similarity(), None,
                                                             fids=FIDS)
        assert k is None
        assert fids == FIDS
        assert matrix.shape == (4, 4)


# ---------------------------------------------------------------------------
# запрет ремонта
# ---------------------------------------------------------------------------

class TestNoRepair:
    def test_asymmetric_input_is_not_symmetrised(self):
        matrix = similarity()
        matrix[0, 1] = 0.5
        before = matrix.copy()
        with pytest.raises(partitions.PartitionError):
            partitions.check_similarity_matrix(matrix, FIDS)
        assert np.array_equal(matrix, before), "симметризация запрещена"

    def test_out_of_range_input_is_not_clipped(self):
        matrix = similarity()
        matrix[0, 1] = matrix[1, 0] = 2.0
        before = matrix.copy()
        with pytest.raises(partitions.PartitionError):
            partitions.check_similarity_matrix(matrix, FIDS)
        assert np.array_equal(matrix, before), "обрезка значений запрещена"

    def test_diagonal_is_not_rewritten(self):
        matrix = similarity()
        matrix[1, 1] = 0.0
        before = matrix.copy()
        with pytest.raises(partitions.PartitionError):
            partitions.check_similarity_matrix(matrix, FIDS)
        assert np.array_equal(matrix, before), "перезапись диагонали запрещена"

    def test_valid_input_is_not_copied_or_reordered(self):
        matrix = similarity()
        checked, _k, _fids = partitions.check_similarity_inputs(matrix, 2, fids=FIDS)
        assert checked is matrix, "проверка не подменяет объект и не пересобирает его"


# ---------------------------------------------------------------------------
# перестановка обеих осей
# ---------------------------------------------------------------------------

class TestSortedView:
    def test_both_axes_are_permuted(self):
        fids = ("f03", "f01", "f02")
        matrix = np.array([[1.0, 0.2, 0.3],
                           [0.2, 1.0, 0.5],
                           [0.3, 0.5, 1.0]], dtype=np.float64)
        sorted_matrix, sorted_fids, order, inverse = partitions.sorted_view(matrix, fids)
        assert sorted_fids == ("f01", "f02", "f03")
        assert np.array_equal(np.diag(sorted_matrix), np.ones(3))
        # сходство f01 и f02 стояло на позиции (1, 2) исходной матрицы
        assert sorted_matrix[0, 1] == matrix[1, 2]
        assert np.array_equal(order, np.array([1, 2, 0]))
        assert np.array_equal(sorted_matrix[inverse][:, inverse], matrix)

    def test_permutation_keeps_the_contract_valid(self):
        matrix = block_similarity((3, 3))
        fids = tuple(f"f{index:02d}" for index in (5, 4, 3, 2, 1, 0))
        sorted_matrix, sorted_fids, _order, _inverse = partitions.sorted_view(matrix, fids)
        assert partitions.check_similarity_matrix(sorted_matrix, sorted_fids) is \
            sorted_matrix


# ---------------------------------------------------------------------------
# objective_direction = none
# ---------------------------------------------------------------------------

def make_run(seed, objective, *, labels=(0, 0, 1)):
    return partitions.PartitionRun(seed=seed,
                                   labels=np.asarray(labels, dtype=np.int64),
                                   objective=objective, medoids=(), converged=True,
                                   n_iter=0)


class TestNoneDirection:
    def test_single_run_gives_index_zero(self):
        runs = [make_run(0, None)]
        assert partitions.canonical_run_index(runs, direction="none") == 0

    def test_single_run_with_objective_is_still_index_zero(self):
        """У average objective есть, но при none он не читается вовсе."""
        runs = [make_run(None, 0.42)]
        assert partitions.canonical_run_index(runs, direction="none") == 0

    def test_two_runs_are_rejected(self):
        runs = [make_run(0, None), make_run(1, None)]
        with pytest.raises(partitions.PartitionError, match="objective_direction"):
            partitions.canonical_run_index(runs, direction="none")

    def test_two_runs_with_objective_are_rejected_too(self):
        """Молчаливого перехода к min при появлении второго прогона нет."""
        runs = [make_run(0, 5.0), make_run(1, 1.0)]
        with pytest.raises(partitions.PartitionError, match="один прогон"):
            partitions.canonical_run_index(runs, direction="none")

    def test_unknown_direction_is_still_rejected(self):
        with pytest.raises(partitions.PartitionError, match="objective_direction"):
            partitions.canonical_run_index([make_run(0, 1.0)], direction="minimum")

    def test_min_and_max_are_unchanged(self):
        runs = [make_run(0, 5.0), make_run(1, 1.0), make_run(2, 3.0)]
        assert partitions.canonical_run_index(runs, direction="min") == 1
        assert partitions.canonical_run_index(runs, direction="max") == 0

    def test_build_result_rejects_two_runs_at_none(self):
        runs = [make_run(0, None), make_run(1, None)]
        with pytest.raises(partitions.PartitionError, match="objective_direction"):
            partitions.build_result(algorithm="spectral", k=2,
                                    fids=("a", "b", "c"), runs=runs, direction="none")


# ---------------------------------------------------------------------------
# регрессия average: результат не изменился
# ---------------------------------------------------------------------------

class TestAverageRegression:
    FIDS = tuple(f"f{index:02d}" for index in range(6))

    def matrix(self) -> np.ndarray:
        return distance(block_similarity((3, 3)))

    def test_average_uses_the_none_path(self):
        assert average.OBJECTIVE_DIRECTION == "none"

    def test_single_run_result_is_canonical(self):
        result = average.fit_partition(self.matrix(), 2, fids=self.FIDS)
        assert len(result.runs) == 1
        assert result.canonical_run_index == 0
        assert result.status == "PASS"
        assert result.canonical_run is result.runs[0]

    def test_objective_is_still_the_merge_height(self):
        """Направление none не обнуляет native_objective и не меняет его число."""
        result = average.fit_partition(self.matrix(), 2, fids=self.FIDS)
        run = result.runs[0]
        assert run.objective is not None
        assert run.objective == run.diagnostics["last_included_merge_height"]
        assert run.seed is None

    def test_labels_are_unchanged_by_the_direction(self):
        matrix = self.matrix()
        run = average.fit_once(matrix, 2, fids=self.FIDS, seed=None)
        result = average.fit_partition(matrix, 2, fids=self.FIDS)
        assert np.array_equal(result.labels_canonical, run.labels)
        assert set(run.labels.tolist()) == {0, 1}

    def test_seeds_are_still_forbidden(self):
        with pytest.raises(partitions.PartitionError, match="детерминирован"):
            average.fit_partition(self.matrix(), 2, fids=self.FIDS, seeds=(0,))
