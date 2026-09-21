"""Общий интерфейс разбиений: один прогон, ансамбль прогонов и канонизация.

Назначение: единственное место, где проверяется вход кластеризации, наводится порядок
            по fid, кластеры перенумеровываются по минимальному fid, проверяется
            exact-K и выбирается канонический прогон. Сами алгоритмы живут в
            `average.py`, `kmedoids.py`, `kmeans.py` и `gmm.py` и ничего из этого
            не дублируют.
Входы:      квадратная float64-матрица расстояний, матрица сходства либо координаты E,
            плюс список fid ровно к их строкам.
Выходы:     PartitionRun (один сид), PartitionResult (все сиды), labels_sha256.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.9-п.12 и §7.3 (сессии S3, S4, S5).

Входов три, и валидатор у каждого свой (§3.4 п.12, `methods.shared.input_contracts`).
`check_matrix` написан под матрицу расстояний: квадратность, симметрия,
неотрицательность, нулевая диагональ и перестановка обеих осей. Координаты `E` ни
одному из этих условий не обязаны удовлетворять, поэтому у них отдельный
`check_coordinates`: сортируется только ось строк, а отрицательные значения и
прямоугольная форма законны. У матрицы сходства `k_abs` диагональ единичная, а
значения лежат в `[0, 1]`, поэтому её проверяет третий валидатор
`check_similarity_matrix`; обе оси у неё, как и у расстояния, индексируют факторы.
Ни один из трёх ничего не чинит: нарушение контракта останавливает расчёт.

Здесь нет ни одной метрики: ARI, silhouette и структурные индексы — это S6, а
обогащённый `cluster_membership.parquet` — результат S7. S3 и S4 обязаны лишь
сохранить labels всех прогонов, чтобы следующие сессии не повторяли кластеризацию.
Исключение одно и намеренное: `cluster_sizes` — общий примитив пересчёта, которым
пользуются диагностика прогона и тесты; таблица размеров со всеми её колонками
остаётся за S6.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

#: допуск симметрии входной матрицы; зеркалит tolerances.corr_symmetry_atol
SYMMETRY_ATOL = 1e-12
#: допуск нулевой диагонали расстояния; зеркалит tolerances.corr_diag_atol
DIAGONAL_ATOL = 1e-12
#: сид детерминированного метода: у average прогон ровно один и его seed пуст
DETERMINISTIC_SEED: int | None = None
#: methods.shared.input_contracts.E — минимум одна координата на объект
MIN_COORDINATE_COLUMNS = 1
#: methods.shared.input_contracts.k_abs — нижняя граница значений матрицы сходства
SIMILARITY_MIN = 0.0
#: methods.shared.input_contracts.k_abs — верхняя граница значений матрицы сходства
SIMILARITY_MAX = 1.0
#: methods.shared.input_contracts.k_abs.max_atol — запас над единицей на округление
SIMILARITY_MAX_ATOL = 1e-12
#: methods.shared.input_contracts.k_abs.symmetry_atol
SIMILARITY_SYMMETRY_ATOL = 1e-12
#: methods.shared.input_contracts.k_abs.diagonal — сходство фактора с самим собой
SIMILARITY_DIAGONAL = 1.0
#: methods.shared.input_contracts.k_abs.diagonal_atol
SIMILARITY_DIAGONAL_ATOL = 1e-12
#: methods.<method>.objective_direction; 'none' — путь детерминированных методов, где
#: канонический прогон вообще не выбирается по objective (methods.shared.canonical_selection_none)
NO_OBJECTIVE_DIRECTION = "none"
OBJECTIVE_DIRECTIONS = ("min", "max", NO_OBJECTIVE_DIRECTION)
#: причина NA из formats.na_reasons, которой помечается пара, нарушившая exact-K
EXACT_K_NA_REASON = "empty_cluster"


class PartitionError(RuntimeError):
    """Вход кластеризации или полученное разбиение нарушают замороженный контракт."""


# ---------------------------------------------------------------------------
# структуры результата (§3.4 п.11)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PartitionRun:
    """Один прогон одного сида.

    `labels` — канонические номера кластеров 0..K-1 в **исходном** порядке `fids`,
    в каком вызывающая сторона передала матрицу. Внутренняя сортировка по fid
    полностью скрыта здесь и наружу не протекает.
    """

    seed: int | None
    labels: np.ndarray
    objective: float | None
    medoids: tuple[str, ...]
    converged: bool
    n_iter: int
    diagnostics: dict[str, Any] = field(default_factory=dict)
    #: полная матрица posterior (n_factors × K) в исходном порядке fid и уже с
    #: канонической нумерацией компонент; заполняет её только GMM и только когда
    #: прогон удовлетворяет exact-K. В diagnostics её класть нельзя: диагностика
    #: целиком уезжает в колонку diagnostics_json таблицы прогонов
    posterior: np.ndarray | None = None

    @property
    def n_clusters(self) -> int:
        """Фактическое число непустых кластеров этого прогона."""
        return int(np.unique(self.labels).size)


@dataclass(frozen=True)
class PartitionResult:
    """Ансамбль прогонов одного разбиения (algorithm, K) плюс канонический выбор.

    У пары, нарушившей exact-K, канонического разбиения не существует: `status`
    равен `BLOCKED`, а `labels_canonical` и `canonical_run_index` равны None. Сами
    прогоны и их диагностика при этом сохраняются целиком — контракт требует
    записать проблемный сид, а не потерять его (§3.4 п.9).
    """

    algorithm: str
    k: int
    fids: tuple[str, ...]
    labels_canonical: np.ndarray | None
    canonical_run_index: int | None
    runs: tuple[PartitionRun, ...]
    status: str = "PASS"
    na_reason: str = ""

    @property
    def canonical_run(self) -> PartitionRun | None:
        """Прогон, чьи labels стали каноническими; None у заблокированной пары."""
        if self.canonical_run_index is None:
            return None
        return self.runs[self.canonical_run_index]

    @property
    def seeds(self) -> tuple[int | None, ...]:
        """Сиды всех сохранённых прогонов в порядке запуска."""
        return tuple(run.seed for run in self.runs)

    @property
    def is_blocked(self) -> bool:
        """Разбиение записывается, но в последующие стадии не допускается."""
        return self.status == "BLOCKED"

    @property
    def exact_k_flags(self) -> tuple[bool, ...]:
        """Соблюдение exact-K каждым сохранённым прогоном в порядке запуска."""
        return tuple(is_exact_k(run.labels, self.k) for run in self.runs)


# ---------------------------------------------------------------------------
# проверка входа
# ---------------------------------------------------------------------------

def check_fids(fids: Sequence[str]) -> tuple[str, ...]:
    """Привести fid к кортежу строк и проверить количество и уникальность."""
    values = tuple(str(value) for value in fids)
    if len(values) < 2:
        raise PartitionError(f"нужно минимум два фактора, получено {len(values)}")
    if len(set(values)) != len(values):
        counts = Counter(values)
        duplicates = sorted(fid for fid, count in counts.items() if count > 1)
        raise PartitionError(f"fid обязаны быть уникальны, повторяются {duplicates[:5]}")
    return values


def check_matrix(x: np.ndarray, fids: tuple[str, ...], *,
                 symmetry_atol: float = SYMMETRY_ATOL,
                 diagonal_atol: float = DIAGONAL_ATOL) -> np.ndarray:
    """Проверить квадратную float64-матрицу расстояний под порядок `fids`."""
    matrix = np.asarray(x)
    if matrix.dtype != np.float64:
        raise PartitionError(
            f"матрица обязана быть float64 (§3.4 п.10), получено {matrix.dtype}"
        )
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise PartitionError(f"матрица обязана быть квадратной, получено {matrix.shape}")
    if matrix.shape[0] != len(fids):
        raise PartitionError(
            f"матрица {matrix.shape} не совпадает с числом fid {len(fids)}"
        )
    if not np.isfinite(matrix).all():
        raise PartitionError("матрица содержит NaN или inf")
    if matrix.min() < 0.0:
        raise PartitionError(f"расстояния отрицательны, минимум {float(matrix.min())}")
    symmetry = float(np.max(np.abs(matrix - matrix.T)))
    if symmetry > symmetry_atol:
        raise PartitionError(
            f"матрица несимметрична: max|x - xᵀ| = {symmetry} > {symmetry_atol}"
        )
    diagonal = float(np.max(np.abs(np.diag(matrix))))
    if diagonal > diagonal_atol:
        raise PartitionError(
            f"диагональ расстояния обязана быть нулевой: max|diag| = {diagonal}"
        )
    return matrix


def check_coordinates(x: np.ndarray, fids: tuple[str, ...]) -> np.ndarray:
    """Проверить координаты `E` под порядок `fids` (§3.4 п.12).

    Контракт намеренно короче матричного: `float64`, двумерность, конечность, число
    строк ровно по числу fid и минимум один столбец. Отрицательные координаты и
    прямоугольная форма законны — `E` это точки, а не расстояния, и требовать от них
    симметрии, неотрицательности или нулевой диагонали не за что.
    """
    matrix = np.asarray(x)
    if matrix.dtype != np.float64:
        raise PartitionError(
            f"координаты обязаны быть float64 (§3.4 п.10), получено {matrix.dtype}"
        )
    if matrix.ndim != 2:
        raise PartitionError(
            f"координаты обязаны быть двумерными, получено ndim={matrix.ndim} "
            f"и shape={matrix.shape}"
        )
    if matrix.shape[0] != len(fids):
        raise PartitionError(
            f"координаты {matrix.shape} не совпадают с числом fid {len(fids)}"
        )
    if matrix.shape[1] < MIN_COORDINATE_COLUMNS:
        raise PartitionError(
            f"координатам нужен минимум {MIN_COORDINATE_COLUMNS} столбец, "
            f"получено {matrix.shape[1]}"
        )
    if not np.isfinite(matrix).all():
        raise PartitionError("координаты содержат NaN или inf")
    return matrix


def check_similarity_matrix(x: np.ndarray, fids: tuple[str, ...], *,
                            symmetry_atol: float = SIMILARITY_SYMMETRY_ATOL,
                            diagonal_atol: float = SIMILARITY_DIAGONAL_ATOL,
                            max_atol: float = SIMILARITY_MAX_ATOL) -> np.ndarray:
    """Проверить квадратную float64-матрицу сходства `k_abs` (§3.4 п.12, S4.5).

    Третий тип входа и третий валидатор. `check_matrix` требует нулевой диагонали и
    написан под расстояния, `check_coordinates` не требует ни квадратности, ни
    симметрии; `k_abs = corr ** 2` не подходит ни одному из них: диагональ единичная,
    значения лежат в `[0, 1]`, а обе оси индексируют факторы.

    Валидатор ничего не исправляет: симметризация, обрезка значений по границам и
    перезапись диагонали запрещены контрактом — расхождение обязано остановить
    расчёт, а не быть молча подчищенным. Положительная полуопределённость здесь
    повторно не диагностируется: её гейтит S2 через `embedding_negative_mass`.
    """
    matrix = np.asarray(x)
    if matrix.dtype != np.float64:
        raise PartitionError(
            f"матрица сходства обязана быть float64 (§3.4 п.10), получено {matrix.dtype}"
        )
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise PartitionError(
            f"матрица сходства обязана быть квадратной, получено {matrix.shape}"
        )
    if matrix.shape[0] != len(fids):
        raise PartitionError(
            f"матрица сходства {matrix.shape} не совпадает с числом fid {len(fids)}"
        )
    if not np.isfinite(matrix).all():
        raise PartitionError("матрица сходства содержит NaN или inf")
    minimum = float(matrix.min())
    if minimum < SIMILARITY_MIN:
        raise PartitionError(
            f"сходство отрицательно: минимум {minimum} < {SIMILARITY_MIN}"
        )
    maximum = float(matrix.max())
    if maximum > SIMILARITY_MAX + max_atol:
        raise PartitionError(
            f"сходство больше единицы: максимум {maximum} > "
            f"{SIMILARITY_MAX} + {max_atol}"
        )
    symmetry = float(np.max(np.abs(matrix - matrix.T)))
    if symmetry > symmetry_atol:
        raise PartitionError(
            f"матрица сходства несимметрична: max|K - Kᵀ| = {symmetry} > {symmetry_atol}"
        )
    diagonal = float(np.max(np.abs(np.diag(matrix) - SIMILARITY_DIAGONAL)))
    if diagonal > diagonal_atol:
        raise PartitionError(
            f"диагональ сходства обязана быть единичной: "
            f"max|diag(K) - {SIMILARITY_DIAGONAL}| = {diagonal} > {diagonal_atol}"
        )
    return matrix


def check_k(k: int, n_points: int) -> int:
    """Проверить K: целое, не меньше одного и не больше числа факторов."""
    if isinstance(k, bool) or not isinstance(k, (int, np.integer)):
        raise PartitionError(f"K обязан быть целым, получено {type(k).__name__}")
    value = int(k)
    if not 1 <= value <= n_points:
        raise PartitionError(f"K={value} вне диапазона 1..{n_points}")
    return value


def check_inputs(x: np.ndarray, k: int, *,
                 fids: Sequence[str]) -> tuple[np.ndarray, int, tuple[str, ...]]:
    """Единая проверка входа, общая для average и kmedoids."""
    fid_tuple = check_fids(fids)
    matrix = check_matrix(x, fid_tuple)
    return matrix, check_k(k, len(fid_tuple)), fid_tuple


def check_coordinate_inputs(x: np.ndarray, k: int, *,
                            fids: Sequence[str]) -> tuple[np.ndarray, int, tuple[str, ...]]:
    """Единая проверка координатного входа, общая для kmeans и gmm."""
    fid_tuple = check_fids(fids)
    matrix = check_coordinates(x, fid_tuple)
    return matrix, check_k(k, len(fid_tuple)), fid_tuple


def check_similarity_inputs(x: np.ndarray, k: int | None = None, *,
                            fids: Sequence[str]) -> tuple[np.ndarray, int | None,
                                                          tuple[str, ...]]:
    """Единая проверка входа `k_abs`: spectral передаёт K, discovery — нет.

    У `affinity_propagation` числа кластеров на входе не существует, поэтому `k`
    необязателен: при `None` проверка K просто не выполняется, а сама матрица
    проверяется тем же контрактом. Подставлять фиктивное K ради единообразия нельзя —
    discovery-методы находят K сами (`discovery.shared.exact_k_applies = false`).
    """
    fid_tuple = check_fids(fids)
    matrix = check_similarity_matrix(x, fid_tuple)
    n_clusters = None if k is None else check_k(k, len(fid_tuple))
    return matrix, n_clusters, fid_tuple


# ---------------------------------------------------------------------------
# внутренний порядок по fid
# ---------------------------------------------------------------------------

def fid_order(fids: Sequence[str]) -> tuple[np.ndarray, np.ndarray]:
    """Перестановка в порядок возрастания fid и обратная к ней.

    `order[j]` — позиция j-го по возрастанию fid во входных данных;
    `inverse[i]` — место входного фактора i внутри отсортированного вида.
    """
    order = np.asarray(sorted(range(len(fids)), key=lambda index: fids[index]),
                       dtype=np.intp)
    inverse = np.empty(len(fids), dtype=np.intp)
    inverse[order] = np.arange(len(fids), dtype=np.intp)
    return order, inverse


def sorted_view(x: np.ndarray, fids: Sequence[str]
                ) -> tuple[np.ndarray, tuple[str, ...], np.ndarray, np.ndarray]:
    """Матрица и fid, отсортированные по fid, плюс обе перестановки.

    Сортировка обязательна: тай-брейки всех методов заданы через «меньший fid», а
    индекс точки обязан однозначно отображаться в fid (§3.4 п.6, `input_order`).
    """
    order, inverse = fid_order(fids)
    matrix = np.ascontiguousarray(x[np.ix_(order, order)])
    return matrix, tuple(fids[index] for index in order), order, inverse


def sorted_rows(x: np.ndarray, fids: Sequence[str]
                ) -> tuple[np.ndarray, tuple[str, ...], np.ndarray, np.ndarray]:
    """Координаты и fid, отсортированные **только по оси строк**, плюс перестановки.

    Ось столбцов у `E` — это координаты, порядка fid у неё нет, и переставлять её
    нельзя: это изменило бы сами точки. Ось строк сортируется по той же причине, что
    и у матрицы расстояний, — чтобы индекс точки однозначно отображался в fid, а
    тай-брейки «меньший fid» оставались выразимыми через сравнение индексов.
    """
    order, inverse = fid_order(fids)
    matrix = np.ascontiguousarray(x[order, :])
    return matrix, tuple(fids[index] for index in order), order, inverse


# ---------------------------------------------------------------------------
# канонизация и exact-K
# ---------------------------------------------------------------------------

def canonical_label_map(labels: Sequence[int] | np.ndarray,
                        fids: Sequence[str]) -> dict[Any, int]:
    """Отображение исходных номеров кластеров в канонические 0..m-1.

    Ключ — номер, который выдал конкретный алгоритм (у GMM это номер компоненты),
    значение — канонический номер по возрастанию минимального fid внутри кластера.
    Отдельная функция нужна GMM: у posterior столбцы пронумерованы исходными
    номерами компонент, и их надо переставить той же самой перестановкой, что и
    hard labels, иначе вероятность уедет не в свой кластер (§3.4 п.8).
    """
    raw = np.asarray(labels).ravel()
    if raw.size != len(fids):
        raise PartitionError(f"labels {raw.size} != числа fid {len(fids)}")
    smallest: dict[Any, str] = {}
    for position, value in enumerate(raw.tolist()):
        fid = fids[position]
        if value not in smallest or fid < smallest[value]:
            smallest[value] = fid
    return {value: number for number, (value, _) in
            enumerate(sorted(smallest.items(), key=lambda item: item[1]))}


def canonical_labels(labels: Sequence[int] | np.ndarray,
                     fids: Sequence[str]) -> np.ndarray:
    """Перенумеровать кластеры по минимальному fid внутри кластера.

    Идемпотентна: повторное применение к уже каноническим labels ничего не меняет.
    Номера получаются 0..K-1 в порядке возрастания минимального fid кластера,
    поэтому разбиение не зависит ни от внутреннего порядка точек, ни от того,
    какие номера выдал конкретный алгоритм.
    """
    raw = np.asarray(labels).ravel()
    ranking = canonical_label_map(raw, fids)
    return np.asarray([ranking[value] for value in raw.tolist()], dtype=np.int64)


def canonical_posterior(posterior: np.ndarray, mapping: dict[Any, int], *,
                        k: int) -> np.ndarray:
    """Переставить столбцы posterior в каноническую нумерацию компонент.

    `mapping` — результат `canonical_label_map` по hard labels того же прогона,
    поэтому столбец канонического кластера `c` это столбец исходной компоненты
    `mapping⁻¹(c)`. Требование покрытия строгое: перенумеровывать posterior имеет
    смысл только когда каждая из K компонент получила хотя бы один объект, то есть
    когда прогон вообще удовлетворяет exact-K.
    """
    values = np.asarray(posterior, dtype=np.float64)
    if values.ndim != 2 or values.shape[1] != k:
        raise PartitionError(
            f"posterior обязан быть (n, {k}), получено {values.shape}"
        )
    if sorted(int(value) for value in mapping) != list(range(k)):
        raise PartitionError(
            f"нумерация компонент posterior неполна: hard labels покрывают "
            f"{sorted(int(value) for value in mapping)[:8]}, ожидалось 0..{k - 1}"
        )
    columns = np.empty(k, dtype=np.intp)
    for raw_id, canonical_id in mapping.items():
        columns[int(canonical_id)] = int(raw_id)
    return np.ascontiguousarray(values[:, columns])


def is_exact_k(labels: Sequence[int] | np.ndarray, k: int) -> bool:
    """Ровно K непустых кластеров с номерами 0..K-1 — без исключения.

    Нужна там, где нарушение обязано сначала попасть в диагностику и только потом
    заблокировать пару (algorithm, K): у kmeans и gmm exact-K это runtime-гейт, а
    не свойство построения (§3.4 п.9).
    """
    unique = np.unique(np.asarray(labels))
    return (int(unique.size) == int(k)
            and bool(np.array_equal(unique, np.arange(k, dtype=unique.dtype))))


def check_exact_k(labels: np.ndarray, k: int, *, algorithm: str) -> int:
    """Проверить ровно K непустых кластеров с номерами 0..K-1 (§3.4 п.9).

    Нарушение — это стоп-условие `exact_k_violation_policy = stop_blocked`, а не
    повод чинить разбиение постфактум, поэтому здесь исключение, а не «ремонт».
    Методы с runtime-гейтом вместо исключения пользуются `is_exact_k`: им сначала
    надо сохранить диагностику проблемного сида.
    """
    unique = np.unique(np.asarray(labels))
    n_clusters = int(unique.size)
    if not is_exact_k(unique, k):
        raise PartitionError(
            f"{algorithm}: exact-K нарушен — получено {n_clusters} кластеров "
            f"с номерами {unique.tolist()[:8]}, ожидалось ровно {k} (0..{k - 1})"
        )
    return n_clusters


def cluster_sizes(labels: np.ndarray, k: int) -> list[int]:
    """Размеры кластеров в порядке номеров 0..K-1."""
    return np.bincount(np.asarray(labels, dtype=np.int64), minlength=k).tolist()


# ---------------------------------------------------------------------------
# сборка прогона и ансамбля
# ---------------------------------------------------------------------------

def make_run(labels_sorted: np.ndarray, *, algorithm: str, k: int,
             fids_sorted: Sequence[str], inverse: np.ndarray, seed: int | None,
             objective: float | None, medoids: Sequence[str] = (),
             converged: bool = True, n_iter: int = 0,
             diagnostics: dict[str, Any] | None = None,
             posterior: np.ndarray | None = None,
             enforce_exact_k: bool = True) -> PartitionRun:
    """Канонизировать labels отсортированного вида и вернуть их в исходный порядок.

    `enforce_exact_k=False` — режим методов с runtime-гейтом (kmeans, gmm): прогон,
    вернувший меньше K кластеров, собирается и сохраняется вместе со своей
    диагностикой, а решение о блокировке принимает `build_result` уже по всему
    ансамблю. Исключение здесь потеряло бы ровно тот сид, который надо записать.
    У average и kmedoids exact-K выполняется по построению, поэтому умолчание
    остаётся строгим и нарушение у них по-прежнему означает ошибку реализации.

    `posterior` переставляется теми же двумя перестановками, что и labels: столбцы —
    в каноническую нумерацию компонент, строки — обратно в исходный порядок fid. У
    прогона, нарушившего exact-K, канонической нумерации компонент не существует,
    поэтому posterior не сохраняется: писать его всё равно некуда, пара блокируется.
    """
    mapping = canonical_label_map(labels_sorted, fids_sorted)
    canonical = np.asarray([mapping[value] for value in
                            np.asarray(labels_sorted).ravel().tolist()], dtype=np.int64)
    exact_k_ok = is_exact_k(canonical, k)
    if enforce_exact_k:
        check_exact_k(canonical, k, algorithm=algorithm)
    restored = np.asarray(canonical[inverse], dtype=np.int64)
    restored.flags.writeable = False
    stored_posterior: np.ndarray | None = None
    if posterior is not None and exact_k_ok:
        ordered = canonical_posterior(posterior, mapping, k=k)
        stored_posterior = np.ascontiguousarray(ordered[inverse, :], dtype=np.float64)
        stored_posterior.flags.writeable = False
    return PartitionRun(
        seed=None if seed is None else int(seed),
        labels=restored,
        objective=None if objective is None else float(objective),
        medoids=tuple(str(value) for value in medoids),
        converged=bool(converged),
        n_iter=int(n_iter),
        diagnostics=dict(diagnostics or {}),
        posterior=stored_posterior,
    )


def canonical_run_index(runs: Sequence[PartitionRun], *,
                        direction: str = "min") -> int:
    """Канонический прогон по objective, затем seed, затем medoid fid.

    `direction` берётся из `methods.<method>.objective_direction`: `min` у kmeans и
    kmedoids, `max` у gmm (§3.4 п.12). Знак objective при этом не инвертируется —
    направление влияет только на сравнение, а в прогоне и в `partition_runs.csv`
    остаётся ровно та величина, которая названа в `native_objective`.

    Тай-брейк полный (§3.4 п.6, `canonical_rule_full`) и от направления не зависит:
    при равном objective всегда выигрывает меньший seed, затем лексикографически
    меньший список medoid fid.

    `none` — путь детерминированных методов (`average`, `spectral`). Он законен
    только для ансамбля ровно из одного прогона: канонический индекс равен нулю, а
    `objective` не читается вовсе — ни как минимум, ни как максимум. Два прогона при
    `none` — ошибка контракта, а не молчаливый переход к `min`
    (`methods.shared.canonical_selection_none`).
    """
    if direction not in OBJECTIVE_DIRECTIONS:
        raise PartitionError(
            f"objective_direction обязан быть одним из {list(OBJECTIVE_DIRECTIONS)}, "
            f"получено {direction!r}"
        )
    if not runs:
        raise PartitionError("ансамбль пуст: канонический прогон не определён")
    if direction == NO_OBJECTIVE_DIRECTION:
        if len(runs) != 1:
            raise PartitionError(
                f"objective_direction={NO_OBJECTIVE_DIRECTION!r} требует ровно один "
                f"прогон, получено {len(runs)}: у детерминированного метода "
                f"выбирать по objective нечего, а неявный min запрещён"
            )
        return 0
    if len(runs) == 1:
        return 0
    missing = [index for index, run in enumerate(runs) if run.objective is None]
    if missing:
        raise PartitionError(
            f"прогоны {missing[:5]} без objective: канонический выбор не определён"
        )
    # умножение на -1.0 точное в IEEE754 и меняет только порядок сравнения
    sign = 1.0 if direction == "min" else -1.0

    def key(item: tuple[int, PartitionRun]) -> tuple[float, int, tuple[str, ...]]:
        _index, run = item
        return (sign * float(run.objective), -1 if run.seed is None else int(run.seed),
                tuple(run.medoids))

    return int(min(enumerate(runs), key=key)[0])


def build_result(*, algorithm: str, k: int, fids: Sequence[str],
                 runs: Sequence[PartitionRun], direction: str = "min",
                 enforce_exact_k: bool = True) -> PartitionResult:
    """Собрать PartitionResult, ещё раз проверив каждый сохранённый прогон.

    При `enforce_exact_k=False` нарушение exact-K хотя бы одним обязательным
    прогоном блокирует **всю пару** (algorithm, K), а не только проблемный сид
    (§3.4 п.9, `checks.exact_k.blocked_scope`): контракт требует все 20 прогонов для
    `ARI_seed`, поэтому ансамбль с дырой сравнивать не с чем. Прогоны и их
    диагностика всё равно сохраняются, канонического разбиения у такой пары нет.
    """
    fid_tuple = check_fids(fids)
    if not runs:
        raise PartitionError(f"{algorithm}: ансамбль обязан содержать хотя бы один прогон")
    seeds = [run.seed for run in runs]
    if len(set(seeds)) != len(seeds):
        raise PartitionError(f"{algorithm}: сиды прогонов повторяются: {seeds}")
    for run in runs:
        if run.labels.size != len(fid_tuple):
            raise PartitionError(
                f"{algorithm}: прогон seed={run.seed} имеет {run.labels.size} labels "
                f"при {len(fid_tuple)} факторах"
            )
    violating = [run for run in runs if not is_exact_k(run.labels, k)]
    if violating:
        if enforce_exact_k:
            check_exact_k(violating[0].labels, k, algorithm=algorithm)
        return PartitionResult(
            algorithm=str(algorithm),
            k=int(k),
            fids=fid_tuple,
            labels_canonical=None,
            canonical_run_index=None,
            runs=tuple(runs),
            status="BLOCKED",
            na_reason=EXACT_K_NA_REASON,
        )
    index = canonical_run_index(runs, direction=direction)
    labels = np.array(runs[index].labels, dtype=np.int64, copy=True)
    labels.flags.writeable = False
    return PartitionResult(
        algorithm=str(algorithm),
        k=int(k),
        fids=fid_tuple,
        labels_canonical=labels,
        canonical_run_index=index,
        runs=tuple(runs),
    )


# ---------------------------------------------------------------------------
# стабильный отпечаток разбиения
# ---------------------------------------------------------------------------

def labels_sha256(fids: Sequence[str], labels: Sequence[int] | np.ndarray) -> str:
    """sha256 канонической сериализации пар fid -> cluster_id.

    Пары сортируются по fid, поэтому отпечаток не зависит ни от порядка входа, ни
    от платформы; сериализация — компактный JSON без пробелов, как в data.py.
    """
    values = np.asarray(labels).ravel()
    if values.size != len(fids):
        raise PartitionError(f"labels {values.size} != числа fid {len(fids)}")
    pairs = sorted(zip((str(fid) for fid in fids), (int(value) for value in values)),
                   key=lambda pair: pair[0])
    payload = json.dumps(pairs, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
