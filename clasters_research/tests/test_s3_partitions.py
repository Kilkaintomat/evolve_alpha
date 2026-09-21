"""Синтетические тесты общего интерфейса разбиений S3.

Назначение: проверить единый контракт fit_once/fit_partition, канонизацию labels,
            инвариантность к порядку факторов, exact-K и формат обоих артефактов.
Входы:      только небольшие float64-матрицы в памяти и замороженный config.json.
Выходы:     assertions pytest; данные проекта здесь не читаются, parquet exp33 не открывается.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.9-п.11 и §7.3 (сессия S3).
"""
from __future__ import annotations

import dataclasses
import inspect

import numpy as np
import pandas as pd
import pytest

from clasters import (average, formats, grid, kmedoids, partition_io,
                      partitions, paths)
from clasters.paths import PathGuardError

RUN_ID = "20260904T000000Z__cfg0123abcd"


def fid(index: int) -> str:
    """Тот же вид идентификатора, что у реальных факторов: восемь hex-символов."""
    return f"{index:08x}"


def fids_for(n_points: int) -> list[str]:
    return [fid(index) for index in range(n_points)]


def block_distance(sizes: tuple[int, ...], *, within: float = 0.05,
                   between: float = 0.9) -> np.ndarray:
    """Очевидные блоки: внутри блока близко, между блоками далеко."""
    n_points = sum(sizes)
    matrix = np.full((n_points, n_points), float(between), dtype=np.float64)
    start = 0
    for size in sizes:
        matrix[start:start + size, start:start + size] = float(within)
        start += size
    np.fill_diagonal(matrix, 0.0)
    return matrix


def permute(matrix: np.ndarray, fids: list[str], order: list[int]
            ) -> tuple[np.ndarray, list[str]]:
    """Переставить строки, столбцы и fid одной и той же перестановкой."""
    index = np.asarray(order, dtype=np.intp)
    return np.ascontiguousarray(matrix[np.ix_(index, index)]), [fids[i] for i in order]


# ---------------------------------------------------------------------------
# единый интерфейс
# ---------------------------------------------------------------------------

class TestInterface:
    @pytest.mark.parametrize("module", [average, kmedoids])
    def test_fit_once_signature_is_shared(self, module):
        """fit_once(x, k, *, fids, seed) — одинаково у обоих методов."""
        parameters = inspect.signature(module.fit_once).parameters
        positional = [name for name, spec in parameters.items()
                      if spec.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD]
        assert positional == ["x", "k"]
        for name in ("fids", "seed"):
            assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY, name

    @pytest.mark.parametrize("module", [average, kmedoids])
    def test_fit_partition_signature_is_shared(self, module):
        parameters = inspect.signature(module.fit_partition).parameters
        positional = [name for name, spec in parameters.items()
                      if spec.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD]
        assert positional == ["x", "k"]
        for name in ("fids", "seeds"):
            assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY, name

    def test_config_declares_the_same_interface(self, cfg):
        interface = cfg["methods"]["shared"]["partition_interface"]
        assert interface["fit_once"].startswith("fit_once(x, k, *, fids, seed)")
        assert interface["fit_partition"].startswith("fit_partition(x, k, *, fids, seeds)")

    def test_run_and_result_carry_every_declared_field(self, cfg):
        interface = cfg["methods"]["shared"]["partition_interface"]
        run_fields = {field.name for field in dataclasses.fields(partitions.PartitionRun)}
        result_fields = {field.name for field in dataclasses.fields(partitions.PartitionResult)}
        assert set(interface["partition_run_fields"]) <= run_fields
        assert set(interface["partition_result_fields"]) <= result_fields

    def test_module_constants_mirror_frozen_config(self, cfg):
        """Константы модулей не должны разъезжаться с config.json."""
        assert partitions.SYMMETRY_ATOL == cfg["tolerances"]["corr_symmetry_atol"]
        assert partitions.DIAGONAL_ATOL == cfg["tolerances"]["corr_diag_atol"]
        assert average.PARAMS == cfg["methods"]["average"]["params"]
        assert average.NATIVE_OBJECTIVE == cfg["methods"]["average"]["native_objective"]
        assert list(average.SEEDS) == list(cfg["methods"]["average"]["seeds"])
        params = cfg["methods"]["kmedoids"]["params"]
        assert kmedoids.INIT == params["init"]
        assert kmedoids.MAX_ITER == params["max_iter"]
        assert kmedoids.IMPROVEMENT_ATOL == params["improvement_atol"]
        assert "PCG64" in kmedoids.RNG_SPEC
        assert list(kmedoids.SEEDS) == list(cfg["methods"]["kmedoids"]["seeds"])
        assert kmedoids.NATIVE_OBJECTIVE == cfg["methods"]["kmedoids"]["native_objective"]


