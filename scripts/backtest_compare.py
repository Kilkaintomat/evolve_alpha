#!/usr/bin/env python
"""Сводное сравнение двух бэктестов одной книги: таблица метрик и графики капитала.

Читает готовые артефакты scripts/backtest.py двух прогонов (например, библиотека
selected/ против selected_strong/) и на каждом окне строит:
  * блок таблицы с шестью метриками (net_pnl, cagr, sharpe, sortino, calmar,
    max_drawdown) для обеих стратегий и трёх бенчмарков RUONIA / MCFTRR / IMOEX;
  * график капитала с обеими стратегиями и бенчмарками.

Метрики стратегий берутся из metrics.json соответствующего прогона (авторитет
симулятора); согласованность equity-файла с metrics.json проверяется по net_pnl.
Метрики бенчмарков считаются из колонок equity_<win>.csv по сырым формулам
(правило 07-30: Sharpe/Sortino без вычета RUONIA): sharpe/sortino sqrt(252),
calmar_from_path (MDD с полом 0.01, поэтому у монотонной RUONIA calmar упирается
в потолок 50 и носит справочный характер), cagr = path[-1]^(252/n) - 1.

Выход (--out): metrics_compare.csv (длинный формат), metrics_compare.md,
fig_compare_<win>.pdf|png на каждое окно.

Пример (все содержательные параметры выписаны):
    # base/strong: корни --out двух прогонов scripts/backtest.py
    # book b2: бета-нейтральные хвосты; окна должны быть уже посчитаны в обоих
    PYTHONPATH=src .venv/bin/python scripts/backtest_compare.py \
        --exp 22 \
        --base experiments/exp_22/backtest \
        --strong experiments/exp_22/backtest_strong \
        --book b2 \
        --windows full,fit,val,y2024,y2025,y2026 \
        --out experiments/exp_22/backtest_compare
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from foundation.scoring import calmar_from_path          # noqa: E402
from series_raw_metrics import raw_sharpe, raw_sortino   # noqa: E402

WIN_RU = {"full": "full 2014 — конец панели", "fit": "обучение 2014–2022",
          "val": "VAL 2023–2024", "y2024": "2024 год", "y2025": "2025 год",
          "y2026": "2026 год (до конца панели)",
          "w202501": "с 2025-01", "w202601": "с 2026-01", "w202603": "с 2026-03"}
BENCH_RU = {"ruonia": "RUONIA", "mcftrr": "MCFTRR (IMOEX полной доходности)",
            "imoex": "IMOEX (ценовой)"}
METRICS = ("net_pnl", "cagr", "sharpe", "sortino", "calmar", "max_drawdown")

# Палитра домашнего стиля (ср. scripts/holdout26_b1b2_figs.py)
C_BASE, C_STRONG = "#2F6DA3", "#1E5631"
C_MCFTRR, C_IMOEX, C_RUONIA = "#7A1F12", "#6A7280", "#444444"

RC = {
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": "#6A7280", "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": "#6A7280", "ytick.color": "#6A7280",
    "text.color": "#20242B", "axes.labelcolor": "#20242B",
    "grid.color": "#E3E6EA", "grid.linewidth": 0.6,
}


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


def load_run(out_root: Path, book: str) -> tuple[dict, Path]:
    mp = out_root / book / "metrics.json"
    if not mp.exists():
        raise SystemExit(f"нет {mp}: сначала scripts/backtest.py с нужными окнами")
    return json.loads(mp.read_text()), out_root / book


def fmt(v: float) -> str:
    if not np.isfinite(v):
        return "n/a"
    return f"{v:+.3f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exp", type=int, default=22)
    ap.add_argument("--base", default="experiments/exp_22/backtest",
                    help="корень --out первого прогона backtest.py")
    ap.add_argument("--strong", default="experiments/exp_22/backtest_strong",
                    help="корень --out второго прогона backtest.py")
    ap.add_argument("--label-base", default="база 347")
    ap.add_argument("--label-strong", default="strong 263")
    ap.add_argument("--book", choices=("b1", "b2"), default="b2")
    ap.add_argument("--windows", default="full,fit,val,y2024,y2025,y2026")
    ap.add_argument("--out", default="experiments/exp_22/backtest_compare")
    a = ap.parse_args()

    runs = {a.label_base: load_run(ROOT / a.base, a.book),
            a.label_strong: load_run(ROOT / a.strong, a.book)}
    # оба прогона обязаны быть одним типом бэктеста, иначе таблица сравнивает разное
    cards = {lbl: {k: m.get(k) for k in ("book", "k", "n_drop", "fee_bps", "signs")}
             for lbl, (m, _) in runs.items()}
    if len({json.dumps(c, sort_keys=True) for c in cards.values()}) != 1:
        raise SystemExit(f"параметры прогонов расходятся: {cards}")
    card = next(iter(cards.values()))
    bt_note = (f"бэктест: книга {card['book']} (бета-нейтральные хвосты), "
               f"top-k={card['k']}, n_drop={card['n_drop']}, "
               f"комиссия {card['fee_bps']:g} бп, исполнение close t+1, "
               f"знаки {card['signs']} (2014–2022, без look-ahead)"
               if card["book"] == "b2" else
               f"бэктест: книга {card['book']} (long-only top-k/drop-n), "
               f"top-k={card['k']}, n_drop={card['n_drop']}, "
               f"комиссия {card['fee_bps']:g} бп, исполнение close t+1, "
               f"знаки {card['signs']}")

    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(RC)

    wins = [w.strip() for w in a.windows.split(",") if w.strip()]
    rows_long = []
    md = [f"# exp_{a.exp}: сравнение бэктестов, {a.label_base} против {a.label_strong}",
          "", bt_note, "",
          "Метрики сырые, без вычета RUONIA (правило 07-30). Бенчмарки посчитаны "
          "по тем же формулам из тех же окон; у RUONIA просадка нулевая, поэтому "
          "её Calmar упирается в технический потолок и приведён справочно.", ""]

    for win in wins:
        eqs, mets = {}, {}
        for lbl, (m, bdir) in runs.items():
            if win not in m["windows"]:
                raise SystemExit(f"{lbl}: окна {win} нет в metrics.json, "
                                 f"перегоните backtest.py с --windows ...,{win}")
            eq = pd.read_csv(bdir / f"equity_{win}.csv", index_col=0,
                             parse_dates=True)
            eqs[lbl] = eq
            wm = m["windows"][win]
            mets[lbl] = {k: float(wm[k]) for k in METRICS}
            # Согласованность файла и карточки: произведение по колонке net.
            # Колонка strategy для сверки не годится: она нормирована на ПЕРВЫЙ
            # бар окна (equity/equity.iloc[0]) и теряет его доходность, а
            # net_pnl симулятора учитывает все бары.
            pnl_path = float((1.0 + eq["net"].dropna()).prod() - 1.0)
            if abs(pnl_path - wm["net_pnl"]) > 1e-6:
                raise SystemExit(f"{lbl}/{win}: equity-файл ({pnl_path:+.6f}) "
                                 f"расходится с metrics.json ({wm['net_pnl']:+.6f})")

        eq0 = eqs[a.label_base]
        bench = {b: bench_metrics(eq0[b]) for b in ("ruonia", "mcftrr", "imoex")}
        # бенчмарки в обоих файлах обязаны совпадать (одна панель, одно окно)
        eq1 = eqs[a.label_strong]
        for b in ("ruonia", "mcftrr", "imoex"):
            d = float(abs(eq0[b].dropna().iloc[-1] - eq1[b].dropna().iloc[-1]))
            if d > 1e-9:
                raise SystemExit(f"{win}: бенчмарк {b} расходится между прогонами ({d})")

        start = runs[a.label_base][0]["windows"][win]["start"]
        stop = runs[a.label_base][0]["windows"][win]["stop"]
        md += [f"## {WIN_RU.get(win, win)} ({start}..{stop})", "",
               "| ряд | PnL | CAGR | Sharpe | Sortino | Calmar | MDD |",
               "|---|---|---|---|---|---|---|"]
        ordered = [(lbl, mets[lbl]) for lbl in runs] + \
                  [(BENCH_RU[b], bench[b]) for b in ("ruonia", "mcftrr", "imoex")]
        for name, mm in ordered:
            md.append(f"| {name} | {mm['net_pnl']*100:+.1f}% | {mm['cagr']*100:+.1f}% | "
                      f"{fmt(mm['sharpe'])} | {fmt(mm['sortino'])} | {fmt(mm['calmar'])} | "
                      f"{mm['max_drawdown']*100:.1f}% |")
            rows_long.append({"window": win, "start": start, "stop": stop,
                              "series": name, **mm})
        md.append("")

        fig, ax = plt.subplots(figsize=(7.2, 3.4))
        s0 = eq0["strategy"].dropna()
        s1 = eq1["strategy"].dropna()
        ax.plot(s0.index, s0, color=C_BASE, lw=1.4,
                label=f"{a.label_base} (x{s0.iloc[-1]:.2f})")
        ax.plot(s1.index, s1, color=C_STRONG, lw=1.4,
                label=f"{a.label_strong} (x{s1.iloc[-1]:.2f})")
        for b, color, ls in (("mcftrr", C_MCFTRR, "--"), ("imoex", C_IMOEX, "-."),
                             ("ruonia", C_RUONIA, ":")):
            p = eq0[b].dropna()
            ax.plot(p.index, p, color=color, lw=1.0, ls=ls,
                    label=f"{BENCH_RU[b]} (x{p.iloc[-1]:.2f})")
        ax.set_title(f"exp_{a.exp}: {WIN_RU.get(win, win)} {start}..{stop}")
        ax.set_ylabel("капитал, х от старта окна")
        ax.grid(True, axis="y")
        ax.legend(frameon=False, fontsize=8)
        fig.text(0.01, -0.04, bt_note, fontsize=7, color="#6A7280")
        for ext in ("pdf", "png"):
            fig.savefig(out / f"fig_compare_{win}.{ext}")
        plt.close(fig)
        print(f"{win}: {a.label_base} {mets[a.label_base]['net_pnl']:+.1%} / "
              f"{a.label_strong} {mets[a.label_strong]['net_pnl']:+.1%} / "
              f"MCFTRR {bench['mcftrr']['net_pnl']:+.1%} / "
              f"RUONIA {bench['ruonia']['net_pnl']:+.1%}", flush=True)

    pd.DataFrame(rows_long).to_csv(out / "metrics_compare.csv", index=False)
    (out / "metrics_compare.md").write_text("\n".join(md) + "\n")
    print(f"-> {out}/metrics_compare.{{csv,md}} и fig_compare_<окно>.pdf|png")


if __name__ == "__main__":
    main()
