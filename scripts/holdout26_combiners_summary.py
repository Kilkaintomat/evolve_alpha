#!/usr/bin/env python
"""Сводка гонки комбайнеров на VAL: таблица и фигуры по картам обеих книг.

Данные: experiments/holdout26_combiners/<set>/{<arm>__val.json, daily_*.csv},
бенчмарки окна val из experiments/holdout26_b1/sweep/benchmarks_val.csv.

Выход: experiments/holdout26_combiners/
  summary.md, summary.json
  figs/combiners_val_b1.pdf, figs/combiners_val_b2.pdf
    (5 панелей-сетов, кривые = армы на лучшем (k, n_drop) книги, бенчмарки)

Запуск: PYTHONPATH=src .venv/bin/python scripts/holdout26_combiners_summary.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "experiments" / "holdout26_combiners"
FIGS = BASE / "figs"
FIGS.mkdir(exist_ok=True)
BENCH_CSV = ROOT / "experiments" / "holdout26_b1" / "sweep" / "benchmarks_val.csv"

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
SETS = {"exp_22": "exp_22 (F2 IC)", "exp_23": "exp_23 (F3 ICIR)",
        "exp_24": "exp_24 (F4 ricir)", "pool_a158": "alpha158 (пул)",
        "pool_a448": "alpha_448 (пул)"}
# equal_rank со знаками VAL удалён 2026-08-07 (look-ahead), якорь equal_rank_fit
ARMS = ["equal_rank_fit", "ic_blend", "ridge", "elasticnet",
        "lightgbm", "xgboost", "logreg", "lambdarank", "alstm"]
ARM_COLORS = {"equal_rank_fit": INK,
              "ic_blend": "#2F6DA3", "ridge": "#B4622B",
              "elasticnet": "#1E5631", "lightgbm": "#6B3FA0",
              "xgboost": "#8F7A1E", "logreg": "#A83250", "lambdarank": "#3A8F8A",
              "alstm": "#C46A9E"}
BENCH_STYLE = {"mcftrr_ret": ("MCFTRR", "#444444", "--"),
               "ruonia_ret": ("RUONIA", "#8A8983", ":")}

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT,
    "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})


def load_rows() -> list[dict]:
    rows = []
    for s in SETS:
        for arm in ARMS:
            p = BASE / s / f"{arm}__val.json"
            if p.is_file():
                rows.append(json.loads(p.read_text()))
    return rows


def summary(rows: list[dict]) -> None:
    lines = ["# Гонка комбайнеров на VAL 2023-2024 (лучший top-k/drop-n своей книги)",
             "",
             "Методы комбайнера из docs/ml_methods_onepage.pdf; из рекуррентных "
             "по решению заказчика оставлен только alstm (лучшая из трёх сетей "
             "по прежним гонкам). Обучаемые армы фитятся на TRAIN <= 2022-12-31 "
             "(recency 252, код стадии 3), alstm через NNCombiner (вход 20 "
             "баров); equal_rank_fit это преднастроенный П-21 со знаками FIT "
             "2014-2022 (арм со знаками VAL удалён как look-ahead). Пара "
             "(k, n_drop) взята по val net_pnl из fit-свипов holdout26_b{1,2}.", ""]
    for book in ("b1", "b2"):
        lines += [f"## Книга {book.upper()}", "",
                  "| сет | (k, n_drop) | арм | net_pnl | sharpe | mdd |",
                  "|---|---|---|---|---|---|"]
        for s, label in SETS.items():
            rs = [r for r in rows if r["set"] == s]
            if not rs:
                continue
            kn = rs[0]["best_kn"][book]
            rs = sorted(rs, key=lambda r: -r[book]["net_pnl"])
            for j, r in enumerate(rs):
                c = r[book]
                mark = " **<-- лучший**" if j == 0 else ""
                lines.append(
                    f"| {label if j == 0 else ''} "
                    f"| {'k=%d n=%d' % (kn['k'], kn['n_drop']) if j == 0 else ''} "
                    f"| {r['arm']}{mark} | {c['net_pnl']:+.1%} "
                    f"| {c['sharpe']:+.2f} | {c['max_drawdown']:.1%} |")
        lines.append("")
    (BASE / "summary.md").write_text("\n".join(lines))
    (BASE / "summary.json").write_text(json.dumps(rows, indent=1,
                                                  ensure_ascii=False))
    print("wrote summary.md / summary.json")




def _headroom(ax, frac: float = 0.25) -> None:
    """Резерв места под легенду сверху панели, лог-шкала учитывается."""
    lo, hi = ax.get_ylim()
    if ax.get_yscale() == "log":
        ax.set_ylim(lo, lo * (hi / lo) ** (1 + frac))
    else:
        ax.set_ylim(lo, hi + (hi - lo) * frac)

def figures() -> None:
    bench = pd.read_csv(BENCH_CSV, index_col=0, parse_dates=True)
    for book in ("b1", "b2"):
        fig, axes = plt.subplots(len(SETS), 1, figsize=(8.4, 3.0 * len(SETS)),
                                 sharex=True)
        for ax, (s, label) in zip(axes, SETS.items()):
            ax.grid(axis="y", alpha=0.7)
            ax.set_axisbelow(True)
            kn = None
            for arm in ARMS:
                p = BASE / s / f"daily_{arm}_{book}.csv"
                jp = BASE / s / f"{arm}__val.json"
                if not p.is_file() or not jp.is_file():
                    continue
                if kn is None:
                    kn = json.loads(jp.read_text())["best_kn"][book]
                eq = pd.read_csv(p, index_col=0, parse_dates=True)["equity"]
                eq = eq / eq.iloc[0]
                ax.plot(eq.index, eq, color=ARM_COLORS[arm],
                        lw=1.9 if arm == "equal_rank_fit" else 1.2,
                        label=f"{arm}: {eq.iloc[-1]-1:+.1%}")
            for col, (blabel, c, ls) in BENCH_STYLE.items():
                beq = (1 + bench[col].fillna(0)).cumprod()
                ax.plot(beq.index, beq, color=c, lw=1.2, ls=ls,
                        label=f"{blabel}: {beq.iloc[-1]-1:+.1%}")
            ax.axhline(1.0, color=MUT, lw=0.7)
            ax.set_ylabel("капитал, старт = 1")
            kn_txt = f", k={kn['k']} drop={kn['n_drop']}" if kn else ""
            ax.set_title(f"{label}{kn_txt}", fontsize=9, loc="left")
            _headroom(ax, 0.40)
            ax.legend(loc="upper left", frameon=False, fontsize=6,
                      ncol=4, columnspacing=1.2)
        axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%m.%y"))
        book_txt = ("книга B1 (long-only top-k/drop-n)" if book == "b1"
                    else "книга B2 (бета-нейтральная, k имён на ногу)")
        fig.suptitle(f"Комбайнеры на VAL 2023-2024 (выбор арма по val), {book_txt}",
                     fontsize=10, y=0.995)
        fig.tight_layout(rect=(0, 0, 1, 0.99))
        fig.savefig(FIGS / f"combiners_val_{book}.pdf")
        plt.close(fig)
        print(f"wrote combiners_val_{book}.pdf")


def main() -> None:
    rows = load_rows()
    if not rows:
        raise SystemExit("нет результатов в experiments/holdout26_combiners/")
    summary(rows)
    figures()


if __name__ == "__main__":
    main()