# ---------------------------------------------------------------------------
# проверка входа
# ---------------------------------------------------------------------------

class TestInputChecks:
    def test_float32_is_rejected(self):
        matrix = block_distance((2, 2)).astype(np.float32)
        with pytest.raises(partitions.PartitionError, match="float64"):
            partitions.check_inputs(matrix, 2, fids=fids_for(4))

    def test_non_square_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="квадратной"):
            partitions.check_inputs(np.zeros((3, 4)), 2, fids=fids_for(3))

    def test_shape_must_match_fids(self):
        with pytest.raises(partitions.PartitionError, match="не совпадает"):
            partitions.check_inputs(block_distance((2, 2)), 2, fids=fids_for(3))

    def test_duplicate_fid_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="уникальны"):
            partitions.check_inputs(block_distance((2, 2)), 2,
                                    fids=[fid(0), fid(1), fid(2), fid(1)])

    def test_asymmetry_is_rejected(self):
        matrix = block_distance((2, 2))
        matrix[0, 3] += 1e-6
        with pytest.raises(partitions.PartitionError, match="несимметрична"):
            partitions.check_inputs(matrix, 2, fids=fids_for(4))

    def test_non_zero_diagonal_is_rejected(self):
        matrix = block_distance((2, 2))
        matrix[1, 1] = 0.3
        with pytest.raises(partitions.PartitionError, match="диагональ"):
            partitions.check_inputs(matrix, 2, fids=fids_for(4))

    def test_negative_distance_is_rejected(self):
        matrix = block_distance((2, 2))
        matrix[0, 2] = matrix[2, 0] = -0.1
        with pytest.raises(partitions.PartitionError, match="отрицательн"):
            partitions.check_inputs(matrix, 2, fids=fids_for(4))

    def test_nan_is_rejected(self):
        matrix = block_distance((2, 2))
        matrix[0, 2] = matrix[2, 0] = np.nan
        with pytest.raises(partitions.PartitionError, match="NaN"):
            partitions.check_inputs(matrix, 2, fids=fids_for(4))

    @pytest.mark.parametrize("k", [0, -1, 5])
    def test_k_out_of_range_is_rejected(self, k):
        with pytest.raises(partitions.PartitionError, match="вне диапазона"):
            partitions.check_inputs(block_distance((2, 2)), k, fids=fids_for(4))

    def test_bool_is_not_a_valid_k(self):
        with pytest.raises(partitions.PartitionError, match="целым"):
            partitions.check_inputs(block_distance((2, 2)), True, fids=fids_for(4))


# ---------------------------------------------------------------------------
# канонизация и exact-K
# ---------------------------------------------------------------------------

