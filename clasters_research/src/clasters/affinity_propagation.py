"""Affinity Propagation на общей матрице K_abs: exemplar-трек без фиксированного K.

Назначение: одна клетка сетки `preference_quantile × damping`, точная квантиль
            preference, сохранённые exemplars, статус сходимости и warnings.
Входы:      квадратная float64-матрица сходства `k_abs` и список fid к её строкам.
Выходы:     DiscoveryResult из discovery.py в исходном порядке fids.
План:       clasters_research/AGENT_PLAN.md, §3.5 и §7.3 (сессия S5), плюс
            `discovery.affinity_propagation` в config.json.

Preference считается по **полной** внедиагональной выборке `k_abs[~eye]` из
`n·(n-1)` значений, включающей обе симметричные копии каждой пары, и линейной
квантилью. Верхний треугольник не используется намеренно: при линейной интерполяции
дублирование пар сдвигает конечную квантиль, и два разных правила дали бы два разных
preference на одних и тех же данных.

Сходимость определяется правилом `n_iter_ < max_iter and len(cluster_centers_indices_)
> 0`: отдельного признака у sklearn нет, при исчерпании цикла `n_iter_` равен
`max_iter`, а без exemplars результат вырожден. Несходимость даёт `WARN /
not_converged`, но найденные labels и exemplars сохраняются целиком; менять damping,
preference или max_iter ради сходимости запрещено.

Membership probabilities метод не даёт, и выдумывать их запрещено: поле остаётся
`None`. Метка `-1` возникает здесь только при полном отсутствии exemplars и означает
`unlabeled_no_exemplars`, а не noise HDBSCAN.
"""
from __future__ import annotations

import warnings
from collections.abc import Sequence
from typing import Any

import numpy as np
from sklearn.cluster import AffinityPropagation

from . import discovery, partitions

ALGORITHM = "affinity_propagation"

#: discovery.affinity_propagation.impl
IMPL = "sklearn.cluster.AffinityPropagation"

#: замороженные общие параметры; зеркалят discovery.affinity_propagation.params.
#: Клетка добавляет только damping и вычисленный preference
PARAMS: dict[str, Any] = {
    "affinity": "precomputed",
    "max_iter": 1000,
    "convergence_iter": 25,
    "random_state": 0,
    "copy": True,
}

#: discovery.affinity_propagation.grid — 5 × 3 = 15 клеток параметров
PREFERENCE_QUANTILES: tuple[float, ...] = (0.05, 0.25, 0.50, 0.75, 0.95)
DAMPINGS: tuple[float, ...] = (0.70, 0.85, 0.95)

#: discovery.affinity_propagation.preference_formula — метод интерполяции квантили
QUANTILE_METHOD = "linear"
#: метка -1 у AP означает не density-noise, а отсутствие exemplars
UNLABELED_KIND = "no_exemplars"
#: discovery.affinity_propagation.persistence_na_reason — persistence принадлежит
#: иерархии HDBSCAN и у exemplar-метода не определена вовсе
PERSISTENCE_NA_REASON = "internal_indices_not_applicable"


def param_cells() -> tuple[dict[str, float], ...]:
    """15 клеток сетки в порядке `discovery.affinity_propagation.grid`."""
    return tuple({"preference_quantile": float(quantile), "damping": float(damping)}
                 for quantile in PREFERENCE_QUANTILES for damping in DAMPINGS)


