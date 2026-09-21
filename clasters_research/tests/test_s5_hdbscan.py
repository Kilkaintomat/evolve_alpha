"""Синтетические тесты HDBSCAN на общем D_abs: кластеры, noise и probabilities.

Назначение: проверить параметры клетки, сохранение noise меткой -1, канонизацию без
            -1, контракт probabilities, вырожденные исходы (all-noise, один кластер),
            независимость от порядка факторов, copy=True, NA у persistence и запрет
            внешнего пакета hdbscan.
Входы:      только небольшие float64-матрицы расстояний в памяти и config.json.
Выходы:     assertions pytest; данные проекта не читаются.
План:       clasters_research/AGENT_PLAN.md, §3.5 и §7.3 (сессия S5).

Вырожденные исходы задаются monkeypatch-классом с готовыми labels: подбирать под них
числа было бы проверкой конкретной версии sklearn, а не нашей обработки контракта.
Рядом оставлен немокированный smoke-тест на очевидном примере из двух плотных групп
и двух далёких выбросов.
"""
from __future__ import annotations

import inspect
from pathlib import Path

import numpy as np
import pytest
import sklearn.cluster

from clasters import discovery, hdbscan, partitions

TIGHT = 0.02
FAR = 0.9
ISOLATED = 0.99


def fid(index: int) -> str:
    return f"{index:08x}"


def fids_for(n_points: int) -> list[str]:
    return [fid(index) for index in range(n_points)]


def two_groups_with_outliers() -> tuple[np.ndarray, list[str]]:
    """Восемь плотных точек двумя группами плюс два изолированных выброса."""
    n_points = 10
    matrix = np.full((n_points, n_points), FAR, dtype=np.float64)
    for start in (0, 4):
        matrix[start:start + 4, start:start + 4] = TIGHT
    matrix[8:, :] = ISOLATED
    matrix[:, 8:] = ISOLATED
    np.fill_diagonal(matrix, 0.0)
    return matrix, fids_for(n_points)


def permute(matrix: np.ndarray, fids: list[str],
            order: list[int]) -> tuple[np.ndarray, list[str]]:
    index = np.asarray(order, dtype=np.intp)
    return (np.ascontiguousarray(matrix[np.ix_(index, index)]),
            [fids[position] for position in order])


def grouping(fids: list[str], labels: np.ndarray) -> set[frozenset[str]]:
    """Только настоящие кластеры: noise группой не считается."""
    out: dict[int, set[str]] = {}
    for name, label in zip(fids, np.asarray(labels).tolist()):
        if int(label) < 0:
            continue
        out.setdefault(int(label), set()).add(name)
    return {frozenset(group) for group in out.values()}


class FakeHDBSCAN:
    """Подставной sklearn.cluster.HDBSCAN с заранее заданным выходом."""

    labels_to_return: np.ndarray = np.zeros(0, dtype=np.int64)
    probabilities_to_return: np.ndarray | None = None
    calls: list[dict] = []

    def __init__(self, **kwargs):
        self.kwargs = dict(kwargs)
        FakeHDBSCAN.calls.append(dict(kwargs))

    def fit(self, x):
        assert x.shape[0] == FakeHDBSCAN.labels_to_return.size
        self.labels_ = np.array(FakeHDBSCAN.labels_to_return, dtype=np.int64)
        if FakeHDBSCAN.probabilities_to_return is None:
            self.probabilities_ = np.where(self.labels_ >= 0, 1.0, 0.0).astype(np.float64)
        else:
            self.probabilities_ = np.array(FakeHDBSCAN.probabilities_to_return,
                                           dtype=np.float64)
        return self


@pytest.fixture()
def fake_hdbscan(monkeypatch):
    FakeHDBSCAN.calls = []
    FakeHDBSCAN.probabilities_to_return = None
    monkeypatch.setattr(hdbscan, "HDBSCAN", FakeHDBSCAN)
    return FakeHDBSCAN


@pytest.fixture(scope="module")
def case():
    return two_groups_with_outliers()


