#!/usr/bin/env python
"""Таблицы и фигуры гонки комбайнеров на книге B2 k=3/n_drop=2.

Данные: experiments/holdout26_combiners/b2_k3n2/
  {<arm>__b2k3n2.json, daily_<arm>_<win>.csv, benchmarks_<win>.csv}
(счёт: scripts/combiners_b2_k3n2.py). Метрики комбайнеров берутся из json
(авторитет симулятора), метрики бенчмарков считаются из дневных рядов.
Sharpe и Sortino сырые, без вычета RUONIA (правило 2026-07-30).

Выход туда же: metrics.csv (длинный: окно x комбайнер x 6 метрик, бенчмарки
строками), summary.md (таблица на окно), figs/fig_equity_<win>.pdf|png
(общая ось: кривые капитала 9 комбайнеров + MCFTRR/IMOEX/RUONIA) и
figs/fig_panels_<win>.pdf|png (сетка 3x3: каждый комбайнер в своей панели
против трёх бенчмарков).

Ключ --tag strong переключает на каталог b2_k3n2_strong (набор selected_strong),
--label задаёт подпись набора в заголовках.

Запуск: PYTHONPATH=src .venv/bin/python scripts/combiners_b2_k3n2_report.py
        PYTHONPATH=src .venv/bin/python scripts/combiners_b2_k3n2_report.py \
            --tag strong --label "exp_22 strong (263 фактора)"
"""
from __future__ import annotations

import argparse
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

BASE = ROOT / "experiments" / "holdout26_combiners" / "b2_k3n2"
FIGS = BASE / "figs"
LABEL = "exp_22"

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


def bench_metrics(path: pd.Series) -> dict:
    """Шесть метрик из пути капитала (нормирован на 1 в первом баре окна)."""
    p = path.dropna()
    arr = p.to_numpy(dtype=float)
    ret = p.pct_change().dropna().to_numpy(dtype=float)
    n = max(len(arr), 1)
    dd = 1.0 - arr / np.maximum.accumulate(arr)
    return {
        "net_pnl": float(arr[-1] - 1.0),
        "cagr": float(arr[-1] ** (252.0 / n) - 1.0),
        "sharpe": float(raw_sharpe(ret)),
        "sortino": float(raw_sortino(ret)),
        "calmar": float(calmar_from_path(arr)),
        "max_drawdown": float(dd.max()) if len(arr) else float("nan"),
    }


def _f(v: float, spec: str) -> str:
    """Формат с n/a вместо nan/inf (у RUONIA нет отрицательных дней)."""
    return format(v, spec) if v is not None and np.isfinite(v) else "n/a"


def load_rows() -> list[dict]:
    rows = []
    for arm in ARMS:
        p = BASE / f"{arm}__b2k3n2.json"
        if p.is_file():
            rows.append(json.loads(p.read_text()))
    if not rows:
        raise SystemExit(f"нет результатов в {BASE}: "
                         "сначала scripts/combiners_b2_k3n2.py")
    return rows


def bench_paths(win: str) -> dict[str, tuple[pd.Series, str, str]]:
    bench = pd.read_csv(BASE / f"benchmarks_{win}.csv",
                        index_col=0, parse_dates=True)
    return {label: ((1 + bench[col].fillna(0)).cumprod(), c, ls)
            for col, (label, c, ls) in BENCH_STYLE.items()}


