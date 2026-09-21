"""Атомарная запись разбиений: partition_runs, partition_labels, gmm_posteriors.

Назначение: сохранить **все** прогоны всех сидов в замороженном формате, чтобы S6
            считал ARI по готовым labels и не повторял кластеризацию, плюс записать
            posterior канонического прогона GMM.
Входы:      config.json (секции tables и formats), PartitionResult одного алгоритма.
Выходы:     два файла в artifacts/runs/<run_id>/<algorithm>/ и, только у gmm, третий
            `gmm_posteriors.parquet`; все через path guard.
План:       clasters_research/AGENT_PLAN.md, §3.4 п.8, п.11, §8 и §7.3 (S3 и S4).

Пара (algorithm, K), нарушившая exact-K, всё равно попадает в обе таблицы: контракт
требует сохранить прогоны и диагностику проблемного сида. Отличает её `status`
BLOCKED у **каждой** строки пары и отсутствие канонического прогона, поэтому в
следующие стадии такое разбиение не проходит и posterior у него не пишется.

Здесь намеренно нет `cluster_membership.parquet`: это канонический и уже обогащённый
знаками, `abs_icir` и медоидами результат S7, а не сырые прогоны. ARI тоже не
считается — его место в S6.
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import formats, grid, paths
from .partitions import PartitionError, PartitionResult, PartitionRun, labels_sha256

#: разделитель списка medoid fid внутри одной ячейки CSV: не требует кавычек
MEDOID_FIDS_SEPARATOR = "|"

RUNS_TABLE = "partition_runs"
LABELS_TABLE = "partition_labels"
POSTERIORS_TABLE = "gmm_posteriors"

#: единственный алгоритм с posterior (methods.gmm.posterior.artifact)
POSTERIOR_ALGORITHM = "gmm"
#: допуск нормировки posterior: сумма K слагаемых float64 набирает ошибку порядка
#: K·eps, при K = 173 это ≈3.8e-14, поэтому 1e-12 — запас почти в тридцать раз и
#: всё ещё на порядки ниже любой содержательной ошибки сборки
POSTERIOR_SUM_ATOL = 1e-12


def _algorithm_of(results: Sequence[PartitionResult]) -> str:
    """Один файл принадлежит одному алгоритму: смешение разбиений запрещено."""
    if not results:
        raise PartitionError("нечего записывать: список разбиений пуст")
    names = sorted({result.algorithm for result in results})
    if len(names) != 1:
        raise PartitionError(f"в один каталог пишется один алгоритм, получено {names}")
    levels = [result.k for result in results]
    if len(set(levels)) != len(levels):
        raise PartitionError(f"уровни K повторяются: {sorted(levels)}")
    return names[0]


def _ordered(results: Sequence[PartitionResult]) -> list[PartitionResult]:
    """Порядок строк фиксирован сортировкой по K, а не порядком вызовов."""
    return sorted(results, key=lambda result: result.k)


def _seed_key(run: PartitionRun) -> int:
    """Пустой seed детерминированного метода сортируется перед числовыми."""
    return -1 if run.seed is None else int(run.seed)


def run_status(run: PartitionRun, *, exact_k_ok: bool, pair_blocked: bool = False,
               pair_na_reason: str = "") -> tuple[str, str]:
    """Статус строки прогона и причина NA из замороженного словаря (§4, §5.11).

    `pair_blocked` разносит блокировку на все строки пары (algorithm, K), даже на те
    сиды, которые exact-K не нарушили: `checks.exact_k.blocked_scope` блокирует пару
    целиком, потому что ансамбль без полного набора прогонов не сравним по
    `ARI_seed`. Собственное нарушение сида при этом остаётся видимым в колонке
    `exact_k_ok`, а не растворяется в общем статусе.
    """
    if not exact_k_ok:
        return "BLOCKED", "empty_cluster"
    if pair_blocked:
        return "BLOCKED", pair_na_reason or "empty_cluster"
    if not run.converged:
        return "WARN", "not_converged"
    return "PASS", ""


def runs_frame(cfg: dict[str, Any], results: Sequence[PartitionResult], *,
               run_id: str) -> pd.DataFrame:
    """Таблица partition_runs: одна строка на сид, включая неканонические."""
    algorithm = _algorithm_of(results)
    rows: list[dict[str, Any]] = []
    for result in _ordered(results):
        partition = grid.partition_id(result.algorithm, result.k)
        for index, run in sorted(enumerate(result.runs),
                                 key=lambda item: _seed_key(item[1])):
            exact_k_ok = run.n_clusters == result.k
            status, na_reason = run_status(run, exact_k_ok=exact_k_ok,
                                           pair_blocked=result.is_blocked,
                                           pair_na_reason=result.na_reason)
            rows.append({
                "run_id": run_id,
                "algorithm": result.algorithm,
                "k": int(result.k),
                "partition_id": partition,
                "seed": None if run.seed is None else int(run.seed),
                "is_canonical": bool(index == result.canonical_run_index),
                "objective": float("nan") if run.objective is None else float(run.objective),
                "n_clusters": int(run.n_clusters),
                "exact_k_ok": bool(exact_k_ok),
                "converged": bool(run.converged),
                "n_iter": int(run.n_iter),
                "medoid_fids": MEDOID_FIDS_SEPARATOR.join(run.medoids),
                "labels_sha256": labels_sha256(result.fids, run.labels),
                "diagnostics_json": json.dumps(run.diagnostics, ensure_ascii=False,
                                               sort_keys=True, separators=(",", ":"),
                                               default=str),
                "status": status,
                "na_reason": na_reason,
            })
    frame = pd.DataFrame(rows, columns=formats.columns(cfg, RUNS_TABLE))
    # пустой seed детерминированного метода обязан остаться пустым и в CSV, и в
    # parquet, поэтому колонка строится как nullable Int64, а не как float с NaN
    frame["seed"] = pd.array(frame["seed"].tolist(), dtype="Int64")
    for column in ("k", "n_clusters", "n_iter"):
        frame[column] = frame[column].astype("int64")
    _check_frame(cfg, RUNS_TABLE, frame)
    if frame["algorithm"].nunique() != 1 or frame["algorithm"].iloc[0] != algorithm:
        raise PartitionError(f"таблица прогонов содержит не только {algorithm}")
    return frame


def labels_frame(cfg: dict[str, Any], results: Sequence[PartitionResult], *,
                 run_id: str) -> pd.DataFrame:
    """Таблица partition_labels: фактор в одном прогоне одного сида."""
    _algorithm_of(results)
    rows: list[dict[str, Any]] = []
    for result in _ordered(results):
        order = sorted(range(len(result.fids)), key=lambda index: result.fids[index])
        for run in sorted(result.runs, key=_seed_key):
            labels = run.labels.tolist()
            for position in order:
                rows.append({
                    "run_id": run_id,
                    "algorithm": result.algorithm,
                    "k": int(result.k),
                    "seed": None if run.seed is None else int(run.seed),
                    "fid": result.fids[position],
                    "cluster_id": int(labels[position]),
                })
    frame = pd.DataFrame(rows, columns=formats.columns(cfg, LABELS_TABLE))
    # пустой seed детерминированного метода обязан остаться пустым и в CSV, и в
    # parquet, поэтому колонка строится как nullable Int64, а не как float с NaN
    frame["seed"] = pd.array(frame["seed"].tolist(), dtype="Int64")
    for column in ("k", "cluster_id"):
        frame[column] = frame[column].astype("int64")
    _check_frame(cfg, LABELS_TABLE, frame)
    return frame


def check_posterior(result: PartitionResult, run: PartitionRun) -> np.ndarray:
    """Проверить posterior канонического прогона перед записью (§3.4 п.8).

    Три инварианта. Форма — фактор × K. Нормировка — сумма вероятностей по
    компонентам равна единице с допуском `POSTERIOR_SUM_ATOL`. Согласие с hard
    labels — вероятность назначенного кластера равна максимуму строки; проверяется
    именно равенство максимуму, а не совпадение `argmax`, потому что при точной
    ничьей двух компонент `argmax` до и после канонической перенумерации столбцов
    выбрал бы разные номера, хотя разбиение осталось бы законным.
    """
    values = np.asarray(run.posterior, dtype=np.float64)
    n_points, k = len(result.fids), int(result.k)
    if values.shape != (n_points, k):
        raise PartitionError(
            f"posterior обязан быть ({n_points}, {k}), получено {values.shape}"
        )
    if not np.isfinite(values).all():
        raise PartitionError("posterior содержит NaN или inf")
    if values.min() < 0.0:
        raise PartitionError(f"posterior отрицателен: минимум {float(values.min())}")
    sums = values.sum(axis=1)
    deviation = float(np.max(np.abs(sums - 1.0)))
    if deviation > POSTERIOR_SUM_ATOL:
        raise PartitionError(
            f"posterior не нормирован: max|Σp - 1| = {deviation} > {POSTERIOR_SUM_ATOL}"
        )
    labels = np.asarray(run.labels, dtype=np.int64)
    assigned = values[np.arange(n_points), labels]
    mismatched = np.flatnonzero(assigned != values.max(axis=1))
    if mismatched.size:
        raise PartitionError(
            f"hard labels расходятся с posterior у факторов "
            f"{[result.fids[int(i)] for i in mismatched[:5]]}"
        )
    return values


def posteriors_frame(cfg: dict[str, Any], results: Sequence[PartitionResult], *,
                     run_id: str) -> pd.DataFrame:
    """Long-form posterior канонических прогонов: фактор × компонента.

    Пишется только для GMM и только для канонического прогона: hard labels всех 20
    сидов уже лежат в `partition_labels`, а полный posterior — диагностика, хранить
    её двадцать раз незачем. Заблокированная пара канонического прогона не имеет и
    строк сюда не даёт.
    """
    algorithm = _algorithm_of(results)
    if algorithm != POSTERIOR_ALGORITHM:
        raise PartitionError(
            f"posterior есть только у {POSTERIOR_ALGORITHM}, получено {algorithm}"
        )
    rows: list[dict[str, Any]] = []
    for result in _ordered(results):
        run = result.canonical_run
        if run is None or run.posterior is None:
            continue
        values = check_posterior(result, run)
        order = sorted(range(len(result.fids)), key=lambda index: result.fids[index])
        for position in order:
            for cluster_id in range(int(result.k)):
                rows.append({
                    "run_id": run_id,
                    "k": int(result.k),
                    "seed": None if run.seed is None else int(run.seed),
                    "fid": result.fids[position],
                    "cluster_id": int(cluster_id),
                    "probability": float(values[position, cluster_id]),
                })
    frame = pd.DataFrame(rows, columns=formats.columns(cfg, POSTERIORS_TABLE))
    if frame.empty:
        return frame
    frame["seed"] = pd.array(frame["seed"].tolist(), dtype="Int64")
    for column in ("k", "cluster_id"):
        frame[column] = frame[column].astype("int64")
    frame["probability"] = frame["probability"].astype("float64")
    _check_frame(cfg, POSTERIORS_TABLE, frame)
    return frame


def _check_frame(cfg: dict[str, Any], table: str, frame: pd.DataFrame) -> None:
    errors = formats.check_columns(cfg, table, list(frame.columns))
    if errors:
        raise PartitionError("; ".join(errors))
    if frame.empty:
        raise PartitionError(f"{table}: пустая таблица не записывается")


def write_csv(cfg: dict[str, Any], frame: pd.DataFrame, path: Path) -> Path:
    """Атомарная запись CSV в замороженном формате (%.17g, utf-8, LF, без индекса)."""
    kwargs = dict(formats.csv_kwargs(cfg))
    encoding = str(kwargs.pop("encoding", "utf-8"))
    return paths.atomic_write_text(path, frame.to_csv(**kwargs), encoding=encoding)


def write_parquet(cfg: dict[str, Any], frame: pd.DataFrame, path: Path) -> Path:
    """Атомарная запись parquet: временный файл рядом плюс os.replace."""
    kwargs = formats.parquet_kwargs(cfg)

    def writer(handle: Any) -> None:
        frame.to_parquet(handle, **kwargs)

    return paths.atomic_write_with(path, writer)


def write_partitions(cfg: dict[str, Any], results: Sequence[PartitionResult], *,
                     run_id: str, directory: Path | None = None) -> dict[str, Path]:
    """Записать все разбиения одного алгоритма в два файла его каталога.

    Файлы пишутся целиком и атомарно, поэтому вызывающая сторона передаёт сразу все
    посчитанные уровни K одного алгоритма; частичной дозаписи здесь нет намеренно.
    """
    algorithm = _algorithm_of(results)
    runs = runs_frame(cfg, results, run_id=run_id)
    labels = labels_frame(cfg, results, run_id=run_id)
    posteriors = (posteriors_frame(cfg, results, run_id=run_id)
                  if algorithm == POSTERIOR_ALGORITHM else None)
    target = (paths.guard_write(directory) if directory is not None
              else paths.run_dir(run_id, algorithm))
    paths.ensure_dir(target)
    written = {
        RUNS_TABLE: write_csv(cfg, runs, target / "partition_runs.csv"),
        LABELS_TABLE: write_parquet(cfg, labels, target / "partition_labels.parquet"),
    }
    # у GMM, все пары которого заблокированы, канонических прогонов нет вовсе:
    # пустой файл в этом случае не создаётся, а факт блокировки виден в status
    if posteriors is not None and not posteriors.empty:
        written[POSTERIORS_TABLE] = write_parquet(
            cfg, posteriors, target / "gmm_posteriors.parquet",
        )
    return written