@pytest.fixture(scope="module")
def found(case):
    matrix, fids = case
    return hdbscan.fit(matrix, fids=fids, min_cluster_size=3, min_samples=1)


# ---------------------------------------------------------------------------
# реализация и параметры
# ---------------------------------------------------------------------------

class TestFrozenImplementation:
    def test_class_is_the_sklearn_one(self, cfg):
        assert hdbscan.HDBSCAN is sklearn.cluster.HDBSCAN
        assert hdbscan.IMPL == cfg["discovery"]["hdbscan"]["impl"]

    def test_external_package_is_not_imported(self):
        source = inspect.getsource(hdbscan)
        assert "import hdbscan" not in source
        assert "from hdbscan" not in source
        assert "sklearn.cluster" in source

    def test_no_source_file_imports_the_external_package(self, research_root):
        offenders = []
        for path in sorted((research_root / "src").rglob("*.py")):
            text = Path(path).read_text(encoding="utf-8")
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith(("import hdbscan", "from hdbscan")):
                    offenders.append(str(path))
        assert offenders == []

    def test_optional_requirements_keep_it_uninstalled(self, research_root):
        text = (research_root / "requirements-optional.txt").read_text(encoding="utf-8")
        active = [line.strip() for line in text.splitlines()
                  if line.strip() and not line.lstrip().startswith("#")]
        assert active == [], f"пакет из отвергнутых всё-таки объявлен: {active}"

    def test_params_match_config_exactly(self, cfg):
        assert hdbscan.PARAMS == cfg["discovery"]["hdbscan"]["params"]
        assert hdbscan.PARAMS["copy"] is True

    def test_grid_matches_config(self, cfg):
        grid = cfg["discovery"]["hdbscan"]["grid"]
        assert list(hdbscan.MIN_CLUSTER_SIZES) == grid["min_cluster_size"]
        assert list(hdbscan.MIN_SAMPLES) == grid["min_samples"]
        assert len(hdbscan.param_cells()) == 24

    def test_only_cell_parameters_are_added(self, fake_hdbscan, case, cfg):
        matrix, fids = case
        fake_hdbscan.labels_to_return = np.array([0] * 4 + [1] * 4 + [-1, -1],
                                                 dtype=np.int64)
        hdbscan.fit(matrix, fids=fids, min_cluster_size=3, min_samples=5)
        passed = fake_hdbscan.calls[-1]
        assert passed == {"min_cluster_size": 3, "min_samples": 5,
                          **cfg["discovery"]["hdbscan"]["params"]}

    @pytest.mark.parametrize("bad", [1, 0, -1, True])
    def test_min_cluster_size_is_validated(self, case, bad):
        matrix, fids = case
        with pytest.raises(discovery.DiscoveryError, match="min_cluster_size"):
            hdbscan.fit(matrix, fids=fids, min_cluster_size=bad, min_samples=1)

    @pytest.mark.parametrize("bad", [0, -3, True])
    def test_min_samples_is_validated(self, case, bad):
        matrix, fids = case
        with pytest.raises(discovery.DiscoveryError, match="min_samples"):
            hdbscan.fit(matrix, fids=fids, min_cluster_size=3, min_samples=bad)

    def test_distance_contract_is_enforced(self, case):
        """Вход HDBSCAN — d_abs; матрицу сходства distance-валидатор не пропускает."""
        matrix, fids = case
        similarity = 1.0 - matrix
        with pytest.raises(partitions.PartitionError, match="диагональ"):
            hdbscan.fit(similarity, fids=fids, min_cluster_size=3, min_samples=1)

    def test_float32_input_is_rejected(self, case):
        matrix, fids = case
        with pytest.raises(partitions.PartitionError, match="float64"):
            hdbscan.fit(matrix.astype(np.float32), fids=fids, min_cluster_size=3,
                        min_samples=1)


# ---------------------------------------------------------------------------
# smoke на реальном sklearn
# ---------------------------------------------------------------------------