def preference(k_abs: np.ndarray, quantile: float) -> float:
    """Квантиль по полной внедиагональной выборке сходств (`preference_formula`).

    Маска `~np.eye(n, dtype=bool)` оставляет `n·(n-1)` значений, то есть обе
    симметричные копии каждой пары. Квантиль не зависит от порядка выборки, поэтому
    результат одинаков для исходного и отсортированного по fid вида матрицы.
    """
    matrix = np.asarray(k_abs, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise discovery.DiscoveryError(
            f"preference считается по квадратной матрице, получено {matrix.shape}"
        )
    if matrix.shape[0] < 2:
        raise discovery.DiscoveryError("внедиагональная выборка пуста: нужно n >= 2")
    if not 0.0 <= float(quantile) <= 1.0:
        raise discovery.DiscoveryError(
            f"квантиль обязана лежать в [0, 1], получено {quantile!r}"
        )
    mask = ~np.eye(matrix.shape[0], dtype=bool)
    return float(np.quantile(matrix[mask], float(quantile), method=QUANTILE_METHOD))


def converged_of(n_iter: int, n_exemplars: int) -> bool:
    """`discovery.affinity_propagation.convergence_rule` одним выражением."""
    return bool(int(n_iter) < int(PARAMS["max_iter"]) and int(n_exemplars) > 0)


def _warnings_payload(caught: Sequence[warnings.WarningMessage]
                      ) -> list[dict[str, str]]:
    """Предупреждения fit в стабильном JSON-совместимом виде, в порядке появления."""
    return [{"category": str(item.category.__name__), "message": str(item.message)}
            for item in caught]


def _diagnostics(*, params: dict[str, Any], labels: np.ndarray, n_points: int,
                 k_found: int, n_clustered: int, n_iter: int, converged: bool,
                 exemplar_rows: dict[int, int], caught: Sequence[Any]
                 ) -> dict[str, Any]:
    """Диагностика клетки: preference, exemplars, сходимость и warnings."""
    clustered = labels >= 0
    return {
        "impl": IMPL,
        "params": dict(params),
        "preference": float(params["preference"]),
        "preference_quantile": float(params["preference_quantile"]),
        "quantile_method": QUANTILE_METHOD,
        "damping": float(params["damping"]),
        "n_samples": int(n_points),
        "k_found": int(k_found),
        "n_clustered": int(n_clustered),
        "coverage": float(n_clustered / n_points),
        "noise_frac": float((~clustered).mean()),
        "unlabeled_kind": UNLABELED_KIND,
        "cluster_sizes": np.bincount(labels[clustered],
                                     minlength=int(k_found)).tolist(),
        "n_exemplars": int(len(exemplar_rows)),
        "converged": bool(converged),
        "n_iter": int(n_iter),
        "max_iter": int(PARAMS["max_iter"]),
        "convergence_iter": int(PARAMS["convergence_iter"]),
        "convergence_rule": "n_iter_ < max_iter and len(cluster_centers_indices_) > 0",
        "membership_probabilities": "not_provided",
        "warnings": _warnings_payload(caught),
    }


def fit(x: np.ndarray, *, fids: Sequence[str], preference_quantile: float,
        damping: float) -> discovery.DiscoveryResult:
    """Одна клетка сетки: labels, exemplars и диагностика без ретюнинга параметров."""
    fid_tuple = partitions.check_fids(fids)
    matrix, _k, _fids = partitions.check_similarity_inputs(x, None, fids=fid_tuple)
    sorted_matrix, sorted_fids, _order, inverse = partitions.sorted_view(matrix, fid_tuple)

    value = preference(sorted_matrix, preference_quantile)
    params = {**PARAMS, "damping": float(damping),
              "preference_quantile": float(preference_quantile),
              "preference": value}

    model = AffinityPropagation(damping=float(damping), preference=value, **PARAMS)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model.fit(sorted_matrix)

    labels_sorted = np.asarray(model.labels_, dtype=np.int64)
    centers = np.asarray(model.cluster_centers_indices_, dtype=np.int64).ravel()
    n_iter = int(model.n_iter_)
    converged = converged_of(n_iter, int(centers.size))

    # labels sklearn нумеруют кластеры 0..K-1, а centers[label] — строка exemplar
    # в отсортированном виде; отображение уходит в общий канонизатор, поэтому
    # exemplars остаются привязанными к номерам кластеров, а не сортируются отдельно
    exemplar_rows = {int(label): int(centers[label])
                     for label in np.unique(labels_sorted[labels_sorted >= 0]).tolist()}

    clustered = labels_sorted >= 0
    k_found = int(np.unique(labels_sorted[clustered]).size)
    diagnostics = _diagnostics(params=params, labels=labels_sorted,
                               n_points=len(sorted_fids), k_found=k_found,
                               n_clustered=int(clustered.sum()), n_iter=n_iter,
                               converged=converged, exemplar_rows=exemplar_rows,
                               caught=caught)
    return discovery.make_discovery_result(
        labels_sorted, algorithm=ALGORITHM, params=params, fids=fid_tuple,
        fids_sorted=sorted_fids, inverse=inverse,
        # вероятностей принадлежности метод не даёт, и выдумывать их запрещено
        probabilities_sorted=None,
        exemplar_rows=exemplar_rows, converged=converged, n_iter=n_iter,
        persistence_mean=None,
        # persistence — понятие иерархии HDBSCAN; у AP его нет как такового
        persistence_na_reason=PERSISTENCE_NA_REASON,
        diagnostics=diagnostics,
    )
