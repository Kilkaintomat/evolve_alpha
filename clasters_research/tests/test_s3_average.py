"""Синтетические тесты average linkage.

Назначение: проверить восстановление очевидных блоков, singleton, native objective,
            детерминизм и полный обход дерева при замороженных флагах sklearn.
Входы:      только небольшие float64-матрицы в памяти и config.json.
Выходы:     assertions pytest; данные проекта не читаются.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.4 и §7.3 (сессия S3).
"""
from __future__ import annotations

import numpy as np
import pytest
from sklearn.cluster import AgglomerativeClustering

from clasters import average, partitions


def fid(index: int) -> str:
    return f"{index:08x}"


def fids_for(n_points: int) -> list[str]:
    return [fid(index) for index in range(n_points)]


def block_distance(sizes: tuple[int, ...], *, within: float = 0.05,
                   between: float = 0.9) -> np.ndarray:
    n_points = sum(sizes)
    matrix = np.full((n_points, n_points), float(between), dtype=np.float64)
    start = 0
    for size in sizes:
        matrix[start:start + size, start:start + size] = float(within)
        start += size
    np.fill_diagonal(matrix, 0.0)
    return matrix


def blocks_of(labels: np.ndarray, sizes: tuple[int, ...]) -> list[set[int]]:
    """Фактическая группировка индексов по кластерам."""
    groups: dict[int, set[int]] = {}
    for index, value in enumerate(labels.tolist()):
        groups.setdefault(int(value), set()).add(index)
    return [groups[key] for key in sorted(groups)]


# ---------------------------------------------------------------------------
# очевидные блоки и singleton
# ---------------------------------------------------------------------------

class TestObviousStructure:
    def test_recovers_three_well_separated_blocks(self):
        sizes = (4, 3, 3)
        run = average.fit_once(block_distance(sizes), 3, fids=fids_for(10))
        assert blocks_of(run.labels, sizes) == [{0, 1, 2, 3}, {4, 5, 6}, {7, 8, 9}]

    def test_singleton_block_stays_alone(self):
        sizes = (4, 3, 1)
        run = average.fit_once(block_distance(sizes), 3, fids=fids_for(8))
        groups = blocks_of(run.labels, sizes)
        assert {7} in groups
        assert sorted(len(group) for group in groups) == [1, 3, 4]

    def test_every_singleton_at_k_equals_n_minus_one(self):
        """Верхний край решётки: почти все кластеры одиночные, exact-K обязан держаться."""
        run = average.fit_once(block_distance((4, 3, 3)), 9, fids=fids_for(10))
        sizes = sorted(partitions.cluster_sizes(run.labels, 9))
        assert sizes == [1, 1, 1, 1, 1, 1, 1, 1, 2]

    def test_no_medoids_are_reported(self):
        run = average.fit_once(block_distance((4, 3, 3)), 3, fids=fids_for(10))
        assert run.medoids == ()


# ---------------------------------------------------------------------------
# native objective
# ---------------------------------------------------------------------------

class TestNativeObjective:
    @pytest.mark.parametrize("k", [2, 3, 5, 9])
    def test_matches_last_included_merge_height(self, k):
        # fids_for уже возрастает, поэтому внутренняя сортировка по fid ничего не
        # переставляет и sklearn здесь получает ровно ту же матрицу, что и метод
        matrix, fids = block_distance((4, 3, 3)), fids_for(10)
        assert fids == sorted(fids)
        model = AgglomerativeClustering(n_clusters=k, **average.PARAMS)
        model.fit(matrix)
        expected = float(model.distances_[len(fids) - k - 1])
        assert average.fit_once(matrix, k, fids=fids).objective == pytest.approx(expected)

    def test_last_included_is_below_first_excluded(self):
        run = average.fit_once(block_distance((4, 3, 3)), 3, fids=fids_for(10))
        diagnostics = run.diagnostics
        assert diagnostics["last_included_merge_height"] == pytest.approx(run.objective)
        assert diagnostics["first_excluded_merge_height"] >= run.objective

    def test_objective_grows_as_k_falls(self):
        """Высота среза монотонна по K: чем меньше кластеров, тем выше слияние."""
        matrix, fids = block_distance((4, 3, 3)), fids_for(10)
        heights = [average.fit_once(matrix, k, fids=fids).objective for k in (9, 5, 3, 2)]
        assert heights == sorted(heights)

    def test_cut_index_rule_holds_at_the_first_merge(self):
        """Нижний край: при K = n-1 выполнено ровно одно слияние, самое низкое."""
        matrix, fids = block_distance((3, 3)), fids_for(6)
        run = average.fit_once(matrix, 5, fids=fids)
        assert run.diagnostics["cut_index"] == 0
        assert run.objective == pytest.approx(run.diagnostics["merge_height_min"])
        assert run.n_iter == 1