class TestCanonicalLabels:
    def test_clusters_are_numbered_by_smallest_fid(self):
        fids = [fid(11), fid(2), fid(9), fid(1)]
        canonical = partitions.canonical_labels([7, 7, 3, 3], fids)
        # кластер {0b, 02} имеет минимальный fid 02, кластер {09, 01} — 01
        assert canonical.tolist() == [1, 1, 0, 0]

    def test_is_idempotent(self):
        fids = fids_for(6)
        once = partitions.canonical_labels([4, 4, 1, 1, 9, 9], fids)
        twice = partitions.canonical_labels(once, fids)
        assert np.array_equal(once, twice)

    def test_numbering_does_not_depend_on_input_order(self):
        fids = fids_for(6)
        labels = [0, 0, 1, 1, 2, 2]
        direct = dict(zip(fids, partitions.canonical_labels(labels, fids).tolist()))
        order = [5, 0, 3, 1, 4, 2]
        shuffled_fids = [fids[i] for i in order]
        shuffled = partitions.canonical_labels([labels[i] for i in order], shuffled_fids)
        assert dict(zip(shuffled_fids, shuffled.tolist())) == direct

    def test_labels_length_is_checked(self):
        with pytest.raises(partitions.PartitionError, match="labels"):
            partitions.canonical_labels([0, 1], fids_for(3))


class TestExactK:
    def test_valid_partition_passes(self):
        labels = np.asarray([0, 0, 1, 2])
        assert partitions.check_exact_k(labels, 3, algorithm="test") == 3

    def test_missing_cluster_is_blocked(self):
        labels = np.asarray([0, 0, 1, 1])
        with pytest.raises(partitions.PartitionError, match="exact-K"):
            partitions.check_exact_k(labels, 3, algorithm="test")

    def test_non_contiguous_numbering_is_blocked(self):
        labels = np.asarray([0, 0, 2, 2])
        with pytest.raises(partitions.PartitionError, match="exact-K"):
            partitions.check_exact_k(labels, 2, algorithm="test")

    @pytest.mark.parametrize("k", [2, 3, 5, 9])
    def test_both_methods_return_exact_k(self, k):
        matrix = block_distance((4, 3, 3))
        fids = fids_for(10)
        assert average.fit_once(matrix, k, fids=fids).n_clusters == k
        assert kmedoids.fit_once(matrix, k, fids=fids, seed=0).n_clusters == k


# ---------------------------------------------------------------------------
# перестановочная инвариантность
# ---------------------------------------------------------------------------

class TestPermutationInvariance:
    ORDER = [7, 2, 9, 0, 5, 1, 8, 3, 6, 4]

    def test_average_labels_follow_fids(self):
        matrix, fids = block_distance((4, 3, 3)), fids_for(10)
        direct = average.fit_once(matrix, 3, fids=fids)
        shuffled_matrix, shuffled_fids = permute(matrix, fids, self.ORDER)
        shuffled = average.fit_once(shuffled_matrix, 3, fids=shuffled_fids)
        assert dict(zip(shuffled_fids, shuffled.labels.tolist())) == \
            dict(zip(fids, direct.labels.tolist()))
        assert shuffled.objective == pytest.approx(direct.objective)

    def test_kmedoids_labels_follow_fids(self):
        """Сортировка по fid внутри метода делает результат независимым от порядка."""
        matrix, fids = block_distance((4, 3, 3)), fids_for(10)
        direct = kmedoids.fit_once(matrix, 3, fids=fids, seed=4)
        shuffled_matrix, shuffled_fids = permute(matrix, fids, self.ORDER)
        shuffled = kmedoids.fit_once(shuffled_matrix, 3, fids=shuffled_fids, seed=4)
        assert dict(zip(shuffled_fids, shuffled.labels.tolist())) == \
            dict(zip(fids, direct.labels.tolist()))
        assert shuffled.objective == pytest.approx(direct.objective)
        assert shuffled.medoids == direct.medoids

    def test_labels_sha256_is_order_independent(self):
        matrix, fids = block_distance((4, 3, 3)), fids_for(10)
        direct = average.fit_once(matrix, 3, fids=fids)
        shuffled_matrix, shuffled_fids = permute(matrix, fids, self.ORDER)
        shuffled = average.fit_once(shuffled_matrix, 3, fids=shuffled_fids)
        assert partitions.labels_sha256(fids, direct.labels) == \
            partitions.labels_sha256(shuffled_fids, shuffled.labels)

    def test_labels_sha256_separates_different_partitions(self):
        matrix, fids = block_distance((4, 3, 3)), fids_for(10)
        first = average.fit_once(matrix, 3, fids=fids)
        second = average.fit_once(matrix, 4, fids=fids)
        assert partitions.labels_sha256(fids, first.labels) != \
            partitions.labels_sha256(fids, second.labels)


