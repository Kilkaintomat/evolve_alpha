#!/usr/bin/env python
"""Стадия 0 задачи В-1: розыгрыш окон выреза и манифест розыгрыша.

В каждом году панели случайно выбираются 10 недель — подряд идущие (`--variant glued`)
или разрозненные по одной (`--variant separate`, это В-5). Все окна года вместе с окнами
остальных лет образуют ОДИН вырез: эволюция не видит ни одного их бара, а стадия 2
собирает из них новое окно допуска.

Неделя, а не месяц: длина окна задаётся в календарных неделях от понедельника, поэтому
одинакова во всех годах. Десять недель это примерно 50 торговых баров, на одиннадцати
годах — около 550 баров теста.

Панель начинается 2013-01-08, торгуемая история идёт с SIM_START = 2014-01-01, поэтому
по умолчанию разыгрываются годы 2014..VAL_END (2013 — прогрев, 2012 в панели нет).

Выход — JSON-манифест по образцу CPCV-разбиений (В-7): по каждому окну даты, число
баров, sha256 индекса и календарный диапазон, плюс строка ALPHA_FIT_EXCLUDE целиком.
Манифест воспроизводится по семени: те же `--seed`, `--variant`, `--years` и та же
панель дают тот же файл.

Примеры:
    PYTHONPATH=src .venv/bin/python scripts/cutout_windows.py --seed 1 --variant glued
    PYTHONPATH=src .venv/bin/python scripts/cutout_windows.py --seed 1 --variant separate \\
        --out experiments/cutout/draw01_separate.json
    PYTHONPATH=src .venv/bin/python scripts/cutout_windows.py --seed 1 --print-spec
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

from foundation.splits import SIM_START, VAL_END, parse_exclude_windows  # noqa: E402

WEEKS_PER_YEAR = 10


def panel_dates(panel_dir: str | None = None) -> pd.DatetimeIndex:
    """Уникальные торговые бары панели train_val (TEST остаётся закрытым)."""
    import os

    if panel_dir:
        os.environ["ALPHA_PANEL_DIR"] = panel_dir
    from foundation.panel_loader import load_panel

    panel = load_panel("train_val")
    return pd.DatetimeIndex(panel.index.get_level_values("begin").unique()).sort_values()


def year_week_starts(year: int) -> pd.DatetimeIndex:
    """Понедельники года: сетка, по которой нарезаются недельные окна."""
    return pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="W-MON")


def draw_year(rng: np.random.Generator, year: int, *, variant: str, cross_year: bool,
              weeks: int = WEEKS_PER_YEAR) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Окна одного года: один блок из weeks недель (glued) или weeks одиночных (separate).

    Окно всегда начинается в понедельник и кончается в воскресенье, поэтому его длина в
    календарных днях одинакова во всех годах, а в торговых барах гуляет только на
    праздниках. Без --cross-year блок целиком помещается внутрь своего года.
    """
    starts = year_week_starts(year)
    span = pd.offsets.Day(7 * weeks - 1)
    if variant == "glued":
        if cross_year:
            allowed = starts
        else:
            # Ограничение по КОНЦУ блока, а не по числу понедельников: последний
            # понедельник года плюс десять недель уезжает в следующий год, и отсчёт
            # «len(starts) - weeks» этого не ловит.
            year_end = pd.Timestamp(year=year, month=12, day=31)
            allowed = starts[starts + span <= year_end]
        if not len(allowed):
            raise ValueError(f"{year}: {weeks} недель не помещаются в год")
        lo = allowed[int(rng.integers(0, len(allowed)))]
        return [(lo, lo + span)]
    if variant == "separate":
        if weeks > len(starts):
            raise ValueError(f"{year}: недель в году меньше, чем запрошено ({weeks})")
        picked = sorted(int(i) for i in rng.choice(len(starts), size=weeks, replace=False))
        return [(starts[i], starts[i] + pd.offsets.Day(6)) for i in picked]
    raise ValueError(f"unknown variant {variant!r}: glued or separate")


