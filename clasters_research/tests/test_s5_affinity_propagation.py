"""Синтетические тесты Affinity Propagation на матрице сходства K_abs.

Назначение: проверить точную квантиль preference по полной внедиагональной выборке,
            все 15 клеток сетки, exemplars и канонизацию, независимость от порядка
            факторов, сходимость и оба вырожденных исхода, сохранение warnings и
            отсутствие выдуманных membership probabilities.
Входы:      только небольшие float64-матрицы сходства в памяти и config.json.
Выходы:     assertions pytest; данные проекта не читаются.
План:       clasters_research/AGENT_PLAN.md, §3.5 и §7.3 (сессия S5).

Несходимость и отсутствие exemplars задаются monkeypatch-классом: подбирать под них
damping и preference значило бы проверять конкретную версию sklearn, а не нашу
обработку контракта. Рядом оставлены немокированные smoke-тесты.
"""
from __future__ import annotations

import json
import warnings

import numpy as np
import pytest
from sklearn.exceptions import ConvergenceWarning

from clasters import affinity_propagation as ap
from clasters import discovery, grid, partitions

MAX_ITER = ap.PARAMS["max_iter"]


def fid(index: int) -> str:
    return f"{index:08x}"


def fids_for(n_points: int) -> list[str]:
    return [fid(index) for index in range(n_points)]


def blocks(sizes: tuple[int, ...], *, inside: float = 0.9,
           outside: float = 0.05) -> np.ndarray:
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
    out: dict[int, set[str]] = {}
    for name, label in zip(fids, np.asarray(labels).tolist()):
        if int(label) < 0:
            continue
        out.setdefault(int(label), set()).add(name)
    return {frozenset(group) for group in out.values()}


class FakeAP:
    """Подставной AffinityPropagation с заранее заданным выходом."""

    labels_to_return: np.ndarray = np.zeros(0, dtype=np.int64)
    centers_to_return: np.ndarray = np.zeros(0, dtype=np.int64)
    n_iter_to_return: int = 10
    warn: bool = False
    calls: list[dict] = []

    def __init__(self, **kwargs):
        self.kwargs = dict(kwargs)
        FakeAP.calls.append(dict(kwargs))

    def fit(self, x):
        assert x.shape[0] == FakeAP.labels_to_return.size
        if FakeAP.warn:
            warnings.warn("Affinity propagation did not converge",
                          ConvergenceWarning, stacklevel=2)
        self.labels_ = np.array(FakeAP.labels_to_return, dtype=np.int64)
        self.cluster_centers_indices_ = np.array(FakeAP.centers_to_return,
                                                 dtype=np.int64)
        self.n_iter_ = int(FakeAP.n_iter_to_return)
        return self


@pytest.fixture()
def fake_ap(monkeypatch):
    FakeAP.calls = []
    FakeAP.warn = False
    FakeAP.n_iter_to_return = 10
    monkeypatch.setattr(ap, "AffinityPropagation", FakeAP)
    return FakeAP


@pytest.fixture(scope="module")
def case():
    return blocks((3, 3, 3)), fids_for(9)


@pytest.fixture(scope="module")
def found(case):
    matrix, fids = case
    return ap.fit(matrix, fids=fids, preference_quantile=0.5, damping=0.95)


# ---------------------------------------------------------------------------
# preference: точная квантиль по полной внедиагональной выборке
# ---------------------------------------------------------------------------

class TestPreference:
    MATRIX = np.array([[1.0, 0.1, 0.5],
                       [0.1, 1.0, 0.9],
                       [0.5, 0.9, 1.0]], dtype=np.float64)

    def full_sample(self) -> np.ndarray:
        mask = ~np.eye(3, dtype=bool)
        return self.MATRIX[mask]

    def test_sample_has_both_symmetric_copies(self):
        sample = self.full_sample()
        assert sample.size == 3 * 2
        assert sorted(sample.tolist()) == [0.1, 0.1, 0.5, 0.5, 0.9, 0.9]

    @pytest.mark.parametrize("quantile", [0.05, 0.25, 0.5, 0.75, 0.95])
    def test_matches_numpy_linear_quantile(self, quantile):
        expected = float(np.quantile(self.full_sample(), quantile, method="linear"))
        assert ap.preference(self.MATRIX, quantile) == expected

    def test_upper_triangle_would_give_another_number(self):
        """Ровно поэтому контракт запрещает верхний треугольник."""
        upper = self.MATRIX[np.triu_indices(3, k=1)]
        assert float(np.quantile(upper, 0.25, method="linear")) != \
            ap.preference(self.MATRIX, 0.25)

    def test_preference_is_order_independent(self, case):
        matrix, fids = case
        shuffled, _fids = permute(matrix, fids, [4, 0, 8, 2, 6, 1, 7, 3, 5])
        assert ap.preference(matrix, 0.25) == ap.preference(shuffled, 0.25)

    def test_diagonal_never_enters_the_sample(self):
        matrix = np.full((4, 4), 0.2, dtype=np.float64)
        np.fill_diagonal(matrix, 1.0)
        assert ap.preference(matrix, 0.95) == pytest.approx(0.2)

    @pytest.mark.parametrize("bad", [-0.1, 1.5])
    def test_quantile_outside_the_unit_interval_is_rejected(self, bad):
        with pytest.raises(discovery.DiscoveryError, match="квантиль"):
            ap.preference(self.MATRIX, bad)

    def test_non_square_input_is_rejected(self):
        with pytest.raises(discovery.DiscoveryError, match="квадратной"):
            ap.preference(self.MATRIX[:, :2], 0.5)


