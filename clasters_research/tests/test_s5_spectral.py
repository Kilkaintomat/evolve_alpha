"""Синтетические тесты Spectral clustering на матрице сходства K_abs.

Назначение: проверить точное соответствие параметров конфигу, единственный seed,
            детерминизм, канонизацию по минимальному fid, независимость от порядка
            факторов, runtime-гейт exact-K с BLOCKED и запись через partition_io.
Входы:      только небольшие float64-матрицы сходства в памяти и config.json.
Выходы:     assertions pytest; данные проекта не читаются.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.7, п.9 и §7.3 (сессия S5).

Хрупкие edge cases выхода sklearn (меньше K непустых кластеров) проверяются
monkeypatch-классом с заранее заданными labels: тест обязан проверять нашу обработку
контракта, а не случайную границу конкретной версии sklearn. Рядом оставлены
немокированные smoke-тесты на очевидном блочном примере.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from clasters import formats, partition_io, partitions, spectral

RUN_ID = "20260904T000000Z__cfg0123abcd"


def fid(index: int) -> str:
    return f"{index:08x}"


def fids_for(n_points: int) -> list[str]:
    return [fid(index) for index in range(n_points)]


def blocks(sizes: tuple[int, ...], *, inside: float = 0.9,
           outside: float = 0.05) -> np.ndarray:
    """Очевидная блочная матрица сходства со слабой связью между блоками."""
    n_points = sum(sizes)
    matrix = np.full((n_points, n_points), outside, dtype=np.float64)
    start = 0
    for size in sizes:
        matrix[start:start + size, start:start + size] = inside
        start += size
    np.fill_diagonal(matrix, 1.0)
    return matrix


def permute(matrix: np.ndarray, fids: list[str],
            order: list[int]) -> tuple[np.ndarray, list[str]]:
    index = np.asarray(order, dtype=np.intp)
    return (np.ascontiguousarray(matrix[np.ix_(index, index)]),
            [fids[position] for position in order])


def grouping(fids: list[str], labels: np.ndarray) -> set[frozenset[str]]:
    """Разбиение как множество групп fid: не зависит от нумерации кластеров."""
    out: dict[int, set[str]] = {}
    for name, label in zip(fids, np.asarray(labels).tolist()):
        out.setdefault(int(label), set()).add(name)
    return {frozenset(group) for group in out.values()}


class FakeSpectral:
    """Подставной SpectralClustering с заранее заданными labels."""

    labels_to_return: np.ndarray = np.zeros(0, dtype=np.int64)
    calls: list[dict] = []

    def __init__(self, **kwargs):
        self.kwargs = dict(kwargs)
        FakeSpectral.calls.append(dict(kwargs))

    def fit_predict(self, x):
        assert x.shape[0] == FakeSpectral.labels_to_return.size
        return np.array(FakeSpectral.labels_to_return, dtype=np.int64)


@pytest.fixture()
def fake_spectral(monkeypatch):
    FakeSpectral.calls = []
    monkeypatch.setattr(spectral, "SpectralClustering", FakeSpectral)
    return FakeSpectral


@pytest.fixture(scope="module")
def three_blocks():
    return blocks((4, 3, 2)), fids_for(9)


@pytest.fixture(scope="module")
def result(three_blocks):
    matrix, fids = three_blocks
    return spectral.fit_partition(matrix, 3, fids=fids)


# ---------------------------------------------------------------------------
# параметры ровно из конфига
# ---------------------------------------------------------------------------

class TestFrozenParams:
    def test_params_match_config_exactly(self, cfg):
        assert spectral.PARAMS == cfg["methods"]["spectral"]["params"]

    def test_no_extra_parameters_are_passed(self, cfg, fake_spectral, three_blocks):
        matrix, fids = three_blocks
        fake_spectral.labels_to_return = np.array([0, 0, 0, 0, 1, 1, 1, 2, 2],
                                                  dtype=np.int64)
        spectral.fit_once(matrix, 3, fids=fids, seed=0)
        passed = fake_spectral.calls[-1]
        assert passed == {"n_clusters": 3, **cfg["methods"]["spectral"]["params"]}
        assert "n_init" not in passed, "второго мультистарта у детерминированного метода нет"

    def test_seeds_and_direction_match_config(self, cfg):
        method = cfg["methods"]["spectral"]
        assert list(spectral.SEEDS) == list(method["seeds"]) == [0]
        assert spectral.OBJECTIVE_DIRECTION == method["objective_direction"] == "none"
        assert spectral.NATIVE_OBJECTIVE == method["native_objective"] == "none"

    def test_algorithm_is_on_the_main_axis(self, cfg):
        assert spectral.ALGORITHM in cfg["axes"]["algorithm"]
        assert cfg["methods"]["spectral"]["input"] == "k_abs"

    def test_input_goes_through_the_similarity_validator(self, three_blocks):
        _matrix, fids = three_blocks
        distance = 1.0 - blocks((4, 3, 2))
        np.fill_diagonal(distance, 0.0)
        with pytest.raises(partitions.PartitionError, match="единичной"):
            spectral.fit_once(distance, 3, fids=fids, seed=0)

    def test_float32_input_is_rejected(self, three_blocks):
        matrix, fids = three_blocks
        with pytest.raises(partitions.PartitionError, match="float64"):
            spectral.fit_once(matrix.astype(np.float32), 3, fids=fids, seed=0)


# ---------------------------------------------------------------------------
# единственный прогон
# ---------------------------------------------------------------------------

class TestSingleRun:
    @pytest.mark.parametrize("seed", [1, 7, None])
    def test_only_seed_zero_is_accepted(self, three_blocks, seed):
        matrix, fids = three_blocks
        with pytest.raises(partitions.PartitionError, match="детерминирован"):
            spectral.fit_once(matrix, 3, fids=fids, seed=seed)

    def test_default_seed_is_zero(self, three_blocks):
        matrix, fids = three_blocks
        run = spectral.fit_once(matrix, 3, fids=fids)
        assert run.seed == 0

    def test_partition_runs_exactly_once(self, result):
        assert len(result.runs) == 1
        assert result.canonical_run_index == 0
        assert result.seeds == (0,)

    def test_extra_seeds_are_rejected(self, three_blocks):
        matrix, fids = three_blocks
        with pytest.raises(partitions.PartitionError, match="ровно один прогон"):
            spectral.fit_partition(matrix, 3, fids=fids, seeds=(0, 1))

    def test_run_fields_follow_the_contract(self, result):
        run = result.runs[0]
        assert run.objective is None
        assert run.medoids == ()
        assert run.converged is True
        assert run.n_iter == 0
        assert run.posterior is None

    def test_result_is_reproducible(self, three_blocks):
        matrix, fids = three_blocks
        first = spectral.fit_once(matrix, 3, fids=fids, seed=0)
        second = spectral.fit_once(matrix, 3, fids=fids, seed=0)
        assert np.array_equal(first.labels, second.labels)


# ---------------------------------------------------------------------------
# диагностика
# ---------------------------------------------------------------------------

class TestDiagnostics:
    def test_diagnostics_carry_the_full_params(self, result, cfg):
        diagnostics = result.runs[0].diagnostics
        assert diagnostics["params"] == cfg["methods"]["spectral"]["params"]
        assert diagnostics["random_state"] == 0
        assert diagnostics["seed"] == 0

    def test_diagnostics_describe_the_partition(self, result):
        diagnostics = result.runs[0].diagnostics
        assert diagnostics["n_samples"] == 9
        assert diagnostics["n_clusters_requested"] == 3
        assert diagnostics["n_clusters_found"] == 3
        assert sum(diagnostics["cluster_sizes"]) == 9
        assert diagnostics["exact_k_ok"] is True

    def test_absence_of_convergence_api_is_explicit(self, result, cfg):
        diagnostics = result.runs[0].diagnostics
        assert diagnostics["convergence_kind"] == "not_applicable"
        assert "convergence" in diagnostics["convergence_note"]
        assert cfg["methods"]["spectral"]["convergence"].startswith("not_applicable")

    def test_declared_diagnostics_are_all_present(self, result, cfg):
        diagnostics = result.runs[0].diagnostics
        for key in cfg["methods"]["spectral"]["diagnostics"]:
            assert key in diagnostics, key


# ---------------------------------------------------------------------------
# канонизация и порядок факторов
# ---------------------------------------------------------------------------

class TestCanonicalLabels:
    def test_clusters_are_numbered_by_the_smallest_fid(self, fake_spectral,
                                                       three_blocks):
        matrix, fids = three_blocks
        # sklearn пронумеровал кластеры «наоборот»: первый блок получил номер 2
        fake_spectral.labels_to_return = np.array([2, 2, 2, 2, 1, 1, 1, 0, 0],
                                                  dtype=np.int64)
        run = spectral.fit_once(matrix, 3, fids=fids, seed=0)
        assert run.labels.tolist() == [0, 0, 0, 0, 1, 1, 1, 2, 2]

    def test_labels_come_back_in_the_input_order(self, fake_spectral):
        fids = [fid(index) for index in (7, 1, 4)]
        matrix = blocks((1, 1, 1))
        # отсортированный вид — 1, 4, 7; sklearn видит именно его
        fake_spectral.labels_to_return = np.array([5, 5, 9], dtype=np.int64)
        run = spectral.fit_once(matrix, 2, fids=fids, seed=0)
        assert run.labels.tolist() == [1, 0, 0]

    def test_permutation_does_not_change_the_grouping(self, three_blocks):
        matrix, fids = three_blocks
        straight = spectral.fit_once(matrix, 3, fids=fids, seed=0)
        order = [8, 0, 5, 3, 7, 1, 6, 2, 4]
        shuffled_matrix, shuffled_fids = permute(matrix, fids, order)
        shuffled = spectral.fit_once(shuffled_matrix, 3, fids=shuffled_fids, seed=0)
        assert grouping(fids, straight.labels) == grouping(shuffled_fids,
                                                           shuffled.labels)

    def test_labels_are_read_only(self, result):
        with pytest.raises(ValueError):
            result.runs[0].labels[0] = 7


# ---------------------------------------------------------------------------
# smoke на реальном sklearn
# ---------------------------------------------------------------------------

class TestSklearnSmoke:
    def test_blocks_are_recovered(self, three_blocks, result):
        _matrix, fids = three_blocks
        expected = {frozenset(fids[0:4]), frozenset(fids[4:7]), frozenset(fids[7:9])}
        assert grouping(fids, result.labels_canonical) == expected

    def test_status_is_pass(self, result):
        assert result.status == "PASS"
        assert result.na_reason == ""
        assert result.exact_k_flags == (True,)

    @pytest.mark.parametrize("k", [2, 3])
    def test_exact_k_on_separable_data(self, three_blocks, k):
        matrix, fids = three_blocks
        run = spectral.fit_once(matrix, k, fids=fids, seed=0)
        assert run.n_clusters == k

    @pytest.mark.parametrize("k", [4, 5])
    def test_k_above_the_natural_structure_follows_the_contract(self, three_blocks, k):
        """Исход sklearn контрактом не зафиксирован: проверяется обработка, а не он.

        При K больше числа настоящих блоков cluster_qr вправе вернуть меньше K
        непустых кластеров. Контракт требует одного из двух: либо ровно K, либо
        сохранённый прогон и BLOCKED — но не исключение и не ремонт разбиения.
        """
        matrix, fids = three_blocks
        result = spectral.fit_partition(matrix, k, fids=fids)
        assert len(result.runs) == 1
        run = result.runs[0]
        assert run.n_clusters <= k
        if run.n_clusters == k:
            assert result.status == "PASS"
            assert result.canonical_run_index == 0
        else:
            assert result.status == "BLOCKED"
            assert result.na_reason == "empty_cluster"
            assert result.labels_canonical is None


# ---------------------------------------------------------------------------
# exact-K как runtime-гейт
# ---------------------------------------------------------------------------

class TestExactKGate:
    def test_fewer_clusters_block_the_pair(self, fake_spectral, three_blocks):
        matrix, fids = three_blocks
        fake_spectral.labels_to_return = np.array([0, 0, 0, 0, 1, 1, 1, 1, 1],
                                                  dtype=np.int64)
        result = spectral.fit_partition(matrix, 3, fids=fids)
        assert result.is_blocked
        assert result.status == "BLOCKED"
        assert result.na_reason == partitions.EXACT_K_NA_REASON == "empty_cluster"
        assert result.labels_canonical is None
        assert result.canonical_run_index is None

    def test_the_offending_run_is_still_stored(self, fake_spectral, three_blocks):
        matrix, fids = three_blocks
        fake_spectral.labels_to_return = np.array([0, 0, 0, 0, 1, 1, 1, 1, 1],
                                                  dtype=np.int64)
        result = spectral.fit_partition(matrix, 3, fids=fids)
        assert len(result.runs) == 1
        run = result.runs[0]
        assert run.n_clusters == 2
        assert run.diagnostics["exact_k_ok"] is False
        assert run.diagnostics["n_clusters_found"] == 2
        assert run.diagnostics["cluster_sizes"] == [4, 5, 0]

    def test_nothing_is_redistributed(self, fake_spectral, three_blocks):
        """Пустой кластер не заполняется и точки не перераспределяются."""
        matrix, fids = three_blocks
        labels = np.array([0, 0, 0, 0, 1, 1, 1, 1, 1], dtype=np.int64)
        fake_spectral.labels_to_return = labels
        result = spectral.fit_partition(matrix, 3, fids=fids)
        assert result.runs[0].labels.tolist() == labels.tolist()

    def test_na_reason_is_from_the_frozen_dictionary(self, cfg, fake_spectral,
                                                     three_blocks):
        matrix, fids = three_blocks
        fake_spectral.labels_to_return = np.zeros(9, dtype=np.int64)
        result = spectral.fit_partition(matrix, 2, fids=fids)
        assert result.na_reason in formats.na_reasons(cfg)


# ---------------------------------------------------------------------------
# запись через общий partition_io
# ---------------------------------------------------------------------------

class TestArtifacts:
    @pytest.fixture()
    def results(self, three_blocks):
        matrix, fids = three_blocks
        return [spectral.fit_partition(matrix, k, fids=fids) for k in (2, 3)]

    def test_columns_stay_frozen(self, cfg, results):
        frame = partition_io.runs_frame(cfg, results, run_id=RUN_ID)
        assert list(frame.columns) == formats.columns(cfg, "partition_runs")

    def test_one_row_per_k(self, cfg, results, research_tmp_dir):
        written = partition_io.write_partitions(cfg, results, run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_csv(written["partition_runs"])
        assert len(frame) == 2
        assert frame["seed"].tolist() == [0, 0]
        assert frame["is_canonical"].all()
        assert (frame["status"] == "PASS").all()
        assert sorted(frame["k"].tolist()) == [2, 3]

    def test_objective_column_is_empty(self, cfg, results, research_tmp_dir):
        written = partition_io.write_partitions(cfg, results, run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_csv(written["partition_runs"])
        assert frame["objective"].isna().all(), "у spectral objective не существует"
        assert frame["medoid_fids"].isna().all(), "у spectral медоидов нет"
        assert frame["labels_sha256"].str.len().eq(64).all()

    def test_no_special_files_appear(self, cfg, results, research_tmp_dir):
        written = partition_io.write_partitions(cfg, results, run_id=RUN_ID,
                                                directory=research_tmp_dir)
        assert set(written) == {"partition_runs", "partition_labels"}
        assert not (research_tmp_dir / "gmm_posteriors.parquet").exists()

    def test_labels_parquet_holds_the_single_run(self, cfg, results,
                                                 research_tmp_dir):
        written = partition_io.write_partitions(cfg, results, run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_parquet(written["partition_labels"])
        assert len(frame) == sum(len(result.fids) for result in results)
        assert frame["seed"].unique().tolist() == [0]
        for k, part in frame.groupby("k"):
            assert part["cluster_id"].nunique() == k

    def test_blocked_pair_is_written_too(self, cfg, fake_spectral, three_blocks,
                                         research_tmp_dir):
        matrix, fids = three_blocks
        fake_spectral.labels_to_return = np.array([0, 0, 0, 0, 1, 1, 1, 1, 1],
                                                  dtype=np.int64)
        blocked = spectral.fit_partition(matrix, 3, fids=fids)
        written = partition_io.write_partitions(cfg, [blocked], run_id=RUN_ID,
                                                directory=research_tmp_dir)
        frame = pd.read_csv(written["partition_runs"])
        assert (frame["status"] == "BLOCKED").all()
        assert (frame["na_reason"] == "empty_cluster").all()
        assert not frame["is_canonical"].any()
        assert not frame["exact_k_ok"].any()
