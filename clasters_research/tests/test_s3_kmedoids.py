"""Синтетические тесты локального K-Medoids.

Назначение: проверить инициализацию k-medoids++, нулевые расстояния, оба тай-брейка,
            политику max_iter, сохранение всех сидов, выбор канонического прогона и
            отсутствие улучшающего one-swap у канонического результата.
Входы:      только небольшие float64-матрицы в памяти и config.json.
Выходы:     assertions pytest; данные проекта не читаются.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.6 и §7.3 (сессия S3).
"""
from __future__ import annotations

import itertools

import numpy as np
import pytest

from clasters import kmedoids, partitions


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


#: два плотных блока по две точки: минимальный пример с равными вариантами SWAP
TWO_PAIRS = np.array([
    [0.0, 0.1, 0.9, 0.9],
    [0.1, 0.0, 0.9, 0.9],
    [0.9, 0.9, 0.0, 0.1],
    [0.9, 0.9, 0.1, 0.0],
], dtype=np.float64)


# ---------------------------------------------------------------------------
# генератор и инициализация k-medoids++
# ---------------------------------------------------------------------------

class TestInitialisation:
    def test_generator_is_pcg64(self):
        rng = kmedoids.make_rng(7)
        assert isinstance(rng, np.random.Generator)
        assert isinstance(rng.bit_generator, np.random.PCG64)

    def test_generator_differs_from_numpy_defaults(self):
        """Именно поэтому генератор закреплён явно, а не оставлен умолчанию."""
        pinned = kmedoids.make_rng(0).integers(1000, size=5).tolist()
        legacy = np.random.RandomState(0).randint(1000, size=5).tolist()
        assert pinned != legacy

    @pytest.mark.parametrize("seed", [0, 1, 5, 19])
    def test_first_medoid_is_uniform_over_fid_sorted_candidates(self, seed):
        matrix = block_distance((4, 3, 3))
        expected = int(kmedoids.make_rng(seed).integers(matrix.shape[0]))
        chosen = kmedoids.initial_medoids(matrix, 1, rng=kmedoids.make_rng(seed))
        assert chosen.medoids == [expected]
        assert chosen.n_zero_weight_fallbacks == 0

    @pytest.mark.parametrize("seed", list(range(20)))
    def test_next_medoid_weight_is_squared_distance(self, seed):
        """Точка на нулевом расстоянии от медоида получает нулевой вес и не выбирается.

        Дубликаты 0 и 1 неразличимы, точка 2 удалена от обеих. При любом первом
        медоиде второй обязан оказаться точкой 2 — при равномерном выборе это было
        бы не так.
        """
        matrix = np.array([
            [0.0, 0.0, 1.0],
            [0.0, 0.0, 1.0],
            [1.0, 1.0, 0.0],
        ], dtype=np.float64)
        chosen = kmedoids.initial_medoids(matrix, 2, rng=kmedoids.make_rng(seed))
        assert 2 in chosen.medoids
        assert chosen.n_zero_weight_fallbacks == 0

    @pytest.mark.parametrize("seed", [0, 3, 11])
    def test_zero_weight_sum_falls_back_to_smallest_unselected_fid(self, seed):
        """Все расстояния нулевые: веса вырождены, работает единственный fallback."""
        matrix = np.zeros((6, 6), dtype=np.float64)
        first = int(kmedoids.make_rng(seed).integers(6))
        chosen = kmedoids.initial_medoids(matrix, 3, rng=kmedoids.make_rng(seed))
        expected_extra = [index for index in range(6) if index != first][:2]
        assert chosen.medoids == sorted([first, *expected_extra])
        assert chosen.n_zero_weight_fallbacks == 2

    def test_medoids_are_returned_in_fid_order(self):
        matrix = block_distance((4, 3, 3))
        chosen = kmedoids.initial_medoids(matrix, 4, rng=kmedoids.make_rng(2))
        assert chosen.medoids == sorted(chosen.medoids)
        assert len(set(chosen.medoids)) == 4

    def test_k_out_of_range_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="вне диапазона"):
            kmedoids.initial_medoids(block_distance((2, 2)), 5,
                                     rng=kmedoids.make_rng(0))


# ---------------------------------------------------------------------------
# назначение: тай-брейки и exact-K при нулевых расстояниях
# ---------------------------------------------------------------------------