# ---------------------------------------------------------------------------
# параметры и сетка
# ---------------------------------------------------------------------------

class TestFrozenParams:
    def test_params_match_config_exactly(self, cfg):
        assert ap.PARAMS == cfg["discovery"]["affinity_propagation"]["params"]
        assert ap.PARAMS["copy"] is True
        assert ap.IMPL == cfg["discovery"]["affinity_propagation"]["impl"]

    def test_grid_matches_config(self, cfg):
        frozen = cfg["discovery"]["affinity_propagation"]["grid"]
        assert list(ap.PREFERENCE_QUANTILES) == frozen["preference_quantile"]
        assert list(ap.DAMPINGS) == frozen["damping"]
        assert len(ap.param_cells()) == 15

    def test_only_cell_parameters_are_added(self, fake_ap, case):
        matrix, fids = case
        fake_ap.labels_to_return = np.array([0] * 9, dtype=np.int64)
        fake_ap.centers_to_return = np.array([0], dtype=np.int64)
        ap.fit(matrix, fids=fids, preference_quantile=0.25, damping=0.85)
        passed = fake_ap.calls[-1]
        assert passed["damping"] == 0.85
        assert passed["preference"] == ap.preference(matrix, 0.25)
        assert {key: passed[key] for key in ap.PARAMS} == ap.PARAMS

    def test_all_fifteen_cells_run(self, cfg, case):
        matrix, fids = case
        seen = set()
        for cell in ap.param_cells():
            result = ap.fit(matrix, fids=fids, **cell)
            assert result.algorithm == "affinity_propagation"
            assert result.status in {"PASS", "WARN"}
            assert result.params["preference"] == ap.preference(
                matrix, cell["preference_quantile"])
            seen.add(grid.discovery_id("affinity_propagation", cell))
        assert len(seen) == cfg["discovery"]["affinity_propagation"][
            "expected_param_cells"] == 15

    def test_input_goes_through_the_similarity_validator(self, case):
        matrix, fids = case
        distance = 1.0 - matrix
        np.fill_diagonal(distance, 0.0)
        with pytest.raises(partitions.PartitionError, match="единичной"):
            ap.fit(distance, fids=fids, preference_quantile=0.5, damping=0.95)

    def test_input_matrix_is_not_modified(self, case):
        matrix, fids = case
        before = matrix.copy()
        ap.fit(matrix, fids=fids, preference_quantile=0.5, damping=0.95)
        assert np.array_equal(matrix, before), "copy=True запрещает правку на месте"


# ---------------------------------------------------------------------------
# smoke на реальном sklearn
# ---------------------------------------------------------------------------

class TestSklearnSmoke:
    def test_valid_result_covers_everything(self, found):
        if found.k_found == 0:
            pytest.skip("вырожденный исход проверяется monkeypatch-тестами")
        assert found.n_clustered == found.n_points
        assert found.coverage == 1.0
        assert found.noise_frac == 0.0
        assert not found.noise_mask.any()

    def test_exemplars_belong_to_their_clusters(self, case, found):
        _matrix, fids = case
        assert len(found.exemplars) == found.k_found
        positions = {name: index for index, name in enumerate(fids)}
        for cluster_id, exemplar in enumerate(found.exemplars):
            assert found.labels[positions[exemplar]] == cluster_id

    def test_clusters_are_numbered_by_the_smallest_fid(self, case, found):
        _matrix, fids = case
        smallest = {}
        for name, label in zip(fids, found.labels.tolist()):
            if label < 0:
                continue
            smallest[label] = min(smallest.get(label, name), name)
        assert [smallest[label] for label in sorted(smallest)] == \
            sorted(smallest.values())

    def test_permutation_does_not_change_the_grouping(self, case, found):
        matrix, fids = case
        order = [8, 0, 5, 3, 7, 1, 6, 2, 4]
        shuffled_matrix, shuffled_fids = permute(matrix, fids, order)
        shuffled = ap.fit(shuffled_matrix, fids=shuffled_fids,
                          preference_quantile=0.5, damping=0.95)
        assert grouping(shuffled_fids, shuffled.labels) == grouping(fids, found.labels)
        assert set(shuffled.exemplars) == set(found.exemplars)

    def test_diagnostics_are_json_serialisable(self, found):
        assert json.loads(json.dumps(found.diagnostics))["impl"] == \
            "sklearn.cluster.AffinityPropagation"


