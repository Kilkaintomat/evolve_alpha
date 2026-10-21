#!/usr/bin/env python
"""Собрать стартовый пул нового прогона из альф прошлого прогона (дообучение).

Берёт альфы из experiments/exp_K/all_elites и кладёт их код в src/seed_pools/<pool>/ вместе с
index.json, где записано происхождение: родительский прогон, его целевая оценка, вырез окон, панель,
число опробованных программ и правило выбора. Новый прогон стартует с этого пула обычным
способом (--seeds <pool>); лончер делает это сам по ключу --init-from (scripts/run_alpha.sh).

Правила выбора:
  --by fitness   N лучших валидных альф по целевой оценке родителя (по умолчанию, N = --top);
  --by stage2    альфы, допущенные стадией 2 родителя (selection_no_cluster.json).

Код альфы копируется без изменений: он уже прошёл проверки движка и импортирует операторы
из helper, который сборка контракта кладёт в каждый прогон. Шапку с происхождением в код не
пишем: комментарии уходят в текст для LLM, а даты в нём запрещены проверкой утечек.

  .venv/bin/python scripts/build_seed_pool_from_exp.py --exp 909 --top 50 --pool warm_exp1001
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
EXPERIMENTS = REPO / "experiments"
POOLS = REPO / "src" / "seed_pools"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _elites(exp_dir: Path) -> list[dict]:
    out = []
    for d in sorted((exp_dir / "all_elites").iterdir()):
        code = d / "strategy.py"
        if not (d.is_dir() and code.is_file()):
            continue
        metrics = json.loads((d / "metrics.json").read_text()) if (d / "metrics.json").exists() else {}
        meta = json.loads((d / "metadata.json").read_text()) if (d / "metadata.json").exists() else {}
        if not metrics.get("is_valid", 0):
            continue
        out.append({"id": d.name, "code": code, "fitness": float(metrics.get("fitness", float("nan"))),
                    "source": meta.get("source", ""), "name": meta.get("strategy_name", "")})
    return out


def _admitted(exp_dir: Path) -> list[str]:
    sel = exp_dir / "selection_no_cluster.json"
    if not sel.is_file():
        raise SystemExit(f"--by stage2: нет {sel} (стадия 2 прогона exp_{exp_dir.name[4:]} никого не допустила "
                         "или постобработка не шла)")
    d = json.loads(sel.read_text())
    # новый формат (postrun_alpha.sh) пишет admitted, старые прогоны 909–916 — library
    ids = d.get("admitted") or d.get("library") or []
    return [str(x.get("id") or x.get("short_id")) if isinstance(x, dict) else str(x) for x in ids]


def build(exp: int, pool: str, by: str, top: int, force: bool) -> Path:
    if by == "objective":
        by = "fitness"
    exp_dir = EXPERIMENTS / f"exp_{exp}"
    meta_path = exp_dir / "run_meta.json"
    if not (exp_dir / "all_elites").is_dir():
        raise SystemExit(f"нет {exp_dir}/all_elites: архив прогона exp_{exp} не выгружен")
    run_meta = json.loads(meta_path.read_text()) if meta_path.is_file() else {}
    exp_meta_p = exp_dir / "exp_meta.json"
    exp_meta = json.loads(exp_meta_p.read_text()) if exp_meta_p.is_file() else {}

    elites = _elites(exp_dir)
    if by == "stage2":
        wanted = set(_admitted(exp_dir))
        chosen = [e for e in elites if e["id"] in wanted]
    else:
        chosen = sorted((e for e in elites if e["fitness"] == e["fitness"]),
                        key=lambda e: -e["fitness"])[:top]
    if not chosen:
        raise SystemExit(f"exp_{exp}: по правилу {by} не выбрано ни одной альфы")

    out = POOLS / pool
    if out.exists():
        if not force:
            raise SystemExit(f"пул {out} уже есть; другое имя или --force")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    files = []
    for e in chosen:
        name = f"warm_{e['id']}.py"
        shutil.copyfile(e["code"], out / name)
        files.append(name)
    files.sort()

    fe = run_meta.get("fit_exclude") or {}
    index = {
        "pool": pool, "count": len(files), "files": files,
        "provenance": {
            "kind": "warm_start",
            "parent_exp": exp,
            "parent_fitness": run_meta.get("fitness"),
            "parent_fitness_book": run_meta.get("fitness_book"),
            "parent_seed_pool": run_meta.get("seed_pool"),
            "parent_panel_dir": run_meta.get("panel_dir"),
            "parent_panel_digest": (run_meta.get("panel") or {}).get("digest"),
            "parent_fit_exclude": fe.get("spec") or "",
            "parent_fit_exclude_embargo": int(fe.get("embargo_bars", 0) or 0),
            "parent_fitness_end": run_meta.get("fitness_end"),
            "parent_turnover_penalty": (run_meta.get("constants") or {}).get("ALPHA_TURNOVER_PENALTY"),
            "parent_programs_stored": int(exp_meta.get("programs_stored", 0) or 0),
            "parent_run_meta_sha256": _sha256(meta_path) if meta_path.is_file() else None,
            # что видел отбор, по которому выбраны родители: train (целевая оценка на окне обучения)
            # или окно допуска стадии 2 (дыры выреза либо 2023–2024)
            "selection_saw": "train" if by == "fitness" else "stage2_window",
            "by": by, "top": top if by == "fitness" else None,
            "chosen": [{"id": e["id"], "file": f"warm_{e['id']}.py", "fitness": e["fitness"],
                        "source": e["source"]} for e in chosen],
        },
    }
    (out / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--exp", type=int, required=True, help="номер родительского прогона")
    ap.add_argument("--pool", required=True, help="имя нового пула в src/seed_pools/")
    ap.add_argument("--by", choices=["objective", "fitness", "stage2"], default="objective")
    ap.add_argument("--top", type=int, default=50, help="сколько лучших по целевой оценке (для --by objective)")
    ap.add_argument("--force", action="store_true", help="перезаписать существующий пул")
    a = ap.parse_args(argv)
    if a.top < 1:
        ap.error("--top должно быть >= 1")
    out = build(a.exp, a.pool, a.by, a.top, a.force)
    idx = json.loads((out / "index.json").read_text())
    print(f"пул {out}: {idx['count']} альф из exp_{a.exp} (правило {a.by})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