class TestSklearnSmoke:
    def test_two_groups_and_two_noise_points(self, case, found):
        _matrix, fids = case
        assert found.k_found == 2
        assert grouping(fids, found.labels) == {frozenset(fids[0:4]),
                                                frozenset(fids[4:8])}
        assert found.labels[8] == discovery.NOISE_LABEL
        assert found.labels[9] == discovery.NOISE_LABEL

    def test_counters_agree_with_labels(self, found):
        labels = np.asarray(found.labels)
        assert found.n_clustered == int((labels >= 0).sum()) == 8
        assert found.coverage == pytest.approx(0.8)
        assert found.noise_frac == pytest.approx(0.2)
        assert np.array_equal(found.noise_mask, labels < 0)

    def test_noise_is_not_a_singleton_cluster(self, found):
        """Два выброса остаются noise: своих кластеров они не образуют."""
        assert found.k_found == len(found.cluster_sizes) == 2
        assert sum(found.cluster_sizes) == found.n_clustered == 8
        assert all(size >= 3 for size in found.cluster_sizes), found.cluster_sizes
        assert 1 not in found.cluster_sizes, "singleton из noise не делается"

    def test_status_is_pass(self, found):
        assert found.status == "PASS"
        assert found.na_reason == ""

    def test_probabilities_are_a_valid_vector(self, found):
        probabilities = np.asarray(found.membership_probabilities)
        assert probabilities.dtype == np.float64
        assert probabilities.shape == (10,)
        assert np.isfinite(probabilities).all()
        assert probabilities.min() >= 0.0 and probabilities.max() <= 1.0

    def test_input_matrix_is_not_modified(self, case):
        matrix, fids = case
        before = matrix.copy()
        hdbscan.fit(matrix, fids=fids, min_cluster_size=3, min_samples=1)
        assert np.array_equal(matrix, before), "copy=True запрещает правку на месте"

    def test_permutation_does_not_change_the_grouping(self, case, found):
        matrix, fids = case
        order = [9, 3, 0, 7, 2, 8, 5, 1, 6, 4]
        shuffled_matrix, shuffled_fids = permute(matrix, fids, order)
        shuffled = hdbscan.fit(shuffled_matrix, fids=shuffled_fids,
                               min_cluster_size=3, min_samples=1)
        assert grouping(shuffled_fids, shuffled.labels) == grouping(fids, found.labels)
        assert shuffled.k_found == found.k_found
        assert shuffled.noise_frac == found.noise_frac


# ---------------------------------------------------------------------------
# канонизация меток
# ---------------------------------------------------------------------------

class TestCanonicalLabels:
    def test_noise_never_becomes_a_cluster(self, fake_hdbscan, case):
        matrix, fids = case
        fake_hdbscan.labels_to_return = np.array([1, 1, 1, 1, 0, 0, 0, 0, -1, -1],
                                                 dtype=np.int64)
        result = hdbscan.fit(matrix, fids=fids, min_cluster_size=3, min_samples=1)
        assert result.labels.tolist() == [0, 0, 0, 0, 1, 1, 1, 1, -1, -1]
        assert result.k_found == 2

    def test_clusters_are_numbered_by_the_smallest_fid(self, fake_hdbscan):
        fids = [fid(index) for index in (5, 2, 9, 1)]
        matrix = np.full((4, 4), 0.5, dtype=np.float64)
        np.fill_diagonal(matrix, 0.0)
        # отсортированный вид — 1, 2, 5, 9
        fake_hdbscan.labels_to_return = np.array([7, -1, 7, 3], dtype=np.int64)
        result = hdbscan.fit(matrix, fids=fids, min_cluster_size=2, min_samples=1)
        # кластер 7 содержит наименьший fid 00000001 -> 0; кластер 3 -> 1
        assert dict(zip(fids, result.labels.tolist())) == {
            fid(5): 0, fid(2): -1, fid(9): 1, fid(1): 0}

    def test_labels_below_noise_are_rejected(self):
        with pytest.raises(discovery.DiscoveryError, match="-1"):
            discovery.canonical_discovery_labels([0, -2, 1], ["a", "b", "c"])

    def test_arrays_are_read_only(self, found):
        for array in (found.labels, found.noise_mask, found.membership_probabilities):
            with pytest.raises(ValueError):
                array[0] = array[0]

    def test_input_dictionaries_are_copied(self):
        """Вызывающая сторона не может изменить результат задним числом."""
        params = {"min_cluster_size": 3, "min_samples": 1}
        diagnostics = {"impl": "sklearn.cluster.HDBSCAN"}
        fids = [fid(index) for index in range(3)]
        result = discovery.make_discovery_result(
            np.array([0, 0, -1], dtype=np.int64), algorithm="hdbscan", params=params,
            fids=fids, fids_sorted=tuple(fids), inverse=np.arange(3, dtype=np.intp),
            diagnostics=diagnostics,
        )
        params["min_cluster_size"] = 999
        diagnostics["impl"] = "подменено"
        assert result.params["min_cluster_size"] == 3
        assert result.diagnostics["impl"] == "sklearn.cluster.HDBSCAN"