class TestAssignment:
    def test_equal_distance_goes_to_smaller_medoid_fid(self):
        matrix = np.array([
            [0.0, 0.8, 0.5, 0.7],
            [0.8, 0.0, 0.5, 0.7],
            [0.5, 0.5, 0.0, 0.3],
            [0.7, 0.7, 0.3, 0.0],
        ], dtype=np.float64)
        stats = kmedoids.nearest_stats(matrix, [0, 1])
        assert int(stats.nearest_slot[2]) == 0, "равные 0.5 — выигрывает меньший fid"
        assert stats.d1[2] == pytest.approx(0.5)
        assert stats.d2[2] == pytest.approx(0.5)

    def test_medoid_belongs_to_its_own_cluster(self):
        """При нулевом расстоянии между разными факторами это и держит exact-K."""
        matrix = np.zeros((4, 4), dtype=np.float64)
        stats = kmedoids.nearest_stats(matrix, [0, 1])
        assert stats.nearest_slot.tolist() == [0, 0, 0, 0]
        labels = kmedoids.labels_from(stats, [0, 1])
        assert labels.tolist() == [0, 1, 0, 0]

    def test_medoids_must_be_sorted(self):
        with pytest.raises(partitions.PartitionError, match="возрастанию"):
            kmedoids.nearest_stats(block_distance((2, 2)), [2, 0])

    def test_single_medoid_has_infinite_second_distance(self):
        stats = kmedoids.nearest_stats(TWO_PAIRS, [0])
        assert np.isinf(stats.d2).all()
        assert stats.objective == pytest.approx(0.1 + 0.9 + 0.9)

    def test_objective_matches_direct_computation(self):
        matrix = block_distance((4, 3, 3))
        stats = kmedoids.nearest_stats(matrix, [1, 5, 8])
        assert stats.objective == pytest.approx(kmedoids.objective_of(matrix, [1, 5, 8]))

    def test_zero_distances_keep_exact_k(self):
        matrix = np.zeros((8, 8), dtype=np.float64)
        run = kmedoids.fit_once(matrix, 3, fids=fids_for(8), seed=0)
        assert run.n_clusters == 3
        assert sorted(partitions.cluster_sizes(run.labels, 3)) == [1, 1, 6]
        assert run.objective == pytest.approx(0.0)
        assert run.converged is True


# ---------------------------------------------------------------------------
# полный перебор SWAP и его тай-брейк
# ---------------------------------------------------------------------------

class TestSwap:
    def test_equal_swaps_pick_the_lexicographically_smallest_pair(self):
        """Из [0,1] четыре замены дают одно и то же улучшение; берётся (0, 2)."""
        stats = kmedoids.nearest_stats(TWO_PAIRS, [0, 1])
        swap = kmedoids.best_swap(TWO_PAIRS, [0, 1], stats)
        assert (swap.outgoing, swap.incoming) == (0, 2)
        assert swap.delta == pytest.approx(0.2 - 1.8)

    def test_delta_equals_exact_objective_change(self):
        stats = kmedoids.nearest_stats(TWO_PAIRS, [0, 1])
        swap = kmedoids.best_swap(TWO_PAIRS, [0, 1], stats)
        before = kmedoids.objective_of(TWO_PAIRS, [0, 1])
        after = kmedoids.objective_of(TWO_PAIRS, [1, swap.incoming])
        assert swap.delta == pytest.approx(after - before)

    def test_no_candidates_returns_none(self):
        matrix = block_distance((2, 2))
        stats = kmedoids.nearest_stats(matrix, [0, 1, 2, 3])
        assert kmedoids.best_swap(matrix, [0, 1, 2, 3], stats) is None

    def test_delta_is_exact_for_every_pair(self):
        """Формула через первый и второй ближайшие обязана совпадать с перебором в лоб."""
        matrix = block_distance((4, 3, 3))
        medoids = [0, 1, 4]
        stats = kmedoids.nearest_stats(matrix, medoids)
        before = kmedoids.objective_of(matrix, medoids)
        best = kmedoids.best_swap(matrix, medoids, stats)
        exact = min(
            kmedoids.objective_of(matrix, sorted(set(medoids) - {out} | {incoming}))
            for out in medoids
            for incoming in range(10) if incoming not in medoids
        )
        assert before + best.delta == pytest.approx(exact)


# ---------------------------------------------------------------------------
# политика max_iter
# ---------------------------------------------------------------------------

