"""Границы записи и служебные каталоги исследования кластеризации.

Назначение: единственная точка проверки, что запись идёт внутри clasters_research/,
            и подготовка служебных каталогов matplotlib/joblib внутри разрешённой папки.
Входы:      пути (str | Path), переменные окружения процесса.
Выходы:     проверенные Path, атомарная запись текста и байтов, карта каталогов.
План:       clasters_research/AGENT_PLAN.md, §2 (ограничения) и §8 (артефакты).
"""
from __future__ import annotations

import os
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO

# clasters_research/src/clasters/paths.py -> parents[2] == clasters_research/
RESEARCH_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = RESEARCH_ROOT.parent

PLAN = RESEARCH_ROOT / "AGENT_PLAN.md"
CONFIG = RESEARCH_ROOT / "config.json"
ENV_SH = RESEARCH_ROOT / "env.sh"
RUN_PY = RESEARCH_ROOT / "run.py"
SCHEMA_DIR = RESEARCH_ROOT / "schemas"
SRC_DIR = RESEARCH_ROOT / "src"
TESTS_DIR = RESEARCH_ROOT / "tests"

RUNTIME_DIR = RESEARCH_ROOT / ".runtime"
ARTIFACTS_DIR = RESEARCH_ROOT / "artifacts"
CACHE_DIR = ARTIFACTS_DIR / "cache"
RUNS_DIR = ARTIFACTS_DIR / "runs"
DISCOVERY_DIR = ARTIFACTS_DIR / "discovery"
AGGREGATE_DIR = ARTIFACTS_DIR / "aggregate"
FIGURES_DIR = RESEARCH_ROOT / "figures"
REPORT = RESEARCH_ROOT / "report.md"

# Служебные каталоги сторонних библиотек: без них matplotlib и joblib пишут в $HOME.
RUNTIME_ENV_DIRS: dict[str, Path] = {
    "MPLCONFIGDIR": RUNTIME_DIR / "mpl",
    "JOBLIB_TEMP_FOLDER": RUNTIME_DIR / "joblib",
    "XDG_CACHE_HOME": RUNTIME_DIR / "xdg",
}

THREAD_VARS: tuple[str, ...] = (
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)


class PathGuardError(RuntimeError):
    """Путь записи вне clasters_research/ или путь чтения вне репозитория."""


def _absolute(path: str | os.PathLike[str]) -> Path:
    """Абсолютный путь без обращения к файловой системе за существованием."""
    p = Path(path).expanduser()
    if not p.is_absolute():
        p = Path.cwd() / p
    # resolve(strict=False) раскрывает симлинки во всех существующих компонентах,
    # поэтому подмена каталога симлинком наружу не проходит проверку ниже.
    return p.resolve()


def is_inside(path: str | os.PathLike[str], root: Path) -> bool:
    """Лежит ли путь внутри корня (сам корень считается внутренним)."""
    return _absolute(path).is_relative_to(root)


def guard_write(path: str | os.PathLike[str]) -> Path:
    """Проверить путь записи (§2.3, §2.4) и вернуть его абсолютную форму."""
    resolved = _absolute(path)
    if not resolved.is_relative_to(RESEARCH_ROOT):
        raise PathGuardError(
            f"запись вне clasters_research/ запрещена: {resolved} "
            f"(разрешённый корень {RESEARCH_ROOT})"
        )
    return resolved


def guard_read(path: str | os.PathLike[str]) -> Path:
    """Проверить путь чтения: читать разрешено только внутри репозитория."""
    resolved = _absolute(path)
    if not resolved.is_relative_to(REPO_ROOT):
        raise PathGuardError(f"чтение вне репозитория запрещено: {resolved}")
    return resolved


def repo_input(relative: str) -> Path:
    """Входной файл репозитория по пути из config.json (только чтение)."""
    return guard_read(REPO_ROOT / relative)


def rel(path: str | os.PathLike[str]) -> str:
    """Путь относительно корня репозитория — для печати и манифеста."""
    resolved = _absolute(path)
    try:
        return str(resolved.relative_to(REPO_ROOT))
    except ValueError:
        return str(resolved)


def ensure_dir(path: str | os.PathLike[str]) -> Path:
    """Создать каталог внутри разрешённого корня."""
    target = guard_write(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def atomic_write_bytes(path: str | os.PathLike[str], data: bytes) -> Path:
    """Атомарная запись байтов: временный файл рядом плюс os.replace."""
    target = guard_write(path)
    ensure_dir(target.parent)
    tmp = target.with_name(f".{target.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            tmp.unlink()
    return target


def atomic_write_text(path: str | os.PathLike[str], text: str, *,
                      encoding: str = "utf-8") -> Path:
    """Атомарная запись текста в кодировке config.formats.csv/json."""
    return atomic_write_bytes(path, text.encode(encoding))


def atomic_write_with(path: str | os.PathLike[str], writer: Callable[[BinaryIO], None]) -> Path:
    """Атомарно записать бинарный формат через callback, не обходя path guard.

    Нужен для форматов вроде NumPy NPZ, которые пишут в файловый объект. Временный
    файл создаётся рядом с целью, поэтому ``os.replace`` остаётся атомарным.
    """
    target = guard_write(path)
    ensure_dir(target.parent)
    tmp = target.with_name(f".{target.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp")
    try:
        with tmp.open("wb") as handle:
            writer(handle)
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            tmp.unlink()
    return target


def run_dir(run_id: str, algorithm: str) -> Path:
    """Каталог одного алгоритма одного прогона: artifacts/runs/<run_id>/<algorithm>."""
    return guard_write(RUNS_DIR / run_id / algorithm)


def lock_path(run_id: str, algorithm: str) -> Path:
    """Локальный lock алгоритма — параллельные tmux-сессии не делят один CSV."""
    return run_dir(run_id, algorithm) / "lock"


def runtime_env(*, create: bool = False) -> dict[str, str]:
    """Значения служебных переменных окружения; при create=True создаёт каталоги.

    Ничего не выставляет в os.environ: за это отвечает env.sh или явный вызов
    apply_runtime_env в вычислительных сессиях.
    """
    out: dict[str, str] = {}
    for var, directory in RUNTIME_ENV_DIRS.items():
        if create:
            ensure_dir(directory)
        out[var] = str(directory)
    return out


def apply_runtime_env(*, create: bool = True) -> dict[str, str]:
    """Выставить служебные переменные окружения процесса (только внутренние пути)."""
    values = runtime_env(create=create)
    os.environ.update(values)
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    return values


def path_map() -> dict[str, str]:
    """Карта путей исследования для dry-run и манифеста (пути от корня репозитория)."""
    return {
        "repo_root": str(REPO_ROOT),
        "research_root": rel(RESEARCH_ROOT),
        "plan": rel(PLAN),
        "config": rel(CONFIG),
        "env_sh": rel(ENV_SH),
        "schemas": rel(SCHEMA_DIR),
        "src": rel(SRC_DIR),
        "tests": rel(TESTS_DIR),
        "runtime": rel(RUNTIME_DIR),
        "cache": rel(CACHE_DIR),
        "runs": rel(RUNS_DIR),
        "discovery": rel(DISCOVERY_DIR),
        "aggregate": rel(AGGREGATE_DIR),
        "figures": rel(FIGURES_DIR),
        "report": rel(REPORT),
    }
