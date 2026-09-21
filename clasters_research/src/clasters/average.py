"""Average linkage на общем D_abs: единственный иерархический метод основной решётки.

Назначение: детерминированное разбиение среза дендрограммы на K кластеров плюс
            достижимый native objective `last_included_merge_height`.
Входы:      квадратная float64-матрица D_abs и список fid ровно к её строкам.
Выходы:     PartitionRun / PartitionResult общего интерфейса из partitions.py.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.4, п.9-п.11 и §7.3 (сессия S3).

Метод детерминирован: сидов нет, прогон ровно один и его seed равен None. Флаги
`compute_distances` и `compute_full_tree` на labels не влияют, но без первого sklearn
вовсе не создаёт `distances_`, а эвристика `'auto'` у второго при K = 173 и K = 100 на
263 точках уходит в ветку частичного дерева, не поддержанную для неструктурированного
linkage. Оба зафиксированы явно.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from sklearn.cluster import AgglomerativeClustering

from . import partitions

ALGORITHM = "average"

#: замороженные параметры sklearn; зеркалят methods.average.params в config.json
PARAMS: dict[str, Any] = {
    "metric": "precomputed",
    "linkage": "average",
    "compute_distances": True,
    "compute_full_tree": True,
}

#: имя целевой функции метода; зеркалит methods.average.native_objective
NATIVE_OBJECTIVE = "last_included_merge_height"

#: methods.average.objective_direction: прогон один, и канонический выбор по objective
#: не производится вовсе. Высота слияния при этом сохраняется как native_objective —
#: она регистрируется, но в выборе не участвует (methods.shared.canonical_selection_none)
OBJECTIVE_DIRECTION = partitions.NO_OBJECTIVE_DIRECTION

#: метод детерминирован, поэтому список сидов пуст (methods.average.seeds)
SEEDS: tuple[int, ...] = ()

#: допуск, с которым высоты слияний считаются неубывающими
MONOTONE_ATOL = 1e-12


def _tree_diagnostics(distances: np.ndarray, *, n_points: int, k: int,
                      cut_index: int, objective: float | None,
                      n_connected_components: int) -> dict[str, Any]:
    """Диагностика дерева без единой структурной метрики: их считает S6."""
    n_merges = int(distances.size)
    increments = np.diff(distances) if n_merges > 1 else np.zeros(0, dtype=np.float64)
    return {
        "n_samples": int(n_points),
        "n_merges": n_merges,
        "tree_is_full": bool(n_merges == n_points - 1),
        "cut_index": int(cut_index),
        "native_objective_name": NATIVE_OBJECTIVE,
        "last_included_merge_height": objective,
        "first_excluded_merge_height": (
            float(distances[cut_index + 1])
            if 0 <= cut_index + 1 < n_merges else None
        ),
        "merge_height_min": float(distances.min()) if n_merges else None,
        "merge_height_max": float(distances.max()) if n_merges else None,
        # инверсий у average linkage быть не должно; величину записываем как факт
        "max_merge_height_inversion": (
            float(max(0.0, -float(increments.min()))) if increments.size else 0.0
        ),
        "merge_heights_monotone": bool(
            increments.size == 0 or float(increments.min()) >= -MONOTONE_ATOL
        ),
        "n_connected_components": int(n_connected_components),
        "params": dict(PARAMS),
    }


def fit_once(x: np.ndarray, k: int, *, fids: Sequence[str],
             seed: int | None = partitions.DETERMINISTIC_SEED) -> partitions.PartitionRun:
    """Один — и единственный — детерминированный прогон average linkage.

    `seed` существует только ради общего интерфейса `fit_once(x, k, *, fids, seed)`
    и обязан быть None: у метода нет ни одного случайного шага, а вымышленный сид
    создал бы видимость мультистарта там, где все прогоны совпадают.
    """
    if seed is not None:
        raise partitions.PartitionError(
            f"{ALGORITHM} детерминирован: допустим только seed=None, получено {seed!r}"
        )
    matrix, n_clusters, fid_tuple = partitions.check_inputs(x, k, fids=fids)
    sorted_matrix, sorted_fids, _order, inverse = partitions.sorted_view(matrix, fid_tuple)
    n_points = len(sorted_fids)

    model = AgglomerativeClustering(n_clusters=n_clusters, **PARAMS)
    labels = np.asarray(model.fit_predict(sorted_matrix))
    distances = np.asarray(model.distances_, dtype=np.float64)

    # срез на k кластеров выполняет ровно n - k слияний, последнее из них имеет
    # индекс n - k - 1; при k = n не выполнено ни одного и высоты не существует
    cut_index = n_points - n_clusters - 1
    objective = (float(distances[cut_index])
                 if 0 <= cut_index < distances.size else None)
    diagnostics = _tree_diagnostics(
        distances, n_points=n_points, k=n_clusters, cut_index=cut_index,
        objective=objective,
        n_connected_components=int(getattr(model, "n_connected_components_", 1)),
    )
    return partitions.make_run(
        labels, algorithm=ALGORITHM, k=n_clusters, fids_sorted=sorted_fids,
        inverse=inverse, seed=None, objective=objective, medoids=(),
        converged=True,
        # у иерархического метода «итерация» — это выполненное слияние
        n_iter=n_points - n_clusters,
        diagnostics=diagnostics,
    )


def fit_partition(x: np.ndarray, k: int, *, fids: Sequence[str],
                  seeds: Sequence[int] | None = None) -> partitions.PartitionResult:
    """Ансамбль average linkage: ровно одна строка прогона с пустым seed."""
    if seeds:
        raise partitions.PartitionError(
            f"{ALGORITHM} детерминирован: сиды не применяются, получено {list(seeds)}"
        )
    run = fit_once(x, k, fids=fids, seed=None)
    return partitions.build_result(algorithm=ALGORITHM, k=partitions.check_k(k, len(fids)),
                                   fids=fids, runs=(run,),
                                   direction=OBJECTIVE_DIRECTION)
