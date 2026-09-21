#!/usr/bin/env python
"""Пул розыгрышей выреза: сотня заранее посчитанных разбиений и проверка их несовпадения.

Полный перебор разбиений невозможен: только выбор начальной недели блока даёт около 43
вариантов на год, а лет одиннадцать, то есть порядка 43^11 разбиений. Поэтому берётся
случайная выборка: `scripts/cutout_windows.py` умеет разыграть ОДИН вырез по семени, а
этот скрипт разыгрывает сразу `--n` штук, проверяет, что они не совпадают, и складывает
их в каталог, из которого кампания (`scripts/cutout_campaign.py`) берёт подмножество.

Разделение ролей намеренное: пул считается один раз и живёт в репозитории как файл,
а какие именно его элементы уйдут в счёт — решается позже и записывается отдельно. Без
этого «случайные 20 розыгрышей» было бы невозможно отличить от «двадцати попыток, пока
не получилось», потому что пул перерисовывался бы под каждый запуск.

Что значит «не совпадают». Проверяются две вещи, обе по барам, а не по календарю:

  1. одинаковость — маска баров дыр совпала с уже принятым розыгрышем бит в бит.
     Такой розыгрыш отбрасывается всегда;
  2. пересечение — доля Жаккара между масками баров (|A∩B| / |A∪B|). Порог задаётся
     ключом `--max-overlap`, по умолчанию 1.0, то есть отбрасывается только полное
     совпадение. Меньший порог заставляет пул расходиться сильнее, но и отбраковка
     растёт: значение и число отказов пишутся в каталог, чтобы отбор был виден.

Полное совпадение маски при разных строках окон возможно (границы дыр падают на
выходные), поэтому проверка идёт по барам панели, а не по строке ALPHA_FIT_EXCLUDE.

Воспроизводимость: `--master-seed` задаёт генератор, который выдаёт семена отдельных
розыгрышей. Те же `--master-seed`, `--n`, `--variant`, `--weeks`, `--years` и та же
панель дают тот же каталог, включая порядок и номера розыгрышей.

TEST не открывается: панель train_val.

    PYTHONPATH=src .venv/bin/python scripts/cutout_draws.py --n 100
    PYTHONPATH=src .venv/bin/python scripts/cutout_draws.py --n 100 --max-overlap 0.5
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from cutout_windows import WEEKS_PER_YEAR, build_manifest, panel_dates  # noqa: E402
from foundation.splits import SIM_START, VAL_END, parse_exclude_windows  # noqa: E402

SEED_HI = 2**31 - 1


def hole_mask(spec: str, dates: pd.DatetimeIndex) -> np.ndarray:
    """Булева маска баров панели, попавших в дыры розыгрыша."""
    from foundation.splits import in_windows

    return in_windows(dates, parse_exclude_windows(spec))


def jaccard(a: np.ndarray, b: np.ndarray) -> float:
    """Доля Жаккара двух масок баров; 0.0, если обе пусты."""
    union = int((a | b).sum())
    return float((a & b).sum() / union) if union else 0.0


def build_pool(*, n: int, master_seed: int, variant: str, weeks: int, years: list[int],
               cross_year: bool, embargo_bars: int, dates: pd.DatetimeIndex,
               max_overlap: float = 1.0,
               max_attempts: int | None = None) -> tuple[dict, list[dict]]:
    """Разыграть n неповторяющихся вырезов; вернуть каталог пула и сами манифесты.

    Семена берутся из генератора `master_seed`, а не идут подряд: подряд идущие семена
    ничем не хуже статистически, но по номеру розыгрыша тогда угадывается его семя, и
    «случайный выбор двадцати» выглядит как выбор первых двадцати.
    """
    if not 0.0 < max_overlap <= 1.0:
        raise ValueError(f"--max-overlap={max_overlap}: нужно значение в (0, 1]")
    rng = np.random.default_rng(master_seed)
    attempts_cap = max_attempts if max_attempts is not None else max(200, 50 * n)

    entries: list[dict] = []
    manifests: list[dict] = []
    masks: list[np.ndarray] = []
    seen_seeds: set[int] = set()
    rejected: list[dict] = []

    attempts = 0
    while len(entries) < n and attempts < attempts_cap:
        attempts += 1
        seed = int(rng.integers(1, SEED_HI))
        if seed in seen_seeds:
            continue
        seen_seeds.add(seed)
        manifest = build_manifest(seed=seed, variant=variant, years=years,
                                  cross_year=cross_year, embargo_bars=embargo_bars,
                                  dates=dates, weeks=weeks)
        mask = hole_mask(manifest["alpha_fit_exclude"], dates)
        overlaps = [jaccard(mask, m) for m in masks]
        worst = max(overlaps) if overlaps else 0.0
        if worst >= 1.0 or worst > max_overlap:
            rejected.append({"seed": seed, "max_overlap": round(worst, 6),
                             "against": int(np.argmax(overlaps))})
            continue
        entries.append({
            "draw_id": len(entries),
            "seed": seed,
            "n_holes": manifest["holes_after_merge"],
            "gate_bars": manifest["gate_bars_total"],
            "gate_bars_trimmed": manifest["gate_bars_trimmed_total"],
            "spec_sha256": hashlib.sha256(
                manifest["alpha_fit_exclude"].encode()).hexdigest(),
            "alpha_fit_exclude": manifest["alpha_fit_exclude"],
            "max_overlap_with_earlier": round(worst, 6),
        })
        manifests.append(manifest)
        masks.append(mask)

    if len(entries) < n:
        raise RuntimeError(
            f"за {attempts} попыток принято только {len(entries)} розыгрышей из {n}: "
            f"порог --max-overlap={max_overlap} слишком строг для {len(years)} лет "
            f"по {weeks} недель")

    # Матрица пересечений считается по принятым розыгрышам целиком: она нужна отчёту,
    # чтобы утверждение «разбиения разные» было числом, а не словом.
    m = np.zeros((len(masks), len(masks)), dtype=np.float64)
    for i in range(len(masks)):
        for j in range(i + 1, len(masks)):
            m[i, j] = m[j, i] = jaccard(masks[i], masks[j])
    off = m[~np.eye(len(masks), dtype=bool)] if len(masks) > 1 else np.array([0.0])

    return {
        "schema_version": "1.0.0",
        "task": "В-1",
        "kind": "cutout_draw_pool",
        "master_seed": int(master_seed),
        "n_requested": int(n),
        "n_accepted": len(entries),
        "attempts": int(attempts),
        "n_rejected": len(rejected),
        "variant": variant,
        "weeks_per_year": int(weeks),
        "years": years,
        "cross_year": bool(cross_year),
        "embargo_bars": int(embargo_bars),
        "max_overlap": float(max_overlap),
        "panel_bars": int(len(dates)),
        "panel_first_bar": str(dates[0].date()),
        "panel_last_bar": str(dates[-1].date()),
        "panel_dates_sha256": hashlib.sha256(
            "\n".join(str(d.date()) for d in dates).encode()).hexdigest(),
        "overlap": {
            "max": float(off.max()),
            "mean": float(off.mean()),
            "median": float(np.median(off)),
            "p95": float(np.quantile(off, 0.95)),
        },
        "rejected": rejected,
        "draws": entries,
    }, manifests


def main() -> int:
    ap = argparse.ArgumentParser(
        description="пул розыгрышей выреза с проверкой несовпадения (стадия 0 задачи В-1)")
    ap.add_argument("--n", type=int, default=100, help="сколько розыгрышей принять")
    ap.add_argument("--master-seed", type=int, default=20260908,
                    help="семя генератора семян; задаёт весь каталог целиком")
    ap.add_argument("--variant", choices=("glued", "separate"), default="glued",
                    help="glued: блок подряд идущих недель в каждом году; separate: В-5")
    ap.add_argument("--weeks", type=int, default=WEEKS_PER_YEAR,
                    help=f"недель на год (по умолчанию {WEEKS_PER_YEAR})")
    ap.add_argument("--years", default=None,
                    help="диапазон YYYY-YYYY; по умолчанию от года SIM_START до года VAL_END")
    ap.add_argument("--cross-year", action="store_true",
                    help="разрешить блоку переходить через границу года")
    ap.add_argument("--embargo-bars", type=int, default=0,
                    help="баров эмбарго с каждой стороны дыры, скрываемых ДОПОЛНИТЕЛЬНО")
    ap.add_argument("--max-overlap", type=float, default=1.0,
                    help="порог доли Жаккара между масками баров двух розыгрышей; "
                         "1.0 (по умолчанию) отбрасывает только полное совпадение")
    ap.add_argument("--panel", default=None, help="каталог панели (дефолт ALPHA_PANEL_DIR)")
    ap.add_argument("--out-dir", default=None,
                    help="куда писать пул (дефолт experiments/cutout/draws)")
    ap.add_argument("--force", action="store_true",
                    help="перезаписать каталог, если он уже есть")
    args = ap.parse_args()

    if args.years:
        lo_year, hi_year = (int(x) for x in args.years.split("-"))
    else:
        lo_year, hi_year = SIM_START.year, VAL_END.year
    years = list(range(lo_year, hi_year + 1))

    out_dir = Path(args.out_dir) if args.out_dir else ROOT / "experiments" / "cutout" / "draws"
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    catalog_path = out_dir / "catalog.json"
    if catalog_path.exists() and not args.force:
        raise SystemExit(
            f"{catalog_path} уже есть. Пул переигрывать нельзя молча: на него уже могли "
            f"сослаться кампании. Добавьте --force, если это осознанная замена")

    dates = panel_dates(args.panel)
    catalog, manifests = build_pool(
        n=args.n, master_seed=args.master_seed, variant=args.variant, weeks=args.weeks,
        years=years, cross_year=args.cross_year, embargo_bars=args.embargo_bars,
        dates=dates, max_overlap=args.max_overlap)

    out_dir.mkdir(parents=True, exist_ok=True)
    for entry, manifest in zip(catalog["draws"], manifests):
        name = f"draw_{entry['draw_id']:03d}_{args.variant}.json"
        path = out_dir / name
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
        # Путь пишется относительным, пока пул лежит в дереве проекта: каталог переживает
        # переезд репозитория. Пул вне дерева (сухие прогоны, /tmp) хранит полный путь.
        entry["manifest"] = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) \
            else str(path)
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1))

    bars = [e["gate_bars"] for e in catalog["draws"]]
    print(f"пул: {catalog['n_accepted']} розыгрышей, вариант {args.variant}, "
          f"{args.weeks} нед/год, годы {years[0]}..{years[-1]}, семя {args.master_seed}")
    print(f"  попыток {catalog['attempts']}, отброшено {catalog['n_rejected']} "
          f"(порог пересечения {args.max_overlap})")
    print(f"  баров в дырах: медиана {int(np.median(bars))}, "
          f"мин {min(bars)}, макс {max(bars)}")
    print(f"  пересечение масок: макс {catalog['overlap']['max']:.3f}, "
          f"медиана {catalog['overlap']['median']:.3f}, "
          f"p95 {catalog['overlap']['p95']:.3f}")
    print(f"каталог: {catalog_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