def tables(rows: list[dict]) -> None:
    recs = []
    for r in rows:
        for win, c in r["windows"].items():
            recs.append({"window": win, "combiner": r["arm"],
                         "start": c["start"], "stop": c["stop"],
                         "n_days": c["n_days"],
                         **{m: c.get(m) for m in METRICS},
                         "in_sample": win == "fit" and r["arm"] != "lightgbm_wf"})
    for win in WINDOWS:
        bp = BASE / f"benchmarks_{win}.csv"
        if not bp.is_file():
            continue
        bench = pd.read_csv(bp, index_col=0, parse_dates=True)
        for col, (label, _c, _ls) in BENCH_STYLE.items():
            path = (1 + bench[col].fillna(0)).cumprod()
            recs.append({"window": win, "combiner": label,
                         "start": str(path.index[0].date()),
                         "stop": str(path.index[-1].date()),
                         "n_days": len(path),
                         **bench_metrics(path), "in_sample": False})
    df = pd.DataFrame(recs)
    order = {w: i for i, w in enumerate(WINDOWS)}
    df = df.sort_values(["window", "net_pnl"],
                        key=lambda s: s.map(order) if s.name == "window" else s,
                        ascending=[True, False])
    df.to_csv(BASE / "metrics.csv", index=False, float_format="%.6g")

    lines = [f"# Гонка комбайнеров ({LABEL}), книга B2 k=3/n_drop=2, "
             "пять окон", "",
             BT_NOTE + ".", "",
             "Комбайнеры (модели агрегации признаков): equal_rank_fit "
             "(П-21 со знаками FIT, без обучения), ic_blend, ridge, "
             "elasticnet, lightgbm, xgboost, logreg, lambdarank, alstm "
             "(NNCombiner, вход 20 баров). На окне fit обучаемые комбайнеры "
             "оцениваются на собственной обучающей выборке. lightgbm_wf "
             "(если посчитан) это walk-forward вариант lightgbm: перефит "
             "каждые 30 баров на скользящих 100 барах с подбором "
             "гиперпараметров optuna, его прогнозы вневыборочные на всех "
             "окнах, включая fit.", ""]
    for win, wlabel in WINDOWS.items():
        sub = df[df["window"] == win]
        if sub.empty:
            continue
        lines += [f"## Окно {win}: {wlabel}", "",
                  "| комбайнер | net_pnl | cagr | sharpe | sortino | calmar "
                  "| mdd |",
                  "|---|---|---|---|---|---|---|"]
        bench_names = [v[0] for v in BENCH_STYLE.values()]
        cmb_sub = sub[~sub["combiner"].isin(bench_names)]
        bench_sub = sub[sub["combiner"].isin(bench_names)]
        for j, (_, r) in enumerate(cmb_sub.iterrows()):
            mark = " **<-- лучший**" if j == 0 else ""
            lines.append(
                f"| {r['combiner']}{mark} | {_f(r['net_pnl'], '+.1%')} "
                f"| {_f(r['cagr'], '+.1%')} | {_f(r['sharpe'], '+.2f')} "
                f"| {_f(r['sortino'], '+.2f')} | {_f(r['calmar'], '+.2f')} "
                f"| {_f(r['max_drawdown'], '.1%')} |")
        for _, r in bench_sub.iterrows():
            lines.append(
                f"| {r['combiner']} | {_f(r['net_pnl'], '+.1%')} "
                f"| {_f(r['cagr'], '+.1%')} | {_f(r['sharpe'], '+.2f')} "
                f"| {_f(r['sortino'], '+.2f')} | {_f(r['calmar'], '+.2f')} "
                f"| {_f(r['max_drawdown'], '.1%')} |")
        lines.append("")
    (BASE / "summary.md").write_text("\n".join(lines))
    print("wrote metrics.csv / summary.md")


def _headroom(ax, frac: float = 0.25) -> None:
    """Резерв места под легенду сверху панели, лог-шкала учитывается."""
    lo, hi = ax.get_ylim()
    if ax.get_yscale() == "log":
        ax.set_ylim(lo, lo * (hi / lo) ** (1 + frac))
    else:
        ax.set_ylim(lo, hi + (hi - lo) * frac)


def figures(rows: list[dict]) -> None:
    FIGS.mkdir(exist_ok=True)
    have = {r["arm"] for r in rows}
    for win, wlabel in WINDOWS.items():
        arms_win = [a for a in ARMS if a in have
                    and (BASE / f"daily_{a}_{win}.csv").is_file()]
        if not arms_win:
            continue
        fig, ax = plt.subplots(figsize=(8.4, 3.8))
        ax.grid(axis="y", alpha=0.7)
        ax.set_axisbelow(True)
        for arm in arms_win:
            # equity = cumprod(1+net) с первого бара окна; НЕ нормировать на
            # eq.iloc[0]: это съедает доходность первого бара и метка легенды
            # расходится с net_pnl таблицы (гоча strategy-колонки backtest_compare)
            eq = pd.read_csv(BASE / f"daily_{arm}_{win}.csv",
                             index_col=0, parse_dates=True)["equity"]
            ax.plot(eq.index, eq, color=ARM_COLORS[arm],
                    lw=1.9 if arm == "equal_rank_fit" else 1.2,
                    label=f"{arm}: {eq.iloc[-1] - 1:+.1%}")
        for label, (beq, c, ls) in bench_paths(win).items():
            ax.plot(beq.index, beq, color=c, lw=1.2, ls=ls,
                    label=f"{label}: {beq.iloc[-1] - 1:+.1%}")
        ax.axhline(1.0, color=MUT, lw=0.7)
        ax.set_ylabel("капитал, старт = 1")
        if win == "fit":
            ax.set_yscale("log")
            ax.set_ylabel("капитал, старт = 1 (лог)")
        ax.set_title(f"Комбайнеры {LABEL}, окно {win}: {wlabel}, "
                     "книга B2 (бета-нейтральная, k=3 drop=2, 3 бп)",
                     fontsize=9, loc="left")
        fmt = {"w202603": "%d.%m", "fit": "%Y"}.get(win, "%m.%y")
        ax.xaxis.set_major_formatter(mdates.DateFormatter(fmt))
        _headroom(ax, 0.40)
        ax.legend(loc="upper left", frameon=False, fontsize=6.5,
                  ncol=3, columnspacing=1.2)
        for ext in ("pdf", "png"):
            fig.savefig(FIGS / f"fig_equity_{win}.{ext}")
        plt.close(fig)
        print(f"wrote fig_equity_{win}.pdf|png")