# ---------------------------------------------------------------------------
# сходимость
# ---------------------------------------------------------------------------

class TestConvergence:
    def test_rule_matches_the_contract(self):
        assert ap.converged_of(MAX_ITER - 1, 2) is True
        assert ap.converged_of(MAX_ITER, 2) is False
        assert ap.converged_of(5, 0) is False

    def test_converged_run_is_pass(self, fake_ap, case):
        matrix, fids = case
        fake_ap.labels_to_return = np.array([0, 0, 0, 1, 1, 1, 2, 2, 2],
                                            dtype=np.int64)
        fake_ap.centers_to_return = np.array([0, 4, 8], dtype=np.int64)
        fake_ap.n_iter_to_return = 17
        result = ap.fit(matrix, fids=fids, preference_quantile=0.5, damping=0.7)
        assert result.converged is True
        assert result.n_iter == 17
        assert result.status == "PASS"
        assert result.na_reason == ""
        assert result.k_found == 3

    def test_not_converged_keeps_labels_and_exemplars(self, fake_ap, case):
        matrix, fids = case
        fake_ap.labels_to_return = np.array([0, 0, 0, 0, 1, 1, 1, 1, 1],
                                            dtype=np.int64)
        fake_ap.centers_to_return = np.array([1, 5], dtype=np.int64)
        fake_ap.n_iter_to_return = MAX_ITER
        result = ap.fit(matrix, fids=fids, preference_quantile=0.5, damping=0.95)
        assert result.converged is False
        assert result.status == "WARN"
        assert result.na_reason == "not_converged"
        assert result.k_found == 2
        assert result.exemplars == (fid(1), fid(5))
        assert result.n_clustered == 9
        assert result.coverage == 1.0

    def test_no_exemplars_is_not_hdbscan_noise(self, fake_ap, case):
        matrix, fids = case
        fake_ap.labels_to_return = np.full(9, -1, dtype=np.int64)
        fake_ap.centers_to_return = np.zeros(0, dtype=np.int64)
        fake_ap.n_iter_to_return = MAX_ITER
        result = ap.fit(matrix, fids=fids, preference_quantile=0.05, damping=0.95)
        assert result.k_found == 0
        assert result.n_clustered == 0
        assert result.coverage == 0.0
        assert result.exemplars == ()
        assert result.diagnostics["unlabeled_kind"] == "no_exemplars"
        assert result.status == "WARN"

    def test_not_converged_wins_over_the_other_reasons(self, fake_ap, case):
        """Приоритет причин: несходимость важнее и одного кластера, и пустоты."""
        matrix, fids = case
        fake_ap.labels_to_return = np.full(9, -1, dtype=np.int64)
        fake_ap.centers_to_return = np.zeros(0, dtype=np.int64)
        fake_ap.n_iter_to_return = MAX_ITER
        empty = ap.fit(matrix, fids=fids, preference_quantile=0.05, damping=0.95)
        assert empty.na_reason == "not_converged"

        fake_ap.labels_to_return = np.zeros(9, dtype=np.int64)
        fake_ap.centers_to_return = np.array([3], dtype=np.int64)
        single = ap.fit(matrix, fids=fids, preference_quantile=0.05, damping=0.95)
        assert single.na_reason == "not_converged"

    def test_single_cluster_when_converged(self, fake_ap, case):
        matrix, fids = case
        fake_ap.labels_to_return = np.zeros(9, dtype=np.int64)
        fake_ap.centers_to_return = np.array([3], dtype=np.int64)
        fake_ap.n_iter_to_return = 12
        result = ap.fit(matrix, fids=fids, preference_quantile=0.05, damping=0.7)
        assert result.k_found == 1
        assert result.status == "WARN"
        assert result.na_reason == "single_cluster"
        assert result.exemplars == (fid(3),)

    def test_parameters_are_not_retuned_after_a_warn(self, fake_ap, case):
        matrix, fids = case
        fake_ap.labels_to_return = np.zeros(9, dtype=np.int64)
        fake_ap.centers_to_return = np.array([3], dtype=np.int64)
        fake_ap.n_iter_to_return = MAX_ITER
        result = ap.fit(matrix, fids=fids, preference_quantile=0.05, damping=0.95)
        assert len(fake_ap.calls) == 1, "второго прогона с другими параметрами нет"
        assert result.params["damping"] == 0.95
        assert result.params["max_iter"] == MAX_ITER


