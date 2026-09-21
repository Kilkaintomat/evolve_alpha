"""Оркестратор S9: один алгоритм, атомарные атомы, resume и мягкая остановка.

Назначение: соединить готовые API S2-S7 в один пользовательский прогон одного
            алгоритма, ничего не меняя в их математике.
Входы:      config.json, кэш геометрии S2, кэш bootstrap-реплик S6, архивные вайды.
Выходы:     атомы прогона, таблицы алгоритма, run_manifest.json и checks_report.json.
План:       clasters_research/AGENT_PLAN.md, §6, §7.3 (сессия S9) и §8.

Единицы атомарности (§7.3):

* partition-атом ``(algorithm, K)`` — кластеризация, структурные метрики S6 и обе
  семьи ARI; он же хранит membership, общий для трёх представителей;
* cell-атом ``(algorithm, representative, K)`` — композит S7 и дневной RankIC.

Режим исполнения — ``rankic_first``: успешная клетка получает состояние
``rankic_complete``; книга B2, discovery и K-Medoids не вызываются вовсе.
Вычисления запускает только пользователь (§2.11) — модуль сам себя не стартует.
"""
from __future__ import annotations

import json
import os
import signal
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Sequence

from . import config as config_mod
from . import formats, grid, paths, run_store
from . import manifest as manifest_mod

#: какая матрица геометрии идёт на вход каждому методу (config.methods.*.input)
INPUT_ARRAY = {"d_abs": "d_abs", "k_abs": "k_abs", "E": "embedding"}

STATUS_ORDER = {"PASS": 0, "WARN": 1, "BLOCKED": 2}

PASS = "PASS"
WARN = "WARN"
BLOCKED = "BLOCKED"
INTERRUPTED = "INTERRUPTED"


class OrchestratorError(RuntimeError):
    """Прогон невозможен в текущем контуре или противоречит контракту."""


class ScopeError(OrchestratorError):
    """Запрошен алгоритм или ветка, отключённые в config.execution_scope."""


class GateError(OrchestratorError):
    """Не выполнен машинно-проверяемый входной гейт прогона."""


class RunInterrupted(RuntimeError):
    """Пользователь попросил мягкую остановку между атомами."""


# ---------------------------------------------------------------------------
# область действия
# ---------------------------------------------------------------------------

def resolve_scope(cfg: dict[str, Any], algorithm: str) -> str:
    """Проверить, что алгоритм входит в текущий основной контур."""
    scope = cfg["execution_scope"]
    name = str(algorithm)
    if name in grid.DISCOVERY_ALGORITHMS:
        raise ScopeError(
            f"discovery_disabled: {name} — метод с переменным K, основной контур его "
            "не запускает (Q16 открыт)"
        )
    if name in tuple(scope["deferred_main_algorithms"]):
        raise ScopeError(
            f"algorithm_deferred: {name} отложен в config.execution_scope "
            "(Q17 открыт); включить его может только пользователь"
        )
    if name not in tuple(scope["enabled_main_algorithms"]):
        raise ScopeError(
            f"algorithm_not_enabled: {name} нет в "
            f"{list(scope['enabled_main_algorithms'])}"
        )
    if str(scope["mode"]) != "rankic_first":
        raise ScopeError(f"execution_scope.mode={scope['mode']!r}, ожидался rankic_first")
    return name


def check_discovery_enabled(cfg: dict[str, Any]) -> None:
    """`discover` остаётся закрытым, пока пользователь не закроет Q16."""
    if not bool(cfg["execution_scope"]["discovery_enabled"]):
        raise ScopeError(
            "discovery_disabled: discovery-трек выключен в config.execution_scope "
            "(Q16 открыт); ни HDBSCAN, ни Affinity Propagation не запускаются"
        )


# ---------------------------------------------------------------------------
# входные данные прогона (сюда подставляются фейки в тестах S9)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class GeometryBundle:
    """Полная FIT-геометрия одного прогона плюс её паспорт."""

    cache_key: str
    arrays_sha256: str
    fids: tuple[str, ...]
    arrays: dict[str, Any]
    manifest: dict[str, Any]

    def matrix(self, name: str) -> Any:
        if name not in self.arrays:
            raise OrchestratorError(f"в кэше геометрии нет массива {name!r}")
        return self.arrays[name]


@dataclass(frozen=True)
class AriBundle:
    """Общие bootstrap-реплики FIT-корреляции для ARI_data."""

    cache_key: str
    arrays_sha256: str
    corr_boot: Any
    manifest: dict[str, Any]


def validate_environment(cfg: dict[str, Any]) -> None:
    """Потоки, изолированный venv и ALPHA_* обязаны быть выставлены до расчёта."""
    from . import s2  # noqa: PLC0415

    paths.apply_runtime_env(create=True)
    s2.validate_process_environment(cfg)


