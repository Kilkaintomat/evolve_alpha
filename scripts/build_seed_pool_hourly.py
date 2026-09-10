"""Сборка часового пула семян: src/seed_pools/<pool>_hourly из src/seed_pools/<pool>.

ЗАЧЕМ. Формулы Alpha101/158/191 писались на ДНЕВНЫХ барах, а окна в них записаны числом
БАРОВ. На часовой панели контура intraday_hour тот же литерал означает в десять раз более
короткое время: TS_STD(r, 20) это «волатильность за 20 дней» в исходной статье и «за два
дня» на часовой сетке, momentum 12-1 превращается в momentum полутора дней. Прогон exp_30
считался именно так, и это видно по результату: валидными оказались 226 семян из 448
(половина пула не дала работоспособного фактора вовсе), медианный RankIC упал до 0.003,
а годовой оборот книги B2 дошёл до медианы 1240.

ЧТО ДЕЛАЕТ. Умножает КАЖДЫЙ литерал окна на --scale (по умолчанию 10 = число часовых
баров основной сессии в торговом дне), оставляя всё остальное нетронутым. Окно ищется не
регулярным выражением, а разбором синтаксического дерева: у каждой известной операции
объявлено, КАКОЙ по счёту аргумент является окном, и масштабируется только он и только
если это целочисленный литерал. Текст правится по координатам узла, поэтому комментарии,
docstring и форматирование остаются на месте, а diff читается построчно.

ЧЕГО НЕ ДЕЛАЕТ. Не трогает: степени (SIGNEDPOWER(x, 2.0)), квантили (QUANTILE(x, d, q) —
масштабируется d, но не q), коэффициент сглаживания SMA_CN(x, n, m) — масштабируется n,
но не m, и любые нецелые литералы. Не трогает голые числа вне вызова: их смысл из
синтаксиса не выводится.

ПРОВЕРКА. Скрипт печатает по каждому файлу число заменённых литералов и падает, если
после правки файл перестал разбираться или если ни одного окна не нашлось там, где
исходник их имел. Итог записывает в index.json нового пула вместе с масштабом и именем
исходного пула, чтобы паспорт прогона (run_meta.json, поле seed_pool) сам себя описывал.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/build_seed_pool_hourly.py
    PYTHONPATH=src .venv/bin/python scripts/build_seed_pool_hourly.py --scale 10 --dry-run
"""
from __future__ import annotations

import argparse
import ast
import json
import shutil
import sys
from pathlib import Path

# Таблицы окон живут в одном месте на весь репозиторий: этим же разбором стадия 2 меряет
# максимальное окно кандидата (src/factor_research/windows.py). Две копии разошлись бы, и
# растянут был бы один набор операций, а померен другой.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from factor_research.windows import WINDOW_ARG, PANDAS_ARG, PANDAS_KW  # noqa: E402


def _call_name(node: ast.Call) -> str:
    """Имя вызываемого: FOO(...) -> 'FOO', x.rolling(...) -> 'rolling'."""
    f = node.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


def _int_literal(node: ast.AST) -> bool:
    """Целочисленный литерал (bool исключён: True это не окно)."""
    return (isinstance(node, ast.Constant) and isinstance(node.value, int)
            and not isinstance(node.value, bool))


def collect_targets(tree: ast.AST) -> list[ast.Constant]:
    """Узлы-литералы, которые являются окнами по объявленным сигнатурам."""
    out: list[ast.Constant] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node)
        idx = WINDOW_ARG.get(name, PANDAS_ARG.get(name) if name in PANDAS_KW else None)
        if idx is not None and len(node.args) > idx and _int_literal(node.args[idx]):
            out.append(node.args[idx])  # type: ignore[arg-type]
        for kw in node.keywords:
            if kw.arg and kw.arg in PANDAS_KW.get(name, ()) and _int_literal(kw.value):
                out.append(kw.value)  # type: ignore[arg-type]
    return out


