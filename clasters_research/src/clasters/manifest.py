"""Паспорт прогона: run_id, окружение и заготовка run_manifest.json.

Назначение: собрать всё, что §5.9 требует записать до расчёта, и отдать заготовку
            манифеста, которую вычислительные сессии дозаполняют фактами.
Входы:      config.json, переменные окружения, метаданные установленных пакетов.
Выходы:     словарь манифеста (stage=skeleton), run_id, блок окружения.
План:       clasters_research/AGENT_PLAN.md, §5 (контроли) и §8 (артефакты).
"""
from __future__ import annotations

import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from importlib import metadata
from typing import Any

from . import config as config_mod
from . import grid, paths

TRACKED_PACKAGES = (
    "numpy", "pandas", "scipy", "scikit-learn", "pyarrow", "matplotlib",
    "threadpoolctl", "jsonschema", "pytest", "hdbscan", "scikit-learn-extra",
)


# ---------------------------------------------------------------------------
# окружение
# ---------------------------------------------------------------------------

def library_versions() -> dict[str, str | None]:
    """Версии значимых пакетов; None — пакет не установлен. Импортов пакетов нет."""
    out: dict[str, str | None] = {}
    for name in TRACKED_PACKAGES:
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            out[name] = None
    return out


def thread_env() -> dict[str, str | None]:
    """Фактические значения обязательных переменных потоков (§2.6)."""
    return {var: os.environ.get(var) for var in paths.THREAD_VARS}


def runtime_env_state() -> dict[str, str | None]:
    """Фактические служебные каталоги matplotlib/joblib и флаги python (§2.5)."""
    state = {var: os.environ.get(var) for var in paths.RUNTIME_ENV_DIRS}
    state["PYTHONDONTWRITEBYTECODE"] = os.environ.get("PYTHONDONTWRITEBYTECODE")
    state["PYTHONUNBUFFERED"] = os.environ.get("PYTHONUNBUFFERED")
    return state


def alpha_env_state() -> dict[str, str | None]:
    """Переменные данных, которые читаются на импорте foundation.*."""
    return {"ALPHA_PANEL_DIR": os.environ.get("ALPHA_PANEL_DIR"),
            "ALPHA_PARTITION": os.environ.get("ALPHA_PARTITION")}


def platform_info() -> dict[str, str]:
    """OS, архитектура и интерпретатор — часть требуемой записи §5.9."""
    return {
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "system": platform.system(),
    }


def threadpool_info(*, heavy: bool = False) -> list[dict[str, Any]]:
    """Реальные threadpool-лимиты BLAS/OpenMP.

    Возвращает [] при heavy=False или отсутствии threadpoolctl: функция обязана
    оставаться безопасной для dry-run, который ничего не считает и не грузит BLAS.
    """
    if not heavy:
        return []
    try:
        import threadpoolctl
    except ImportError:
        return []
    return list(threadpoolctl.threadpool_info())


def numpy_build_dependencies(*, heavy: bool = False) -> dict[str, Any]:
    """BLAS/LAPACK, с которыми собран NumPy; дополняет runtime-данные threadpoolctl.

    На macOS Accelerate может не появляться в ``threadpoolctl.threadpool_info()``.
    NumPy 2.x сохраняет build-зависимости в ``numpy.__config__.CONFIG``, поэтому их
    можно честно записать в manifest, не делая численного теста.
    """
    if not heavy:
        return {}
    try:
        import numpy as np
    except ImportError:
        return {}
    build = getattr(np.__config__, "CONFIG", {}).get("Build Dependencies", {})
    return {str(name): dict(value) if isinstance(value, dict) else value
            for name, value in build.items()}


def git_state() -> dict[str, Any]:
    """Ветка, коммит и грязность рабочего дерева (только чтение через git)."""
    def _git(*args: str) -> str | None:
        try:
            done = subprocess.run(("git", *args), cwd=paths.REPO_ROOT,
                                  capture_output=True, text=True, timeout=20, check=False)
        except (OSError, subprocess.SubprocessError):
            return None
        return done.stdout.strip() if done.returncode == 0 else None

    status = _git("status", "--porcelain")
    return {
        "commit": _git("rev-parse", "HEAD"),
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "dirty": None if status is None else bool(status),
    }


def environment_block(*, heavy: bool = False) -> dict[str, Any]:
    """Полный блок environment для манифеста (§5.9)."""
    info = platform_info()
    pools = threadpool_info(heavy=heavy)
    build_dependencies = numpy_build_dependencies(heavy=heavy)
    return {
        "python_version": info["python_version"],
        "python_executable": info["python_executable"],
        "platform": info["platform"],
        "machine": info["machine"],
        "system": info["system"],
        "thread_env": thread_env(),
        "runtime_dirs": runtime_env_state(),
        "alpha_env": alpha_env_state(),
        "library_versions": library_versions(),
        "threadpool_info": pools,
        "numpy_build_dependencies": build_dependencies,
        "blas": ([pool for pool in pools if pool.get("user_api") == "blas"]
                 if heavy else None),
        "git": git_state(),
    }


