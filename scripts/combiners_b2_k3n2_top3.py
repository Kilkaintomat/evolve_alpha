#!/usr/bin/env python
"""Сравнение топ-3 комбайнеров базового набора (347 факторов) и strong (263).

Данные: experiments/holdout26_combiners/{b2_k3n2, b2_k3n2_strong}/
(счёт: scripts/combiners_b2_k3n2.py, отчёты: combiners_b2_k3n2_report.py).
По каждому окну берутся 3 лучших комбайнера по net_pnl из каждого набора.
Метрики комбайнеров из json, бенчмарков из дневных рядов; Sharpe и Sortino
сырые, без вычета RUONIA (правило 2026-07-30).

Выход: experiments/holdout26_combiners/b2_k3n2_compare/
  metrics_top3.csv, summary_top3.md
  figs/fig_top3_<win>.pdf|png   6 кривых (база пунктиром, strong сплошной)
                                + MCFTRR/IMOEX/RUONIA

Запуск: PYTHONPATH=src .venv/bin/python scripts/combiners_b2_k3n2_top3.py
"""
from __future__ import annotations

import json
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

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
ARMS = ["equal_rank_fit", "ic_blend", "ridge", "elasticnet",
        "lightgbm", "lightgbm_wf", "xgboost", "logreg", "lambdarank", "alstm"]
ARM_COLORS = {"equal_rank_fit": INK,
              "ic_blend": "#2F6DA3", "ridge": "#B4622B",
              "elasticnet": "#1E5631", "lightgbm": "#6B3FA0",
              "lightgbm_wf": "#7A1F12",
              "xgboost": "#8F7A1E", "logreg": "#A83250", "lambdarank": "#3A8F8A",
              "alstm": "#C46A9E"}
# база пунктиром, strong сплошной; бенчмарки серые, стили как в остальных фигурах
SET_LS = {"347": (0, (4, 2)), "263": "-"}
BENCH_STYLE = {"mcftrr_ret": ("MCFTRR", "#444444", "--"),
               "imoex_ret": ("IMOEX ценовой", MUT, "-."),
               "ruonia_ret": ("RUONIA", "#8A8983", ":")}
WINDOWS = {"fit": "2014–2022, in-sample для обучаемых",
           "val": "2023–2024",
           "w202501": "январь 2025 – июль 2026",
           "w202601": "январь – июль 2026",
           "w202603": "март – июль 2026"}
METRICS = ("net_pnl", "cagr", "sharpe", "sortino", "calmar", "max_drawdown")
BT_NOTE = ("книга B2 (бета-нейтральные хвосты, k=3 имени на ногу, drop-n=2, "
           "комиссия 3 бп за сторону, исполнение close t+1); обучаемые "
           "комбайнеры фитятся на TRAIN 2014-2022, recency 252; панель "
           "data/panel_holdout_202603_202607")

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT,
    "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})


def _f(v: float, spec: str) -> str:
    return format(v, spec) if v is not None and np.isfinite(v) else "n/a"


def bench_metrics(path: pd.Series) -> dict:
    p = path.dropna()
    arr = p.to_numpy(dtype=float)
    ret = p.pct_change().dropna().to_numpy(dtype=float)
    n = max(len(arr), 1)
    dd = 1.0 - arr / np.maximum.accumulate(arr)
    return {"net_pnl": float(arr[-1] - 1.0),
            "cagr": float(arr[-1] ** (252.0 / n) - 1.0),
            "sharpe": float(raw_sharpe(ret)),
            "sortino": float(raw_sortino(ret)),
            "calmar": float(calmar_from_path(arr)),
            "max_drawdown": float(dd.max()) if len(arr) else float("nan")}


def load_set(base: Path) -> dict[str, dict]:
    rows = {}
    for arm in ARMS:
        p = base / f"{arm}__b2k3n2.json"
        if p.is_file():
            rows[arm] = json.loads(p.read_text())
    if not rows:
        raise SystemExit(f"нет результатов в {base}")
    return rows


