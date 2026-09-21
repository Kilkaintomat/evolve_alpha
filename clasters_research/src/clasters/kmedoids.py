"""Локальный K-Medoids на D_abs: k-medoids++ без фазы BUILD плюс полный PAM SWAP.

Назначение: прототипный метод прямо на матрице расстояний, без новой зависимости
            (решение Q2 от 2026-09-04); медоид — всегда реальный фактор.
Входы:      квадратная float64-матрица D_abs, список fid к её строкам и сид.
Выходы:     PartitionRun / PartitionResult общего интерфейса из partitions.py.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.6, п.9-п.11 и §7.3 (сессия S3).

Все публичные функции ниже работают на матрице, **уже отсортированной по fid**, и
оперируют целыми индексами точек. Поэтому «меньший индекс» здесь буквально означает
«меньший fid», и все тай-брейки контракта выражаются сравнением индексов.

Фазы BUILD нет намеренно: классический `BUILD + SWAP` детерминирован, и при нём 20
сидов и `ARI_seed` потеряли бы смысл — все прогоны совпали бы. Мультистарт даёт только
инициализация `k-medoids++`.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any, NamedTuple

import numpy as np

from . import partitions

ALGORITHM = "kmedoids"

#: methods.kmedoids.params.init
INIT = "k-medoids++"
#: methods.kmedoids.params.rng — генератор закреплён явно: RandomState на MT19937 и
#: default_rng дают разные стартовые медоиды при одном и том же seed
RNG_SPEC = "numpy.random.Generator(PCG64(seed))"
#: methods.kmedoids.seeds
SEEDS: tuple[int, ...] = tuple(range(20))
#: methods.kmedoids.params.max_iter — предел числа применённых SWAP
MAX_ITER = 300
#: methods.kmedoids.params.improvement_atol — улучшения меньше него не принимаются
IMPROVEMENT_ATOL = 1e-12
#: methods.kmedoids.native_objective
NATIVE_OBJECTIVE = "sum_d_abs_to_medoid"


class Initialisation(NamedTuple):
    """Результат k-medoids++: индексы медоидов и число срабатываний fallback."""

    medoids: list[int]
    n_zero_weight_fallbacks: int


class NearestStats(NamedTuple):
    """Ближайший медоид каждой точки и расстояния до первого и второго ближайших."""

    nearest_slot: np.ndarray
    d1: np.ndarray
    d2: np.ndarray

    @property
    def objective(self) -> float:
        """Сумма D_abs до назначенного медоида — целевая функция метода."""
        return float(self.d1.sum())


class Swap(NamedTuple):
    """Лучшая замена одного медоида на одного кандидата."""

    delta: float
    slot: int
    outgoing: int
    incoming: int


class Refinement(NamedTuple):
    """Итог фазы SWAP: медоиды, статистики назначения и честный признак сходимости."""

    medoids: list[int]
    stats: NearestStats
    objective: float
    n_iter: int
    converged: bool
    last_delta: float | None


# ---------------------------------------------------------------------------
# генератор и инициализация
# ---------------------------------------------------------------------------

def make_rng(seed: int) -> np.random.Generator:
    """Генератор ровно по контракту: Generator(PCG64(seed)), без умолчаний numpy."""
    return np.random.Generator(np.random.PCG64(int(seed)))


def _smallest_unselected(n_points: int, selected: Sequence[int]) -> int:
    """Наименьший ещё не выбранный индекс, то есть наименьший невыбранный fid."""
    taken = set(int(index) for index in selected)
    for index in range(n_points):
        if index not in taken:
            return index
    raise partitions.PartitionError("все точки уже выбраны медоидами")


def initial_medoids(matrix: np.ndarray, k: int, *,
                    rng: np.random.Generator) -> Initialisation:
    """k-medoids++ без фазы BUILD на матрице, отсортированной по fid.

    Первый медоид — равномерно по всем кандидатам (`rng.integers(n)`), вес каждого
    следующего пропорционален квадрату D_abs до ближайшего уже выбранного медоида.
    Точка на нулевом расстоянии от уже выбранного медоида получает нулевой вес и
    выбрана быть не может; если нулевую сумму весов дают все кандидаты сразу, берётся
    наименьший невыбранный fid.
    """
    n_points = int(matrix.shape[0])
    if not 1 <= k <= n_points:
        raise partitions.PartitionError(f"K={k} вне диапазона 1..{n_points}")
    first = int(rng.integers(n_points))
    medoids = [first]
    nearest = np.asarray(matrix[:, first], dtype=np.float64).copy()
    fallbacks = 0
    while len(medoids) < k:
        weights = np.square(nearest)
        weights[medoids] = 0.0
        total = float(weights.sum())
        if not np.isfinite(total) or total <= 0.0:
            chosen = _smallest_unselected(n_points, medoids)
            fallbacks += 1
        else:
            chosen = int(rng.choice(n_points, p=weights / total))
        medoids.append(chosen)
        nearest = np.minimum(nearest, matrix[:, chosen])
    return Initialisation(sorted(medoids), fallbacks)


# ---------------------------------------------------------------------------
# назначение и целевая функция
# ---------------------------------------------------------------------------

def nearest_stats(matrix: np.ndarray, medoids: Sequence[int]) -> NearestStats:
    """Первый и второй ближайшие медоиды каждой точки.

    `medoids` обязан быть отсортирован по возрастанию: тогда стабильная сортировка
    столбцов при равных расстояниях оставляет первым меньший `medoid_fid` — это и
    есть тай-брейк назначения из контракта.
    """
    order_check = list(int(index) for index in medoids)
    if order_check != sorted(order_check):
        raise partitions.PartitionError(f"медоиды обязаны идти по возрастанию fid: {order_check}")
    columns = np.ascontiguousarray(matrix[:, order_check], dtype=np.float64)
    n_points, k = columns.shape
    if k == 1:
        nearest_slot = np.zeros(n_points, dtype=np.intp)
        d1 = columns[:, 0].copy()
        d2 = np.full(n_points, np.inf, dtype=np.float64)
        return NearestStats(nearest_slot, d1, d2)
    order = np.argsort(columns, axis=1, kind="stable")
    rows = np.arange(n_points)
    nearest_slot = np.asarray(order[:, 0], dtype=np.intp)
    d1 = np.asarray(columns[rows, order[:, 0]], dtype=np.float64)
    d2 = np.asarray(columns[rows, order[:, 1]], dtype=np.float64)
    return NearestStats(nearest_slot, d1, d2)


def labels_from(stats: NearestStats, medoids: Sequence[int]) -> np.ndarray:
    """Метки кластеров: медоид принудительно относится к собственному кластеру.

    Именно это правило, а не расстояния, гарантирует exact-K: при нулевом расстоянии
    между разными факторами кластер медоида иначе мог бы остаться пустым.
    """
    labels = np.asarray(stats.nearest_slot, dtype=np.int64).copy()
    for slot, index in enumerate(medoids):
        labels[int(index)] = slot
    return labels


def objective_of(matrix: np.ndarray, medoids: Sequence[int]) -> float:
    """Целевая функция «в лоб»: сумма D_abs до ближайшего медоида.

    Совпадает с `NearestStats.objective`, потому что диагональ D_abs нулевая и
    принудительное отнесение медоида к себе стоимость не меняет.
    """
    return float(np.asarray(matrix[:, list(medoids)], dtype=np.float64).min(axis=1).sum())


# ---------------------------------------------------------------------------
# полный перебор SWAP
# ---------------------------------------------------------------------------

def best_swap(matrix: np.ndarray, medoids: Sequence[int],
              stats: NearestStats) -> Swap | None:
    """Лучшая замена (outgoing, incoming) полным перебором; None — кандидатов нет.

    Дельта считается через первый и второй ближайшие медоиды, поэтому полный перебор
    стоит O(k · n · (n-k)) и остаётся приемлемым при n = 263. Медоиды перебираются по
    возрастанию, кандидаты внутри — тоже, а обновление идёт по строгому «меньше»,
    поэтому при равном улучшении выигрывает лексикографически меньшая пара
    `(outgoing_medoid_fid, incoming_fid)`.
    """
    n_points = int(matrix.shape[0])
    selected = [int(index) for index in medoids]
    is_medoid = np.zeros(n_points, dtype=bool)
    is_medoid[selected] = True
    candidates = np.flatnonzero(~is_medoid)
    if candidates.size == 0:
        return None
    columns = np.ascontiguousarray(matrix[:, candidates], dtype=np.float64)
    d1 = stats.d1[:, None]
    d2 = stats.d2[:, None]
    best: Swap | None = None
    for slot, outgoing in enumerate(selected):
        loses = (stats.nearest_slot == slot)[:, None]
        # точка теряет свой медоид -> уходит к лучшему из (второй ближайший, кандидат);
        # остальные точки меняют медоид только если кандидат к ним ближе
        gain = np.where(loses,
                        np.minimum(d2, columns) - d1,
                        np.minimum(columns - d1, 0.0))
        deltas = gain.sum(axis=0)
        position = int(np.argmin(deltas))
        delta = float(deltas[position])
        if best is None or delta < best.delta:
            best = Swap(delta=delta, slot=slot, outgoing=int(outgoing),
                        incoming=int(candidates[position]))
    return best


def refine(matrix: np.ndarray, medoids: Sequence[int], *, max_iter: int = MAX_ITER,
           improvement_atol: float = IMPROVEMENT_ATOL) -> Refinement:
    """Фаза SWAP: применять лучшую замену, пока она улучшает objective.

    `converged=True` выставляется только когда полный перебор действительно не нашёл
    улучшения больше `improvement_atol`. Достижение предела итераций записывается как
    `converged=False` и не маскируется (`max_iter_policy`).
    """
    if max_iter < 0:
        raise partitions.PartitionError(f"max_iter обязан быть неотрицательным, дано {max_iter}")
    current = sorted(int(index) for index in medoids)
    stats = nearest_stats(matrix, current)
    n_iter = 0
    last_delta: float | None = None
    while True:
        proposal = best_swap(matrix, current, stats)
        if proposal is None:
            return Refinement(current, stats, stats.objective, n_iter, True, None)
        last_delta = proposal.delta
        if proposal.delta > -improvement_atol:
            return Refinement(current, stats, stats.objective, n_iter, True, last_delta)
        if n_iter >= max_iter:
            return Refinement(current, stats, stats.objective, n_iter, False, last_delta)
        current = sorted(index for index in current if index != proposal.outgoing)
        current = sorted(current + [proposal.incoming])
        stats = nearest_stats(matrix, current)
        n_iter += 1


# ---------------------------------------------------------------------------
# общий интерфейс разбиений
# ---------------------------------------------------------------------------

def fit_once(x: np.ndarray, k: int, *, fids: Sequence[str], seed: int,
             max_iter: int = MAX_ITER,
             improvement_atol: float = IMPROVEMENT_ATOL) -> partitions.PartitionRun:
    """Один прогон одного сида: k-medoids++, затем полный PAM SWAP.

    `max_iter` и `improvement_atol` вынесены в аргументы только для синтетических
    тестов; боевые значения — замороженные умолчания модуля.
    """
    if seed is None:
        raise partitions.PartitionError(
            f"{ALGORITHM} недетерминирован: seed обязателен, мультистарт даёт "
            f"только инициализация"
        )
    matrix, n_clusters, fid_tuple = partitions.check_inputs(x, k, fids=fids)
    sorted_matrix, sorted_fids, _order, inverse = partitions.sorted_view(matrix, fid_tuple)

    rng = make_rng(seed)
    start = initial_medoids(sorted_matrix, n_clusters, rng=rng)
    init_objective = objective_of(sorted_matrix, start.medoids)
    result = refine(sorted_matrix, start.medoids, max_iter=max_iter,
                    improvement_atol=improvement_atol)

    labels_sorted = labels_from(result.stats, result.medoids)
    canonical = partitions.canonical_labels(labels_sorted, sorted_fids)
    medoid_fids = tuple(sorted_fids[index] for index in result.medoids)
    diagnostics: dict[str, Any] = {
        "init": INIT,
        "rng": RNG_SPEC,
        "build_phase": False,
        "seed": int(seed),
        "native_objective_name": NATIVE_OBJECTIVE,
        "init_medoid_fids": [sorted_fids[index] for index in start.medoids],
        "init_objective": init_objective,
        "init_zero_weight_fallbacks": int(start.n_zero_weight_fallbacks),
        "objective_improvement": float(init_objective - result.objective),
        "n_swaps": int(result.n_iter),
        "max_iter": int(max_iter),
        "improvement_atol": float(improvement_atol),
        "last_delta": result.last_delta,
        "medoid_fid_by_cluster": {
            int(canonical[index]): sorted_fids[index] for index in result.medoids
        },
        "cluster_sizes": partitions.cluster_sizes(canonical, n_clusters),
    }
    return partitions.make_run(
        canonical, algorithm=ALGORITHM, k=n_clusters, fids_sorted=sorted_fids,
        inverse=inverse, seed=int(seed), objective=result.objective,
        medoids=medoid_fids, converged=result.converged, n_iter=int(result.n_iter),
        diagnostics=diagnostics,
    )


def fit_partition(x: np.ndarray, k: int, *, fids: Sequence[str],
                  seeds: Sequence[int] | None = None,
                  max_iter: int = MAX_ITER,
                  improvement_atol: float = IMPROVEMENT_ATOL) -> partitions.PartitionResult:
    """Ансамбль всех 20 сидов; сохраняются все прогоны, а не только канонический."""
    used = SEEDS if seeds is None else tuple(int(value) for value in seeds)
    if not used:
        raise partitions.PartitionError(f"{ALGORITHM}: список сидов пуст")
    runs = tuple(
        fit_once(x, k, fids=fids, seed=seed, max_iter=max_iter,
                 improvement_atol=improvement_atol)
        for seed in used
    )
    return partitions.build_result(algorithm=ALGORITHM,
                                   k=partitions.check_k(k, len(fids)),
                                   fids=fids, runs=runs)