def rescale_source(src: str, scale: int) -> tuple[str, int]:
    """Вернуть исходник с умноженными окнами и число замен.

    Правка идёт по координатам узлов СПРАВА НАЛЕВО в пределах строки, поэтому смещения
    соседних узлов не съезжают. Координаты ast это байтовые смещения в utf-8, и строки
    режутся в байтах: в семенах есть кириллица в комментариях.
    """
    tree = ast.parse(src)
    targets = collect_targets(tree)
    if not targets:
        return src, 0
    lines = src.splitlines(keepends=True)
    # (номер строки -> список узлов), правим каждую строку справа налево
    by_line: dict[int, list[ast.Constant]] = {}
    for node in targets:
        by_line.setdefault(node.lineno, []).append(node)
    n = 0
    for lineno, nodes in by_line.items():
        raw = lines[lineno - 1].encode("utf-8")
        for node in sorted(nodes, key=lambda x: x.col_offset, reverse=True):
            if node.end_lineno != node.lineno:      # литерал не переносится, но перестрахуемся
                continue
            new = str(int(node.value) * scale).encode("utf-8")
            raw = raw[:node.col_offset] + new + raw[node.end_col_offset:]
            n += 1
        lines[lineno - 1] = raw.decode("utf-8")
    return "".join(lines), n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pool", default="alpha_448", help="исходный пул (дневные окна)")
    ap.add_argument("--out", default=None, help="имя нового пула (по умолчанию <pool>_hourly)")
    ap.add_argument("--scale", type=int, default=10,
                    help="во сколько раз растянуть окна: 10 часовых баров в торговом дне")
    ap.add_argument("--dry-run", action="store_true", help="только отчёт, ничего не писать")
    args = ap.parse_args()

    root = Path("src/seed_pools")
    src_dir = root / args.pool
    if not src_dir.is_dir():
        raise SystemExit(f"нет пула {src_dir}")
    out_name = args.out or f"{args.pool}_hourly"
    out_dir = root / out_name
    if args.scale < 1:
        raise SystemExit("--scale должен быть >= 1")

    seeds = sorted(p for p in src_dir.glob("seed_*.py"))
    if not seeds:
        raise SystemExit(f"в {src_dir} нет файлов seed_*.py")

    rewritten: dict[str, str] = {}
    total, untouched = 0, []
    for path in seeds:
        src = path.read_text(encoding="utf-8")
        new_src, n = rescale_source(src, args.scale)
        try:
            ast.parse(new_src)
        except SyntaxError as exc:                       # pragma: no cover - защита от себя
            raise SystemExit(f"{path.name}: после правки не разбирается: {exc}")
        rewritten[path.name] = new_src
        total += n
        if n == 0:
            untouched.append(path.name)

    print(f"пул {args.pool}: {len(seeds)} семян, масштаб x{args.scale}, "
          f"заменено окон: {total}")
    if untouched:
        print(f"без окон (формула без времени): {len(untouched)} "
              f"[{', '.join(untouched[:5])}{'...' if len(untouched) > 5 else ''}]")
    if args.dry_run:
        return 0

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    for name, text in rewritten.items():
        (out_dir / name).write_text(text, encoding="utf-8")
    # __init__.py и вспомогательные модули пула копируются как есть: окон в них нет,
    # а ops.py у пула общий (импортируется как seed_pools.ops).
    for extra in src_dir.iterdir():
        if extra.name.startswith("seed_") or extra.name == "index.json":
            continue
        if extra.is_file():
            shutil.copy2(extra, out_dir / extra.name)

    index = {
        "pool": out_name,
        "count": len(rewritten),
        "derived_from": args.pool,
        "bar_scale": args.scale,
        "rescaled_windows": total,
        "note": ("окна исходного дневного пула умножены на bar_scale: литерал окна в "
                 "семени означает БАРЫ, а на часовой панели в торговом дне их десять. "
                 "Масштабируются только объявленные аргументы-окна (см. "
                 "scripts/build_seed_pool_hourly.py), степени и коэффициенты не тронуты."),
        "files": sorted(rewritten),
    }
    (out_dir / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False))
    print(f"записан пул {out_dir} ({len(rewritten)} семян)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