# ---------------------------------------------------------------------------
# выбор канонического прогона
# ---------------------------------------------------------------------------

def make_run(*, seed, objective, medoids=("a",), labels=(0, 0, 1)):
    return partitions.PartitionRun(
        seed=seed, labels=np.asarray(labels, dtype=np.int64), objective=objective,
        medoids=tuple(medoids), converged=True, n_iter=0, diagnostics={},
    )


class TestCanonicalRunIndex:
    def test_single_run_is_canonical(self):
        assert partitions.canonical_run_index([make_run(seed=None, objective=None)]) == 0

    def test_minimal_objective_wins(self):
        runs = [make_run(seed=0, objective=1.0), make_run(seed=1, objective=0.5),
                make_run(seed=2, objective=0.7)]
        assert partitions.canonical_run_index(runs) == 1

    def test_equal_objective_falls_back_to_seed(self):
        runs = [make_run(seed=3, objective=0.5), make_run(seed=1, objective=0.5)]
        assert partitions.canonical_run_index(runs) == 1

    def test_equal_seed_falls_back_to_medoid_fids(self):
        """Третий уровень тай-брейка: в боевом ансамбле сиды уникальны, но правило полное."""
        runs = [make_run(seed=1, objective=0.5, medoids=("b", "c")),
                make_run(seed=1, objective=0.5, medoids=("a", "d"))]
        assert partitions.canonical_run_index(runs) == 1

    def test_missing_objective_in_ensemble_is_rejected(self):
        runs = [make_run(seed=0, objective=None), make_run(seed=1, objective=0.5)]
        with pytest.raises(partitions.PartitionError, match="objective"):
            partitions.canonical_run_index(runs)

    def test_empty_ensemble_is_rejected(self):
        with pytest.raises(partitions.PartitionError, match="пуст"):
            partitions.canonical_run_index([])

    def test_duplicate_seeds_are_rejected_by_build_result(self):
        runs = [make_run(seed=1, objective=0.5), make_run(seed=1, objective=0.6)]
        with pytest.raises(partitions.PartitionError, match="повторяются"):
            partitions.build_result(algorithm="test", k=2, fids=fids_for(3), runs=runs)


# ---------------------------------------------------------------------------
# артефакты partition_runs.csv и partition_labels.parquet
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def small_case():
    return block_distance((5, 4, 3)), fids_for(12)


@pytest.fixture(scope="module")
def average_results(small_case):
    matrix, fids = small_case
    return [average.fit_partition(matrix, k, fids=fids) for k in (3, 4)]


@pytest.fixture(scope="module")
def kmedoids_results(small_case):
    matrix, fids = small_case
    return [kmedoids.fit_partition(matrix, 3, fids=fids)]