class TestRefine:
    def test_max_iter_zero_is_reported_as_not_converged(self):
        result = kmedoids.refine(TWO_PAIRS, [0, 1], max_iter=0)
        assert result.converged is False
        assert result.n_iter == 0
        assert result.last_delta == pytest.approx(-1.6)
        assert result.medoids == [0, 1]

    def test_one_swap_is_enough_here(self):
        result = kmedoids.refine(TWO_PAIRS, [0, 1], max_iter=1)
        assert result.converged is True
        assert result.n_iter == 1
        assert result.medoids == [1, 2]
        assert result.objective == pytest.approx(0.2)

    def test_converged_means_no_improving_swap_remains(self):
        result = kmedoids.refine(TWO_PAIRS, [0, 1])
        remaining = kmedoids.best_swap(TWO_PAIRS, result.medoids, result.stats)
        assert result.converged is True
        assert remaining is None or remaining.delta > -kmedoids.IMPROVEMENT_ATOL

    def test_negative_max_iter_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="max_iter"):
            kmedoids.refine(TWO_PAIRS, [0, 1], max_iter=-1)

    def test_max_iter_policy_reaches_the_run_honestly(self):
        """converged определяется полным перебором, а не фактом выхода из цикла."""
        run = kmedoids.fit_once(block_distance((4, 3, 3)), 3, fids=fids_for(10),
                                seed=0, max_iter=0)
        assert run.n_iter == 0
        assert run.diagnostics["max_iter"] == 0
        assert run.diagnostics["n_swaps"] == 0
        assert run.converged == (run.diagnostics["last_delta"] is None
                                 or run.diagnostics["last_delta"]
                                 > -kmedoids.IMPROVEMENT_ATOL)


# ---------------------------------------------------------------------------
# ансамбль сидов и канонический прогон
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def ensemble():
    matrix, fids = block_distance((5, 4, 3)), fids_for(12)
    return matrix, fids, kmedoids.fit_partition(matrix, 3, fids=fids)


class TestEnsemble:
    def test_all_twenty_seeds_are_kept(self, ensemble):
        _matrix, _fids, result = ensemble
        assert len(result.runs) == 20
        assert result.seeds == tuple(range(20))
        assert list(kmedoids.SEEDS) == list(range(20))

    def test_every_run_returns_exact_k(self, ensemble):
        _matrix, _fids, result = ensemble
        assert all(run.n_clusters == 3 for run in result.runs)

    def test_every_run_reports_its_medoids(self, ensemble):
        _matrix, fids, result = ensemble
        for run in result.runs:
            assert len(run.medoids) == 3
            assert list(run.medoids) == sorted(run.medoids)
            assert set(run.medoids) <= set(fids)

    def test_canonical_run_has_the_minimal_objective(self, ensemble):
        _matrix, _fids, result = ensemble
        objectives = [run.objective for run in result.runs]
        canonical = result.canonical_run
        assert canonical.objective == pytest.approx(min(objectives))
        ties = [run.seed for run in result.runs
                if run.objective == canonical.objective]
        assert canonical.seed == min(ties), "при равном objective побеждает меньший seed"

    def test_canonical_labels_come_from_the_canonical_run(self, ensemble):
        _matrix, _fids, result = ensemble
        assert np.array_equal(result.labels_canonical, result.canonical_run.labels)

    def test_no_improving_one_swap_for_the_canonical_result(self, ensemble):
        """Локальная оптимальность канонического разбиения проверяется перебором в лоб."""
        matrix, fids, result = ensemble
        position = {value: index for index, value in enumerate(sorted(fids))}
        medoids = sorted(position[value] for value in result.canonical_run.medoids)
        objective = kmedoids.objective_of(matrix, medoids)
        assert objective == pytest.approx(result.canonical_run.objective)
        others = [index for index in range(len(fids)) if index not in medoids]
        for outgoing, incoming in itertools.product(medoids, others):
            candidate = sorted(set(medoids) - {outgoing} | {incoming})
            assert kmedoids.objective_of(matrix, candidate) >= \
                objective - kmedoids.IMPROVEMENT_ATOL, (outgoing, incoming)

    def test_seed_is_required(self):
        with pytest.raises(partitions.PartitionError, match="seed"):
            kmedoids.fit_once(TWO_PAIRS, 2, fids=fids_for(4), seed=None)

    def test_empty_seed_list_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="сидов пуст"):
            kmedoids.fit_partition(TWO_PAIRS, 2, fids=fids_for(4), seeds=[])

    def test_same_seed_reproduces_the_same_run(self):
        matrix, fids = block_distance((5, 4, 3)), fids_for(12)
        first = kmedoids.fit_once(matrix, 4, fids=fids, seed=13)
        second = kmedoids.fit_once(matrix, 4, fids=fids, seed=13)
        assert np.array_equal(first.labels, second.labels)
        assert first.objective == second.objective
        assert first.medoids == second.medoids

    def test_recovers_obvious_blocks(self, ensemble):
        _matrix, _fids, result = ensemble
        labels = result.labels_canonical.tolist()
        assert labels[:5] == [labels[0]] * 5
        assert labels[5:9] == [labels[5]] * 4
        assert labels[9:] == [labels[9]] * 3
        assert len({labels[0], labels[5], labels[9]}) == 3
