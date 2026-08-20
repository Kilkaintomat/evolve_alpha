#!/usr/bin/env python
"""equal_rank_fit против lightgbm по трём контурам издержек, наборы 347 и 263.

Контуры (книга B2 k=3/n_drop=2, исполнение close t+1):
  base        комиссия 3 бп за сторону с оборота обеих ног (ряд net);
  honest      base + заём бумаг 2% годовых на короткий гросс (ACT/365) +
              полный дивиденд шорта, доплата 0.13 в экс-дату (ряд net_honest);
  with_ruonia honest + перекладка свободных денег (капитал минус длинная нога,
              ~50%) в RUONIA; выручка шорта не зарабатывает (ряд net_ruonia).

Данные: experiments/holdout26_combiners/{b2_k3n2, b2_k3n2_strong}/
daily_<arm>_<win>.csv (колонки net / net_honest / net_ruonia, счёт
scripts/combiners_b2_k3n2.py + combiners_b2_k3n2_honest.py) и
benchmarks_<win>.csv. Все метрики считаются одними формулами по дневным рядам;
Sharpe и Sortino сырые, без вычета RUONIA (правило 2026-07-30). У бенчмарков
издержек нет, их строки одинаковы во всех контурах.

Выход: experiments/holdout26_combiners/b2_k3n2_compare/
  summary_duel_contours.md      таблица на контур x окно, жирным лучший из
                                четырёх стратегий, бенчмарки строками
  metrics_duel_contours.csv     длинный формат: контур x окно x строка
  figs/fig_duel_<contour>_<win>.pdf|png  4 кривые (база пунктиром, strong
                                сплошной) + MCFTRR/IMOEX/RUONIA, итоги в легенде

Запуск: PYTHONPATH=src .venv/bin/python scripts/combiners_duel_contours.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from series_raw_metrics import raw_sharpe, raw_sortino  # noqa: E402
from foundation.scoring import calmar_from_path  # noqa: E402

COMB = ROOT / "experiments" / "holdout26_combiners"
SETS = {"347": (COMB / "b2_k3n2", "база 347"),
        "263": (COMB / "b2_k3n2_strong", "strong 263")}
OUT = COMB / "b2_k3n2_compare"
FIGS = OUT / "figs"
ARMS = {"equal_rank_fit": "equal_rank", "lightgbm": "lightgbm"}
CONTOURS = {
    "base": ("net", "обычный: комиссия 3 бп"),
    "honest": ("net_honest", "честный: 3 бп + заём 2% + полный дивиденд шорта"),
    "with_ruonia": ("net_ruonia",
                    "честный + перекладка свободных денег (~50%) в RUONIA"),
}
WINDOWS = {"fit": "2014–2022, in-sample для обучаемых",
           "val": "2023–2024",
           "w202501": "январь 2025 – июль 2026",
           "w202601": "январь – июль 2026",
           "w202603": "март – июль 2026"}
METRICS = ("net_pnl", "cagr", "sharpe", "sortino", "calmar", "max_drawdown")
MUT = "#6A7280"
SET_LS = {"347": (0, (4, 2)), "263": "-"}
PALETTE = ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728"]
BENCH_STYLE = {"mcftrr_ret": ("MCFTRR", "#444444", "--"),
               "imoex_ret": ("IMOEX ценовой", MUT, "-."),
               "ruonia_ret": ("RUONIA", "#8A8983", ":")}

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT,
    "text.color": "#20242B", "axes.labelcolor": "#20242B",
    "grid.color": "#E3E6EA", "grid.linewidth": 0.6,
})


def _f(v: float, spec: str) -> str:
    return format(v, spec) if v is not None and np.isfinite(v) else "n/a"


def series_metrics(ret: np.ndarray) -> dict:
    path = np.cumprod(1.0 + ret)
    n = max(len(path), 1)
    dd = 1.0 - path / np.maximum.accumulate(path)
    return {"net_pnl": float(path[-1] - 1.0) if len(path) else 0.0,
            "cagr": float(path[-1] ** (252.0 / n) - 1.0) if len(path) else 0.0,
            "sharpe": float(raw_sharpe(ret)),
            "sortino": float(raw_sortino(ret)),
            "calmar": float(calmar_from_path(path)),
            "max_drawdown": float(dd.max()) if len(path) else float("nan")}


def main() -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    # daily[(key, arm, win)] = DataFrame с net / net_honest / net_ruonia
    daily: dict[tuple[str, str, str], pd.DataFrame] = {}
    for key, (base, _) in SETS.items():
        for arm in ARMS:
            for win in WINDOWS:
                d = pd.read_csv(base / f"daily_{arm}_{win}.csv",
                                index_col=0, parse_dates=True)
                for col in ("net_honest", "net_ruonia"):
                    if col not in d.columns:
                        raise SystemExit(
                            f"{base}/daily_{arm}_{win}.csv: нет {col}, сначала "
                            "scripts/combiners_b2_k3n2_honest.py")
                daily[(key, arm, win)] = d

    recs = []
    lines = ["# equal_rank_fit против lightgbm по трём контурам издержек, "
             "наборы 347 и 263, книга B2 k=3/n_drop=2", "",
             "Бэктест B2 (бета-нейтральные хвосты, исполнение close t+1), "
             "панель data/panel_holdout_202603_202607; обучаемый lightgbm "
             "фитится на TRAIN 2014-2022 (recency 252), окно fit для него "
             "in-sample. Sharpe и Sortino сырые, без вычета RUONIA. Жирным "
             "лучший из четырёх стратегий контура (mdd: меньше = лучше); "
             "у бенчмарков издержек нет, их строки одинаковы во всех "
             "контурах.", ""]
    duel = [(key, arm) for key in SETS for arm in ARMS]
    for cont, (col, clabel) in CONTOURS.items():
        lines += [f"## Контур {cont}: {clabel}", ""]
        for win, wlabel in WINDOWS.items():
            cells = {(key, arm): series_metrics(
                daily[(key, arm, win)][col].to_numpy(dtype=float))
                for key, arm in duel}
            best = {}
            for mname in METRICS:
                vals = {ka: c[mname] for ka, c in cells.items()
                        if np.isfinite(c[mname])}
                if vals:
                    pick = min if mname == "max_drawdown" else max
                    best[mname] = pick(vals, key=vals.get)
            lines += [f"### Окно {win}: {wlabel}", "",
                      "| набор, метод | net_pnl | cagr | sharpe | sortino "
                      "| calmar | mdd |",
                      "|---|---|---|---|---|---|---|"]
            for key, arm in duel:
                c = cells[(key, arm)]
                recs.append({"contour": cont, "window": win,
                             "set": SETS[key][1], "combiner": arm, **c})

                def cell(mname: str, spec: str) -> str:
                    s = _f(c[mname], spec)
                    return (f"**{s}**" if best.get(mname) == (key, arm) else s)

                lines.append(
                    f"| {key} {ARMS[arm]} | {cell('net_pnl', '+.1%')} "
                    f"| {cell('cagr', '+.1%')} | {cell('sharpe', '+.2f')} "
                    f"| {cell('sortino', '+.2f')} | {cell('calmar', '+.2f')} "
                    f"| {cell('max_drawdown', '.1%')} |")
            bench = pd.read_csv(SETS["347"][0] / f"benchmarks_{win}.csv",
                                index_col=0, parse_dates=True)
            for bcol, (blabel, _c, _ls) in BENCH_STYLE.items():
                bm = series_metrics(bench[bcol].fillna(0.0).to_numpy(dtype=float))
                recs.append({"contour": cont, "window": win, "set": "бенчмарк",
                             "combiner": blabel, **bm})
                lines.append(
                    f"| {blabel} | {_f(bm['net_pnl'], '+.1%')} "
                    f"| {_f(bm['cagr'], '+.1%')} | {_f(bm['sharpe'], '+.2f')} "
                    f"| {_f(bm['sortino'], '+.2f')} "
                    f"| {_f(bm['calmar'], '+.2f')} "
                    f"| {_f(bm['max_drawdown'], '.1%')} |")
            lines.append("")
    pd.DataFrame(recs).to_csv(OUT / "metrics_duel_contours.csv", index=False,
                              float_format="%.6g")
    (OUT / "summary_duel_contours.md").write_text("\n".join(lines))
    print("wrote summary_duel_contours.md / metrics_duel_contours.csv",
          flush=True)

    # --- фигуры: окно x контур, 4 кривые + бенчмарки ------------------------
    for cont, (col, clabel) in CONTOURS.items():
        for win, wlabel in WINDOWS.items():
            fig, ax = plt.subplots(figsize=(8.0, 3.6))
            curves = sorted(
                duel, key=lambda ka: -series_metrics(
                    daily[(ka[0], ka[1], win)][col]
                    .to_numpy(dtype=float))["net_pnl"])
            for i, (key, arm) in enumerate(curves):
                ret = daily[(key, arm, win)][col]
                pnl = float(np.prod(1.0 + ret.to_numpy(dtype=float)) - 1.0)
                eq = (1.0 + ret).cumprod()
                ax.plot(eq.index, eq / eq.iloc[0], color=PALETTE[i],
                        ls=SET_LS[key], lw=1.3,
                        label=f"{SETS[key][1]}: {ARMS[arm]} {pnl:+.1%}")
            bench = pd.read_csv(SETS["347"][0] / f"benchmarks_{win}.csv",
                                index_col=0, parse_dates=True)
            for bcol, (blabel, bc, bls) in BENCH_STYLE.items():
                beq = (1.0 + bench[bcol].fillna(0.0)).cumprod()
                ax.plot(beq.index, beq, color=bc, ls=bls, lw=1.1,
                        label=f"{blabel} {float(beq.iloc[-1]) - 1.0:+.1%}")
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
            ax.set_title(f"Контур {cont}, окно {win}: {wlabel}")
            ax.set_ylabel("капитал, х от старта окна")
            ax.grid(True, axis="y")
            ax.legend(frameon=False, fontsize=7, ncol=2)
            for ext in ("pdf", "png"):
                fig.savefig(FIGS / f"fig_duel_{cont}_{win}.{ext}")
            plt.close(fig)
    print(f"фигуры: {FIGS}/fig_duel_<contour>_<win>.pdf|png", flush=True)


if __name__ == "__main__":
    main()