def merge_touching(windows: list[tuple[pd.Timestamp, pd.Timestamp]],
                   ) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Склеить окна, которые смыкаются календарно (декабрь года Y и январь Y+1).

    parse_exclude_windows отвергает ПЕРЕСЕКАЮЩИЕСЯ окна, а смыкающиеся принимает как два
    отдельных; для панели это одна длинная дыра, и записывать её двумя строками значит
    врать манифесту. Слияние делается здесь, до записи, и видно в самом манифесте.
    """
    windows = sorted(windows)
    merged: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    for lo, hi in windows:
        if merged and (lo - merged[-1][1]).days <= 1:
            prev_lo, prev_hi = merged[-1]
            merged[-1] = (prev_lo, max(prev_hi, hi))
        else:
            merged.append((lo, hi))
    return merged


def spec_of(windows: list[tuple[pd.Timestamp, pd.Timestamp]]) -> str:
    """Строка ALPHA_FIT_EXCLUDE: границы в форме YYYY-MM-DD, чтобы читалось однозначно."""
    return ",".join(f"{lo.date()}:{hi.date()}" for lo, hi in windows)


def _sha(dates: pd.DatetimeIndex) -> str:
    payload = "\n".join(str(d.date()) for d in dates).encode()
    return hashlib.sha256(payload).hexdigest()


def describe(windows: list[tuple[pd.Timestamp, pd.Timestamp]],
             dates: pd.DatetimeIndex) -> list[dict]:
    """Карточка каждой дыры: календарный диапазон, число баров, отпечаток."""
    from foundation.eval_protocol import trim_window_tail

    out = []
    for i, (lo, hi) in enumerate(windows):
        block = dates[(dates >= lo) & (dates <= hi)]
        trimmed = trim_window_tail(block)
        out.append({
            "hole_id": f"H{i:05d}",
            "range": [str(lo.date()), str(hi.date())],
            "bars": int(len(block)),
            "bars_trimmed": int(len(trimmed)),
            "first_bar": str(block[0].date()) if len(block) else None,
            "last_bar": str(block[-1].date()) if len(block) else None,
            "dates_sha256": _sha(block),
        })
    return out


def build_manifest(*, seed: int, variant: str, years: list[int], cross_year: bool,
                   embargo_bars: int, dates: pd.DatetimeIndex,
                   weeks: int = WEEKS_PER_YEAR) -> dict:
    rng = np.random.default_rng(seed)
    raw: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    for year in years:
        raw.extend(draw_year(rng, year, variant=variant, cross_year=cross_year,
                             weeks=weeks))
    windows = merge_touching(raw)
    spec = spec_of(windows)
    parse_exclude_windows(spec)          # контракт формата проверяется здесь же
    holes = describe(windows, dates)
    return {
        "schema_version": "1.0.0",
        "task": "В-1",
        "seed": int(seed),
        "variant": variant,
        "years": years,
        "weeks_per_year": weeks,
        "cross_year": bool(cross_year),
        "embargo_bars": int(embargo_bars),
        "alpha_fit_exclude": spec,
        "holes_drawn": len(raw),
        "holes_after_merge": len(windows),
        "gate_bars_total": int(sum(h["bars"] for h in holes)),
        "gate_bars_trimmed_total": int(sum(h["bars_trimmed"] for h in holes)),
        "panel_first_bar": str(dates[0].date()),
        "panel_last_bar": str(dates[-1].date()),
        "panel_bars": int(len(dates)),
        "panel_dates_sha256": _sha(dates),
        "holes": holes,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="розыгрыш окон выреза (стадия 0 задачи В-1)")
    ap.add_argument("--seed", type=int, required=True, help="семя розыгрыша")
    ap.add_argument("--variant", choices=("glued", "separate"), default="glued",
                    help="glued: подряд идущий блок из --weeks недель; separate: столько "
                         "же разрозненных одиночных недель (В-5)")
    ap.add_argument("--weeks", type=int, default=WEEKS_PER_YEAR,
                    help=f"недель на год (по умолчанию {WEEKS_PER_YEAR})")
    ap.add_argument("--years", default=None,
                    help="диапазон YYYY-YYYY; по умолчанию от года SIM_START до года VAL_END")
    ap.add_argument("--cross-year", action="store_true",
                    help="разрешить тройке месяцев переходить через границу года")
    ap.add_argument("--embargo-bars", type=int, default=0,
                    help="баров эмбарго с каждой стороны дыры, скрываемых ДОПОЛНИТЕЛЬНО "
                         "от эволюции; окно допуска не расширяет")
    ap.add_argument("--panel", default=None, help="каталог панели (дефолт ALPHA_PANEL_DIR)")
    ap.add_argument("--out", default=None,
                    help="куда писать манифест (дефолт experiments/cutout/"
                         "draw<seed>_<variant>.json)")
    ap.add_argument("--print-spec", action="store_true",
                    help="напечатать только строку ALPHA_FIT_EXCLUDE и выйти")
    args = ap.parse_args()

    if args.years:
        lo_year, hi_year = (int(x) for x in args.years.split("-"))
    else:
        lo_year, hi_year = SIM_START.year, VAL_END.year
    years = list(range(lo_year, hi_year + 1))

    dates = panel_dates(args.panel)
    manifest = build_manifest(seed=args.seed, variant=args.variant, years=years,
                              cross_year=args.cross_year, embargo_bars=args.embargo_bars,
                              dates=dates, weeks=args.weeks)

    if args.print_spec:
        print(manifest["alpha_fit_exclude"])
        return

    out = Path(args.out) if args.out else \
        ROOT / "experiments" / "cutout" / f"draw{args.seed}_{args.variant}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=1))

    print(f"вырез: {manifest['holes_after_merge']} дыр по {len(years)} годам "
          f"({years[0]}..{years[-1]}), вариант {args.variant}, {args.weeks} нед/год, "
          f"семя {args.seed}")
    print(f"баров в окне допуска: {manifest['gate_bars_total']} "
          f"(после хвостового пропуска {manifest['gate_bars_trimmed_total']})")
    if manifest["holes_drawn"] != manifest["holes_after_merge"]:
        print(f"ВНИМАНИЕ: {manifest['holes_drawn']} разыгранных окон слились в "
              f"{manifest['holes_after_merge']} дыр (смыкание через границу года)")
    print(f"манифест: {out}")
    print(f"ALPHA_FIT_EXCLUDE={manifest['alpha_fit_exclude']}")


if __name__ == "__main__":
    main()
