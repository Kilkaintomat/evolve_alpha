"""HDBSCAN на общем D_abs: density-based трек без фиксированного K.

Назначение: одна клетка сетки `min_cluster_size × min_samples`, сохранённые noise,
            membership probabilities и вся диагностика найденного разбиения.
Входы:      квадратная float64-матрица расстояний `d_abs` и список fid к её строкам.
Выходы:     DiscoveryResult из discovery.py в исходном порядке fids.
План:       clasters_research/AGENT_PLAN.md, §3.5 и §7.3 (сессия S5), плюс
            `discovery.hdbscan` в config.json.

Класс только `sklearn.cluster.HDBSCAN` (решение Q3): внешний пакет `hdbscan` в
замороженное окружение не ставится, и fallback на него запрещён. Отсюда же
`persistence_mean = None` с причиной `dependency_missing`: `cluster_persistence_` у
sklearn-реализации нет, а вытаскивать private-атрибуты или эмулировать persistence
контракт запрещает.

Вход — `d_abs = 1 - abs(corr)`. Он не метрика, и это уже зафиксированное ограничение
интерпретации (`similarity.distance.is_metric`); подменять его расстоянием в `E`
нельзя. `copy=True` запрещает sklearn менять переданную матрицу на месте.

Noise остаётся меткой `-1`: singleton из него не делается, в `k_found` он не входит,
а его probability записывается ровно такой, какой её вернул sklearn.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from sklearn.cluster import HDBSCAN

from . import discovery, partitions

ALGORITHM = "hdbscan"

#: discovery.hdbscan.impl — единственная разрешённая реализация
IMPL = "sklearn.cluster.HDBSCAN"

#: замороженные общие параметры; зеркалят discovery.hdbscan.params в config.json.
#: Клетка добавляет только min_cluster_size и min_samples
PARAMS: dict[str, Any] = {
    "metric": "precomputed",
    "cluster_selection_method": "eom",
    "allow_single_cluster": False,
    "copy": True,
}

#: discovery.hdbscan.grid — 6 × 4 = 24 клетки параметров
MIN_CLUSTER_SIZES: tuple[int, ...] = (2, 3, 5, 10, 15, 20)
MIN_SAMPLES: tuple[int, ...] = (1, 3, 5, 10)

#: discovery.hdbscan.persistence_na_reason
PERSISTENCE_NA_REASON = discovery.PERSISTENCE_NA_REASON
#: discovery.hdbscan.convergence_kind
CONVERGENCE_KIND = discovery.CONVERGENCE_NOT_APPLICABLE
CONVERGENCE_NOTE = ("у sklearn.cluster.HDBSCAN нет iterative convergence API: "
                    "converged=True регистрирует успешно завершившийся неитеративный "
                    "вызов, а не сошедшуюся итерацию")
#: у AP метка -1 означала бы отсутствие exemplars; здесь это именно density-noise
UNLABELED_KIND = "density_noise"


def param_cells() -> tuple[dict[str, int], ...]:
    """24 клетки сетки в порядке `discovery.hdbscan.grid`."""
    return tuple({"min_cluster_size": int(size), "min_samples": int(samples)}
                 for size in MIN_CLUSTER_SIZES for samples in MIN_SAMPLES)


def _diagnostics(model: HDBSCAN, *, params: dict[str, Any], labels: np.ndarray,
                 probabilities: np.ndarray, n_points: int, k_found: int,
                 n_clustered: int) -> dict[str, Any]:
    """Диагностика клетки: параметры, состав, вероятности и отсутствие persistence."""
    clustered = labels >= 0
    return {
        "impl": IMPL,
        "params": dict(params),
        "min_cluster_size": int(params["min_cluster_size"]),
        "min_samples": int(params["min_samples"]),
        "n_samples": int(n_points),
        "k_found": int(k_found),
        "n_clustered": int(n_clustered),
        "n_noise": int(n_points - n_clustered),
        "coverage": float(n_clustered / n_points),
        "noise_frac": float((~clustered).mean()),
        "noise_label": discovery.NOISE_LABEL,
        "unlabeled_kind": UNLABELED_KIND,
        "cluster_sizes": np.bincount(labels[clustered],
                                     minlength=int(k_found)).tolist(),
        "probability_min": float(probabilities.min()) if probabilities.size else None,
        "probability_max": float(probabilities.max()) if probabilities.size else None,
        "probability_mean": float(probabilities.mean()) if probabilities.size else None,
        "converged": True,
        "n_iter": 0,
        "convergence_kind": CONVERGENCE_KIND,
        "convergence_note": CONVERGENCE_NOTE,
        "persistence_available": False,
        "persistence_na_reason": PERSISTENCE_NA_REASON,
        "sklearn_labels_min": int(model.labels_.min()) if n_points else None,
        "sklearn_n_raw_clusters": int(np.unique(
            np.asarray(model.labels_)[np.asarray(model.labels_) >= 0]).size),
    }


def fit(x: np.ndarray, *, fids: Sequence[str], min_cluster_size: int,
        min_samples: int) -> discovery.DiscoveryResult:
    """Одна клетка сетки: labels, probabilities и диагностика без постобработки."""
    if isinstance(min_cluster_size, bool) or not isinstance(min_cluster_size,
                                                            (int, np.integer)) \
            or int(min_cluster_size) < 2:
        raise discovery.DiscoveryError(
            f"min_cluster_size обязан быть целым не меньше 2, получено "
            f"{min_cluster_size!r}"
        )
    if isinstance(min_samples, bool) or not isinstance(min_samples, (int, np.integer)) \
            or int(min_samples) < 1:
        raise discovery.DiscoveryError(
            f"min_samples обязан быть целым не меньше 1, получено {min_samples!r}"
        )
    fid_tuple = partitions.check_fids(fids)
    matrix = partitions.check_matrix(x, fid_tuple)
    sorted_matrix, sorted_fids, _order, inverse = partitions.sorted_view(matrix, fid_tuple)

    params = {**PARAMS, "min_cluster_size": int(min_cluster_size),
              "min_samples": int(min_samples)}
    model = HDBSCAN(min_cluster_size=int(min_cluster_size),
                    min_samples=int(min_samples), **PARAMS)
    model.fit(sorted_matrix)

    labels_sorted = np.asarray(model.labels_, dtype=np.int64)
    probabilities_sorted = discovery.check_probabilities(
        np.asarray(model.probabilities_, dtype=np.float64),
    )

    clustered = labels_sorted >= 0
    k_found = int(np.unique(labels_sorted[clustered]).size)
    n_clustered = int(clustered.sum())
    diagnostics = _diagnostics(model, params=params, labels=labels_sorted,
                               probabilities=probabilities_sorted,
                               n_points=len(sorted_fids), k_found=k_found,
                               n_clustered=n_clustered)
    return discovery.make_discovery_result(
        labels_sorted, algorithm=ALGORITHM, params=params, fids=fid_tuple,
        fids_sorted=sorted_fids, inverse=inverse,
        probabilities_sorted=probabilities_sorted,
        # неитеративный API: успешно вернувшийся вызов — это converged, а не итерация
        converged=True, n_iter=0,
        persistence_mean=None, persistence_na_reason=PERSISTENCE_NA_REASON,
        diagnostics=diagnostics,
    )