class TestArtifacts:
    def test_runs_columns_are_frozen(self, cfg, average_results):
        frame = partition_io.runs_frame(cfg, average_results, run_id=RUN_ID)
        assert list(frame.columns) == formats.columns(cfg, "partition_runs")

    def test_labels_columns_are_frozen(self, cfg, average_results):
        frame = partition_io.labels_frame(cfg, average_results, run_id=RUN_ID)
        assert list(frame.columns) == formats.columns(cfg, "partition_labels")

    def test_average_writes_one_row_with_empty_seed(self, cfg, average_results,
                                                    research_tmp_dir):
        written = partition_io.write_partitions(cfg, average_results, run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_csv(written["partition_runs"])
        assert list(frame.columns) == formats.columns(cfg, "partition_runs")
        assert len(frame) == len(average_results)
        assert frame["seed"].isna().all(), "у детерминированного метода seed пуст"
        assert frame["is_canonical"].all()
        assert frame["medoid_fids"].isna().all(), "у average медоидов нет"
        assert set(frame["partition_id"]) == {grid.partition_id("average", 3),
                                              grid.partition_id("average", 4)}
        assert (frame["status"] == "PASS").all()

    def test_kmedoids_writes_all_twenty_seeds(self, cfg, kmedoids_results,
                                              research_tmp_dir):
        written = partition_io.write_partitions(cfg, kmedoids_results, run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_csv(written["partition_runs"])
        assert len(frame) == 20
        assert sorted(frame["seed"].tolist()) == list(range(20))
        assert int(frame["is_canonical"].sum()) == 1
        assert frame["medoid_fids"].str.count(r"\|").eq(2).all(), "три медоида на K=3"
        assert frame["labels_sha256"].str.len().eq(64).all()
        canonical = frame.loc[frame["is_canonical"], "objective"].iloc[0]
        assert canonical == pytest.approx(frame["objective"].min())

    def test_labels_parquet_holds_every_run(self, cfg, kmedoids_results,
                                            research_tmp_dir):
        written = partition_io.write_partitions(cfg, kmedoids_results, run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_parquet(written["partition_labels"])
        result = kmedoids_results[0]
        assert len(frame) == len(result.runs) * len(result.fids)
        assert sorted(frame["seed"].unique().tolist()) == list(range(20))
        for seed, part in frame.groupby("seed"):
            assert sorted(part["fid"]) == sorted(result.fids), seed
            assert part["cluster_id"].nunique() == result.k, seed

    def test_labels_match_the_in_memory_result(self, cfg, average_results,
                                               research_tmp_dir):
        written = partition_io.write_partitions(cfg, average_results, run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_parquet(written["partition_labels"])
        result = average_results[0]
        stored = frame[frame["k"] == result.k].set_index("fid")["cluster_id"].to_dict()
        assert stored == dict(zip(result.fids, result.labels_canonical.tolist()))

    def test_rows_are_ordered_deterministically(self, cfg, average_results,
                                                research_tmp_dir):
        first = pd.read_csv(partition_io.write_partitions(
            cfg, average_results, run_id=RUN_ID, directory=research_tmp_dir,
        )["partition_runs"])
        second = pd.read_csv(partition_io.write_partitions(
            cfg, list(reversed(average_results)), run_id=RUN_ID,
            directory=research_tmp_dir,
        )["partition_runs"])
        assert first.equals(second)
        assert first["k"].tolist() == sorted(first["k"].tolist())

    def test_mixing_algorithms_is_rejected(self, cfg, average_results, kmedoids_results):
        with pytest.raises(partitions.PartitionError, match="один алгоритм"):
            partition_io.runs_frame(cfg, [*average_results, *kmedoids_results],
                                    run_id=RUN_ID)

    def test_duplicate_k_is_rejected(self, cfg, average_results):
        with pytest.raises(partitions.PartitionError, match="повторяются"):
            partition_io.runs_frame(cfg, [average_results[0], average_results[0]],
                                    run_id=RUN_ID)

    def test_writing_outside_research_root_is_blocked(self, cfg, average_results,
                                                      research_root):
        with pytest.raises(PathGuardError):
            partition_io.write_partitions(cfg, average_results, run_id=RUN_ID,
                                          directory=research_root.parent / "outside")

    def test_default_directory_is_the_guarded_run_dir(self, research_root):
        """Каталог по умолчанию берётся из общего path guard, а не собирается строкой."""
        expected = research_root / "artifacts" / "runs" / RUN_ID / "average"
        assert paths.run_dir(RUN_ID, "average") == expected

    def test_cluster_membership_is_not_written_here(self, cfg, average_results,
                                                    research_tmp_dir):
        """cluster_membership.parquet — обогащённый результат S7, а не сырые прогоны."""
        written = partition_io.write_partitions(cfg, average_results, run_id=RUN_ID,
                                                directory=research_tmp_dir)
        assert set(written) == {"partition_runs", "partition_labels"}
        assert not (research_tmp_dir / "cluster_membership.parquet").exists()
        assert not (research_tmp_dir / "ari_repeats.csv").exists()