# ---------------------------------------------------------------------------
# вырожденные исходы
# ---------------------------------------------------------------------------

class TestDegenerateOutcomes:
    def test_all_noise(self, fake_hdbscan, case):
        matrix, fids = case
        fake_hdbscan.labels_to_return = np.full(10, discovery.NOISE_LABEL,
                                                dtype=np.int64)
        result = hdbscan.fit(matrix, fids=fids, min_cluster_size=20, min_samples=10)
        assert result.k_found == 0
        assert result.n_clustered == 0
        assert result.coverage == 0.0
        assert result.noise_frac == 1.0
        assert result.status == "WARN"
        assert result.na_reason == "n_clustered_lt_2"
        assert result.exemplars == ()

    def test_single_cluster(self, fake_hdbscan, case):
        matrix, fids = case
        fake_hdbscan.labels_to_return = np.array([0] * 8 + [-1, -1], dtype=np.int64)
        result = hdbscan.fit(matrix, fids=fids, min_cluster_size=3, min_samples=1)
        assert result.k_found == 1
        assert result.status == "WARN"
        assert result.na_reason == "single_cluster"
        assert result.coverage == pytest.approx(0.8)

    def test_one_clustered_point_is_n_clustered_lt_2(self, fake_hdbscan, case):
        """Приоритет причин: n_clustered < 2 важнее, чем «один кластер»."""
        matrix, fids = case
        fake_hdbscan.labels_to_return = np.array([0] + [-1] * 9, dtype=np.int64)
        result = hdbscan.fit(matrix, fids=fids, min_cluster_size=3, min_samples=1)
        assert result.k_found == 1
        assert result.n_clustered == 1
        assert result.na_reason == "n_clustered_lt_2"

    def test_result_is_kept_and_not_recomputed(self, fake_hdbscan, case):
        matrix, fids = case
        fake_hdbscan.labels_to_return = np.full(10, discovery.NOISE_LABEL,
                                                dtype=np.int64)
        result = hdbscan.fit(matrix, fids=fids, min_cluster_size=20, min_samples=10)
        assert result.params["min_cluster_size"] == 20, "параметры клетки не подменены"
        assert len(fake_hdbscan.calls) == 1, "повторного прогона с другой клеткой нет"


# ---------------------------------------------------------------------------
# probabilities и persistence
# ---------------------------------------------------------------------------