# ---------------------------------------------------------------------------
# run_id и заготовка манифеста
# ---------------------------------------------------------------------------

def utc_now() -> datetime:
    """Текущее время UTC — единственный источник времени для run_id."""
    return datetime.now(timezone.utc)


def stamp(moment: datetime | None = None) -> str:
    """Метка времени формата 2026-09-03T19:05:00Z."""
    return (moment or utc_now()).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_run_id(config_sha8: str, *, moment: datetime | None = None) -> str:
    """`<UTC>__cfg<8 hex>` из config.formats.run_id_pattern."""
    if len(config_sha8) != 8:
        raise ValueError(f"нужен восьмисимвольный хеш конфигурации, получено {config_sha8!r}")
    return f"{(moment or utc_now()).strftime('%Y%m%dT%H%M%SZ')}__cfg{config_sha8}"


def skeleton(cfg: dict[str, Any], *, run_id: str, algorithm: str, mode: str,
             planned_cells: list[str] | None = None, heavy: bool = False) -> dict[str, Any]:
    """Заготовка run_manifest.json: статические факты без единого расчёта.

    Поля, требующие данных (число факторов, фактические даты, геометрия), остаются
    None и заполняются сессиями S2 и далее вместе со stage='complete'.
    """
    windows = cfg["windows"]
    return {
        "schema_version": cfg["schema_version"],
        "research_id": cfg["research_id"],
        "run_id": run_id,
        "stage": "skeleton",
        "mode": mode,
        "algorithm": algorithm,
        "created_utc": stamp(),
        "finished_utc": None,
        "produced_by": "clasters_research/run.py",
        "config": {"path": "clasters_research/config.json",
                   "sha256": config_mod.sha256(),
                   "schema_version": cfg["schema_version"]},
        "cells": {"planned": planned_cells or [], "done": [], "skipped": []},
        "inputs": {
            "wides_dir": cfg["inputs"]["wides_dir"],
            "wides_checksums_sha256": None,
            "n_factors": None,
            "fids_sha256": None,
            "library_fingerprint": None,
            "factor_stats": cfg["inputs"]["factor_stats"],
            "panel_dir": cfg["inputs"]["panel_dir"],
            "panel_partition": cfg["inputs"]["panel_partition"],
        },
        "windows": {
            "fit": {"start": windows["fit"]["start"], "end": windows["fit"]["end"],
                    "n_bars": None, "first_bar": None, "last_bar": None,
                    "dates_sha256": None},
            "val": {"start": windows["val"]["start"], "end": windows["val"]["end"],
                    "n_book_bars": None, "n_rankic_bars": None,
                    "first_bar": None, "last_bar": None},
            "no_overlap": None,
        },
        "geometry": {
            "corr_symmetric": None, "corr_finite": None, "corr_diag_max_abs_delta": None,
            "embedding_dim": None, "embedding_kept_fraction": None,
            "embedding_negative_mass_fraction": None,
            "embedding_row_norm_min": None, "embedding_row_norm_max": None,
            "spectrum_path": None,
        },
        "seeds": {
            "method_seeds": list(cfg["methods"].get(algorithm, {}).get("seeds", [])),
            "bootstrap": {
                "rankic_ci_seed": cfg["bootstrap"]["rankic_ci"]["seed"],
                "ari_data_seed": cfg["bootstrap"]["ari_data"]["seed"],
                "ari_seed_list": cfg["bootstrap"]["ari_seed"]["seeds"],
            },
        },
        "tolerances": dict(cfg["tolerances"]),
        "book": {
            "name": cfg["book"]["name"],
            "top_k": cfg["book"]["top_k"],
            "n_drop": cfg["book"]["n_drop"],
            "fee_per_side": cfg["book"]["fee_per_side"],
            "beta_window_bars": cfg["book"]["beta_window_bars"],
            "sim_window": list(cfg["book"]["sim_window"]),
        },
        "environment": environment_block(heavy=heavy),
        "outputs": {"run_dir": f"clasters_research/artifacts/runs/{run_id}/{algorithm}",
                    "files": []},
        "checks": [],
    }


def planned_cell_ids(cfg: dict[str, Any], *, algorithm: str, mode: str,
                     k: int | None = None, representative: str | None = None) -> list[str]:
    """Список идентификаторов клеток, которые накроет одна пользовательская команда."""
    if mode == "discover":
        rows = grid.discovery_cells(cfg, algorithm)
        return [row["row_id"] for row in rows if representative in (None, row["representative"])]
    cells = grid.filter_cells(grid.main_cells(cfg), algorithm=algorithm, k=k,
                              representative=representative)
    return [cell["config_id"] for cell in cells]
