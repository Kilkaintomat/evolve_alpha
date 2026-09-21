#!/usr/bin/env python3
"""Инвентаризация всех очагов результатов в репозитории.

Скрипт только читает. Ничего не запускает, ничего не меняет, ничего не удаляет.

Две части:

A. Прогоны эволюции — каталоги с ``run_meta.json`` или ``exp_meta.json``.
   Для каждого собирается паспорт (коммит, модель, алгоритм, отпечаток панели),
   срез стадии 2 по каждому варианту гейтов и флаги рисков.

B. Прочие очаги результатов — каталоги вне ``experiments/``, где лежат числа:
   research/, clasters_research/, notebooks/, outputs/, work/, plots_GPT/,
   docs/*_src/gen/ и так далее. Для них — лёгкая карточка: объём, состав,
   дата последнего изменения.

Смысл флагов в части A:

NO_ALL_ELITES     нет ``all_elites/`` — вывод эволюции локально отсутствует,
                  пересчёт стадии 2 невозможен в принципе
DIRTY             прогон шёл на незакоммиченном дереве; ``repo.commit`` не
                  идентифицирует код, которым посчитаны числа
WINDOWS_MISMATCH  ``run_meta.fit_exclude.n_windows`` не совпал с
                  ``stage2_report.geometry.n_blocks`` — паспорт прогона и
                  артефакт отбора описывают разную геометрию
SIGN_THRESHOLD    порог гейта знака (s из k); прогоны с разным s между собой
                  несопоставимы, даже если объявленная alpha одинакова
NO_PROTOCOL       в docs/protocol/ нет документа, упоминающего прогон
STALE_SUMMARY     SUMMARY.md старше отчёта стадии 2 — сводка описывает
                  предыдущий прогон гейтов

Запуск:

    python3 scripts/inventory_experiments.py
    python3 scripts/inventory_experiments.py --out .planning/inventory
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent

# Каталоги, где могут лежать результаты помимо experiments/.
OTHER_ROOTS = [
    "research",
    "clasters_research",
    "deliverables",
    "notebooks",
    "outputs",
    "work",
    "plots_GPT",
    "report 7 сентября",
    "report_pv_src",
    "site",
    "tmp",
]

# Расширения, которые считаем носителями результата.
RESULT_EXT = {".json", ".csv", ".parquet", ".md", ".png", ".pdf", ".ipynb", ".tex", ".jsonl"}

SKIP_DIR_NAMES = {".git", "__pycache__", ".ipynb_checkpoints", ".mypy_cache", ".ruff_cache"}


# --------------------------------------------------------------------------- utils


def jload(path: Path) -> dict[str, Any] | None:
    try:
        with path.open(encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def dig(obj: Any, *keys: str, default: Any = None) -> Any:
    """Пройти по вложенным словарям, вернуть default на первом промахе."""
    cur = obj
    for key in keys:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def mtime(path: Path) -> str:
    try:
        return dt.datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    except OSError:
        return "-"


def du_bytes(path: Path) -> int:
    """Объём каталога. du быстрее обхода на десятках тысяч файлов."""
    try:
        out = subprocess.run(
            ["du", "-sk", str(path)], capture_output=True, text=True, timeout=120
        ).stdout.split()
        return int(out[0]) * 1024
    except Exception:
        return 0


def human(n: int) -> str:
    for unit in ("B", "K", "M", "G"):
        if n < 1024 or unit == "G":
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024.0
    return f"{n:.1f}G"


def count_files(path: Path, limit: int = 200_000) -> tuple[int, dict[str, int]]:
    total = 0
    by_ext: dict[str, int] = {}
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIR_NAMES]
        for name in files:
            total += 1
            ext = os.path.splitext(name)[1].lower()
            if ext in RESULT_EXT:
                by_ext[ext] = by_ext.get(ext, 0) + 1
            if total >= limit:
                return total, by_ext
    return total, by_ext


# ----------------------------------------------------------------- protocol index


def protocol_index() -> dict[str, list[str]]:
    """Карта: упоминание прогона -> файлы в docs/protocol/."""
    index: dict[str, list[str]] = {}
    proto = REPO / "docs" / "protocol"
    if not proto.is_dir():
        return index
    for path in sorted(proto.iterdir()):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for token in set(re.findall(r"\bexp_?(\d{2,4})\b", text)):
            index.setdefault(token, []).append(path.name)
    return index


# -------------------------------------------------------------------- stage 2 slice


def stage2_slices(run_dir: Path) -> list[dict[str, Any]]:
    """Все stage2_report*.json каталога, по одному срезу на файл."""
    slices: list[dict[str, Any]] = []
    for path in sorted(run_dir.glob("stage2_report*.json")):
        report = jload(path)
        if report is None:
            continue
        admitted = report.get("admitted")
        hard = report.get("hard_admitted")
        slices.append(
            {
                "file": path.name,
                "mtime": mtime(path),
                "variant": report.get("gates") or path.stem.replace("stage2_report", "").strip("_") or "base",
                "mode": report.get("mode"),
                "n_blocks": dig(report, "geometry", "n_blocks"),
                "embargo_bars": dig(report, "geometry", "embargo_bars"),
                "span": dig(report, "geometry", "span"),
                "sign_alpha": dig(report, "thresholds", "hole_sign", "alpha"),
                "sign_k": dig(report, "thresholds", "hole_sign", "k"),
                "sign_s": dig(report, "thresholds", "hole_sign", "s"),
                "sign_p": dig(report, "thresholds", "hole_sign", "p_achieved"),
                "candidates": dig(report, "funnel", "all", "candidates"),
                "admitted": len(admitted) if isinstance(admitted, (list, dict)) else admitted,
                "hard_admitted": len(hard) if isinstance(hard, (list, dict)) else hard,
                "pool_pbo": report.get("pool_pbo"),
                "n_corr_clusters": report.get("n_corr_clusters"),
                "selection_span_status": dig(report, "params", "selection_span_status"),
            }
        )
    return slices


# ------------------------------------------------------------------ evolution runs


def scan_run(run_dir: Path, proto: dict[str, list[str]]) -> dict[str, Any]:
    run_meta = jload(run_dir / "run_meta.json") or {}
    exp_meta = jload(run_dir / "exp_meta.json") or {}
    repo_info = run_meta.get("repo") or {}

    # Каждый элит лежит своим подкаталогом: all_elites/<id>/strategy.py
    elites = run_dir / "all_elites"
    n_elites = len(list(elites.glob("*/strategy.py"))) if elites.is_dir() else 0
    if elites.is_dir() and n_elites == 0:
        n_elites = sum(1 for d in elites.iterdir() if d.is_dir())

    slices = stage2_slices(run_dir)
    n_windows = dig(run_meta, "fit_exclude", "n_windows")

    summary = run_dir / "SUMMARY.md"
    best_fitness = None
    if summary.is_file():
        match = re.search(r"best fitness:\s*([\d.+-]+)", summary.read_text(encoding="utf-8", errors="ignore"))
        if match:
            best_fitness = match.group(1)

    exp_num = re.sub(r"\D", "", run_dir.name) or run_dir.name

    record: dict[str, Any] = {
        "name": run_dir.name,
        "path": str(run_dir.relative_to(REPO)),
        "started_at": run_meta.get("started_at") or mtime(run_dir),
        "commit": (repo_info.get("commit") or "")[:8] or None,
        "branch": repo_info.get("branch"),
        "dirty": repo_info.get("dirty"),
        "dirty_files": repo_info.get("dirty_files"),
        "model": run_meta.get("model"),
        "algorithm": run_meta.get("algorithm"),
        "epochs": run_meta.get("epochs"),
        "seed_pool": run_meta.get("seed_pool"),
        "fitness": run_meta.get("fitness"),
        "fitness_book": run_meta.get("fitness_book"),
        "book": run_meta.get("book"),
        "contour": run_meta.get("contour"),
        "panel_dir": run_meta.get("panel_dir") or dig(run_meta, "panel", "dir"),
        "panel_train_sha": (dig(run_meta, "panel", "parts", "train", "sha256") or "")[:8] or None,
        "panel_bars": dig(run_meta, "panel", "parts", "train", "bars"),
        "n_windows_meta": n_windows,
        "embargo_meta": dig(run_meta, "fit_exclude", "embargo_bars"),
        "programs_stored": exp_meta.get("programs_stored"),
        "valid_factors": exp_meta.get("valid_factors"),
        "seeds": exp_meta.get("seeds"),
        "evolved": exp_meta.get("evolved"),
        "best_fitness": best_fitness,
        "n_all_elites": n_elites,
        "size": human(du_bytes(run_dir)),
        "protocol_docs": proto.get(exp_num, []),
        "stage2": slices,
    }

    record["story"] = describe(record)

    # --- замечания
    # Каждое — законченное предложение: что не так и чем это грозит.
    # Код вместо предложения бесполезен: его читает тот, кто его написал.
    notes: list[str] = []

    if not run_meta:
        notes.append(
            "Паспорта прогона нет. Ни параметров, ни даты, ни версии кода — "
            "восстановить, что тут считалось, нечем."
        )

    if n_elites == 0:
        notes.append(
            "Кода факторов на диске нет. Отбор пересчитать нельзя ни за какое время — "
            "пришлось бы заново гонять эволюцию."
        )

    if repo_info.get("dirty"):
        notes.append(
            f"Прогон шёл на несохранённом коде: {repo_info.get('dirty_files')} файлов "
            "отличались от последнего коммита. Какой именно версией посчитаны числа — "
            "установить нельзя."
        )

    blocks = {s["n_blocks"] for s in slices if s["n_blocks"] is not None}
    if n_windows is not None and blocks and n_windows not in blocks:
        got = ", ".join(str(b) for b in sorted(blocks))
        notes.append(
            f"Эволюция училась с {n_windows} вырезанными кусками данных, а отбор проверял {got}. "
            "Раскрой разный: числа отбора относятся не к тому раскрою, на котором учился прогон."
        )

    signs = {(s["sign_k"], s["sign_s"]) for s in slices if s["sign_s"] is not None}
    if len(signs) > 1:
        variants = "; ".join(f"{s} из {k}" for k, s in sorted(signs))
        notes.append(
            f"В каталоге лежат отборы с разной строгостью: {variants} "
            "(фактор проходил, если знак совпал в стольких кусках). "
            "Это разные отборы, их списки факторов между собой не сравнивают."
        )
    elif signs:
        k, s = next(iter(signs))
        notes.append(
            f"Фактор допускался, если знак совпал в {s} кусках из {k}. "
            "С прогоном, где порог другой, числа несравнимы."
        )

    if not proto.get(exp_num):
        notes.append(
            "Нет документа, где заранее записано, что этот прогон проверяет. "
            "Результат можно показать как наблюдение, но не как проверку гипотезы."
        )

    if summary.is_file() and slices:
        newest = max(s["mtime"] for s in slices)
        if mtime(summary) < newest:
            notes.append(
                f"Сводка SUMMARY.md от {mtime(summary)} старше отчёта отбора от {newest}. "
                "В сводке числа предыдущего отбора — цитировать её нельзя."
            )

    record["notes"] = notes
    return record


def describe(rec: dict[str, Any]) -> str:
    """Одно предложение: что это был за прогон. Читается без знания схемы."""
    date = (rec.get("started_at") or "")[:10]
    bits = [f"Прогон {rec['name']}"]
    if date:
        bits.append(f"от {date}")
    if rec.get("epochs") is not None:
        bits.append(f"{rec['epochs']} эпох")
    if rec.get("contour"):
        bits.append(f"контур {rec['contour']}")
    if rec.get("fitness"):
        bits.append(f"фитнес {rec['fitness']}")
    if rec.get("book"):
        bits.append(f"книга {rec['book']}")
    head = ", ".join(bits) + "."

    tail = []
    if rec.get("n_windows_meta"):
        tail.append(f"Из обучающих данных вырезано {rec['n_windows_meta']} кусков")
        if rec.get("embargo_meta") is not None:
            tail.append(f"отступ вокруг каждого {rec['embargo_meta']} баров")
    if rec.get("valid_factors") is not None:
        tail.append(
            f"получилось {rec['valid_factors']} рабочих факторов "
            f"из {rec.get('programs_stored', '?')} попыток"
        )
    if rec.get("n_all_elites"):
        tail.append(f"код {rec['n_all_elites']} факторов лежит на диске")
    return head + (" " + ", ".join(tail) + "." if tail else "")


def find_runs(proto: dict[str, list[str]]) -> list[dict[str, Any]]:
    runs = []
    root = REPO / "experiments"
    if not root.is_dir():
        return runs
    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.name in SKIP_DIR_NAMES:
            continue
        if (child / "run_meta.json").is_file() or (child / "exp_meta.json").is_file():
            runs.append(scan_run(child, proto))
    return runs


# ------------------------------------------------------------------- other results


def scan_other(rel: str) -> list[dict[str, Any]]:
    """Очаги результатов вне experiments/. Глубина 2, чтобы не утонуть."""
    root = REPO / rel
    if not root.is_dir():
        return []

    def card(path: Path) -> dict[str, Any] | None:
        total, by_ext = count_files(path)
        if total == 0:
            return None
        return {
            "path": str(path.relative_to(REPO)),
            "mtime": mtime(path),
            "size": human(du_bytes(path)),
            "files": total,
            "composition": ", ".join(f"{k.lstrip('.')}:{v}" for k, v in sorted(by_ext.items(), key=lambda x: -x[1])[:5]),
            "has_status": any((path / n).is_file() for n in ("STATUS.md", "PLAN.md", "README.md", "SUMMARY.md")),
        }

    subdirs = [d for d in sorted(root.iterdir()) if d.is_dir() and d.name not in SKIP_DIR_NAMES]
    if not subdirs:
        entry = card(root)
        return [entry] if entry else []

    cards = []
    for sub in subdirs:
        entry = card(sub)
        if entry:
            cards.append(entry)
    # файлы, лежащие прямо в корне очага, тоже считаем
    loose = [f for f in root.iterdir() if f.is_file() and f.suffix.lower() in RESULT_EXT]
    if loose:
        cards.append(
            {
                "path": f"{rel}/ (файлы верхнего уровня)",
                "mtime": max(mtime(f) for f in loose),
                "size": human(sum(f.stat().st_size for f in loose)),
                "files": len(loose),
                "composition": ", ".join(
                    f"{ext.lstrip('.')}:{sum(1 for f in loose if f.suffix.lower() == ext)}"
                    for ext in sorted({f.suffix.lower() for f in loose})
                ),
                "has_status": False,
            }
        )
    return cards


def scan_docs_gen() -> list[dict[str, Any]]:
    """Сгенерированные таблицы под docs/*_src/gen/ — числа, попавшие в отчёты."""
    cards = []
    docs = REPO / "docs"
    if not docs.is_dir():
        return cards
    for gen in sorted(docs.glob("*_src/gen")):
        files = [f for f in gen.iterdir() if f.is_file()]
        if not files:
            continue
        cards.append(
            {
                "path": str(gen.relative_to(REPO)),
                "mtime": max(mtime(f) for f in files),
                "size": human(sum(f.stat().st_size for f in files)),
                "files": len(files),
                "composition": ", ".join(
                    f"{ext.lstrip('.')}:{sum(1 for f in files if f.suffix.lower() == ext)}"
                    for ext in sorted({f.suffix.lower() for f in files})
                ),
                "has_status": False,
            }
        )
    return cards


# ------------------------------------------------------------------------ markdown


def md_table(rows: list[list[str]], header: list[str]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    for row in rows:
        out.append("| " + " | ".join("-" if c in (None, "") else str(c) for c in row) + " |")
    return "\n".join(out)


def render(runs: list[dict[str, Any]], others: list[dict[str, Any]]) -> str:
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    parts = [
        f"# Инвентаризация результатов — {now}",
        "",
        "Собрано `scripts/inventory_experiments.py`. Скрипт только читает.",
        "",
        "## A. Прогоны эволюции — паспорт",
        "",
        md_table(
            [
                [
                    r["name"],
                    (r["started_at"] or "")[:10],
                    r["commit"],
                    "грязное" if r["dirty"] else ("чистое" if r["dirty"] is False else "-"),
                    r["dirty_files"],
                    r["contour"],
                    r["fitness"],
                    r["book"],
                    r["epochs"],
                    r["model"],
                    r["panel_train_sha"],
                    r["n_windows_meta"],
                    r["embargo_meta"],
                    r["size"],
                ]
                for r in runs
            ],
            ["прогон", "дата", "коммит", "дерево", "грязных", "контур", "фитнес", "книга",
             "эпох", "модель", "панель", "окон", "эмбарго", "объём"],
        ),
        "",
        "Столбец «панель» — первые 8 символов sha256 от `train.parquet`. Совпадение",
        "означает, что прогоны считались на одних и тех же данных: это единственная",
        "ось сопоставимости, которую можно предъявить без оговорок.",
        "",
        "## B. Прогоны эволюции — стадия 2",
        "",
        md_table(
            [
                [
                    r["name"],
                    s["file"],
                    s["mtime"],
                    s["variant"],
                    s["mode"],
                    s["n_blocks"],
                    f"{s['sign_s']}/{s['sign_k']}" if s["sign_s"] is not None else "-",
                    f"{s['sign_alpha']}" if s["sign_alpha"] is not None else "-",
                    round(s["sign_p"], 4) if isinstance(s["sign_p"], float) else "-",
                    s["candidates"],
                    s["admitted"],
                    round(s["pool_pbo"], 3) if isinstance(s["pool_pbo"], float) else s["pool_pbo"],
                    s["n_corr_clusters"],
                ]
                for r in runs
                for s in r["stage2"]
            ],
            ["прогон", "файл", "изменён", "вариант", "режим", "блоков", "порог s/k",
             "alpha", "p", "кандидатов", "допущено", "PBO", "кластеров"],
        ),
        "",
        "Порог `s/k` — гейт знака. Прогоны с разным `s` между собой несопоставимы,",
        "даже если объявленная `alpha` одинакова. Ставить их числа рядом нельзя.",
        "",
        "## C. Что это были за прогоны и что с ними не так",
        "",
    ]

    for r in runs:
        parts.append(f"### {r['name']}")
        parts.append("")
        parts.append(r["story"])
        parts.append("")
        if r["notes"]:
            for note in r["notes"]:
                parts.append(f"- {note}")
        else:
            parts.append("- Замечаний нет.")
        parts.append("")

    parts += [
        "## D. Прочие очаги результатов",
        "",
        md_table(
            [[o["path"], o["mtime"], o["size"], o["files"], o["composition"], "да" if o["has_status"] else "нет"] for o in others],
            ["путь", "изменён", "объём", "файлов", "состав", "есть описание"],
        ),
        "",
    ]
    return "\n".join(parts)


# ---------------------------------------------------------------------------- main


def main() -> None:
    parser = argparse.ArgumentParser(description="Инвентаризация результатов (только чтение)")
    parser.add_argument(
        "--out",
        default=".planning/inventory",
        help="префикс для .md и .json (по умолчанию .planning/inventory)",
    )
    args = parser.parse_args()

    proto = protocol_index()
    runs = find_runs(proto)

    others: list[dict[str, Any]] = []
    for rel in OTHER_ROOTS:
        others.extend(scan_other(rel))
    others.extend(scan_docs_gen())
    others.sort(key=lambda o: o["mtime"], reverse=True)

    out = REPO / args.out
    out.parent.mkdir(parents=True, exist_ok=True)

    md_path = out.with_suffix(".md")
    json_path = out.with_suffix(".json")
    md_path.write_text(render(runs, others), encoding="utf-8")
    json_path.write_text(
        json.dumps({"runs": runs, "others": others}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"прогонов эволюции: {len(runs)}")
    print(f"прочих очагов:     {len(others)}")
    print(f"записано: {md_path.relative_to(REPO)}, {json_path.relative_to(REPO)}")
    print()
    for r in runs:
        if not r["notes"]:
            continue
        print(r["story"])
        for note in r["notes"]:
            print(f"  - {note}")
        print()


if __name__ == "__main__":
    main()