# ---------------------------------------------------------------------------
# дерево и замороженные флаги
# ---------------------------------------------------------------------------

class TestTreeDiagnostics:
    def test_tree_is_full(self):
        run = average.fit_once(block_distance((4, 3, 3)), 3, fids=fids_for(10))
        assert run.diagnostics["n_merges"] == 9
        assert run.diagnostics["tree_is_full"] is True
        assert run.diagnostics["cut_index"] == 10 - 3 - 1

    def test_merge_heights_are_monotone(self):
        run = average.fit_once(block_distance((5, 4, 3)), 4, fids=fids_for(12))
        assert run.diagnostics["merge_heights_monotone"] is True
        assert run.diagnostics["max_merge_height_inversion"] == pytest.approx(0.0)

    def test_frozen_flags_are_recorded_in_diagnostics(self):
        run = average.fit_once(block_distance((4, 3, 3)), 3, fids=fids_for(10))
        assert run.diagnostics["params"]["compute_distances"] is True
        assert run.diagnostics["params"]["compute_full_tree"] is True
        assert run.diagnostics["params"]["metric"] == "precomputed"
        assert run.diagnostics["params"]["linkage"] == "average"

    def test_n_iter_counts_performed_merges(self):
        run = average.fit_once(block_distance((4, 3, 3)), 3, fids=fids_for(10))
        assert run.n_iter == 10 - 3

    def test_without_compute_distances_sklearn_has_no_attribute(self):
        """Причина, по которой флаг заморожен: без него native objective недостижим."""
        model = AgglomerativeClustering(n_clusters=3, metric="precomputed",
                                        linkage="average")
        model.fit(block_distance((4, 3, 3)))
        assert not hasattr(model, "distances_")


# ---------------------------------------------------------------------------
# детерминизм
# ---------------------------------------------------------------------------

class TestDeterminism:
    def test_repeated_runs_are_identical(self):
        matrix, fids = block_distance((5, 4, 3)), fids_for(12)
        first = average.fit_once(matrix, 4, fids=fids)
        second = average.fit_once(matrix, 4, fids=fids)
        assert np.array_equal(first.labels, second.labels)
        assert first.objective == second.objective
        assert first.seed is None and second.seed is None

    def test_seed_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="детерминирован"):
            average.fit_once(block_distance((3, 3)), 2, fids=fids_for(6), seed=0)

    def test_fit_partition_rejects_seeds(self):
        with pytest.raises(partitions.PartitionError, match="детерминирован"):
            average.fit_partition(block_distance((3, 3)), 2, fids=fids_for(6),
                                  seeds=[0, 1])

    def test_fit_partition_stores_exactly_one_run(self):
        result = average.fit_partition(block_distance((5, 4, 3)), 4, fids=fids_for(12))
        assert len(result.runs) == 1
        assert result.canonical_run_index == 0
        assert result.seeds == (None,)
        assert result.runs[0].converged is True
        assert np.array_equal(result.labels_canonical, result.runs[0].labels)
        assert result.algorithm == average.ALGORITHM