# ---------------------------------------------------------------------------
# exemplars, канонизация и warnings
# ---------------------------------------------------------------------------

class TestExemplarsAndWarnings:
    def test_exemplars_follow_the_canonical_numbering(self, fake_ap):
        fids = [fid(index) for index in (5, 2, 9, 1)]
        matrix = np.full((4, 4), 0.4, dtype=np.float64)
        np.fill_diagonal(matrix, 1.0)
        # отсортированный вид — 1, 2, 5, 9; sklearn пронумеровал кластеры наоборот
        fake_ap.labels_to_return = np.array([1, 1, 0, 0], dtype=np.int64)
        fake_ap.centers_to_return = np.array([3, 0], dtype=np.int64)
        result = ap.fit(matrix, fids=fids, preference_quantile=0.5, damping=0.7)
        # кластер с наименьшим fid 00000001 становится нулевым
        assert dict(zip(fids, result.labels.tolist())) == {
            fid(5): 1, fid(2): 0, fid(9): 1, fid(1): 0}
        assert result.exemplars == (fid(1), fid(9))

    def test_sorted_exemplar_list_is_not_enough(self, fake_ap):
        """Порядок exemplars задаётся номерами кластеров, а не сортировкой fid."""
        fids = [fid(index) for index in (5, 2, 9, 1)]
        matrix = np.full((4, 4), 0.4, dtype=np.float64)
        np.fill_diagonal(matrix, 1.0)
        fake_ap.labels_to_return = np.array([1, 1, 0, 0], dtype=np.int64)
        fake_ap.centers_to_return = np.array([3, 0], dtype=np.int64)
        result = ap.fit(matrix, fids=fids, preference_quantile=0.5, damping=0.7)
        positions = {name: index for index, name in enumerate(fids)}
        for cluster_id, exemplar in enumerate(result.exemplars):
            assert result.labels[positions[exemplar]] == cluster_id

    def test_warnings_are_recorded_in_a_stable_shape(self, fake_ap, case):
        matrix, fids = case
        fake_ap.warn = True
        fake_ap.labels_to_return = np.zeros(9, dtype=np.int64)
        fake_ap.centers_to_return = np.array([0], dtype=np.int64)
        result = ap.fit(matrix, fids=fids, preference_quantile=0.5, damping=0.95)
        recorded = result.diagnostics["warnings"]
        assert recorded and recorded[0]["category"] == "ConvergenceWarning"
        assert "did not converge" in recorded[0]["message"]
        assert json.loads(json.dumps(recorded)) == recorded

    def test_no_warnings_gives_an_empty_list(self, fake_ap, case):
        matrix, fids = case
        fake_ap.labels_to_return = np.array([0, 0, 0, 1, 1, 1, 2, 2, 2],
                                            dtype=np.int64)
        fake_ap.centers_to_return = np.array([0, 3, 6], dtype=np.int64)
        result = ap.fit(matrix, fids=fids, preference_quantile=0.5, damping=0.7)
        assert result.diagnostics["warnings"] == []

    def test_membership_probabilities_are_not_invented(self, found, cfg):
        assert found.membership_probabilities is None
        assert found.diagnostics["membership_probabilities"] == "not_provided"
        assert cfg["discovery"]["affinity_propagation"][
            "membership_probabilities"] is None

    def test_persistence_is_na_with_its_own_reason(self, found, cfg):
        assert found.persistence_mean is None
        assert found.persistence_na_reason == cfg["discovery"][
            "affinity_propagation"]["persistence_na_reason"]
        assert found.persistence_na_reason in cfg["metrics"]["na_reasons"]

    def test_arrays_are_read_only(self, found):
        for array in (found.labels, found.noise_mask):
            with pytest.raises(ValueError):
                array[0] = array[0]

    def test_diagnostics_describe_the_cell(self, found):
        diagnostics = found.diagnostics
        assert diagnostics["quantile_method"] == "linear"
        assert diagnostics["preference_quantile"] == 0.5
        assert diagnostics["damping"] == 0.95
        assert diagnostics["max_iter"] == MAX_ITER
        assert diagnostics["convergence_iter"] == 25
        assert diagnostics["n_samples"] == 9
        assert diagnostics["n_exemplars"] == found.k_found