def figures_panels(rows: list[dict]) -> None:
    """Сетка 3x3: каждый комбайнер в своей панели против трёх бенчмарков."""
    FIGS.mkdir(exist_ok=True)
    have = {r["arm"] for r in rows}
    pnl = {(r["arm"], w): c["net_pnl"]
           for r in rows for w, c in r["windows"].items()}
    for win, wlabel in WINDOWS.items():
        cmbs = [a for a in ARMS if a in have
                and (BASE / f"daily_{a}_{win}.csv").is_file()]
        if not cmbs:
            continue
        benches = bench_paths(win)
        ncols = 3
        nrows = (len(cmbs) + ncols - 1) // ncols
        fig, axes = plt.subplots(nrows, ncols, figsize=(10.8, 2.4 * nrows),
                                 sharex=True, sharey=True, squeeze=False)
        for ax, cmb in zip(axes.flat, cmbs):
            ax.grid(axis="y", alpha=0.7)
            ax.set_axisbelow(True)
            for label, (beq, c, ls) in benches.items():
                ax.plot(beq.index, beq, color=c, lw=0.9, ls=ls, label=label)
            eq = pd.read_csv(BASE / f"daily_{cmb}_{win}.csv",
                             index_col=0, parse_dates=True)["equity"]
            ax.plot(eq.index, eq, color=ARM_COLORS[cmb], lw=1.5, label=cmb)
            ax.axhline(1.0, color=MUT, lw=0.6)
            ax.set_title(f"{cmb}: {pnl[(cmb, win)]:+.1%}",
                         fontsize=8.5, loc="left")
            if win == "fit":
                ax.set_yscale("log")
        for ax in axes.flat[len(cmbs):]:
            ax.set_visible(False)
        for ax in axes[:, 0]:
            ax.set_ylabel("капитал, старт = 1"
                          + (" (лог)" if win == "fit" else ""))
        fmt = {"w202603": "%d.%m", "fit": "%Y"}.get(win, "%m.%y")
        # панели узкие: без прореживания месячные тики слипаются
        locator = {"fit": mdates.YearLocator(2),
                   "val": mdates.MonthLocator(interval=3),
                   "w202501": mdates.MonthLocator(interval=3),
                   "w202601": mdates.MonthLocator(interval=1),
                   "w202603": mdates.MonthLocator(interval=1)}[win]
        for ax in axes.flat:
            ax.xaxis.set_major_locator(locator)
            ax.xaxis.set_major_formatter(mdates.DateFormatter(fmt))
            ax.tick_params(axis="x", labelsize=7)
        # sharex прячет подписи X у колонок со скрытой нижней панелью: вернуть
        for col in range(ncols):
            vis = [axes[r, col] for r in range(nrows)
                   if axes[r, col].get_visible()]
            if vis:
                vis[-1].tick_params(axis="x", labelbottom=True)
        handles = [plt.Line2D([], [], color=c, ls=ls, lw=1.2,
                              label=f"{label}: {beq.iloc[-1] - 1:+.1%}")
                   for label, (beq, c, ls) in benches.items()]
        fig.legend(handles=handles, loc="lower center", frameon=False,
                   fontsize=8, ncol=3, bbox_to_anchor=(0.5, -0.02))
        fig.suptitle(f"Комбайнеры {LABEL} по одному, окно {win}: {wlabel}, "
                     "книга B2 (бета-нейтральная, k=3 drop=2, 3 бп)",
                     fontsize=10, y=0.995)
        fig.tight_layout(rect=(0, 0.02, 1, 0.98))
        for ext in ("pdf", "png"):
            fig.savefig(FIGS / f"fig_panels_{win}.{ext}")
        plt.close(fig)
        print(f"wrote fig_panels_{win}.pdf|png")


def main() -> None:
    global BASE, FIGS, LABEL
    ap = argparse.ArgumentParser(description="таблицы и фигуры гонки комбайнеров")
    ap.add_argument("--tag", default="",
                    help="суффикс каталога расчёта, например strong "
                         "(вход b2_k3n2_strong)")
    ap.add_argument("--label", default=None,
                    help="подпись набора в заголовках (дефолт exp_22[ <tag>])")
    args = ap.parse_args()
    if args.tag:
        BASE = ROOT / "experiments" / "holdout26_combiners" / f"b2_k3n2_{args.tag}"
        FIGS = BASE / "figs"
    LABEL = args.label or ("exp_22" + (f" {args.tag}" if args.tag else ""))
    rows = load_rows()
    tables(rows)
    figures(rows)
    figures_panels(rows)


if __name__ == "__main__":
    main()
