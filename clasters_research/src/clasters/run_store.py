"""Хранилище прогона S9: run_id, атомы, locks и сборка таблиц одного алгоритма.

Назначение: единственная точка, которая заводит каталог прогона, публикует атомы
            атомарно, проверяет их при возобновлении и пересобирает из них
            замороженные таблицы алгоритма.
Входы:      config.json и каталог clasters_research/artifacts/runs/.
Выходы:     run_manifest.json, checks_report.json, атомы и таблицы прогона.
План:       clasters_research/AGENT_PLAN.md, §5.9, §6, §7.3 (сессия S9) и §8.

Модуль намеренно не импортирует numpy, pandas и parquet на верхнем уровне: команда
`status` обязана читать только манифесты и `atom.json`, ничего не вычисляя и не
загружая тяжёлые библиотеки (§6). Записи идут через `paths.guard_write`, поэтому ни
один путь не может уехать за пределы `clasters_research/`.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence

from . import config as config_mod
from . import formats, grid, paths

#: версия формата атома; несовпадение делает атом непригодным для resume
ATOM_VERSION = 1

PARTITION_KIND = "partition"
CELL_KIND = "cell"
ATOM_KINDS = (PARTITION_KIND, CELL_KIND)

#: состояния атомов; `rankic_complete` и `blocked` обязаны совпадать с
#: config.execution_scope.cell_states, `partition_complete` относится только к
#: разбиению и в число состояний клетки не входит
PARTITION_COMPLETE = "partition_complete"
RANKIC_COMPLETE = "rankic_complete"
BLOCKED = "blocked"

#: фрагменты, из которых собираются таблицы прогона (§8)
PARTITION_PARTS = ("partition_runs", "partition_labels", "gmm_posteriors",
                   "partition_metrics", "ari_repeats", "cluster_membership")
CELL_PARTS = ("rankic_metrics", "rankic_daily")

#: расширение таблицы прогона; внутри атома всё лежит в parquet, чтобы при сборке
#: не терялись nullable-типы (`seed`) и точные float64
RUN_TABLE_SUFFIX = {
    "partition_runs": ".csv",
    "partition_labels": ".parquet",
    "gmm_posteriors": ".parquet",
    "partition_metrics": ".csv",
    "ari_repeats": ".csv",
    "cluster_membership": ".parquet",
    "rankic_metrics": ".csv",
    "rankic_daily": ".parquet",
}

#: порядок строк собранной таблицы; K всегда по возрастанию, как в partition_io
ASSEMBLY_SORT = {
    "partition_runs": ("k", "seed"),
    "partition_labels": ("k", "seed", "fid"),
    "gmm_posteriors": ("k", "seed", "cluster_id", "fid"),
    "partition_metrics": ("k",),
    "ari_repeats": ("k", "ari_family", "repeat_index"),
    "cluster_membership": ("k", "cluster_id", "fid"),
    "rankic_metrics": ("k", "representative"),
    "rankic_daily": ("config_id", "begin"),
}

RUN_ID_RE = re.compile(r"^[0-9]{8}T[0-9]{6}Z__cfg[0-9a-f]{8}$")
TMP_PREFIX = ".tmp__"
CORRUPT_PREFIX = ".corrupt__"


class RunStoreError(RuntimeError):
    """Каталог прогона, атом или lock противоречат контракту S9."""


class LockHeldError(RunStoreError):
    """Каталог алгоритма уже занят другим процессом."""


# ---------------------------------------------------------------------------
# отпечатки
# ---------------------------------------------------------------------------

def json_default(value: Any) -> Any:
    """Сериализовать то, что json не умеет сам, не теряя числовой точности.

    В диагностику методов попадают скаляры numpy: `.item()` возвращает обычный
    Python-float, поэтому в манифесте остаётся полное значение, а не его строка.
    """
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            return value.item()
        except (AttributeError, ValueError, TypeError):
            pass
    if isinstance(value, (set, frozenset, tuple)):
        return list(value)
    return str(value)


def _dumps(payload: Any) -> str:
    """Единый формат JSON-файлов прогона: UTF-8, отступ 1, порядок ключей автора."""
    return json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=False,
                      default=json_default) + "\n"


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sha256_json(payload: Any) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(raw)


def sha256_file(path: str | os.PathLike[str]) -> str:
    """sha256 файла блоками: атомы проверяются без загрузки в память целиком."""
    digest = hashlib.sha256()
    with paths.guard_read(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inputs_fingerprint(*, config_sha256: str, geometry_cache_key: str,
                       geometry_sha256: str, ari_cache_key: str, ari_sha256: str,
                       library_fingerprint: str, strong_fids_sha256: str,
                       fit_dates_sha256: str) -> str:
    """Отпечаток всего, что обязано совпасть, чтобы атом можно было доиграть.

    Сюда входят только вещи, способные изменить числа: SHA конфигурации, ключи и
    содержимое обоих кэшей, отпечаток библиотеки факторов, состав strong и точные
    даты FIT. Версия окружения уже учтена в ключе geometry-кэша (`cache.cache_key`).
    """
    return _sha256_json({
        "fingerprint_version": 1,
        "atom_version": ATOM_VERSION,
        "config_sha256": str(config_sha256),
        "geometry_cache_key": str(geometry_cache_key),
        "geometry_sha256": str(geometry_sha256),
        "ari_data_cache_key": str(ari_cache_key),
        "ari_data_sha256": str(ari_sha256),
        "library_fingerprint": str(library_fingerprint),
        "strong_fids_sha256": str(strong_fids_sha256),
        "fit_dates_sha256": str(fit_dates_sha256),
    })


def selection_fingerprint(algorithm: str, cell_ids: Sequence[str]) -> str:
    """Отпечаток точного набора запрошенных клеток: сужение запроса — новый прогон."""
    return _sha256_json({"algorithm": str(algorithm),
                         "cells": sorted(str(value) for value in cell_ids)})


# ---------------------------------------------------------------------------
# имена атомов и раскладка прогона
# ---------------------------------------------------------------------------

def atom_name(kind: str, *, algorithm: str, k: int,
              representative: str | None = None) -> str:
    """`partition__average__K30` либо `cell__average__medoid__K30`."""
    if kind == PARTITION_KIND:
        if representative is not None:
            raise RunStoreError("partition-атом не имеет представителя")
        return f"{PARTITION_KIND}__{algorithm}__K{int(k)}"
    if kind == CELL_KIND:
        if not representative:
            raise RunStoreError("cell-атом обязан назвать представителя")
        return f"{CELL_KIND}__{algorithm}__{representative}__K{int(k)}"
    raise RunStoreError(f"неизвестный вид атома {kind!r}; известны {ATOM_KINDS}")


def parse_atom_name(name: str) -> dict[str, Any]:
    """Разобрать имя атома обратно в оси; ValueError при неверном формате."""
    parts = str(name).split("__")
    if len(parts) == 3 and parts[0] == PARTITION_KIND and parts[2].startswith("K"):
        return {"kind": PARTITION_KIND, "algorithm": parts[1],
                "representative": None, "k": int(parts[2][1:])}
    if len(parts) == 4 and parts[0] == CELL_KIND and parts[3].startswith("K"):
        return {"kind": CELL_KIND, "algorithm": parts[1],
                "representative": parts[2], "k": int(parts[3][1:])}
    raise ValueError(f"не имя атома S9: {name!r}")


@dataclass(frozen=True)
class RunLayout:
    """Все пути одного `(run_id, algorithm)`; каталоги создаются отдельно."""

    run_id: str
    algorithm: str
    root: Path
    atoms: Path
    manifest: Path
    checks: Path
    log: Path
    lock: Path


def layout(run_id: str, algorithm: str) -> RunLayout:
    """Раскладка каталога прогона; путь проверяется guard_write."""
    if not RUN_ID_RE.match(str(run_id)):
        raise RunStoreError(f"некорректный run_id: {run_id!r}")
    root = paths.run_dir(run_id, algorithm)
    return RunLayout(
        run_id=str(run_id), algorithm=str(algorithm), root=root,
        atoms=paths.guard_write(root / "atoms"),
        manifest=paths.guard_write(root / "run_manifest.json"),
        checks=paths.guard_write(root / "checks_report.json"),
        log=paths.guard_write(root / "run.log"),
        lock=paths.lock_path(run_id, algorithm),
    )


def ensure_layout(run_layout: RunLayout) -> RunLayout:
    """Создать каталог прогона и подкаталог атомов."""
    paths.ensure_dir(run_layout.root)
    paths.ensure_dir(run_layout.atoms)
    return run_layout


# ---------------------------------------------------------------------------
# чтение атомов
# ---------------------------------------------------------------------------

def atom_dir(run_layout: RunLayout, name: str) -> Path:
    """Каталог опубликованного атома."""
    return paths.guard_write(run_layout.atoms / str(name))


def read_atom(run_layout: RunLayout, name: str) -> dict[str, Any] | None:
    """Прочитать `atom.json`; None, если атома нет или он нечитаем."""
    path = atom_dir(run_layout, name) / "atom.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def atom_state(run_layout: RunLayout, name: str, *,
               inputs_sha: str | None = None) -> dict[str, Any]:
    """Состояние атома: готов ли он и почему нет.

    Повреждённый атом никогда не считается готовым (§7.3, S9): недостающий файл,
    несовпавший sha256, чужой отпечаток входов или другая версия формата дают
    `ready=False` с явной причиной, а не молчаливое переиспользование.
    """
    directory = atom_dir(run_layout, name)
    out: dict[str, Any] = {"name": str(name), "ready": False, "reason": "missing",
                           "atom": None, "path": paths.rel(directory)}
    if not directory.is_dir():
        return out
    payload = read_atom(run_layout, name)
    if payload is None:
        out["reason"] = "unreadable_atom_json"
        return out
    out["atom"] = payload
    try:
        version = int(payload.get("atom_version", -1))
    except (TypeError, ValueError):
        version = -1
    if version != ATOM_VERSION:
        out["reason"] = "atom_version_mismatch"
        return out
    if payload.get("name") != str(name):
        out["reason"] = "name_mismatch"
        return out
    if payload.get("state") not in (PARTITION_COMPLETE, RANKIC_COMPLETE, BLOCKED):
        out["reason"] = "unknown_state"
        return out
    if inputs_sha is not None and payload.get("inputs_fingerprint") != inputs_sha:
        out["reason"] = "fingerprint_mismatch"
        return out
    files = payload.get("files")
    if not isinstance(files, dict):
        out["reason"] = "files_missing"
        return out
    for filename, meta in sorted(files.items()):
        target = paths.guard_write(directory / str(filename))
        if not target.is_file():
            out["reason"] = f"file_missing:{filename}"
            return out
        try:
            actual = sha256_file(target)
        except OSError:
            out["reason"] = f"file_unreadable:{filename}"
            return out
        if actual != meta.get("sha256"):
            out["reason"] = f"sha256_mismatch:{filename}"
            return out
    out["ready"] = True
    out["reason"] = ""
    return out


def read_atom_frame(run_layout: RunLayout, name: str, part: str):
    """Прочитать фрагмент таблицы атома; None, если этой части в атоме нет."""
    import pandas as pd  # noqa: PLC0415

    path = atom_dir(run_layout, name) / f"{part}.parquet"
    if not path.is_file():
        return None
    return pd.read_parquet(paths.guard_read(path))


def read_atom_arrays(run_layout: RunLayout, name: str, part: str = "labels"):
    """Прочитать NPZ атома без pickle; None, если файла нет."""
    import numpy as np  # noqa: PLC0415

    path = atom_dir(run_layout, name) / f"{part}.npz"
    if not path.is_file():
        return None
    with np.load(paths.guard_read(path), allow_pickle=False) as archive:
        return {key: np.asarray(archive[key]).copy() for key in archive.files}


# ---------------------------------------------------------------------------
# публикация атома
# ---------------------------------------------------------------------------

@dataclass
class AtomDraft:
    """Черновик атома: пишется во временный каталог и публикуется одним rename.

    До `publish` каталога с финальным именем не существует, поэтому падение,
    прерывание или убитый процесс не могут оставить «готовый» атом.
    """

    run_layout: RunLayout
    name: str
    tmp: Path
    written: list[str] = field(default_factory=list)
    published: bool = False

    def path(self, filename: str) -> Path:
        return paths.guard_write(self.tmp / str(filename))

    def write_parquet(self, cfg: dict[str, Any], part: str, frame,
                      *, table: str | None = None) -> Path:
        """Записать фрагмент таблицы, сверив состав колонок с замороженным."""
        from . import partition_io  # noqa: PLC0415

        errors = formats.check_columns(cfg, table or part, list(frame.columns))
        if errors:
            raise RunStoreError("; ".join(errors))
        target = partition_io.write_parquet(cfg, frame, self.path(f"{part}.parquet"))
        self.written.append(target.name)
        return target

    def write_arrays(self, part: str, **arrays) -> Path:
        """Записать NPZ атома (labels канонического разбиения и порядок fid)."""
        import numpy as np  # noqa: PLC0415

        def writer(handle) -> None:
            np.savez(handle, **arrays)

        target = paths.atomic_write_with(self.path(f"{part}.npz"), writer)
        self.written.append(target.name)
        return target

    def publish(self, payload: dict[str, Any]) -> Path:
        """Дописать `atom.json` с хешами и атомарно переименовать каталог."""
        files: dict[str, Any] = {}
        for filename in sorted(set(self.written)):
            target = self.path(filename)
            files[filename] = {"sha256": sha256_file(target),
                               "bytes": int(target.stat().st_size)}
        body = dict(payload)
        body.update({"atom_version": ATOM_VERSION, "name": self.name, "files": files})
        paths.atomic_write_text(self.path("atom.json"), _dumps(body))

        final = atom_dir(self.run_layout, self.name)
        if final.exists():
            # сюда попадает только атом, который уже признан невалидным: переносим
            # его в сторону, чтобы улика осталась, а публикация была атомарной
            aside = paths.guard_write(
                self.run_layout.atoms / f"{CORRUPT_PREFIX}{self.name}__{uuid.uuid4().hex[:8]}"
            )
            os.replace(final, aside)
        os.replace(self.tmp, final)
        self.published = True
        return final

    def abort(self) -> None:
        """Убрать временный каталог; опубликованные атомы не трогаются."""
        if not self.published:
            shutil.rmtree(self.tmp, ignore_errors=True)

    def __enter__(self) -> "AtomDraft":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.abort()
        return False


def new_atom(run_layout: RunLayout, name: str) -> AtomDraft:
    """Создать черновик атома во временном каталоге внутри `atoms/`."""
    ensure_layout(run_layout)
    tmp = paths.guard_write(
        run_layout.atoms / f"{TMP_PREFIX}{name}__{os.getpid()}__{uuid.uuid4().hex[:8]}"
    )
    paths.ensure_dir(tmp)
    return AtomDraft(run_layout=run_layout, name=str(name), tmp=tmp)


def atom_payload(*, kind: str, run_id: str, algorithm: str, k: int,
                 representative: str | None, state: str, status: str,
                 na_reason: str, inputs_fingerprint_sha: str,
                 checks: Sequence[dict[str, Any]] | None = None,
                 created_utc: str | None = None,
                 extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """Собрать тело `atom.json` в едином порядке полей."""
    from . import manifest as manifest_mod  # noqa: PLC0415

    body: dict[str, Any] = {
        "kind": str(kind),
        "run_id": str(run_id),
        "algorithm": str(algorithm),
        "k": int(k),
        "representative": representative,
        "partition_id": grid.partition_id(algorithm, int(k)),
        "config_id": (None if representative is None
                      else grid.config_id(algorithm, representative, int(k))),
        "state": str(state),
        "status": str(status),
        "na_reason": str(na_reason),
        "inputs_fingerprint": str(inputs_fingerprint_sha),
        "created_utc": created_utc or manifest_mod.stamp(),
        "checks": list(checks or []),
    }
    body.update(extra or {})
    return body


# ---------------------------------------------------------------------------
# сборка таблиц прогона из атомов
# ---------------------------------------------------------------------------

def ready_atoms(run_layout: RunLayout, *, inputs_sha: str | None = None,
                kind: str | None = None) -> list[dict[str, Any]]:
    """Все опубликованные и валидные атомы прогона в порядке (K, имя)."""
    if not run_layout.atoms.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for entry in sorted(run_layout.atoms.iterdir(), key=lambda item: item.name):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        try:
            parsed = parse_atom_name(entry.name)
        except ValueError:
            continue
        if kind is not None and parsed["kind"] != kind:
            continue
        state = atom_state(run_layout, entry.name, inputs_sha=inputs_sha)
        if state["ready"]:
            out.append(state)
    return sorted(out, key=lambda item: (int(item["atom"]["k"]), item["name"]))


def assemble(cfg: dict[str, Any], run_layout: RunLayout, *,
             inputs_sha: str | None = None) -> dict[str, Path]:
    """Пересобрать таблицы прогона из готовых атомов и заменить их атомарно.

    Сборка идёт только из опубликованных атомов, поэтому частично посчитанный
    прогон даёт частичные, но всегда согласованные таблицы.
    """
    import pandas as pd  # noqa: PLC0415

    from . import partition_io  # noqa: PLC0415

    atoms = ready_atoms(run_layout, inputs_sha=inputs_sha)
    fragments: dict[str, list[Any]] = {}
    for state in atoms:
        parts = PARTITION_PARTS if state["atom"]["kind"] == PARTITION_KIND else CELL_PARTS
        for part in parts:
            frame = read_atom_frame(run_layout, state["name"], part)
            if frame is None or frame.empty:
                continue
            fragments.setdefault(part, []).append(frame)

    written: dict[str, Path] = {}
    for part, frames in sorted(fragments.items()):
        frame = pd.concat(frames, ignore_index=True)
        columns = formats.columns(cfg, part)
        errors = formats.check_columns(cfg, part, list(frame.columns))
        if errors:
            raise RunStoreError("; ".join(errors))
        by = [column for column in ASSEMBLY_SORT[part] if column in frame.columns]
        if by:
            frame = frame.sort_values(by, kind="stable", na_position="first")
        frame = frame.reset_index(drop=True)[columns]
        target = paths.guard_write(run_layout.root / f"{part}{RUN_TABLE_SUFFIX[part]}")
        if RUN_TABLE_SUFFIX[part] == ".csv":
            written[part] = partition_io.write_csv(cfg, frame, target)
        else:
            written[part] = partition_io.write_parquet(cfg, frame, target)
    return written


# ---------------------------------------------------------------------------
# манифест прогона и отчёт проверок
# ---------------------------------------------------------------------------

def read_manifest(run_layout: RunLayout) -> dict[str, Any] | None:
    """Прочитать `run_manifest.json`; None, если его нет или он нечитаем."""
    if not run_layout.manifest.is_file():
        return None
    try:
        return json.loads(run_layout.manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_manifest(run_layout: RunLayout, payload: dict[str, Any]) -> Path:
    """Атомарно записать манифест прогона после проверки схемы."""
    errors = config_mod.validate_manifest(payload)
    if errors:
        raise RunStoreError("run_manifest invalid: " + "; ".join(errors))
    return paths.atomic_write_text(run_layout.manifest, _dumps(payload))


def write_checks_report(cfg: dict[str, Any], run_layout: RunLayout, *, status: str,
                        checks: Sequence[dict[str, Any]]) -> Path:
    """Записать `checks_report.json`; имя каждой проверки обязано быть в config.checks."""
    unknown = sorted({str(item["name"]) for item in checks} - set(cfg["checks"]))
    if unknown:
        raise RunStoreError(f"checks_report содержит незарегистрированные проверки: {unknown}")
    payload = {
        "schema_version": "1.0.0",
        "research_id": cfg["research_id"],
        "run_id": run_layout.run_id,
        "algorithm": run_layout.algorithm,
        "status": str(status),
        "checks": list(checks),
    }
    return paths.atomic_write_text(run_layout.checks, _dumps(payload))


def append_log(run_layout: RunLayout, message: str) -> None:
    """Дописать строку в `run.log` прогона; лог не является источником истины."""
    from . import manifest as manifest_mod  # noqa: PLC0415

    ensure_layout(run_layout)
    target = paths.guard_write(run_layout.log)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(f"{manifest_mod.stamp()} {message}\n")


# ---------------------------------------------------------------------------
# поиск прогона для resume
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ResumeDecision:
    """Что делать с повтором команды: новый прогон, resume или BLOCKED."""

    action: str  # "new" | "resume" | "blocked"
    run_id: str | None
    reason: str
    manifest: dict[str, Any] | None = None


def iter_runs(algorithm: str) -> list[tuple[str, dict[str, Any]]]:
    """Все прогоны алгоритма с читаемым манифестом, новые первыми."""
    if not paths.RUNS_DIR.is_dir():
        return []
    out: list[tuple[str, dict[str, Any]]] = []
    for entry in sorted(paths.RUNS_DIR.iterdir(), key=lambda item: item.name, reverse=True):
        if not entry.is_dir() or not RUN_ID_RE.match(entry.name):
            continue
        if not (entry / algorithm).is_dir():
            continue
        payload = read_manifest(layout(entry.name, algorithm))
        if payload is None:
            continue
        out.append((entry.name, payload))
    return out


def find_resumable(algorithm: str, *, selection_sha: str,
                   inputs_sha: str) -> ResumeDecision:
    """Найти последний прогон того же алгоритма и того же набора клеток.

    Несовместимый отпечаток входов даёт BLOCKED, а не молчаливый пересчёт: решение,
    считать ли заново, принимает пользователь через `--force` (§6, force_policy).
    """
    for run_id, payload in iter_runs(algorithm):
        s9 = payload.get("s9") or {}
        if payload.get("mode") != "run" or payload.get("algorithm") != algorithm:
            continue
        if s9.get("selection_fingerprint") != selection_sha:
            continue
        if s9.get("inputs_fingerprint") != inputs_sha:
            return ResumeDecision("blocked", run_id, "fingerprint_mismatch", payload)
        return ResumeDecision("resume", run_id, "compatible_run", payload)
    return ResumeDecision("new", None, "no_compatible_run")


# ---------------------------------------------------------------------------
# lock алгоритма
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LockHandle:
    """Владение lock-файлом: снимается только тем, кто его взял."""

    path: Path
    token: str


def read_lock(run_layout: RunLayout) -> dict[str, Any] | None:
    """Содержимое lock-файла; None, если lock не взят."""
    if not run_layout.lock.is_file():
        return None
    try:
        return json.loads(run_layout.lock.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"malformed": True}


def lock_is_stale(info: dict[str, Any] | None) -> bool | None:
    """True — процесс мёртв, False — жив, None — судить нельзя (другой host).

    Устаревший lock показывается в `status`, но автоматически не удаляется:
    решение снять его принимает пользователь (§7.3, S9).
    """
    if not info or info.get("malformed"):
        return None
    if str(info.get("host") or "") != socket.gethostname():
        return None
    pid = info.get("pid")
    if not isinstance(pid, int):
        return None
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    except OSError:
        return None
    return False


def acquire_lock(run_layout: RunLayout, *, command: str) -> LockHandle:
    """Взять эксклюзивный lock каталога алгоритма или сообщить, кто его держит."""
    from . import manifest as manifest_mod  # noqa: PLC0415

    ensure_layout(run_layout)
    token = uuid.uuid4().hex
    body = {
        "token": token,
        "pid": os.getpid(),
        "host": socket.gethostname(),
        "tmux_session": os.environ.get("TMUX_SESSION") or os.environ.get("TMUX_PANE"),
        "started_utc": manifest_mod.stamp(),
        "command": str(command),
        "run_id": run_layout.run_id,
        "algorithm": run_layout.algorithm,
    }
    target = paths.guard_write(run_layout.lock)
    try:
        handle = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError as exc:
        info = read_lock(run_layout) or {}
        raise LockHeldError(
            f"lock_held: {paths.rel(target)} занят pid={info.get('pid')} "
            f"host={info.get('host')} с {info.get('started_utc')}"
        ) from exc
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        stream.write(json.dumps(body, ensure_ascii=False, indent=1) + "\n")
    return LockHandle(path=target, token=token)


def release_lock(handle: LockHandle | None) -> None:
    """Снять только свой lock; чужой или уже снятый не трогается."""
    if handle is None or not handle.path.is_file():
        return
    try:
        info = json.loads(handle.path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        info = {}
    if info.get("token") != handle.token:
        return
    try:
        handle.path.unlink()
    except OSError:
        pass


# ---------------------------------------------------------------------------
# состояние прогона для команды status
# ---------------------------------------------------------------------------

def cell_states(run_layout: RunLayout, planned: Iterable[str], *,
                inputs_sha: str | None = None) -> dict[str, dict[str, Any]]:
    """Состояние каждой запланированной клетки только по метаданным атомов."""
    out: dict[str, dict[str, Any]] = {}
    for config_id in planned:
        axes = grid.parse_config_id(config_id)
        name = atom_name(CELL_KIND, algorithm=axes["algorithm"], k=axes["k"],
                         representative=axes["representative"])
        state = atom_state(run_layout, name, inputs_sha=inputs_sha)
        payload = state["atom"] or {}
        out[config_id] = {
            "atom": name,
            "state": payload.get("state") if state["ready"] else "pending",
            "status": payload.get("status") if state["ready"] else None,
            "na_reason": payload.get("na_reason") if state["ready"] else "",
            "ready": bool(state["ready"]),
            "reason": state["reason"],
        }
    return out


def run_status(run_layout: RunLayout, *, inputs_sha: str | None = None) -> dict[str, Any]:
    """Сводка одного прогона: planned/rankic_complete/blocked/pending, lock, ошибка."""
    payload = read_manifest(run_layout)
    if payload is None:
        return {"run_id": run_layout.run_id, "algorithm": run_layout.algorithm,
                "found": False}
    s9 = payload.get("s9") or {}
    planned = list((payload.get("cells") or {}).get("planned") or [])
    states = cell_states(run_layout, planned, inputs_sha=inputs_sha)
    counts = {"planned": len(planned), RANKIC_COMPLETE: 0, BLOCKED: 0, "pending": 0}
    for item in states.values():
        if item["state"] == RANKIC_COMPLETE:
            counts[RANKIC_COMPLETE] += 1
        elif item["state"] == BLOCKED:
            counts[BLOCKED] += 1
        else:
            counts["pending"] += 1
    lock_info = read_lock(run_layout)
    partitions_ready = [state["atom"]["partition_id"]
                        for state in ready_atoms(run_layout, inputs_sha=inputs_sha,
                                                 kind=PARTITION_KIND)]
    return {
        "run_id": run_layout.run_id,
        "algorithm": run_layout.algorithm,
        "found": True,
        "stage": payload.get("stage"),
        "mode": payload.get("mode"),
        "created_utc": payload.get("created_utc"),
        "finished_utc": payload.get("finished_utc"),
        "run_status": s9.get("status"),
        "inputs_fingerprint": s9.get("inputs_fingerprint"),
        "selection_fingerprint": s9.get("selection_fingerprint"),
        "last_error": s9.get("last_error"),
        "counts": counts,
        "cells": states,
        "partitions_ready": partitions_ready,
        "lock": None if lock_info is None else {
            "pid": lock_info.get("pid"), "host": lock_info.get("host"),
            "started_utc": lock_info.get("started_utc"),
            "command": lock_info.get("command"),
            "stale": lock_is_stale(lock_info),
        },
        "run_dir": paths.rel(run_layout.root),
    }


def status_report(cfg: dict[str, Any], *, algorithm: str | None = None,
                  run_id: str | None = None) -> dict[str, Any]:
    """Состояние всех подходящих прогонов; parquet при этом не читается."""
    algorithms = ([str(algorithm)] if algorithm
                  else list(cfg["execution_scope"]["enabled_main_algorithms"]))
    runs: list[dict[str, Any]] = []
    for name in algorithms:
        for found_id, _payload in iter_runs(name):
            if run_id is not None and found_id != run_id:
                continue
            runs.append(run_status(layout(found_id, name)))
    return {"research_id": cfg["research_id"],
            "config_sha256": config_mod.sha256(),
            "algorithms": algorithms,
            "runs": runs}
