"""KMeans на общих координатах E: центроидный метод основной решётки.

Назначение: 20 независимых запусков `sklearn.cluster.KMeans` на неизменных
            координатах `E`, канонический результат по минимальной inertia и
            честная диагностика сходимости и вырождения.
Входы:      float64-координаты `E` (n_factors × dim) и список fid к их строкам.
Выходы:     PartitionRun / PartitionResult общего интерфейса из partitions.py.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.5, п.9-п.12 и §7.3 (сессия S4).

Вход проверяется координатным контрактом `partitions.check_coordinates`, а не
`check_matrix`: последний написан под матрицу расстояний и переставляет обе оси, а у
`E` ось столбцов — это координаты, и порядка fid у неё нет. Сортируется только ось
строк, отрицательные координаты и прямоугольная форма законны (§3.4 п.12).

Мультистарт даёт `random_state`, поэтому `n_init = 1`: контракт требует 20
самостоятельных прогонов, каждый со своим сохранённым objective, а не один прогон,
внутри которого sklearn сам выбрал лучший из двадцати и остальные выбросил.

Exact-K здесь настоящий runtime-гейт, а не свойство построения: на вырожденных
данных KMeans возвращает меньше K различных меток и сам сообщает об этом
ConvergenceWarning. Такой прогон сохраняется вместе с диагностикой, а блокируется
вся пара (kmeans, K) — ремонт разбиения постфактум запрещён (§3.4 п.9).
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from sklearn.cluster import KMeans

from . import partitions

ALGORITHM = "kmeans"

#: замороженные параметры sklearn; зеркалят methods.kmeans.params в config.json
PARAMS: dict[str, Any] = {
    "init": "k-means++",
    "n_init": 1,
    "max_iter": 300,
    "tol": 1e-06,
    "algorithm": "lloyd",
}

#: methods.kmeans.native_objective — сумма квадратов расстояний до центроидов
NATIVE_OBJECTIVE = "inertia"
#: methods.kmeans.objective_direction — канонический прогон минимизирует inertia
OBJECTIVE_DIRECTION = "min"
#: methods.kmeans.seeds
SEEDS: tuple[int, ...] = tuple(range(20))


def _converged(n_iter: int, max_iter: int) -> bool:
    """Признак сходимости KMeans, которого у sklearn нет отдельным атрибутом.

    `_kmeans_single_lloyd` возвращает `i + 1`, поэтому исчерпанный цикл даёт ровно
    `max_iter`, а любой выход по строгой сходимости или по сдвигу центров меньше
    `tol` — строго меньшее число. Признак консервативный: сойтись ровно на последней
    разрешённой итерации он записывает как несходимость, и это WARN, а не подгонка
    `max_iter` постфактум.
    """
    return int(n_iter) < int(max_iter)


def _diagnostics(model: KMeans, *, labels: np.ndarray, k: int, n_points: int,
                 n_features: int, seed: int, exact_k_ok: bool) -> dict[str, Any]:
    """Диагностика прогона: параметры, сходимость и вырождение, без метрик S6."""
    sizes = partitions.cluster_sizes(labels, k)
    n_iter = int(model.n_iter_)
    return {
        "seed": int(seed),
        "random_state": int(seed),
        "native_objective_name": NATIVE_OBJECTIVE,
        "objective_direction": OBJECTIVE_DIRECTION,
        "inertia": float(model.inertia_),
        "n_iter": n_iter,
        "max_iter": int(PARAMS["max_iter"]),
        "converged": bool(_converged(n_iter, int(PARAMS["max_iter"]))),
        "n_samples": int(n_points),
        "n_features": int(n_features),
        "n_clusters_found": int(np.unique(np.asarray(labels)).size),
        "n_empty_clusters": int(sum(1 for size in sizes if size == 0)),
        "exact_k_ok": bool(exact_k_ok),
        "cluster_sizes": sizes,
        "params": dict(PARAMS),
    }


def fit_once(x: np.ndarray, k: int, *, fids: Sequence[str],
             seed: int) -> partitions.PartitionRun:
    """Один прогон одного сида: `KMeans(random_state=seed)` с `n_init = 1`."""
    if seed is None:
        raise partitions.PartitionError(
            f"{ALGORITHM} недетерминирован: seed обязателен, мультистарт даёт "
            f"только инициализация k-means++"
        )
    coordinates, n_clusters, fid_tuple = partitions.check_coordinate_inputs(x, k, fids=fids)
    sorted_x, sorted_fids, _order, inverse = partitions.sorted_rows(coordinates, fid_tuple)

    model = KMeans(n_clusters=n_clusters, random_state=int(seed), **PARAMS)
    model.fit(sorted_x)
    labels_sorted = np.asarray(model.labels_, dtype=np.int64)

    canonical = partitions.canonical_labels(labels_sorted, sorted_fids)
    exact_k_ok = partitions.is_exact_k(canonical, n_clusters)
    diagnostics = _diagnostics(
        model, labels=canonical, k=n_clusters, n_points=len(sorted_fids),
        n_features=int(sorted_x.shape[1]), seed=int(seed), exact_k_ok=exact_k_ok,
    )
    return partitions.make_run(
        canonical, algorithm=ALGORITHM, k=n_clusters, fids_sorted=sorted_fids,
        inverse=inverse, seed=int(seed), objective=float(model.inertia_), medoids=(),
        converged=_converged(int(model.n_iter_), int(PARAMS["max_iter"])),
        n_iter=int(model.n_iter_), diagnostics=diagnostics,
        # exact-K у kmeans — runtime-гейт: проблемный сид обязан сначала попасть в
        # диагностику, а блокировку всей пары выставляет уже fit_partition
        enforce_exact_k=False,
    )


def fit_partition(x: np.ndarray, k: int, *, fids: Sequence[str],
                  seeds: Sequence[int] | None = None) -> partitions.PartitionResult:
    """Ансамбль всех 20 сидов; сохраняются все прогоны, а не только канонический.

    Нарушение exact-K хотя бы одним сидом блокирует пару (kmeans, K) целиком: без
    полного набора из 20 разбиений `ARI_seed` в S6 посчитать не по чему.
    """
    used = SEEDS if seeds is None else tuple(int(value) for value in seeds)
    if not used:
        raise partitions.PartitionError(f"{ALGORITHM}: список сидов пуст")
    runs = tuple(fit_once(x, k, fids=fids, seed=seed) for seed in used)
    return partitions.build_result(
        algorithm=ALGORITHM, k=partitions.check_k(k, len(fids)), fids=fids, runs=runs,
        direction=OBJECTIVE_DIRECTION, enforce_exact_k=False,
    )
