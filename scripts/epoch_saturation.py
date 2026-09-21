#!/usr/bin/env python3
"""Когда эволюция перестаёт приносить в библиотеку новые факторы.

По `lineage.json` каждого допущенного фактора читается `generation` — эпоха, на
которой родилась мутация. Сиды (без родителей, generation 0) не считаются: вопрос
про мутации, а не про стартовый пул.

Печатает на прогон: сколько эволюционных факторов в библиотеке, последняя эпоха,
давшая хотя бы один, и накопленная доля библиотеки к заданным эпохам.

Usage:
  python3 scripts/epoch_saturation.py --exp experiments/exp_22 --lib selected_strong
  python3 scripts/epoch_saturation.py --exp experiments/exp_2{2,3,4} --checkpoints 20 30 40 50
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def _is_evolved(data: dict) -> bool:
    """Мутация это или сид, по lineage.json любого из двух форматов.

    `all_elites/*/lineage.json` — плоский: `parents` + `generation`.
    `selected*/*/lineage.json` — цепочка до сида, свой узел лежит первым.
    """
    chain = data.get("chain_to_seed")
    if chain:
        return chain[0].get("source") == "evolved"
    return bool(data.get("parents"))


def read_epochs(lib_dir: Path, archive_dir: Path, axis: str) -> tuple[list[int], int, int]:
    """Эпохи рождения эволюционных факторов библиотеки, число сидов, число потерь.

    `axis="iteration"` — номер эпохи прогона, `metadata.iteration`. Это то, что
    отвечает на вопрос «сколько эпох гонять»: счётчик доходит до `epochs - 1`.
    `axis="generation"` — глубина цепочки мутаций от сида (`program.py:231`:
    `max(родительских generation) + 1`). К номеру эпохи отношения не имеет.
    """
    epochs: list[int] = []
    seeds = 0
    missing = 0
    for entry in sorted(lib_dir.iterdir()):
        lineage = entry / "lineage.json"
        if not lineage.is_file():
            continue
        data = json.loads(lineage.read_text())
        if not _is_evolved(data):
            seeds += 1
            continue
        if axis == "generation":
            chain = data.get("chain_to_seed")
            value = chain[0].get("generation") if chain else data.get("generation")
        else:
            meta_path = archive_dir / entry.name / "metadata.json"
            if not meta_path.is_file():
                missing += 1
                continue
            value = json.loads(meta_path.read_text()).get("iteration")
        if value is None:
            missing += 1
            continue
        epochs.append(int(value))
    return epochs, seeds, missing


def summarize(gens: list[int], checkpoints: list[int]) -> dict:
    total = len(gens)
    if total == 0:
        return {"total": 0, "last": None, "shares": {c: None for c in checkpoints}}
    return {
        "total": total,
        "last": max(gens),
        "shares": {c: sum(g <= c for g in gens) / total for c in checkpoints},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", nargs="+", required=True, help="каталоги experiments/exp_N")
    ap.add_argument(
        "--lib",
        nargs="+",
        default=["selected_strong", "selected"],
        help="какие библиотеки внутри прогона читать; берётся первая существующая, "
        "если указано несколько — печатаются все найденные",
    )
    ap.add_argument("--checkpoints", nargs="+", type=int, default=[20, 30, 40, 50])
    ap.add_argument(
        "--axis",
        choices=("iteration", "generation"),
        default="iteration",
        help="iteration — номер эпохи прогона (по умолчанию); generation — глубина "
        "цепочки мутаций, это НЕ эпоха",
    )
    ap.add_argument("--json", type=Path, default=None, help="куда сложить сырые числа")
    args = ap.parse_args()

    rows = []
    for exp in args.exp:
        exp_dir = Path(exp)
        meta_path = exp_dir / "run_meta.json"
        meta = json.loads(meta_path.read_text()) if meta_path.is_file() else {}
        for lib in args.lib:
            lib_dir = exp_dir / lib
            if not lib_dir.is_dir():
                continue
            gens, seeds, missing = read_epochs(lib_dir, exp_dir / "all_elites", args.axis)
            row = summarize(gens, args.checkpoints)
            row.update(
                exp=exp_dir.name,
                lib=lib,
                seeds=seeds,
                missing=missing,
                axis=args.axis,
                epochs=meta.get("epochs"),
                candidates=meta.get("candidates_per_generation"),
                fitness=meta.get("fitness"),
                fitness_book=meta.get("fitness_book"),
                contour=meta.get("contour"),
                fit_exclude=bool(meta.get("fit_exclude")),
            )
            rows.append(row)

    head = ["прогон", "эволюционных", "последняя эпоха"] + [f"{c} эп" for c in args.checkpoints]
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        name = f"{r['exp']} `{r['lib']}`"
        cells = [name, str(r["total"]), "—" if r["last"] is None else str(r["last"])]
        for c in args.checkpoints:
            s = r["shares"][c]
            cells.append("—" if s is None else f"{s * 100:.0f}%")
        print("| " + " | ".join(cells) + " |")

    if args.json:
        args.json.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
        print(f"\nсырые числа: {args.json}")


if __name__ == "__main__":
    main()
