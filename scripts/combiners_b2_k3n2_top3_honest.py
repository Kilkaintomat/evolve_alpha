#!/usr/bin/env python
"""Топ-3 комбайнеров базового набора (347) и strong (263) на ЧЕСТНОМ бэктесте.

Та же структура, что summary_top3.md (scripts/combiners_b2_k3n2_top3.py), но
все метрики считаются по ряду net_honest: net (комиссия 3 бп) минус заём бумаг
2% годовых на короткий гросс (ACT/365) минус доплата 0.13 дивиденда шорта в
экс-дату; упущенная ставка на выручку не вычитается (конвенция 2026-08-14,
счёт оверлея: scripts/combiners_b2_k3n2_honest.py).

Данные: experiments/holdout26_combiners/{b2_k3n2, b2_k3n2_strong}/
daily_<arm>_<win>.csv (колонка net_honest) и benchmarks_<win>.csv. Метрики
комбайнеров и бенчмарков считаются одними формулами по дневным рядам; Sharpe и
Sortino сырые, без вычета RUONIA (правило 2026-07-30). Ранжирование топ-3
по net_pnl_honest.

Выход: experiments/holdout26_combiners/b2_k3n2_compare/
  metrics_top3_honest.csv, summary_top3_honest.md
  figs/fig_top3_honest_<win>.pdf|png  6 честных кривых (база пунктиром,
                                      strong сплошной) + MCFTRR/IMOEX/RUONIA

Запуск: PYTHONPATH=src .venv/bin/python scripts/combiners_b2_k3n2_top3_honest.py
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
           "исполнение close t+1); честные издержки: комиссия 3 бп за сторону, "
           "заём бумаг 2% годовых на короткий гросс (ACT/365), полный дивиденд "
           "шорта (доплата 0.13 в экс-дату); упущенная ставка на выручку не "
           "вычитается; обучаемые комбайнеры фитятся на TRAIN 2014-2022, "
           "recency 252; панель data/panel_holdout_202603_202607")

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


def series_metrics(ret: np.ndarray) -> dict:
    """Метрики дневного ряда доходностей: одна формула для армов и бенчмарков."""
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
    # cards[key][arm][win] = метрики честного ряда; paths для фигур
    cards: dict[str, dict[str, dict[str, dict]]] = {}
    hpaths: dict[str, dict[str, dict[str, pd.Series]]] = {}
    seconds: dict[str, dict[str, float]] = {}
    for key, (base, _) in SETS.items():
        cards[key], hpaths[key], seconds[key] = {}, {}, {}
        for arm in ARMS:
            jp = base / f"{arm}__b2k3n2.json"
            if not jp.is_file():
                continue
            seconds[key][arm] = float(json.loads(jp.read_text())
                                      .get("seconds", float("nan")))
            cards[key][arm], hpaths[key][arm] = {}, {}
            for win in WINDOWS:
                dp = base / f"daily_{arm}_{win}.csv"
                if not dp.is_file():
                    continue
                daily = pd.read_csv(dp, index_col=0, parse_dates=True)
                if "net_honest" not in daily.columns:
                    raise SystemExit(f"{dp}: нет net_honest, сначала "
                                     "scripts/combiners_b2_k3n2_honest.py")
                ret = daily["net_honest"].to_numpy(dtype=float)
                cards[key][arm][win] = series_metrics(ret)
                eq = (1.0 + daily["net_honest"]).cumprod()
                hpaths[key][arm][win] = eq / eq.iloc[0]

    top3: dict[str, dict[str, list[str]]] = {}
    for win in WINDOWS:
        top3[win] = {}
        for key in SETS:
            ranked = sorted((a for a in cards[key] if win in cards[key][a]),
                            key=lambda a: -cards[key][a][win]["net_pnl"])
            top3[win][key] = ranked[:3]

    # --- таблицы -------------------------------------------------------------
    recs = []
    lines = ["# Топ-3 комбайнера на честном бэктесте: база 347 факторов "
             "против strong 263, книга B2 k=3/n_drop=2", "",
             BT_NOTE + ".", "",
             "По каждому окну 3 лучших комбайнера каждого набора по честному "
             "net_pnl. На окне fit обучаемые комбайнеры оцениваются на "
             "собственной обучающей выборке. У бенчмарков издержек нет, их "
             "строки совпадают с базовой сводкой.", ""]
    for win, wlabel in WINDOWS.items():
        lines += [f"## Окно {win}: {wlabel}", "",
                  "| набор | комбайнер | net_pnl | cagr | sharpe | sortino "
                  "| calmar | mdd |",
                  "|---|---|---|---|---|---|---|---|"]
        for key, (base, slabel) in SETS.items():
            for j, arm in enumerate(top3[win][key]):
                c = cards[key][arm][win]
                recs.append({"window": win, "set": slabel, "combiner": arm,
                             "rank": j + 1, **c})
                lines.append(
                    f"| {slabel if j == 0 else ''} | {arm} "
                    f"| {_f(c['net_pnl'], '+.1%')} | {_f(c['cagr'], '+.1%')} "
                    f"| {_f(c['sharpe'], '+.2f')} | {_f(c['sortino'], '+.2f')} "
                    f"| {_f(c['calmar'], '+.2f')} "
                    f"| {_f(c['max_drawdown'], '.1%')} |")
        bench = pd.read_csv(SETS["347"][0] / f"benchmarks_{win}.csv",
                            index_col=0, parse_dates=True)
        for col, (blabel, _c, _ls) in BENCH_STYLE.items():
            bm = series_metrics(bench[col].fillna(0.0).to_numpy(dtype=float))
            recs.append({"window": win, "set": "бенчмарк", "combiner": blabel,
                         "rank": None, **bm})
            lines.append(
                f"| бенчмарк | {blabel} | {_f(bm['net_pnl'], '+.1%')} "
                f"| {_f(bm['cagr'], '+.1%')} | {_f(bm['sharpe'], '+.2f')} "
                f"| {_f(bm['sortino'], '+.2f')} | {_f(bm['calmar'], '+.2f')} "
                f"| {_f(bm['max_drawdown'], '.1%')} |")
        lines.append("")
    pd.DataFrame(recs).to_csv(OUT / "metrics_top3_honest.csv", index=False,
                              float_format="%.6g")

    # --- equal_rank_fit против lightgbm по каузальным окнам ------------------
    lines += ["## equal_rank_fit против lightgbm, оба набора, честный ряд "
              "(жирным лучший в окне; mdd: меньше = лучше)", "",
              "| окно | набор, метод | pnl | cagr | sharpe | sortino "
              "| calmar | mdd | время |",
              "|---|---|---|---|---|---|---|---|---|"]
    duel = [(key, arm) for key in SETS for arm in ("equal_rank_fit", "lightgbm")]
    for win in WINDOWS:
        if win == "fit":
            continue
        cells = {(key, arm): cards[key][arm][win] for key, arm in duel}
        best = {}
        for m in METRICS:
            vals = {ka: c[m] for ka, c in cells.items()
                    if c.get(m) is not None and np.isfinite(c[m])}
            if vals:
                pick = min if m == "max_drawdown" else max
                best[m] = pick(vals, key=vals.get)
        for j, (key, arm) in enumerate(duel):
            c = cells[(key, arm)]
            sec = seconds[key].get(arm, float("nan"))

            def cell(m: str, spec: str) -> str:
                s = _f(c[m], spec)
                return f"**{s}**" if best.get(m) == (key, arm) else s

            name = f"{key} {'equal_rank' if arm == 'equal_rank_fit' else arm}"
            lines.append(
                f"| {win if j == 0 else ''} | {name} "
                f"| {cell('net_pnl', '+.1%')} | {cell('cagr', '+.1%')} "
                f"| {cell('sharpe', '+.2f')} | {cell('sortino', '+.2f')} "
                f"| {cell('calmar', '+.2f')} | {cell('max_drawdown', '.1%')} "
                f"| {_f(sec, '.0f')} с |")
        bench = pd.read_csv(SETS["347"][0] / f"benchmarks_{win}.csv",
                            index_col=0, parse_dates=True)
        for col, blabel in (("ruonia_ret", "RUONIA"),
                            ("imoex_ret", "IMOEX ценовой")):
            bm = series_metrics(bench[col].fillna(0.0).to_numpy(dtype=float))
            lines.append(
                f"|  | {blabel} | {_f(bm['net_pnl'], '+.1%')} "
                f"| {_f(bm['cagr'], '+.1%')} | {_f(bm['sharpe'], '+.2f')} "
                f"| {_f(bm['sortino'], '+.2f')} | {_f(bm['calmar'], '+.2f')} "
                f"| {_f(bm['max_drawdown'], '.1%')} | |")
    lines.append("")
    (OUT / "summary_top3_honest.md").write_text("\n".join(lines))
    print("wrote metrics_top3_honest.csv / summary_top3_honest.md", flush=True)

    # --- фигуры: топ-3 каждого набора, честные кривые ------------------------
    # контрастная палитра tab10 по позиции линии (не по комбайнеру): шесть
    # кривых различимы попарно, итог окна в подписи легенды, лучший сверху
    palette = ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728", "#9467BD",
               "#8C564B", "#E377C2", "#17BECF"]
    for win, wlabel in WINDOWS.items():
        fig, ax = plt.subplots(figsize=(8.4, 3.8))
        curves = [(key, arm) for key in SETS for arm in top3[win][key]]
        curves.sort(key=lambda ka: -cards[ka[0]][ka[1]][win]["net_pnl"])
        for i, (key, arm) in enumerate(curves):
            eq = hpaths[key][arm][win]
            # цифра легенды = net_pnl таблицы (включая первый бар окна), а не
            # итог нормированной кривой: они расходятся на доходность первого бара
            pnl = cards[key][arm][win]["net_pnl"]
            ax.plot(eq.index, eq, color=palette[i % len(palette)],
                    ls=SET_LS[key], lw=1.3,
                    label=f"{SETS[key][1]}: {arm} {pnl:+.1%}")
        bench = pd.read_csv(SETS["347"][0] / f"benchmarks_{win}.csv",
                            index_col=0, parse_dates=True)
        for col, (blabel, bc, bls) in BENCH_STYLE.items():
            beq = (1.0 + bench[col].fillna(0.0)).cumprod()
            ax.plot(beq.index, beq, color=bc, ls=bls, lw=1.1,
                    label=f"{blabel} {float(beq.iloc[-1]) - 1.0:+.1%}")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax.set_title(f"Честный бэктест, топ-3 обоих наборов, окно {win}: "
                     f"{wlabel}")
        ax.set_ylabel("капитал, х от старта окна")
        ax.grid(True, axis="y")
        ax.legend(frameon=False, fontsize=7, ncol=3)
        for ext in ("pdf", "png"):
            fig.savefig(FIGS / f"fig_top3_honest_{win}.{ext}")
        plt.close(fig)
    print(f"фигуры: {FIGS}/fig_top3_honest_*.pdf|png", flush=True)


if __name__ == "__main__":
    main()