def main() -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    data = {key: load_set(base) for key, (base, _) in SETS.items()}

    # топ-3 по net_pnl на каждом окне в каждом наборе
    top3: dict[str, dict[str, list[str]]] = {}
    for win in WINDOWS:
        top3[win] = {}
        for key, rows in data.items():
            ranked = sorted(rows, key=lambda a: -rows[a]["windows"][win]["net_pnl"])
            top3[win][key] = ranked[:3]

    # --- таблицы -------------------------------------------------------------
    recs = []
    lines = ["# Топ-3 комбайнера: база 347 факторов против strong 263, "
             "книга B2 k=3/n_drop=2", "",
             BT_NOTE + ".", "",
             "По каждому окну 3 лучших комбайнера каждого набора по net_pnl. "
             "На окне fit обучаемые комбайнеры оцениваются на собственной "
             "обучающей выборке.", ""]
    for win, wlabel in WINDOWS.items():
        lines += [f"## Окно {win}: {wlabel}", "",
                  "| набор | комбайнер | net_pnl | cagr | sharpe | sortino "
                  "| calmar | mdd |",
                  "|---|---|---|---|---|---|---|---|"]
        for key, (base, slabel) in SETS.items():
            for j, arm in enumerate(top3[win][key]):
                c = data[key][arm]["windows"][win]
                recs.append({"window": win, "set": slabel, "combiner": arm,
                             "rank": j + 1, **{m: c.get(m) for m in METRICS}})
                lines.append(
                    f"| {slabel if j == 0 else ''} | {arm} "
                    f"| {_f(c['net_pnl'], '+.1%')} | {_f(c['cagr'], '+.1%')} "
                    f"| {_f(c['sharpe'], '+.2f')} | {_f(c['sortino'], '+.2f')} "
                    f"| {_f(c['calmar'], '+.2f')} "
                    f"| {_f(c['max_drawdown'], '.1%')} |")
        bench = pd.read_csv(SETS["347"][0] / f"benchmarks_{win}.csv",
                            index_col=0, parse_dates=True)
        for col, (blabel, _c, _ls) in BENCH_STYLE.items():
            path = (1 + bench[col].fillna(0)).cumprod()
            bm = bench_metrics(path)
            recs.append({"window": win, "set": "бенчмарк", "combiner": blabel,
                         "rank": None, **bm})
            lines.append(
                f"| бенчмарк | {blabel} | {_f(bm['net_pnl'], '+.1%')} "
                f"| {_f(bm['cagr'], '+.1%')} | {_f(bm['sharpe'], '+.2f')} "
                f"| {_f(bm['sortino'], '+.2f')} | {_f(bm['calmar'], '+.2f')} "
                f"| {_f(bm['max_drawdown'], '.1%')} |")
        lines.append("")
    pd.DataFrame(recs).to_csv(OUT / "metrics_top3.csv", index=False,
                              float_format="%.6g")

    # --- equal_rank_fit против lightgbm по каузальным окнам ------------------
    lines += ["## equal_rank_fit против lightgbm, оба набора "
              "(жирным лучший в окне; mdd: меньше = лучше)", "",
              "| окно | набор, метод | pnl | cagr | sharpe | sortino "
              "| calmar | mdd | время |",
              "|---|---|---|---|---|---|---|---|---|"]
    duel = [(key, arm) for key in SETS for arm in ("equal_rank_fit", "lightgbm")]
    for win in WINDOWS:
        if win == "fit":
            continue
        cells = {(key, arm): data[key][arm]["windows"][win]
                 for key, arm in duel}
        best = {}
        for m in METRICS:
            vals = {ka: c[m] for ka, c in cells.items()
                    if c.get(m) is not None and np.isfinite(c[m])}
            if vals:
                pick = min if m == "max_drawdown" else max
                best[m] = pick(vals, key=vals.get)
        for j, (key, arm) in enumerate(duel):
            c = cells[(key, arm)]
            sec = data[key][arm]["seconds"]

            def cell(m: str, spec: str) -> str:
                s = _f(c[m], spec)
                return f"**{s}**" if best.get(m) == (key, arm) else s

            name = f"{key} {'equal_rank' if arm == 'equal_rank_fit' else arm}"
            lines.append(
                f"| {win if j == 0 else ''} | {name} "
                f"| {cell('net_pnl', '+.1%')} | {cell('cagr', '+.1%')} "
                f"| {cell('sharpe', '+.2f')} | {cell('sortino', '+.2f')} "
                f"| {cell('calmar', '+.2f')} | {cell('max_drawdown', '.1%')} "
                f"| {sec:.0f} с |")
        # бенчмарки справочно, в конкурсе жирного не участвуют
        bench = pd.read_csv(SETS["347"][0] / f"benchmarks_{win}.csv",
                            index_col=0, parse_dates=True)
        for col, blabel in (("ruonia_ret", "RUONIA"),
                            ("imoex_ret", "IMOEX ценовой")):
            bm = bench_metrics((1 + bench[col].fillna(0)).cumprod())
            lines.append(
                f"|  | {blabel} | {_f(bm['net_pnl'], '+.1%')} "
                f"| {_f(bm['cagr'], '+.1%')} | {_f(bm['sharpe'], '+.2f')} "
                f"| {_f(bm['sortino'], '+.2f')} | {_f(bm['calmar'], '+.2f')} "
                f"| {_f(bm['max_drawdown'], '.1%')} | |")
    lines.append("")
    (OUT / "summary_top3.md").write_text("\n".join(lines))
    print("wrote metrics_top3.csv / summary_top3.md")

    # --- фигуры --------------------------------------------------------------
    def _headroom(ax, frac: float) -> None:
        lo, hi = ax.get_ylim()
        if ax.get_yscale() == "log":
            ax.set_ylim(lo, lo * (hi / lo) ** (1 + frac))
        else:
            ax.set_ylim(lo, hi + (hi - lo) * frac)

    for win, wlabel in WINDOWS.items():
        fig, ax = plt.subplots(figsize=(8.4, 3.8))
        ax.grid(axis="y", alpha=0.7)
        ax.set_axisbelow(True)
        for key, (base, slabel) in SETS.items():
            for arm in top3[win][key]:
                eq = pd.read_csv(base / f"daily_{arm}_{win}.csv",
                                 index_col=0, parse_dates=True)["equity"]
                ax.plot(eq.index, eq, color=ARM_COLORS[arm], ls=SET_LS[key],
                        lw=1.6 if key == "263" else 1.2,
                        label=f"{key} {arm}: {eq.iloc[-1] - 1:+.1%}")
        bench = pd.read_csv(SETS["347"][0] / f"benchmarks_{win}.csv",
                            index_col=0, parse_dates=True)
        for col, (blabel, c, ls) in BENCH_STYLE.items():
            beq = (1 + bench[col].fillna(0)).cumprod()
            ax.plot(beq.index, beq, color=c, lw=0.9, ls=ls,
                    label=f"{blabel}: {beq.iloc[-1] - 1:+.1%}")
        ax.axhline(1.0, color=MUT, lw=0.7)
        ax.set_ylabel("капитал, старт = 1")
        if win == "fit":
            ax.set_yscale("log")
            ax.set_ylabel("капитал, старт = 1 (лог)")
        ax.set_title(f"Топ-3 комбайнера 347 (пунктир) и 263 (сплошная), окно "
                     f"{win}: {wlabel},\nкнига B2 (бета-нейтральная, k=3 "
                     "drop=2, 3 бп)", fontsize=9, loc="left")
        fmt = {"w202603": "%d.%m", "fit": "%Y"}.get(win, "%m.%y")
        ax.xaxis.set_major_formatter(mdates.DateFormatter(fmt))
        _headroom(ax, 0.40)
        ax.legend(loc="upper left", frameon=False, fontsize=6.5,
                  ncol=3, columnspacing=1.2)
        for ext in ("pdf", "png"):
            fig.savefig(FIGS / f"fig_top3_{win}.{ext}")
        plt.close(fig)
        print(f"wrote fig_top3_{win}.pdf|png")


if __name__ == "__main__":
    main()