def load_geometry(cfg: dict[str, Any]) -> GeometryBundle:
    """Прочитать готовый кэш S2; отсутствующий или BLOCKED кэш останавливает прогон."""
    import numpy as np  # noqa: PLC0415

    from . import cache, data  # noqa: PLC0415

    universe = data.load_universe(cfg, verify_wide_files=True)
    environment = manifest_mod.environment_block(heavy=True)
    key = cache.cache_key(cfg, universe, environment)
    files = cache.files(key)
    if not cache.exists(files):
        raise GateError(
            "geometry_cache_missing: совместимого кэша S2 нет; сначала выполните "
            "run.py preflight"
        )
    payload = json.loads(paths.guard_read(files.manifest).read_text(encoding="utf-8"))
    if payload.get("cache_key") != key:
        raise GateError("geometry_cache_key_mismatch: manifest указывает другой ключ")
    if payload.get("status") == BLOCKED:
        raise GateError("geometry_cache_blocked: preflight закончился BLOCKED")
    arrays_sha256 = run_store.sha256_file(files.arrays)
    if arrays_sha256 != (payload.get("arrays") or {}).get("sha256"):
        raise GateError("geometry_cache_sha256_mismatch: NPZ не совпал с manifest")
    arrays = cache.load_arrays(files)
    fids = tuple(str(value) for value in np.asarray(arrays["strong_fids"]).tolist())
    if fids != universe.strong_fids:
        raise GateError("geometry_cache_universe_mismatch: strong-состав кэша изменился")
    payload = dict(payload)
    payload["arrays_path"] = paths.rel(files.arrays)
    return GeometryBundle(cache_key=key, arrays_sha256=arrays_sha256, fids=fids,
                          arrays=arrays, manifest=payload)


def load_ari_replicas(cfg: dict[str, Any], geometry: GeometryBundle) -> AriBundle:
    """Прочитать готовый ARI-data кэш; он строится только `prepare-ari-data`."""
    import numpy as np  # noqa: PLC0415

    from . import s6_ari_cache  # noqa: PLC0415

    fit_dates_sha256 = str(geometry.manifest["windows"]["fit"]["dates_sha256"])
    key = s6_ari_cache.ari_data_cache_key(
        cfg, geometry_cache_key=geometry.cache_key, fit_dates_sha256=fit_dates_sha256,
    )
    files = s6_ari_cache.files(key)
    payload = s6_ari_cache.load_cached(cfg, files)
    if payload.get("status") == BLOCKED:
        raise GateError("ari_data_cache_blocked: кэш реплик закончился BLOCKED")
    with np.load(paths.guard_read(files.arrays), allow_pickle=False) as archive:
        corr_boot = np.asarray(archive["corr_boot"]).copy()
    expected = int(cfg["bootstrap"]["ari_data"]["n_repeat"])
    if corr_boot.shape[0] != expected:
        raise GateError(
            f"ari_data_cache_shape: реплик {corr_boot.shape[0]}, ожидалось {expected}"
        )
    return AriBundle(cache_key=key,
                     arrays_sha256=run_store.sha256_file(files.arrays),
                     corr_boot=corr_boot, manifest=payload)


def fit_full_partition(cfg: dict[str, Any], *, algorithm: str, k: int,
                       fids: Sequence[str], geometry: GeometryBundle):
    """Полное FIT-разбиение одного `(algorithm, K)` на своём входе геометрии."""
    spec = cfg["methods"][algorithm]
    name = INPUT_ARRAY.get(str(spec["input"]))
    if name is None:
        raise OrchestratorError(
            f"{algorithm}: неизвестный вход {spec['input']!r}, известны {sorted(INPUT_ARRAY)}"
        )
    x = geometry.matrix(name)
    if algorithm == "average":
        from . import average as module  # noqa: PLC0415
    elif algorithm == "spectral":
        from . import spectral as module  # noqa: PLC0415
    elif algorithm == "kmeans":
        from . import kmeans as module  # noqa: PLC0415
    elif algorithm == "gmm":
        from . import gmm as module  # noqa: PLC0415
    else:
        raise ScopeError(f"для {algorithm!r} нет full-FIT dispatcher в основном контуре")
    return module.fit_partition(x, int(k), fids=list(fids))


def fit_replica(cfg: dict[str, Any], *, algorithm: str, k: int,
                fids: Sequence[str], corr: Any):
    """Одна bootstrap-реплика того же метода на кэшированной корреляции."""
    from . import s6_metrics  # noqa: PLC0415

    return s6_metrics.fit_replica_partition(
        cfg, algorithm=algorithm, k=int(k), fids=list(fids), corr=corr,
    )


def build_context(cfg: dict[str, Any], fids: Sequence[str],
                  progress: Callable[[str], None] | None = None):
    """Один общий S7Context на весь прогон алгоритма (§7.3, шаг 5)."""
    from . import s7_context  # noqa: PLC0415

    return s7_context.prepare_s7_context(cfg, fids=list(fids), progress=progress)


def load_factor_stats(cfg: dict[str, Any], fids: Sequence[str]):
    """Неизменный CSV знаков и качества факторов; читается один раз на прогон."""
    from . import s7_context  # noqa: PLC0415

    return s7_context.read_factor_stats(cfg, required_fids=list(fids))


def build_membership(*, algorithm: str, k: int, fids: Sequence[str], labels, d_abs,
                     factor_stats, run_id: str):
    """Membership канонического разбиения — общий вход всех трёх представителей.

    Зависит только от labels, `d_abs` и знаков/качества факторов, поэтому считается
    на стадии разбиения и живёт в partition-атоме: 263 архивных вайда здесь не нужны.
    """
    from . import s7_representatives  # noqa: PLC0415

    return s7_representatives.build_cluster_membership(
        labels, fids, d_abs, factor_stats, run_id=run_id, algorithm=algorithm,
        k=int(k),
    )


