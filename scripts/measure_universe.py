#!/usr/bin/env python
"""Замер ширины вселенной и ёмкости книги (П-23 отчёта об аудите).

Печатает три таблицы и пишет их в docs/protocol/universe_width.md:

  1. число имён с медианным дневным оборотом не ниже порога, по годам: ликвидная часть
     рынка узка и сильно меняется во времени, поэтому ширина обязана быть измеренной
     величиной, а не предположением;
  2. фактическая вселенная оценивания (foundation.universe.liquid_mask): сколько имён
     проходит все три условия членства на баре;
  3. ёмкость: при ограничении позиции в 5% дневного оборота и книге k = 10 порог ADV
     переводится в капитал, который книга выдерживает.

Запуск (панель уже собрана scripts/build_panel.py):
    PYTHONPATH=src .venv/bin/python scripts/measure_universe.py [--partition train_val]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from foundation.panel_loader import load_panel
from foundation import universe as U

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "protocol" / "universe_width.md"
THRESHOLDS = (1e7, 5e7, 1e8, 2e8, 5e8, 1e9)


def _fmt_rub(x: float) -> str:
    return f"{x / 1e6:.0f} млн" if x < 1e9 else f"{x / 1e9:.0f} млрд"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partition", default="train_val",
                    help="раздел панели (train_val по умолчанию; test требует "
                         "ALPHA_PARTITION=test и однократного вскрытия)")
    args = ap.parse_args()

    panel = load_panel(args.partition, include_warmup=True)
    ret = panel["ret"].unstack("secid")
    adv = U.adv_rub(panel)
    mask = U.liquid_mask(panel)

    width = U.width_by_threshold(panel, THRESHOLDS)
    live = ret.notna().sum(axis=1).groupby(ret.index.year).median().astype(int)
    admitted = mask.sum(axis=1).groupby(mask.index.year).median().astype(int)

    lines: list[str] = []
    lines.append("# Ширина вселенной и ёмкость книги (П-23)\n")
    lines.append(f"Панель: раздел {args.partition}, "
                 f"{ret.index.min():%Y-%m-%d}..{ret.index.max():%Y-%m-%d}, "
                 f"{ret.shape[1]} имён в файле.\n")
    lines.append("Вселенная оставлена на 50 именах по решению пользователя от 2026-07-28: "
                 "дозагрузка котировок MOEX ISS до 100-150 имён не делается, поэтому "
                 "потолок IR из П-17 считается при N около 40, а ограничение ёмкости "
                 "остаётся на уровне десятков миллионов рублей.\n")

    lines.append("\n## Число имён с медианным дневным оборотом не ниже порога\n")
    header = "| год | живых | " + " | ".join(_fmt_rub(t) for t in THRESHOLDS) + " |"
    lines.append(header)
    lines.append("|" + "---|" * (len(THRESHOLDS) + 2))
    for year in width.index:
        row = [str(int(year)), str(int(live.get(year, 0)))]
        row += [str(int(width.loc[year, t])) for t in THRESHOLDS]
        lines.append("| " + " | ".join(row) + " |")

    lines.append("\n## Вселенная оценивания (все три условия членства)\n")
    lines.append(f"Условия: оборот за {U.ADV_WINDOW} баров не ниже "
                 f"{_fmt_rub(U.MIN_ADV_RUB)} руб, не менее {U.MIN_HISTORY_BARS} баров "
                 f"истории, торги не менее чем в {U.MIN_TRADED_FRAC:.0%} последних "
                 f"{U.ADV_WINDOW} баров.\n")
    lines.append("| год | живых | во вселенной | доля |")
    lines.append("|---|---|---|---|")
    for year in admitted.index:
        n_live = int(live.get(year, 0))
        n_adm = int(admitted[year])
        share = f"{n_adm / n_live:.0%}" if n_live else "-"
        lines.append(f"| {int(year)} | {n_live} | {n_adm} | {share} |")

    lines.append("\n## Ёмкость книги\n")
    lines.append(f"При k = 10 и ограничении позиции {U.PARTICIPATION:.0%} дневного оборота "
                 "порог ADV переводится в капитал книги как ADV * участие * k.\n")
    lines.append("| порог ADV | капитал книги |")
    lines.append("|---|---|")
    for t in THRESHOLDS:
        lines.append(f"| {_fmt_rub(t)} руб | {_fmt_rub(t * U.PARTICIPATION * 10)} руб |")

    # Вход и выход имён: сколько имён появилось во вселенной и сколько её покинуло.
    enter = (mask & ~mask.shift(1).fillna(False)).sum().sum()
    leave = (~mask & mask.shift(1).fillna(False)).sum().sum()
    lines.append(f"\nВходов имени во вселенную за период: {int(enter)}, выходов: "
                 f"{int(leave)}. Прежняя вселенная выживших давала ноль и того, и другого.\n")

    text = "\n".join(lines) + "\n"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print(text)
    print(f"записано в {OUT}")


if __name__ == "__main__":
    main()
