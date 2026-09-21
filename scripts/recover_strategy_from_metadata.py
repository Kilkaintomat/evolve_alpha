#!/usr/bin/env python
"""Восстановить strategy.py там, где файл кода вырезан из архива.

Архивы exp_909 и exp_910 приехали без strategy.py. Код восстанавливается из двух
источников, ничего не пересчитывая:

  мутации  — из metadata.json, поле mutation_output.code;
  сиды     — из локального пула seed_pools/alpha_448 по metadata.strategy_name
             (у сида mutation_output отсутствует, он не порождён мутацией).

Существующий strategy.py не трогается никогда: чтобы перезаписать, нужен --force.
Каждый восстановленный файл проверяется compile() и наличием entrypoint.

Запуск:
    .venv/bin/python scripts/recover_strategy_from_metadata.py --exp 909 910
    .venv/bin/python scripts/recover_strategy_from_metadata.py --exp 909 --dry-run
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
HEADER = "# восстановлено: {src}; файл кода в архиве отсутствовал\n"
SEED_POOL = ROOT / "src" / "seed_pools" / "alpha_448"


def extract(meta_path: Path) -> tuple[str | None, str]:
    """Код кандидата и источник: мутация из метаданных или сид из пула."""
    try:
        meta = json.loads(meta_path.read_text())
    except (OSError, json.JSONDecodeError):
        return None, "метаданные не читаются"

    code = (meta.get("mutation_output") or {}).get("code")
    if isinstance(code, str) and code.strip():
        return code, "metadata.json (mutation_output.code)"

    name = meta.get("strategy_name")
    if name:
        seed = SEED_POOL / f"{name}.py"
        if seed.is_file():
            return seed.read_text(), f"seed_pools/alpha_448/{name}.py"
        return None, f"сид {name} не найден в пуле"
    return None, "ни кода мутации, ни имени сида"


def usable(code: str) -> tuple[bool, str]:
    """Код компилируется и содержит entrypoint."""
    if "def entrypoint" not in code:
        return False, "нет entrypoint"
    try:
        compile(code, "<recovered>", "exec")
    except SyntaxError as exc:
        return False, f"SyntaxError: {exc.msg}"
    return True, ""


def recover(exp: str, *, force: bool, dry_run: bool) -> dict:
    root = EXPERIMENTS / f"exp_{exp}"
    if not root.is_dir():
        return {"exp": exp, "error": f"нет каталога {root.relative_to(ROOT)}"}

    written = skipped = no_code = broken = seeds = 0
    digests: set[str] = set()
    problems: list[str] = []

    for meta_path in sorted(root.rglob("metadata.json")):
        target = meta_path.with_name("strategy.py")
        if target.exists() and not force:
            skipped += 1
            continue
        code, src = extract(meta_path)
        if code is None:
            no_code += 1
            problems.append(f"{src}: {meta_path.parent.relative_to(root)}")
            continue
        ok, why = usable(code)
        if not ok:
            broken += 1
            problems.append(f"{why}: {meta_path.parent.relative_to(root)}")
            continue
        if src.startswith("seed_pools"):
            seeds += 1
        digests.add(hashlib.sha256(code.encode()).hexdigest())
        if not dry_run:
            target.write_text(HEADER.format(src=src) + code)
        written += 1

    return {"exp": exp, "written": written, "skipped": skipped, "no_code": no_code,
            "broken": broken, "seeds": seeds, "unique": len(digests),
            "problems": problems}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="вернуть strategy.py из metadata.json")
    ap.add_argument("--exp", nargs="+", required=True, help="номера прогонов, например 909 910")
    ap.add_argument("--force", action="store_true", help="перезаписать существующий strategy.py")
    ap.add_argument("--dry-run", action="store_true", help="только посчитать, ничего не писать")
    args = ap.parse_args(argv)

    rc = 0
    for exp in args.exp:
        r = recover(exp, force=args.force, dry_run=args.dry_run)
        if "error" in r:
            print(f"exp_{exp}: {r['error']}")
            rc = 1
            continue
        head = "посчитано" if args.dry_run else "записано"
        print(f"exp_{r['exp']}: {head} {r['written']} strategy.py "
              f"(из них сидов {r['seeds']}), "
              f"уникальных факторов {r['unique']}, "
              f"пропущено существующих {r['skipped']}, "
              f"не восстановлено {r['no_code']}, с дефектом {r['broken']}")
        for p in r["problems"]:
            print(f"    {p}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
