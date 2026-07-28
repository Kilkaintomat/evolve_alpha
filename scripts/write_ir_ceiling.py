#!/usr/bin/env python
"""П-17: записать потолок IR и разрешающую способность окон в протокол ДО прогонов.

Потолок считается из измеренной ширины вселенной оценивания (П-23) по закону
IR = TC * IC * sqrt(BR); длины окон берутся из фактических границ (П-7). Результат
кладётся в docs/protocol/ir_ceiling.{json,md} и в отчёте о результатах цитируется как
заранее объявленная граница: результат выше потолка разбирается как подозрение на дефект.

Отложенная выборка 2025-2026 не открывается: из её файла читается ТОЛЬКО столбец дат,
чтобы записать фактическую длину окна. Ни одно значение доходности или фактора при этом
не читается, замок партиции не трогается.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/write_ir_ceiling.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from foundation.capacity import (BARS_PER_YEAR, TC_BETA_NEUTRAL, TC_LONG_ONLY,  # noqa: E402
                                 bars_to_confirm_ic, breadth, ir_ceiling,
                                 window_resolution, years_to_confirm_ir)
from foundation.panel_loader import load_panel                                  # noqa: E402
from foundation.splits import (GATE_END, GATE_START, SIM_START, TEST_END,       # noqa: E402
                               TEST_START, TRAIN_END)
from foundation.universe import book_size, liquid_mask                          # noqa: E402

IC_ASSUMED = 0.03
AUTOCORR_ASSUMED = 0.9
SHARPE_FOR_SE = 1.5
OUT_JSON = ROOT / "docs" / "protocol" / "ir_ceiling.json"
OUT_MD = ROOT / "docs" / "protocol" / "ir_ceiling.md"


def measure_universe() -> dict:
    """Медианное число имён вселенной оценивания на окне обучения и на окне допуска."""
    panel = load_panel("train_val", include_warmup=True)
    mask = liquid_mask(panel)
    width = mask.sum(axis=1)
    fit = width[(width.index >= SIM_START) & (width.index <= TRAIN_END)]
    gate = width[(width.index >= GATE_START) & (width.index <= GATE_END)]
    return {"fit_bars": int(len(fit)), "gate_bars": int(len(gate)),
            "fit_median_names": float(np.median(fit.values)) if len(fit) else float("nan"),
            "gate_median_names": float(np.median(gate.values)) if len(gate) else float("nan"),
            "fit_span": [str(fit.index[0].date()), str(fit.index[-1].date())] if len(fit) else [],
            "gate_span": [str(gate.index[0].date()), str(gate.index[-1].date())] if len(gate) else []}


def _holdout_length() -> tuple[int, str]:
    """Длина отложенной выборки в барах: читается ТОЛЬКО колонка дат.

    Замок партиции test закрывает доходности, а не календарь. Здесь берётся столбец
    begin из файла панели, поэтому ни одно значение фактора или доходности не читается,
    а протокол получает фактическую разрешающую способность окна вместо номинальной.
    Без файла возвращается номинал: два года по 252 бара.
    """
    path = ROOT / "data" / "panel" / "test.parquet"
    if not path.is_file():
        return int(round(2 * BARS_PER_YEAR)), "номинально, файла отложенной выборки нет"
    try:
        import pyarrow.parquet as pq
        begins = pd.to_datetime(pq.ParquetFile(path).read(columns=["begin"])
                                .column("begin").to_pandas()).unique()
    except Exception:  # noqa: BLE001 - протокол не должен падать из-за формата файла
        return int(round(2 * BARS_PER_YEAR)), "номинально, столбец дат не прочитан"
    b = pd.DatetimeIndex(begins).sort_values()
    return len(b), f"по календарю панели, {b[0].date()}..{b[-1].date()}"


def main() -> None:
    u = measure_universe()
    n_now = int(round(u["gate_median_names"]))
    widths = sorted({n_now, 100, 150})

    ceilings = {
        str(n): {"breadth": breadth(n, AUTOCORR_ASSUMED),
                 "b1_long_only": ir_ceiling(n, ic=IC_ASSUMED, autocorr=AUTOCORR_ASSUMED,
                                            transfer_coefficient=TC_LONG_ONLY),
                 "b2_beta_neutral": ir_ceiling(n, ic=IC_ASSUMED, autocorr=AUTOCORR_ASSUMED,
                                               transfer_coefficient=TC_BETA_NEUTRAL),
                 "book_size_k": book_size(n)}
        for n in widths}

    holdout_bars, holdout_note = _holdout_length()
    windows = [window_resolution("обучение", u["fit_bars"], n_now, ic=IC_ASSUMED,
                                 sharpe=SHARPE_FOR_SE),
               window_resolution("допуск", u["gate_bars"], n_now, ic=IC_ASSUMED,
                                 sharpe=SHARPE_FOR_SE),
               window_resolution(f"отложенная выборка ({holdout_note})", holdout_bars,
                                 n_now, ic=IC_ASSUMED, sharpe=SHARPE_FOR_SE)]

    report = {
        "assumptions": {"ic": IC_ASSUMED, "rank_autocorr": AUTOCORR_ASSUMED,
                        "tc_long_only": TC_LONG_ONLY, "tc_beta_neutral": TC_BETA_NEUTRAL,
                        "sharpe_for_se": SHARPE_FOR_SE},
        "universe": u,
        "ir_ceiling": ceilings,
        "windows": [w.__dict__ for w in windows],
        "confirmation": {
            "bars_to_confirm_ic": bars_to_confirm_ic(n_now, ic=IC_ASSUMED),
            "years_to_confirm_ir_b1": years_to_confirm_ir(
                ceilings[str(n_now)]["b1_long_only"]),
            "years_to_confirm_ir_b2": years_to_confirm_ir(
                ceilings[str(n_now)]["b2_beta_neutral"])},
        "holdout_span": [str(TEST_START.date()), str(TEST_END.date())],
        "holdout_bars": holdout_bars, "holdout_bars_source": holdout_note,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False))

    n_str = str(n_now)
    lines = [
        "# Потолок достижимого IR и разрешающая способность окон (П-17)",
        "",
        f"Записано до запуска Э-3. Допущения: IC = {IC_ASSUMED}, ранговая автокорреляция "
        f"{AUTOCORR_ASSUMED} (время рассасывания сигнала "
        f"{1.0 / (1.0 - AUTOCORR_ASSUMED):.0f} баров), доля прогноза, доходящая до весов, "
        f"{TC_LONG_ONLY} для книги без коротких позиций и {TC_BETA_NEUTRAL} для "
        f"бета-нейтральной.",
        "",
        f"Вселенная оценивания измерена на панели: медиана {u['fit_median_names']:.0f} имён "
        f"на окне обучения ({u['fit_bars']} баров) и {u['gate_median_names']:.0f} имён на "
        f"окне допуска ({u['gate_bars']} баров).",
        "",
        "## Потолок IR",
        "",
        "| имён во вселенной | ставок в году | k книги | потолок B1 | потолок B2 |",
        "|---|---|---|---|---|",
    ]
    for n in widths:
        c = ceilings[str(n)]
        mark = " (сейчас)" if n == n_now else ""
        lines.append(f"| {n}{mark} | {c['breadth']:.0f} | {c['book_size_k']} | "
                     f"{c['b1_long_only']:.2f} | {c['b2_beta_neutral']:.2f} |")
    lines += [
        "",
        "Результат выше потолка разбирается как подозрение на дефект: утечка, переобучение "
        "или неучтённые издержки. Потолок пересчитывается вместе с шириной вселенной.",
        "",
        "## Что окно способно подтвердить",
        "",
        "| окно | баров | SE(средний RankIC) | t при IC = 0.03 | SE(Sharpe) при SR = 1.5 |",
        "|---|---|---|---|---|",
    ]
    for w in windows:
        lines.append(f"| {w.name} | {w.bars} | {w.se_mean_ic:.4f} | {w.ic_tstat:.1f} | "
                     f"{w.se_sharpe:.2f} |")
    lines += [
        "",
        f"Подтвердить средний RankIC {IC_ASSUMED} на уровне двух стандартных ошибок при "
        f"{n_now} именах требует {report['confirmation']['bars_to_confirm_ic']:.0f} баров, "
        f"около {report['confirmation']['bars_to_confirm_ic'] / BARS_PER_YEAR * 12:.0f} "
        f"месяцев. Подтвердить IR "
        f"{ceilings[n_str]['b1_long_only']:.2f} по годовому Sharpe требует "
        f"{report['confirmation']['years_to_confirm_ir_b1']:.0f} лет.",
        "",
        f"Отсюда правило для отложенной выборки {TEST_START.date()}..{TEST_END.date()}: она "
        "способна подтвердить знак и порядок величины и неспособна подтвердить величину. "
        "Вердикт выносится по среднему RankIC, книжные метрики контрольные.",
        "",
    ]
    OUT_MD.write_text("\n".join(lines))
    print("\n".join(lines))
    print(f"записано в {OUT_JSON} и {OUT_MD}")


if __name__ == "__main__":
    main()
