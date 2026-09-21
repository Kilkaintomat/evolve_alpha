"""Общий результат методов без фиксированного K: HDBSCAN и Affinity Propagation.

Назначение: единственное место, где discovery-разбиение канонизируется, считаются
            k_found, n_clustered, coverage и noise, а статус получает причину из
            замороженного словаря. Сами методы живут в `hdbscan.py` и
            `affinity_propagation.py` и ничего из этого не дублируют.
Входы:      labels отсортированного по fid вида, обе перестановки и диагностика метода.
Выходы:     immutable DiscoveryResult в исходном порядке fids.
План:       clasters_research/AGENT_PLAN.md, §3.5 и §7.3 (сессия S5), а также
            `discovery.shared` в config.json.

`PartitionResult` здесь намеренно не переиспользуется: он предполагает exact-K и
labels `0..K-1`, тогда как HDBSCAN обязан сохранять noise `-1`, а оба метода находят
K сами. Гейт `exact_k` к ним не применяется (`checks.exact_k.not_applicable_to`).

Канонизируются только метки `>= 0` и только по минимальному fid внутри кластера;
`-1` кластером не становится и в `k_found` не входит. Метрики разделимости, ARI и
представители здесь не считаются — это S6 и S7.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .partitions import canonical_label_map, check_fids

#: метка, которой HDBSCAN обозначает noise; у AP она означает отсутствие exemplars
NOISE_LABEL = -1
#: discovery.shared.status_values
STATUS_PASS = "PASS"
STATUS_WARN = "WARN"
#: discovery.shared.na_reason_priority — причина единственная, порядок задан заранее
NA_REASON_PRIORITY = ("not_converged", "n_clustered_lt_2", "single_cluster")
#: discovery.hdbscan.persistence_na_reason
PERSISTENCE_NA_REASON = "dependency_missing"
#: discovery.hdbscan.convergence_kind — у обоих sklearn-методов итеративного API нет
#: в том смысле, в каком он есть у KMeans или EM
CONVERGENCE_NOT_APPLICABLE = "not_applicable"


class DiscoveryError(RuntimeError):
    """Вход или результат discovery-метода нарушают замороженный контракт."""


def _readonly(values: np.ndarray, dtype: Any) -> np.ndarray:
    """Собственная read-only копия массива: результат нельзя менять задним числом."""
    array = np.array(values, dtype=dtype, copy=True)
    array.flags.writeable = False
    return array


@dataclass(frozen=True)
class DiscoveryResult:
    """Одна клетка discovery-сетки: найденное разбиение и вся его диагностика.

    Все массивы возвращаются в **исходном** порядке `fids`, в каком вызывающая
    сторона передала матрицу, и делаются read-only; словари копируются. Внутренняя
    сортировка по fid наружу не протекает, а изменить результат после сборки нельзя
    ни через массив, ни через словарь.
    """

    algorithm: str
    params: dict[str, Any]
    fids: tuple[str, ...]
    labels: np.ndarray
    k_found: int
    n_clustered: int
    coverage: float
    noise_mask: np.ndarray
    noise_frac: float
    membership_probabilities: np.ndarray | None
    exemplars: tuple[str, ...]
    converged: bool
    n_iter: int
    persistence_mean: float | None
    persistence_na_reason: str
    diagnostics: dict[str, Any] = field(default_factory=dict)
    status: str = STATUS_PASS
    na_reason: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "params", dict(self.params))
        object.__setattr__(self, "diagnostics", dict(self.diagnostics))
        object.__setattr__(self, "fids", tuple(str(value) for value in self.fids))
        object.__setattr__(self, "exemplars",
                           tuple(str(value) for value in self.exemplars))
        object.__setattr__(self, "labels", _readonly(self.labels, np.int64))
        object.__setattr__(self, "noise_mask", _readonly(self.noise_mask, bool))
        if self.membership_probabilities is not None:
            object.__setattr__(self, "membership_probabilities",
                               _readonly(self.membership_probabilities, np.float64))

    @property
    def n_points(self) -> int:
        """Число факторов, поданных на вход клетки."""
        return len(self.fids)

    @property
    def clustered_mask(self) -> np.ndarray:
        """Маска объектов, получивших кластер (labels >= 0)."""
        return np.asarray(self.labels) >= 0

    @property
    def cluster_sizes(self) -> list[int]:
        """Размеры найденных кластеров в порядке канонических номеров."""
        labels = np.asarray(self.labels)
        clustered = labels[labels >= 0]
        return np.bincount(clustered, minlength=self.k_found).tolist()

    @property
    def is_warn(self) -> bool:
        """Клетка сохранена, но дальнейшие индексы к ней могут быть неприменимы."""
        return self.status == STATUS_WARN


# ---------------------------------------------------------------------------
# канонизация и общие примитивы
# ---------------------------------------------------------------------------

def canonical_discovery_labels(labels: Sequence[int] | np.ndarray,
                               fids: Sequence[str]) -> np.ndarray:
    """Перенумеровать только кластеры `>= 0` по минимальному fid внутри кластера.

    Метка `-1` проходит насквозь: noise не кластер, singleton из него не делается и
    в нумерацию `0..k_found-1` он не попадает (`discovery.shared.label_canonicalization`).
    Любая метка меньше `-1` — нарушение контракта: у обоих методов её быть не может.
    """
    raw = np.asarray(labels).ravel()
    if raw.size != len(fids):
        raise DiscoveryError(f"labels {raw.size} != числа fid {len(fids)}")
    if raw.size and int(raw.min()) < NOISE_LABEL:
        raise DiscoveryError(
            f"метки меньше {NOISE_LABEL} не предусмотрены контрактом: "
            f"минимум {int(raw.min())}"
        )
    clustered = np.flatnonzero(raw >= 0)
    if clustered.size == 0:
        return np.full(raw.size, NOISE_LABEL, dtype=np.int64)
    mapping = canonical_label_map(raw[clustered],
                                  [fids[int(index)] for index in clustered])
    out = np.full(raw.size, NOISE_LABEL, dtype=np.int64)
    out[clustered] = [mapping[value] for value in raw[clustered].tolist()]
    return out


def discovery_status(*, k_found: int, n_clustered: int,
                     converged: bool) -> tuple[str, str]:
    """Статус клетки и единственная причина NA в замороженном приоритете.

    Приоритет `not_converged -> n_clustered_lt_2 -> single_cluster` задан до расчёта
    (`discovery.shared.na_reason_priority`): у несошедшегося AP с одним кластером
    причина обязана быть одна и та же при любом порядке проверок. Результат при WARN
    не скрывается и не пересчитывается с другими параметрами.
    """
    if not converged:
        return STATUS_WARN, "not_converged"
    if int(k_found) == 0 or int(n_clustered) < 2:
        return STATUS_WARN, "n_clustered_lt_2"
    if int(k_found) == 1:
        return STATUS_WARN, "single_cluster"
    return STATUS_PASS, ""


def make_discovery_result(labels_sorted: Sequence[int] | np.ndarray, *,
                          algorithm: str, params: dict[str, Any],
                          fids: Sequence[str], fids_sorted: Sequence[str],
                          inverse: np.ndarray,
                          probabilities_sorted: np.ndarray | None = None,
                          exemplar_rows: dict[int, int] | None = None,
                          converged: bool = True, n_iter: int = 0,
                          persistence_mean: float | None = None,
                          persistence_na_reason: str = PERSISTENCE_NA_REASON,
                          diagnostics: dict[str, Any] | None = None) -> DiscoveryResult:
    """Канонизировать labels отсортированного вида и вернуть их в исходный порядок.

    `exemplar_rows` — отображение «исходная метка кластера -> строка отсортированного
    вида, в которой стоит его exemplar». Оно обязательно проходит через ту же карту
    канонизации, что и labels, поэтому `exemplars[c]` это представитель канонического
    кластера `c`. Простая сортировка списка exemplars запрещена контрактом: она
    потеряла бы связь с номерами кластеров (`discovery.affinity_propagation.exemplars_rule`).
    """
    fid_tuple = check_fids(fids)
    raw = np.asarray(labels_sorted).ravel()
    if raw.size != len(fid_tuple):
        raise DiscoveryError(f"labels {raw.size} != числа fid {len(fid_tuple)}")

    canonical_sorted = canonical_discovery_labels(raw, fids_sorted)
    labels = np.asarray(canonical_sorted[inverse], dtype=np.int64)

    clustered = labels >= 0
    k_found = int(np.unique(labels[clustered]).size)
    n_clustered = int(clustered.sum())
    n_points = int(labels.size)
    noise_mask = ~clustered
    coverage = float(n_clustered / n_points)
    noise_frac = float(noise_mask.mean())

    probabilities = None
    if probabilities_sorted is not None:
        values = np.asarray(probabilities_sorted, dtype=np.float64).ravel()
        if values.size != n_points:
            raise DiscoveryError(
                f"probabilities {values.size} != числа факторов {n_points}"
            )
        probabilities = values[inverse]

    exemplars: tuple[str, ...] = ()
    if exemplar_rows:
        mapping = _canonical_map_of(raw, fids_sorted)
        exemplars = _exemplars_by_cluster(exemplar_rows, mapping=mapping,
                                          fids_sorted=fids_sorted, k_found=k_found)

    status, na_reason = discovery_status(k_found=k_found, n_clustered=n_clustered,
                                         converged=converged)
    return DiscoveryResult(
        algorithm=str(algorithm),
        params=dict(params),
        fids=fid_tuple,
        labels=labels,
        k_found=k_found,
        n_clustered=n_clustered,
        coverage=coverage,
        noise_mask=noise_mask,
        noise_frac=noise_frac,
        membership_probabilities=probabilities,
        exemplars=exemplars,
        converged=bool(converged),
        n_iter=int(n_iter),
        persistence_mean=None if persistence_mean is None else float(persistence_mean),
        persistence_na_reason=str(persistence_na_reason),
        diagnostics=dict(diagnostics or {}),
        status=status,
        na_reason=na_reason,
    )


def _canonical_map_of(labels_sorted: np.ndarray,
                      fids_sorted: Sequence[str]) -> dict[int, int]:
    """Карта «исходная метка -> канонический номер» только по меткам `>= 0`."""
    raw = np.asarray(labels_sorted).ravel()
    clustered = np.flatnonzero(raw >= 0)
    if clustered.size == 0:
        return {}
    mapping = canonical_label_map(raw[clustered],
                                  [fids_sorted[int(index)] for index in clustered])
    return {int(key): int(value) for key, value in mapping.items()}


def _exemplars_by_cluster(exemplar_rows: dict[int, int], *, mapping: dict[int, int],
                          fids_sorted: Sequence[str], k_found: int) -> tuple[str, ...]:
    """fid представителей в порядке канонических номеров кластеров."""
    out: list[str | None] = [None] * int(k_found)
    for raw_label, row in exemplar_rows.items():
        canonical = mapping.get(int(raw_label))
        if canonical is None:
            raise DiscoveryError(
                f"exemplar объявлен для метки {raw_label}, которой нет среди кластеров"
            )
        out[canonical] = str(fids_sorted[int(row)])
    missing = [index for index, value in enumerate(out) if value is None]
    if missing:
        raise DiscoveryError(
            f"у кластеров {missing[:5]} нет exemplar, хотя метод их объявляет"
        )
    return tuple(value for value in out if value is not None)


def check_probabilities(values: np.ndarray) -> np.ndarray:
    """Контракт вероятностей принадлежности: float64, конечность, диапазон [0, 1].

    Проверка, а не ремонт: значения записываются ровно такими, какими их вернул
    sklearn (`discovery.hdbscan.probabilities`). Клип и перенормировка запрещены.
    """
    array = np.asarray(values)
    if array.dtype != np.float64:
        raise DiscoveryError(
            f"probabilities обязаны быть float64, получено {array.dtype}"
        )
    if array.ndim != 1:
        raise DiscoveryError(
            f"probabilities обязаны быть одномерными, получено {array.shape}"
        )
    if not np.isfinite(array).all():
        raise DiscoveryError("probabilities содержат NaN или inf")
    if array.size and (float(array.min()) < 0.0 or float(array.max()) > 1.0):
        raise DiscoveryError(
            f"probabilities вне [0, 1]: min={float(array.min())}, "
            f"max={float(array.max())}"
        )
    return array


__all__ = ["CONVERGENCE_NOT_APPLICABLE", "DiscoveryError", "DiscoveryResult",
           "NA_REASON_PRIORITY", "NOISE_LABEL", "PERSISTENCE_NA_REASON", "STATUS_PASS",
           "STATUS_WARN", "canonical_discovery_labels", "check_probabilities",
           "discovery_status", "make_discovery_result"]