def evaluate_cell(context, membership, *, algorithm: str, k: int, representative: str):
    """Одна клетка S7: композит, структура выходных фич и дневной RankIC."""
    from . import s7  # noqa: PLC0415

    return s7.evaluate_cell(context, membership, algorithm=algorithm, k=int(k),
                            representative=representative)


# ---------------------------------------------------------------------------
# мягкая остановка
# ---------------------------------------------------------------------------

@dataclass
class StopFlag:
    """Признак запрошенной мягкой остановки между атомами."""

    requested: bool = False
    signal_name: str = ""


@contextmanager
def soft_stop() -> Iterator[StopFlag]:
    """SIGINT/SIGTERM просят остановиться между атомами, а не рвать запись.

    Второй такой же сигнал возвращает поведение по умолчанию: пользователь всегда
    может прервать прогон жёстко. Опубликованные атомы не удаляются ни в одном из
    случаев — незавершённый атом живёт во временном каталоге и исчезает вместе с ним.
    """
    flag = StopFlag()
    previous: dict[int, Any] = {}

    def handler(signum: int, _frame: Any) -> None:
        if flag.requested:
            signal.signal(signum, previous.get(signum, signal.SIG_DFL))
            os.kill(os.getpid(), signum)
            return
        flag.requested = True
        flag.signal_name = signal.Signals(signum).name

    for signum in (signal.SIGINT, signal.SIGTERM):
        try:
            previous[signum] = signal.getsignal(signum)
            signal.signal(signum, handler)
        except (ValueError, OSError, AttributeError):
            previous.pop(signum, None)
    try:
        yield flag
    finally:
        for signum, original in previous.items():
            try:
                signal.signal(signum, original)
            except (ValueError, OSError):
                pass


# ---------------------------------------------------------------------------
# сборка строк таблиц
# ---------------------------------------------------------------------------

#: явные типы колонок таблиц, которые собирает сам S9. Без них колонка, целиком
#: состоящая из None у заблокированного разбиения, склеивалась бы с числовой в
#: object, и `%.17g` из config.formats.csv к ней уже не применялся бы.
TABLE_DTYPES: dict[str, dict[str, str]] = {
    "partition_metrics": {
        "run_id": "string", "algorithm": "string", "k": "int64",
        "partition_id": "string", "n_factors": "int64", "n_clusters": "Int64",
        "exact_k_ok": "boolean", "size_min": "Int64", "size_median": "float64",
        "size_p90": "float64", "size_max": "Int64", "n_singleton": "Int64",
        "singleton_share": "float64", "sizes_json": "string",
        "silhouette": "float64", "calinski_harabasz": "float64",
        "davies_bouldin": "float64", "wss_common": "float64",
        "wss_per_factor": "float64", "one_minus_wss_over_tss": "float64",
        "native_objective_name": "string", "native_objective": "float64",
        "seed_canonical": "Int64", "n_seeds": "int64", "converged": "boolean",
        "ari_seed_kind": "string", "ari_seed_mean": "float64",
        "ari_seed_p10": "float64", "ari_seed_min": "float64",
        "ari_data_mean": "float64", "ari_data_p10": "float64",
        "ari_data_min": "float64", "ari_data_n_valid": "int64",
        "ari_data_n_total": "int64", "n_clustered": "Int64", "noise_frac": "float64",
        "status": "string", "na_reason": "string",
    },
    "rankic_metrics": {
        "run_id": "string", "config_id": "string", "algorithm": "string",
        "representative": "string", "k": "int64", "effective_rank": "float64",
        "mean_abs_offdiag_corr": "float64", "p90_abs_offdiag_corr": "float64",
        "mean_rankic": "float64", "rankic_ir": "float64",
        "pos_rankic_days": "float64", "rankic_ci_lo": "float64",
        "rankic_ci_hi": "float64", "n_bars_rankic": "Int64",
        "composite_score_sha256": "string", "membership_path": "string",
        "rankic_daily_path": "string", "state": "string", "status": "string",
        "na_reason": "string",
    },
}


def _cast(series, dtype: str):
    """Привести колонку к заявленному типу, не пряча нечисловое значение."""
    import pandas as pd  # noqa: PLC0415

    if dtype in ("Int64", "boolean", "string"):
        return pd.array(series.tolist(), dtype=dtype)
    return series.astype(dtype)


def _frame(cfg: dict[str, Any], table: str, rows: Sequence[dict[str, Any]]):
    import pandas as pd  # noqa: PLC0415

    columns = formats.columns(cfg, table)
    frame = pd.DataFrame(list(rows), columns=columns)
    for column, dtype in TABLE_DTYPES.get(table, {}).items():
        frame[column] = _cast(frame[column], dtype)
    errors = formats.check_columns(cfg, table, list(frame.columns))
    if errors:
        raise OrchestratorError("; ".join(errors))
    return frame


def _ordered_frame(cfg: dict[str, Any], table: str, frame):
    """Проверить состав колонок готовой таблицы и вернуть их в замороженном порядке."""
    columns = formats.columns(cfg, table)
    errors = formats.check_columns(cfg, table, list(frame.columns))
    if errors:
        raise OrchestratorError("; ".join(errors))
    return frame[columns]


