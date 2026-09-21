"""Spectral clustering на общей матрице сходства K_abs: графовый метод решётки.

Назначение: один детерминированный прогон `sklearn.cluster.SpectralClustering` с
            precomputed affinity и runtime-проверкой exact-K.
Входы:      квадратная float64-матрица сходства `k_abs` и список fid к её строкам.
Выходы:     PartitionRun / PartitionResult общего интерфейса из partitions.py.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.7, п.9-п.12 и §7.3 (сессия S5).

Вход проверяется третьим валидатором `partitions.check_similarity_matrix`: у `k_abs`
диагональ единичная, поэтому ни `check_matrix` (нулевая диагональ), ни
`check_coordinates` (без квадратности и симметрии) ей не подходят. Обе оси
индексируют факторы и переставляются вместе.

Метод детерминирован: прогон ровно один, `random_state = 0` заморожен в параметрах,
второго сида, дополнительного `n_init` и fallback-солвера нет. Канонический прогон
не выбирается по objective — направление объявлено `none`, и селектор `objective`
не читает; само поле пусто, потому что достижимой целевой функции у метода нет.

Exact-K здесь настоящий runtime-гейт: если единственный прогон вернул не K непустых
кластеров, пара (spectral, K) получает `BLOCKED / empty_cluster`, а прогон и его
диагностика всё равно сохраняются. Заполнять пустые кластеры запрещено (§3.4 п.9).
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from sklearn.cluster import SpectralClustering

from . import partitions

ALGORITHM = "spectral"

#: замороженные параметры sklearn; зеркалят methods.spectral.params в config.json
PARAMS: dict[str, Any] = {
    "affinity": "precomputed",
    "assign_labels": "cluster_qr",
    "eigen_solver": "arpack",
    "random_state": 0,
}

#: methods.spectral.native_objective — достижимой целевой функции у метода нет
NATIVE_OBJECTIVE = "none"
#: methods.spectral.objective_direction — канонический прогон один, выбирать нечего
OBJECTIVE_DIRECTION = partitions.NO_OBJECTIVE_DIRECTION
#: methods.spectral.seeds — единственный допустимый seed совпадает с random_state
SEEDS: tuple[int, ...] = (0,)
#: у SpectralClustering нет iterative convergence API: успешный вызов регистрируется
#: как converged=True, n_iter=0 (methods.spectral.convergence)
CONVERGENCE_KIND = "not_applicable"
CONVERGENCE_NOTE = ("у sklearn.cluster.SpectralClustering нет iterative convergence "
                    "API: converged=True означает успешно вернувшийся вызов, а не "
                    "сошедшуюся итерацию")


def _diagnostics(labels: np.ndarray, *, k: int, n_points: int, seed: int,
                 exact_k_ok: bool) -> dict[str, Any]:
    """Диагностика прогона: параметры, размер задачи и exact-K, без метрик S6."""
    return {
        "seed": int(seed),
        "random_state": int(PARAMS["random_state"]),
        "native_objective_name": NATIVE_OBJECTIVE,
        "objective_direction": OBJECTIVE_DIRECTION,
        "n_samples": int(n_points),
        "n_clusters_requested": int(k),
        "n_clusters_found": int(np.unique(np.asarray(labels)).size),
        "cluster_sizes": partitions.cluster_sizes(labels, k),
        "exact_k_ok": bool(exact_k_ok),
        "converged": True,
        "n_iter": 0,
        "convergence_kind": CONVERGENCE_KIND,
        "convergence_note": CONVERGENCE_NOTE,
        "params": dict(PARAMS),
    }


def fit_once(x: np.ndarray, k: int, *, fids: Sequence[str],
             seed: int = SEEDS[0]) -> partitions.PartitionRun:
    """Единственный прогон метода: `random_state` заморожен, допустим только seed 0."""
    if seed is None or int(seed) != int(PARAMS["random_state"]):
        raise partitions.PartitionError(
            f"{ALGORITHM} детерминирован: допустим только seed="
            f"{PARAMS['random_state']}, получено {seed!r}"
        )
    matrix, n_clusters, fid_tuple = partitions.check_similarity_inputs(x, k, fids=fids)
    sorted_matrix, sorted_fids, _order, inverse = partitions.sorted_view(matrix, fid_tuple)

    model = SpectralClustering(n_clusters=n_clusters, **PARAMS)
    labels_sorted = np.asarray(model.fit_predict(sorted_matrix), dtype=np.int64)

    canonical = partitions.canonical_labels(labels_sorted, sorted_fids)
    exact_k_ok = partitions.is_exact_k(canonical, n_clusters)
    diagnostics = _diagnostics(canonical, k=n_clusters, n_points=len(sorted_fids),
                               seed=int(seed), exact_k_ok=exact_k_ok)
    return partitions.make_run(
        canonical, algorithm=ALGORITHM, k=n_clusters, fids_sorted=sorted_fids,
        inverse=inverse, seed=int(seed), objective=None, medoids=(),
        converged=True, n_iter=0, diagnostics=diagnostics,
        # exact-K у spectral — runtime-гейт: прогон обязан сначала попасть в
        # диагностику, а блокировку пары выставляет уже fit_partition
        enforce_exact_k=False,
    )


def fit_partition(x: np.ndarray, k: int, *, fids: Sequence[str],
                  seeds: Sequence[int] | None = None) -> partitions.PartitionResult:
    """Ансамбль из ровно одного прогона: `partition_runs.csv` получает одну строку.

    Нарушение exact-K блокирует пару (spectral, K) целиком с `na_reason =
    empty_cluster`; прогон и его диагностика при этом сохраняются.
    """
    used = SEEDS if seeds is None else tuple(int(value) for value in seeds)
    if len(used) != 1:
        raise partitions.PartitionError(
            f"{ALGORITHM} выполняет ровно один прогон, получено сидов {list(used)}"
        )
    run = fit_once(x, k, fids=fids, seed=used[0])
    return partitions.build_result(
        algorithm=ALGORITHM, k=partitions.check_k(k, len(fids)), fids=fids, runs=(run,),
        direction=OBJECTIVE_DIRECTION, enforce_exact_k=False,
    )