class TestProbabilitiesAndPersistence:
    def test_probabilities_are_stored_as_returned(self, fake_hdbscan, case):
        matrix, fids = case
        fake_hdbscan.labels_to_return = np.array([0] * 4 + [1] * 4 + [-1, -1],
                                                 dtype=np.int64)
        raw = np.array([1.0, 0.9, 0.8, 0.7, 1.0, 0.6, 0.5, 0.4, 0.0, 0.0])
        fake_hdbscan.probabilities_to_return = raw
        result = hdbscan.fit(matrix, fids=fids, min_cluster_size=3, min_samples=1)
        assert np.array_equal(np.asarray(result.membership_probabilities), raw)

    def test_probabilities_follow_the_input_order(self, fake_hdbscan):
        fids = [fid(index) for index in (5, 2, 9, 1)]
        matrix = np.full((4, 4), 0.5, dtype=np.float64)
        np.fill_diagonal(matrix, 0.0)
        # отсортированный вид — 1, 2, 5, 9
        fake_hdbscan.labels_to_return = np.array([0, 0, 0, 1], dtype=np.int64)
        fake_hdbscan.probabilities_to_return = np.array([0.1, 0.2, 0.3, 0.4])
        result = hdbscan.fit(matrix, fids=fids, min_cluster_size=2, min_samples=1)
        assert np.asarray(result.membership_probabilities).tolist() == [0.3, 0.2, 0.4,
                                                                       0.1]

    @pytest.mark.parametrize("bad", [1.5, -0.1, np.nan, np.inf])
    def test_probabilities_out_of_contract_are_rejected(self, fake_hdbscan, case, bad):
        matrix, fids = case
        fake_hdbscan.labels_to_return = np.array([0] * 4 + [1] * 4 + [-1, -1],
                                                 dtype=np.int64)
        raw = np.ones(10, dtype=np.float64)
        raw[3] = bad
        fake_hdbscan.probabilities_to_return = raw
        with pytest.raises(discovery.DiscoveryError):
            hdbscan.fit(matrix, fids=fids, min_cluster_size=3, min_samples=1)

    def test_probabilities_are_not_clipped(self, fake_hdbscan, case):
        """Значение вне [0, 1] — ошибка контракта, а не повод его подрезать."""
        matrix, fids = case
        fake_hdbscan.labels_to_return = np.array([0] * 4 + [1] * 4 + [-1, -1],
                                                 dtype=np.int64)
        raw = np.ones(10, dtype=np.float64)
        raw[0] = 2.0
        fake_hdbscan.probabilities_to_return = raw
        with pytest.raises(discovery.DiscoveryError, match=r"\[0, 1\]"):
            hdbscan.fit(matrix, fids=fids, min_cluster_size=3, min_samples=1)
        assert raw[0] == 2.0

    def test_persistence_is_na_with_a_reason(self, found, cfg):
        assert found.persistence_mean is None
        assert found.persistence_na_reason == "dependency_missing"
        assert found.persistence_na_reason == cfg["discovery"]["hdbscan"][
            "persistence_na_reason"]
        assert found.persistence_na_reason in cfg["metrics"]["na_reasons"]

    def test_persistence_is_not_emulated(self, found):
        """Ни чтения private-атрибута, ни собственной оценки persistence в коде нет."""
        assert found.diagnostics["persistence_available"] is False
        source = inspect.getsource(hdbscan.fit)
        assert "cluster_persistence" not in source
        assert "getattr(" not in source


# ---------------------------------------------------------------------------
# сходимость и диагностика
# ---------------------------------------------------------------------------

class TestDiagnostics:
    def test_convergence_is_registered_not_invented(self, found):
        assert found.converged is True
        assert found.n_iter == 0
        assert found.diagnostics["convergence_kind"] == "not_applicable"
        assert "не сошедшуюся итерацию" in found.diagnostics["convergence_note"]

    def test_diagnostics_describe_the_cell(self, found):
        diagnostics = found.diagnostics
        assert diagnostics["impl"] == "sklearn.cluster.HDBSCAN"
        assert diagnostics["min_cluster_size"] == 3
        assert diagnostics["min_samples"] == 1
        assert diagnostics["n_samples"] == 10
        assert diagnostics["k_found"] == found.k_found
        assert diagnostics["n_clustered"] == found.n_clustered
        assert diagnostics["noise_label"] == discovery.NOISE_LABEL
        assert diagnostics["unlabeled_kind"] == "density_noise"

    def test_params_are_recorded_in_full(self, found, cfg):
        for key, value in cfg["discovery"]["hdbscan"]["params"].items():
            assert found.params[key] == value, key
        assert found.params["min_cluster_size"] == 3
        assert found.params["min_samples"] == 1
        assert found.algorithm == "hdbscan"