def ari_repeats_frame(cfg: dict[str, Any], rows: Sequence[dict[str, Any]]):
    """Таблица повторов ARI с nullable-целыми, как того требует §8."""
    import pandas as pd  # noqa: PLC0415

    frame = _frame(cfg, "ari_repeats", rows)
    for column in ("seed_a", "seed_b", "block_bars"):
        frame[column] = pd.array(frame[column].tolist(), dtype="Int64")
    for column in ("k", "repeat_index", "n_compared", "n_clustered_a", "n_clustered_b"):
        frame[column] = frame[column].astype("int64")
    frame["ari"] = frame["ari"].astype("float64")
    frame["na_reason"] = frame["na_reason"].fillna("").astype("string")
    return frame


def blocked_rankic_row(cfg: dict[str, Any], *, run_id: str, algorithm: str,
                       representative: str, k: int, na_reason: str) -> dict[str, Any]:
    """Строка клетки, у которой разбиение заблокировано: причина вместо числа."""
    row: dict[str, Any] = {column: None for column in formats.columns(cfg, "rankic_metrics")}
    row.update({
        "run_id": str(run_id),
        "config_id": grid.config_id(algorithm, representative, int(k)),
        "algorithm": str(algorithm),
        "representative": str(representative),
        "k": int(k),
        "n_bars_rankic": 0,
        "composite_score_sha256": "",
        "membership_path": "",
        "rankic_daily_path": "",
        "state": run_store.BLOCKED,
        "status": BLOCKED,
        "na_reason": str(na_reason),
    })
    return row


# ---------------------------------------------------------------------------
# результат прогона
# ---------------------------------------------------------------------------

@dataclass
class RunOutcome:
    """Что сделала одна пользовательская команда `run`."""

    status: str
    reason: str = ""
    run_id: str | None = None
    run_dir: str | None = None
    resumed: bool = False
    planned: tuple[str, ...] = ()
    rankic_complete: tuple[str, ...] = ()
    blocked: tuple[str, ...] = ()
    pending: tuple[str, ...] = ()
    computed_partitions: tuple[str, ...] = ()
    reused_partitions: tuple[str, ...] = ()
    computed_cells: tuple[str, ...] = ()
    reused_cells: tuple[str, ...] = ()
    checks: tuple[dict[str, Any], ...] = ()
    files: dict[str, str] = field(default_factory=dict)


def _worst(statuses: Sequence[str]) -> str:
    if not statuses:
        return PASS
    return max(statuses, key=lambda value: STATUS_ORDER.get(value, 0))


# ---------------------------------------------------------------------------
# манифест прогона
# ---------------------------------------------------------------------------

def _check_status(payload: dict[str, Any], name: str) -> str | None:
    for item in payload.get("checks") or []:
        if item.get("name") == name:
            return str(item.get("status"))
    return None


def build_run_manifest(cfg: dict[str, Any], *, run_id: str, algorithm: str,
                       planned: Sequence[str], geometry: GeometryBundle,
                       ari: AriBundle, inputs_sha: str, selection_sha: str,
                       requested: dict[str, Any], resume: dict[str, Any],
                       gates: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Паспорт прогона: заготовка manifest.skeleton плюс факты обоих кэшей."""
    payload = manifest_mod.skeleton(cfg, run_id=run_id, algorithm=algorithm, mode="run",
                                    planned_cells=list(planned), heavy=True)
    geo_manifest = geometry.manifest
    geo_inputs = geo_manifest["inputs"]
    geo_windows = geo_manifest["windows"]
    diagnostics = geo_manifest["geometry"]

    payload["inputs"].update({
        "wides_checksums_sha256": geo_inputs["wides_manifest_sha256"],
        "n_factors": int(geo_inputs["n_strong_factors"]),
        "fids_sha256": geo_inputs["strong_fids_sha256"],
        "library_fingerprint": geo_inputs["library_fingerprint"],
    })
    payload["windows"]["fit"].update({
        "n_bars": int(geo_windows["fit"]["n_bars"]),
        "first_bar": geo_windows["fit"]["start"],
        "last_bar": geo_windows["fit"]["end"],
        "dates_sha256": geo_windows["fit"]["dates_sha256"],
    })
    payload["windows"]["val"].update({
        "n_book_bars": int(geo_windows["val"]["n_book_bars"]),
        "n_rankic_bars": int(geo_windows["val"]["n_rankic_bars"]),
        "first_bar": geo_windows["val"]["start"],
        "last_bar": geo_windows["val"]["end"],
    })
    payload["windows"]["no_overlap"] = bool(geo_windows["no_overlap"])
    payload["geometry"].update({
        # булев `corr_symmetric` берётся из блокирующей проверки S2, а не из
        # повторной интерпретации допуска: источник границы один
        "corr_symmetric": _check_status(geo_manifest, "corr_symmetry") == PASS,
        "corr_finite": bool(diagnostics["corr_finite"]),
        "corr_diag_max_abs_delta": float(diagnostics["corr_diag_max_abs_delta"]),
        "embedding_dim": int(diagnostics["embedding_dim"]),
        "embedding_kept_fraction": float(diagnostics["embedding_kept_fraction"]),
        "embedding_negative_mass_fraction":
            float(diagnostics["embedding_negative_mass_fraction"]),
        "embedding_row_norm_min": float(diagnostics["embedding_row_norm_min"]),
        "embedding_row_norm_max": float(diagnostics["embedding_row_norm_max"]),
        "spectrum_path": geo_manifest.get("arrays_path"),
    })
    payload["s9"] = {
        "atom_version": run_store.ATOM_VERSION,
        "mode": cfg["execution_scope"]["mode"],
        "status": None,
        "inputs_fingerprint": inputs_sha,
        "selection_fingerprint": selection_sha,
        "requested": dict(requested),
        "resume": dict(resume),
        "caches": {
            "geometry": {"key": geometry.cache_key,
                         "path": geo_manifest.get("arrays_path"),
                         "sha256": geometry.arrays_sha256,
                         "status": geo_manifest.get("status")},
            "ari_data": {"key": ari.cache_key,
                         "path": (ari.manifest.get("arrays") or {}).get("path"),
                         "sha256": ari.arrays_sha256,
                         "status": ari.manifest.get("status")},
        },
        "gates": list(gates),
        "atoms": {"partition": [], "cell": []},
        "last_error": None,
    }
    return payload


def input_gates(geometry: GeometryBundle, ari: AriBundle) -> list[dict[str, Any]]:
    """Гейты §7.3: машинные фиксируются здесь, пользовательские только называются.

    `parity-rankic` ничего не пишет (`config.cli.commands.parity-rankic.writes=false`),
    поэтому S9 не может проверить его артефактом; гейт остаётся процедурным и
    подтверждается пользователем до запуска.
    """
    return [
        {"name": "geometry_cache", "kind": "machine", "status": PASS,
         "detail": f"key={geometry.cache_key} status={geometry.manifest.get('status')}"},
        {"name": "ari_data_cache", "kind": "machine", "status": PASS,
         "detail": f"key={ari.cache_key} status={ari.manifest.get('status')}"},
        {"name": "parity_rankic", "kind": "user",
         "status": "user_confirmed_before_run",
         "detail": "run.py parity-rankic ничего не пишет; PASS блокирующих контролей "
                   "base_K347_equal_rank и exp33_icir_K30 подтверждает пользователь"},
        {"name": "unit_tests_s6_s7", "kind": "user",
         "status": "user_confirmed_before_run",
         "detail": "PASS тестов S6/S7 подтверждает пользователь (§2.11)"},
    ]


# ---------------------------------------------------------------------------
# главный контур
# ---------------------------------------------------------------------------

def run_algorithm(cfg: dict[str, Any], *, algorithm: str, k: int | None = None,
                  representative: str | None = None, force: bool = False,
                  progress: Callable[[str], None] | None = None) -> RunOutcome:
    """Посчитать выбранные клетки одного алгоритма, доиграв незавершённые атомы."""
    name = resolve_scope(cfg, algorithm)
    errors = config_mod.validate_config(cfg) + grid.check_grid(cfg)
    if errors:
        raise OrchestratorError("config invalid: " + "; ".join(errors))

    cells = grid.filter_cells(grid.main_cells(cfg), algorithm=name, k=k,
                              representative=representative)
    if not cells:
        raise OrchestratorError(
            f"выбор algorithm={name} k={k} representative={representative} не даёт клеток"
        )
    planned = [cell["config_id"] for cell in cells]
    emit = progress or (lambda _message: None)

    validate_environment(cfg)
    emit("загружаю кэш геометрии S2")
    geometry = load_geometry(cfg)
    emit("загружаю кэш bootstrap-реплик ARI_data")
    ari = load_ari_replicas(cfg, geometry)

    inputs_sha = run_store.inputs_fingerprint(
        config_sha256=config_mod.sha256(),
        geometry_cache_key=geometry.cache_key,
        geometry_sha256=geometry.arrays_sha256,
        ari_cache_key=ari.cache_key,
        ari_sha256=ari.arrays_sha256,
        library_fingerprint=str(geometry.manifest["inputs"]["library_fingerprint"]),
        strong_fids_sha256=str(geometry.manifest["inputs"]["strong_fids_sha256"]),
        fit_dates_sha256=str(geometry.manifest["windows"]["fit"]["dates_sha256"]),
    )
    selection_sha = run_store.selection_fingerprint(name, planned)

    decision = (run_store.ResumeDecision("new", None, "force_requested") if force
                else run_store.find_resumable(name, selection_sha=selection_sha,
                                              inputs_sha=inputs_sha))
    if decision.action == "blocked":
        return RunOutcome(
            status=BLOCKED, reason=decision.reason, run_id=decision.run_id,
            run_dir=paths.rel(run_store.layout(decision.run_id, name).root),
            planned=tuple(planned), pending=tuple(planned),
        )
    run_id = decision.run_id if decision.action == "resume" else manifest_mod.new_run_id(
        config_mod.sha8()
    )
    run_layout = run_store.ensure_layout(run_store.layout(run_id, name))
    emit(f"run_id={run_id} ({'resume' if decision.action == 'resume' else 'new'}) "
         f"клеток: {len(planned)}")

    lock = run_store.acquire_lock(
        run_layout,
        command=f"run --algorithm {name}"
                f"{f' --k {k}' if k is not None else ''}"
                f"{f' --representative {representative}' if representative else ''}",
    )
    try:
        return _execute(cfg, run_layout=run_layout, geometry=geometry, ari=ari,
                        planned=planned, cells=cells, inputs_sha=inputs_sha,
                        selection_sha=selection_sha, resumed=decision.action == "resume",
                        requested={"algorithm": name, "k": k,
                                   "representative": representative},
                        resume={"action": decision.action, "reason": decision.reason},
                        emit=emit)
    finally:
        run_store.release_lock(lock)


def _execute(cfg: dict[str, Any], *, run_layout: run_store.RunLayout,
             geometry: GeometryBundle, ari: AriBundle, planned: Sequence[str],
             cells: Sequence[dict[str, Any]], inputs_sha: str, selection_sha: str,
             resumed: bool, requested: dict[str, Any], resume: dict[str, Any],
             emit: Callable[[str], None]) -> RunOutcome:
    """Пройти по K и представителям, публикуя атомы по одному."""
    name = run_layout.algorithm
    run_id = run_layout.run_id

    def log(message: str) -> None:
        run_store.append_log(run_layout, message)
        emit(message)

    manifest_payload = build_run_manifest(
        cfg, run_id=run_id, algorithm=name, planned=planned, geometry=geometry, ari=ari,
        inputs_sha=inputs_sha, selection_sha=selection_sha, requested=requested,
        resume=resume, gates=input_gates(geometry, ari),
    )
    run_store.write_manifest(run_layout, manifest_payload)
    log(f"старт: run_id={run_id} algorithm={name} клеток={len(planned)} "
        f"resume={resumed}")

    by_k: dict[int, list[str]] = {}
    for cell in cells:
        by_k.setdefault(int(cell["k"]), []).append(str(cell["representative"]))

    checks: list[dict[str, Any]] = []
    computed_partitions: list[str] = []
    reused_partitions: list[str] = []
    computed_cells: list[str] = []
    reused_cells: list[str] = []
    context: Any = None
    factor_stats: Any = None
    status = PASS
    reason = ""

    try:
        with soft_stop() as stop:
            for k in sorted(by_k):
                if stop.requested:
                    raise RunInterrupted(f"остановка по {stop.signal_name}")
                partition_name = run_store.atom_name(
                    run_store.PARTITION_KIND, algorithm=name, k=k,
                )
                state = run_store.atom_state(run_layout, partition_name,
                                             inputs_sha=inputs_sha)
                if state["ready"]:
                    reused_partitions.append(partition_name)
                    log(f"атом готов, пропускаю: {partition_name}")
                else:
                    log(f"считаю разбиение: {partition_name} ({state['reason']})")
                    if factor_stats is None:
                        factor_stats = load_factor_stats(cfg, geometry.fids)
                    _compute_partition_atom(cfg, run_layout=run_layout, geometry=geometry,
                                            ari=ari, k=k, inputs_sha=inputs_sha,
                                            factor_stats=factor_stats, log=log)
                    computed_partitions.append(partition_name)
                    run_store.assemble(cfg, run_layout, inputs_sha=inputs_sha)

                atom = run_store.read_atom(run_layout, partition_name) or {}
                checks.extend(atom.get("checks") or [])
                partition_blocked = atom.get("state") == run_store.BLOCKED

                for representative in by_k[k]:
                    if stop.requested:
                        raise RunInterrupted(f"остановка по {stop.signal_name}")
                    cell_name = run_store.atom_name(
                        run_store.CELL_KIND, algorithm=name, k=k,
                        representative=representative,
                    )
                    cell_state = run_store.atom_state(run_layout, cell_name,
                                                      inputs_sha=inputs_sha)
                    if cell_state["ready"]:
                        reused_cells.append(cell_name)
                        log(f"атом готов, пропускаю: {cell_name}")
                        continue
                    if partition_blocked:
                        log(f"разбиение заблокировано, S7 не вызывается: {cell_name}")
                        _write_blocked_cell_atom(
                            cfg, run_layout=run_layout, k=k,
                            representative=representative, inputs_sha=inputs_sha,
                            na_reason=str(atom.get("na_reason") or "empty_cluster"),
                        )
                    else:
                        if context is None:
                            log("готовлю общий S7Context на весь прогон алгоритма")
                            context = build_context(cfg, geometry.fids, progress=log)
                        log(f"считаю клетку: {cell_name}")
                        _compute_cell_atom(
                            cfg, run_layout=run_layout, context=context, k=k,
                            representative=representative, inputs_sha=inputs_sha,
                        )
                    computed_cells.append(cell_name)
                    run_store.assemble(cfg, run_layout, inputs_sha=inputs_sha)
    except RunInterrupted as exc:
        status = INTERRUPTED
        reason = str(exc)
        log(f"мягкая остановка: {reason}")
    except KeyboardInterrupt:
        status = INTERRUPTED
        reason = "KeyboardInterrupt"
        log("жёсткое прерывание: опубликованные атомы сохранены")
    except Exception as exc:  # noqa: BLE001 — причина уходит в манифест и в лог
        status = BLOCKED
        reason = f"{type(exc).__name__}: {exc}"
        log(f"ошибка: {reason}")
        try:
            _finalize(cfg, run_layout=run_layout, manifest_payload=manifest_payload,
                      planned=planned, inputs_sha=inputs_sha, checks=checks,
                      status=status, reason=reason)
        except Exception as nested:  # noqa: BLE001 — исходная причина важнее
            log(f"не удалось дописать паспорт прогона: {nested}")
        raise
    return _finalize(cfg, run_layout=run_layout, manifest_payload=manifest_payload,
                     planned=planned, inputs_sha=inputs_sha, checks=checks,
                     status=status, reason=reason, resumed=resumed,
                     computed_partitions=computed_partitions,
                     reused_partitions=reused_partitions,
                     computed_cells=computed_cells, reused_cells=reused_cells)


def _compute_partition_atom(cfg: dict[str, Any], *, run_layout: run_store.RunLayout,
                            geometry: GeometryBundle, ari: AriBundle, k: int,
                            inputs_sha: str, factor_stats: Any,
                            log: Callable[[str], None]) -> None:
    """Кластеризация, S6-метрики и обе семьи ARI одного `(algorithm, K)`."""
    import numpy as np  # noqa: PLC0415

    from . import partition_io, s6_metrics  # noqa: PLC0415

    name = run_layout.algorithm
    run_id = run_layout.run_id
    fids = geometry.fids
    d_abs = geometry.matrix("d_abs")
    embedding = geometry.matrix("embedding")

    result = fit_full_partition(cfg, algorithm=name, k=k, fids=fids, geometry=geometry)
    ari_seed = s6_metrics.ari_seed_stability(cfg, result, run_id=run_id)
    replicas = []
    for index in range(int(cfg["bootstrap"]["ari_data"]["n_repeat"])):
        replicas.append(fit_replica(cfg, algorithm=name, k=k, fids=fids,
                                    corr=ari.corr_boot[index]))
        if (index + 1) % 5 == 0:
            log(f"ARI_data K={k}: реплик {index + 1}/{len(ari.corr_boot)}")
    ari_data = s6_metrics.ari_data_stability(cfg, result, replicas, run_id=run_id)
    metrics_row = s6_metrics.partition_metrics_row(
        cfg, result, d_abs=d_abs, embedding=embedding, ari_seed=ari_seed,
        ari_data=ari_data, run_id=run_id,
    )
    checks = s6_metrics.evaluate_partition_checks(cfg, result)
    checks.append(s6_metrics.evaluate_ari_data_check(cfg, ari_data))
    partition_id = grid.partition_id(name, int(k))
    for item in checks:
        item["partition_id"] = partition_id

    atom = run_store.atom_name(run_store.PARTITION_KIND, algorithm=name, k=k)
    with run_store.new_atom(run_layout, atom) as draft:
        draft.write_parquet(cfg, "partition_runs",
                            partition_io.runs_frame(cfg, [result], run_id=run_id))
        draft.write_parquet(cfg, "partition_labels",
                            partition_io.labels_frame(cfg, [result], run_id=run_id))
        if name == partition_io.POSTERIOR_ALGORITHM and not result.is_blocked:
            posteriors = partition_io.posteriors_frame(cfg, [result], run_id=run_id)
            if not posteriors.empty:
                draft.write_parquet(cfg, "gmm_posteriors", posteriors)
        draft.write_parquet(cfg, "partition_metrics",
                            _frame(cfg, "partition_metrics", [metrics_row]))
        draft.write_parquet(cfg, "ari_repeats",
                            ari_repeats_frame(cfg, list(ari_seed.rows) + list(ari_data.rows)))
        if not result.is_blocked:
            labels = np.asarray(result.labels_canonical, dtype=np.int64)
            membership = build_membership(
                algorithm=name, k=int(k), fids=fids, labels=labels, d_abs=d_abs,
                factor_stats=factor_stats, run_id=run_id,
            )
            draft.write_parquet(cfg, "cluster_membership",
                                _ordered_frame(cfg, "cluster_membership", membership))
            # ширину строки выбирает numpy: фиксированный "U8" молча обрезал бы fid
            draft.write_arrays("labels", fids=np.asarray(fids), labels=labels)
        draft.publish(run_store.atom_payload(
            kind=run_store.PARTITION_KIND, run_id=run_id, algorithm=name, k=int(k),
            representative=None,
            state=run_store.BLOCKED if result.is_blocked else run_store.PARTITION_COMPLETE,
            status=str(metrics_row["status"]), na_reason=str(result.na_reason or ""),
            inputs_fingerprint_sha=inputs_sha, checks=checks,
            extra={"n_seeds": len(result.runs),
                   "seed_canonical": (None if result.canonical_run is None
                                      else result.canonical_run.seed)},
        ))


def _compute_cell_atom(cfg: dict[str, Any], *, run_layout: run_store.RunLayout,
                       context: Any, k: int, representative: str,
                       inputs_sha: str) -> None:
    """Композит одного представителя и его дневной RankIC поверх готового membership."""
    name = run_layout.algorithm
    run_id = run_layout.run_id
    partition_atom = run_store.atom_name(run_store.PARTITION_KIND, algorithm=name, k=k)
    membership = run_store.read_atom_frame(run_layout, partition_atom, "cluster_membership")
    if membership is None:
        raise OrchestratorError(
            f"{partition_atom}: нет cluster_membership, клетку S7 считать не из чего"
        )
    cell = evaluate_cell(context, membership, algorithm=name, k=int(k),
                         representative=representative)
    membership_path = paths.rel(run_layout.root / "cluster_membership.parquet")
    daily_path = paths.rel(run_layout.root / "rankic_daily.parquet")
    row = cell.rankic_metrics_row(run_id=run_id, membership_path=membership_path,
                                  rankic_daily_path=daily_path)
    atom = run_store.atom_name(run_store.CELL_KIND, algorithm=name, k=k,
                               representative=representative)
    with run_store.new_atom(run_layout, atom) as draft:
        draft.write_parquet(cfg, "rankic_metrics", _frame(cfg, "rankic_metrics", [row]))
        draft.write_parquet(cfg, "rankic_daily",
                            _ordered_frame(cfg, "rankic_daily", cell.rankic.daily))
        draft.publish(run_store.atom_payload(
            kind=run_store.CELL_KIND, run_id=run_id, algorithm=name, k=int(k),
            representative=representative, state=cell.state,
            status=str(cell.rankic.status), na_reason=str(cell.rankic.na_reason or ""),
            inputs_fingerprint_sha=inputs_sha,
            extra={"composite_score_sha256": cell.composite_score_sha256,
                   "n_bars_rankic": int(cell.rankic.n_bars_rankic)},
        ))


def _write_blocked_cell_atom(cfg: dict[str, Any], *, run_layout: run_store.RunLayout,
                             k: int, representative: str, inputs_sha: str,
                             na_reason: str) -> None:
    """Заблокированная клетка остаётся видимой строкой с причиной, а не пропуском."""
    name = run_layout.algorithm
    row = blocked_rankic_row(cfg, run_id=run_layout.run_id, algorithm=name,
                             representative=representative, k=int(k), na_reason=na_reason)
    atom = run_store.atom_name(run_store.CELL_KIND, algorithm=name, k=k,
                               representative=representative)
    with run_store.new_atom(run_layout, atom) as draft:
        draft.write_parquet(cfg, "rankic_metrics", _frame(cfg, "rankic_metrics", [row]))
        draft.publish(run_store.atom_payload(
            kind=run_store.CELL_KIND, run_id=run_layout.run_id, algorithm=name,
            k=int(k), representative=representative, state=run_store.BLOCKED,
            status=BLOCKED, na_reason=na_reason, inputs_fingerprint_sha=inputs_sha,
        ))


def _finalize(cfg: dict[str, Any], *, run_layout: run_store.RunLayout,
              manifest_payload: dict[str, Any], planned: Sequence[str],
              inputs_sha: str, checks: Sequence[dict[str, Any]], status: str,
              reason: str, resumed: bool = False,
              computed_partitions: Sequence[str] = (),
              reused_partitions: Sequence[str] = (),
              computed_cells: Sequence[str] = (),
              reused_cells: Sequence[str] = ()) -> RunOutcome:
    """Собрать таблицы, дописать манифест и отчёт проверок, вернуть итог."""
    files = run_store.assemble(cfg, run_layout, inputs_sha=inputs_sha)
    states = run_store.cell_states(run_layout, planned, inputs_sha=inputs_sha)
    complete = tuple(cell for cell, item in states.items()
                     if item["state"] == run_store.RANKIC_COMPLETE)
    blocked = tuple(cell for cell, item in states.items()
                    if item["state"] == run_store.BLOCKED)
    pending = tuple(cell for cell, item in states.items()
                    if item["state"] not in (run_store.RANKIC_COMPLETE, run_store.BLOCKED))

    if status not in (INTERRUPTED, BLOCKED):
        status = _worst([str(item.get("status", PASS)) for item in checks])
        if blocked:
            status = BLOCKED
        if pending:
            status = _worst([status, WARN])

    partition_atoms = [item["name"] for item in
                       run_store.ready_atoms(run_layout, inputs_sha=inputs_sha,
                                             kind=run_store.PARTITION_KIND)]
    cell_atoms = [item["name"] for item in
                  run_store.ready_atoms(run_layout, inputs_sha=inputs_sha,
                                        kind=run_store.CELL_KIND)]
    payload = dict(manifest_payload)
    payload["cells"] = {"planned": list(planned), "done": list(complete),
                        "skipped": list(blocked)}
    payload["checks"] = list(checks)
    payload["finished_utc"] = manifest_mod.stamp()
    payload["outputs"] = {"run_dir": paths.rel(run_layout.root),
                          "files": sorted(paths.rel(path) for path in files.values())}
    payload["s9"] = dict(payload["s9"])
    payload["s9"].update({
        "status": status,
        "last_error": reason or None,
        "atoms": {"partition": partition_atoms, "cell": cell_atoms},
        "counts": {"planned": len(planned), run_store.RANKIC_COMPLETE: len(complete),
                   run_store.BLOCKED: len(blocked), "pending": len(pending)},
    })
    payload["stage"] = "complete" if not pending and status != INTERRUPTED else "skeleton"
    if payload["stage"] == "complete" and not payload["checks"]:
        # схема требует хотя бы одну запись у завершённого прогона
        payload["stage"] = "skeleton"
    run_store.write_manifest(run_layout, payload)
    run_store.write_checks_report(cfg, run_layout, status=status, checks=checks)
    run_store.append_log(
        run_layout,
        f"итог: status={status} rankic_complete={len(complete)} blocked={len(blocked)} "
        f"pending={len(pending)}",
    )
    return RunOutcome(
        status=status, reason=reason, run_id=run_layout.run_id,
        run_dir=paths.rel(run_layout.root), resumed=resumed, planned=tuple(planned),
        rankic_complete=complete, blocked=blocked, pending=pending,
        computed_partitions=tuple(computed_partitions),
        reused_partitions=tuple(reused_partitions),
        computed_cells=tuple(computed_cells), reused_cells=tuple(reused_cells),
        checks=tuple(checks),
        files={key: paths.rel(path) for key, path in files.items()},
    )
