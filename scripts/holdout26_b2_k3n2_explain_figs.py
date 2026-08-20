#!/usr/bin/env python
"""Поясняющие схемы отчёта docs/holdout26_b2_k3n2_src.

Двенадцать фигур одной визуальной системы (структурная инфографика, шрифт
PT Serif из fonts/ каталога отчёта, цвет несёт смысл: синий длинная сторона,
тёмно-красный короткая, зелёный итог, тёмно-синий процесс, серый только
вспомогательное):

  fig_pipeline     конвейер от данных до сделок
  fig_signal       как 347 факторов складываются в один сигнал
  fig_predict      что предсказывает сигнал: порядок остатков
  fig_ladder       сборка портфеля по рейтингу дня: рейтинг -> тройки -> веса
  fig_drop         смена состава день к дню и правило drop n=2
  fig_neutralize   скрытая ставка на рынок при равных весах и её снятие
  fig_neutral      на чём зарабатывает нейтральный портфель: спред троек
  fig_bridge       разложение результата: длинная нога, короткая, комиссия
  fig_topk         механика троек на реальных рангах марта-апреля 2026
  fig_funnel       воронка отбора 7268 -> 734 -> 347 -> 263
  fig_tests        шесть тестов по отдельности: что меряет и что режет
  fig_evolution    цикл эволюции и поколения появления факторов

Данные: experiments/holdout26_b2/trades_2026/ (+ explain/ из
holdout26_b2_k3n2_explain_prep.py), sweep_fit/exp_22/composite_p21fit.parquet,
experiments/exp_22/stage2_report*.json, docs/.../catalog_exp22.json. Скрипт
идемпотентный: при отсутствии входа фигура пропускается с warnings.warn.

Запуск (правило проекта: через tmux):
    .venv/bin/python scripts/holdout26_b2_k3n2_explain_figs.py
"""
from __future__ import annotations

import json
import os
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "experiments" / "holdout26_b2" / "trades_2026"
EXPL = DATA / "explain"
BENCH = ROOT / "experiments" / "holdout26_b2" / "sweep_fit" / "benchmarks_w202601.csv"
COMPOSITE = (ROOT / "experiments" / "holdout26_b2" / "sweep_fit" / "exp_22"
             / "composite_p21fit.parquet")
EXP22 = ROOT / "experiments" / "exp_22"
SRC = ROOT / "docs" / "holdout26_b2_k3n2_src"
CATALOG = SRC / "catalog_exp22.json"
FIGS = SRC / "figs"
PNG_DIR = Path(os.environ.get("EXPLAIN_PNG_DIR", ""))

# --- палитра: цвет закреплён за смыслом ------------------------------------
INK = "#20242B"        # текст и содержательные пометки
MUT = "#6A7280"        # только вспомогательное: оси, тики, рамки, стрелки
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"     # длинная сторона, покупка
C_RED = "#7A1F12"      # короткая сторона, продажа, отрицательный вердикт
C_GREEN = "#1E5631"    # итог, спред, положительный вердикт
C_NAVY = "#1F3A6E"     # процесс, структура, пороги
Z_PREP = "#EEF1F5"     # зона «один раз на истории»
Z_TRADE = "#F3F1EA"    # зона «каждый торговый день»
Z_BLUE = "#DCE6F0"
Z_RED = "#F6E9E5"
Z_RED_SOFT = "#FBF4F2"   # зона, которую снимает только строгий отбор

# шрифт документа: PT Serif лежит в fonts/ каталога отчёта
_FAMILY = "DejaVu Sans"
for _ttf in sorted((SRC / "fonts").glob("PTSerif-*.ttf")):
    font_manager.fontManager.addfont(str(_ttf))
    _FAMILY = "PT Serif"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.family": _FAMILY, "font.size": 9,
    "mathtext.fontset": "custom", "mathtext.rm": _FAMILY,
    "mathtext.it": f"{_FAMILY}:italic", "mathtext.bf": f"{_FAMILY}:bold",
    "mathtext.cal": f"{_FAMILY}:italic", "mathtext.sf": _FAMILY,
    "mathtext.tt": "Ubuntu Mono", "mathtext.default": "it",
    "axes.titlesize": 9.5, "axes.labelsize": 8.8,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT, "xtick.labelsize": 8,
    "ytick.labelsize": 8, "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})


def _save(fig, name: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / name)
    if PNG_DIR.is_dir():
        fig.savefig(PNG_DIR / (name[:-4] + ".png"), dpi=130)
    plt.close(fig)
    print("wrote", name)


# --- стилевое ядро: зоны, карточки, номера шагов, стрелки, легенды ----------
def _zone(ax, x, y, w, h, label, fc=Z_PREP, label_color=MUT):
    """Подложка группы шагов с подписью-плашкой в левом верхнем углу."""
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.10",
        fc=fc, ec="none", zorder=0))
    if label:
        ax.text(x + 0.14, y + h - 0.16, label, fontsize=7.8,
                color=label_color, va="center", ha="left", zorder=2)


def _card(ax, x, y, w, h, title, body, accent=C_NAVY, step=None):
    """Белая карточка с цветной полосой слева, заголовком и телом."""
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.07",
        fc="white", ec=MUT, lw=0.8, zorder=2))
    ax.add_patch(FancyBboxPatch(
        (x, y), w * 0.022, h, boxstyle="round,pad=0.0,rounding_size=0.07",
        fc=accent, ec="none", zorder=3))
    # отступы в пунктах: карточка одинаково свёрстана при любом масштабе осей
    ax.annotate(title, (x + w / 2, y + h), xytext=(0, -11),
                textcoords="offset points", ha="center", va="top",
                fontsize=8.4, color=INK, fontweight="bold", zorder=4)
    ax.annotate(body, (x + w / 2, y + h), xytext=(0, -25),
                textcoords="offset points", ha="center", va="top",
                fontsize=7.4, color=INK, zorder=4, linespacing=1.5)
    if step is not None:
        _badge(ax, x + w * 0.022, y + h, step, accent)


def _badge(ax, x, y, n, color) -> None:
    """Номер шага кружком: размер в пунктах, поэтому не зависит от масштаба осей."""
    ax.text(x, y, str(n), ha="center", va="center", fontsize=7.0,
            color="white", fontweight="bold", zorder=7,
            bbox=dict(boxstyle="circle,pad=0.30", fc=color, ec="white",
                      lw=1.0))


def _flow(ax, p0, p1, color=MUT, lw=1.2, rad=0.0, label=None, fontsize=7.2,
          label_color=None, label_pos=0.5):
    ax.add_patch(FancyArrowPatch(
        p0, p1, arrowstyle="-|>", mutation_scale=10, color=color, lw=lw,
        connectionstyle=f"arc3,rad={rad}", shrinkA=3, shrinkB=3, zorder=5))
    if label:
        mx = p0[0] + (p1[0] - p0[0]) * label_pos
        my = p0[1] + (p1[1] - p0[1]) * label_pos
        ax.text(mx, my, label, ha="center", va="center", fontsize=fontsize,
                color=label_color or color, zorder=8,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none"))


def _plate(ax, x, y, items, fontsize=7.2, title=None, ha="left"):
    """Плашка-легенда: строки «цветной маркер + текст», без рамки графика."""
    dy = 0.062
    if title:
        ax.text(x, y, title, fontsize=fontsize, color=MUT, ha=ha,
                va="center", transform=ax.transAxes)
        y -= dy
    for color, text in items:
        ax.add_patch(FancyBboxPatch(
            (x, y - 0.018), 0.028, 0.036, boxstyle="round,pad=0.004",
            fc=color, ec="none", transform=ax.transAxes, clip_on=False))
        ax.text(x + 0.042, y, text, fontsize=fontsize, color=INK, ha=ha,
                va="center", transform=ax.transAxes)
        y -= dy


def _panel_title(ax, text, color=INK, pad=8.0, loc="center"):
    ax.set_title(text, fontsize=9.0, color=color, pad=pad, loc=loc)


def _note(ax, text, color=INK, y=1.02, x=0.0, fontsize=7.3, ha="left"):
    """Пояснение в полосе над областью данных: текст не ложится на график."""
    ax.text(x, y, text, transform=ax.transAxes, fontsize=fontsize,
            color=color, va="bottom", ha=ha, linespacing=1.5)


def _fig_arrow(fig, xy0, xy1, color=MUT, lw=1.3):
    """Стрелка между панелями в координатах фигуры."""
    fig.add_artist(FancyArrowPatch(xy0, xy1, arrowstyle="-|>",
                                   mutation_scale=12, color=color, lw=lw,
                                   transform=fig.transFigure, zorder=10))


def _gap_arrows(fig, pairs, color=MUT, half=0.013):
    """Стрелки в промежутках между соседними панелями, по их фактическим рамкам."""
    for a, b in pairs:
        pa, pb = a.get_position(), b.get_position()
        xm = (pa.x1 + pb.x0) / 2
        ym = (pa.y0 + pa.y1) / 2
        _fig_arrow(fig, (xm - half, ym), (xm + half, ym), color=color)


def _clean(ax):
    ax.set_axis_off()


def _trading_day_before(index: pd.DatetimeIndex, day: pd.Timestamp):
    prev = index[index < day]
    return prev[-1] if len(prev) else None


# ---------------------------------------------------------------------------
def fig_pipeline() -> None:
    """Конвейер: подготовка на истории и ежедневный торговый цикл."""
    fig, ax = plt.subplots(figsize=(8.9, 3.9))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.5)
    _clean(ax)

    _zone(ax, 0.08, 3.28, 9.84, 1.95, "подготовка: один раз, на истории "
          "2014-2022 годов", Z_PREP)
    yb, hb = 3.44, 1.30
    _card(ax, 0.34, yb, 2.60, hb, "Данные",
          "около 50 ликвидных акций\nМосБиржи, цены с 2014 года",
          C_NAVY, step=1)
    _card(ax, 3.62, yb, 2.70, hb, "Эволюция факторов",
          "LLM переписывает код,\nиспытано 7268 программ", C_NAVY, step=2)
    _card(ax, 7.00, yb, 2.62, hb, "Статистический отбор",
          "батарея тестов,\nдопущено 347 факторов", C_NAVY, step=3)
    _flow(ax, (2.94, yb + hb / 2), (3.62, yb + hb / 2))
    _flow(ax, (6.32, yb + hb / 2), (7.00, yb + hb / 2))

    _zone(ax, 0.08, 0.30, 9.84, 2.62, "торговля: каждый торговый день, "
          "без перенастройки", Z_TRADE)
    yb2, hb2 = 0.52, 1.42
    _card(ax, 0.34, yb2, 2.16, hb2, "Сигнал",
          "347 рангов на бумагу,\nсреднее даёт $s_i$", C_BLUE, step=4)
    _card(ax, 2.82, yb2, 2.16, hb2, "Тройки",
          "3 бумаги вверху рейтинга,\n3 внизу; выходов не более\n"
          "2 в день с каждой стороны", C_BLUE, step=5)
    _card(ax, 5.30, yb2, 2.16, hb2, "Веса",
          "нулевая сумма и нулевая\nбета портфеля", C_BLUE, step=6)
    _card(ax, 7.78, yb2, 1.84, hb2, "Сделки",
          "по цене закрытия\nследующего дня,\nкомиссия 3 б.п.", C_GREEN,
          step=7)
    for x0, x1 in ((2.50, 2.82), (4.98, 5.30), (7.46, 7.78)):
        _flow(ax, (x0, yb2 + hb2 / 2), (x1, yb2 + hb2 / 2))

    _flow(ax, (8.31, yb), (1.42, yb2 + hb2 + 0.22), color=C_NAVY, lw=1.4,
          rad=0.16)
    ax.text(5.55, 2.52, "библиотека из 347 факторов и их знаки:\n"
            "зафиксированы на 2014-2022 и в 2026 году не менялись",
            fontsize=7.5, color=C_NAVY, ha="left", va="center",
            linespacing=1.5)
    _save(fig, "fig_pipeline_2026.pdf")


# ---------------------------------------------------------------------------
def fig_signal() -> None:
    """Три шага от значений одного фактора к общему сигналу."""
    rng = np.random.default_rng(7)
    n = 8
    vals = np.array([1.0, 1.9, 2.4, 3.1, 3.6, 4.4, 5.2, 14.0])
    order = np.argsort(vals)
    ranks = (np.argsort(order).argsort() + 1) / (n + 1)
    centered = ranks - ranks.mean()

    fig, axes = plt.subplots(1, 3, figsize=(8.9, 3.3),
                             gridspec_kw={"width_ratios": [0.85, 1, 1.15]})
    ax0, ax1, ax2 = axes

    # шаг 1: значения -> ранги
    y = np.arange(n)
    ax0.scatter(np.full(n, 0.0), vals / vals.max(), s=26, color=MUT, zorder=3)
    ax0.scatter(np.full(n, 1.0), np.sort(ranks), s=26, color=C_NAVY, zorder=3)
    for i in range(n):
        ax0.plot([0.06, 0.94], [vals[i] / vals.max(), ranks[i]],
                 color=MUT, lw=0.7, alpha=0.45, zorder=1)
    ax0.annotate("выброс сжат: ранг хранит\nпорядок, а не величину",
                 (0.03, 0.99), xytext=(0.18, 0.72), fontsize=7.3, color=C_RED,
                 arrowprops=dict(arrowstyle="->", color=C_RED, lw=0.8))
    ax0.set_xlim(-0.35, 1.45)
    ax0.set_ylim(-0.08, 1.12)
    ax0.set_xticks([0, 1])
    ax0.set_xticklabels(["значения\nфактора", "ранги $p$"], fontsize=7.8)
    ax0.set_yticks([])
    for sp in ax0.spines.values():
        sp.set_visible(False)
    _panel_title(ax0, "шаг 1: ранжирование бумаг")

    # шаг 2: центрирование
    srt = np.sort(centered)
    cols = [C_RED if v < 0 else C_BLUE for v in srt]
    ax1.bar(np.arange(n), srt, color=cols, width=0.62)
    ax1.axhline(0, color=MUT, lw=0.8)
    ax1.text(0.06, 0.93, r"$p - \bar p$: выше среднего плюс,"
             "\nниже минус, сумма по бумагам = 0", transform=ax1.transAxes,
             fontsize=7.3, color=INK, va="top")
    ax1.set_xticks([])
    ax1.set_ylim(-0.52, 0.52)
    ax1.set_ylabel("центрированный ранг")
    ax1.set_xlabel("бумаги, по возрастанию ранга")
    ax1.grid(axis="y", alpha=0.55)
    ax1.set_axisbelow(True)
    _panel_title(ax1, "шаг 2: центрирование")

    # шаг 3: 347 факторов спорят, торгуется их среднее
    spread = rng.normal(0, 0.26, size=(40, n))
    pts = srt[None, :] + spread
    for i in range(n):
        ax2.scatter(np.full(40, i) + rng.normal(0, 0.07, 40), pts[:, i],
                    s=4.5, color=MUT, alpha=0.45, lw=0, zorder=2)
    cols2 = [C_RED] * 3 + [MUT] * (n - 6) + [C_BLUE] * 3
    ax2.bar(np.arange(n), srt, color=cols2, width=0.52, zorder=3, alpha=0.95)
    ax2.axhline(0, color=MUT, lw=0.8)
    ax2.annotate("тройка снизу:\nпродаём", (1.9, -0.72), fontsize=7.4,
                 color=C_RED, ha="center")
    ax2.annotate("тройка сверху:\nпокупаем", (5.6, 0.60), fontsize=7.4,
                 color=C_BLUE, ha="center")
    ax2.set_xticks([])
    ax2.set_ylim(-0.95, 0.95)
    ax2.set_xlabel("бумаги, по возрастанию сигнала")
    ax2.set_ylabel("вклад фактора и сигнал $s_i$")
    ax2.grid(axis="y", alpha=0.55)
    ax2.set_axisbelow(True)
    _plate(ax2, 0.03, 0.96, [(MUT, "347 отдельных факторов"),
                             (C_NAVY, "их среднее: сигнал $s_i$")],
           fontsize=7.0)
    _panel_title(ax2, "шаг 3: согласие 347 факторов")
    fig.tight_layout()
    _save(fig, "fig_signal_2026.pdf")


# ---------------------------------------------------------------------------
def fig_predict() -> None:
    """Что предсказываем: остаток сверх рынка и порядок бумаг по нему."""
    prices, betas = DATA / "prices_2026.csv", DATA / "betas_2026.csv"
    if not (prices.is_file() and betas.is_file() and BENCH.is_file()
            and (EXPL / "buckets.csv").is_file()):
        warnings.warn("нет данных для fig_predict")
        return
    px = pd.read_csv(prices, index_col=0, parse_dates=True)
    bt = pd.read_csv(betas, index_col=0, parse_dates=True)
    bench = pd.read_csv(BENCH, parse_dates=["begin"], index_col="begin")
    buckets = pd.read_csv(EXPL / "buckets.csv", index_col=0)

    tk = "SBER"
    r_s = px[tk].pct_change().dropna() * 100
    r_m = bench["imoex_ret"].reindex(r_s.index) * 100
    beta = float(bt[tk].mean())

    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(8.9, 3.4),
                                   gridspec_kw={"width_ratios": [1, 1.3]})

    ax0.scatter(r_m, r_s, s=9, color=MUT, alpha=0.5, lw=0, zorder=2)
    xx = np.linspace(float(r_m.min()), float(r_m.max()), 2)
    ax0.plot(xx, beta * xx, color=C_NAVY, lw=1.6, zorder=3)
    resid = r_s - beta * r_m
    d = resid.abs().sort_values().index[-3]
    ax0.plot([r_m[d], r_m[d]], [beta * r_m[d], r_s[d]], color=C_RED, lw=1.5,
             ls="--", zorder=4)
    ax0.scatter([r_m[d]], [r_s[d]], s=26, color=C_RED, zorder=5)
    ax0.annotate(f"остаток {resid[d]:+.1f} п.п.:\nдвижение бумаги\n"
                 "сверх рыночного",
                 (r_m[d], (r_s[d] + beta * r_m[d]) / 2), xytext=(-116, -12),
                 textcoords="offset points", fontsize=7.4, color=C_RED)
    ax0.annotate(f"наклон = бета {beta:.2f}", (xx[1], beta * xx[1]),
                 xytext=(-78, 10), textcoords="offset points", fontsize=7.4,
                 color=C_NAVY)
    ax0.axhline(0, color=GRID, lw=0.8)
    ax0.axvline(0, color=GRID, lw=0.8)
    ax0.set_xlabel("дневная доходность IMOEX, %")
    ax0.set_ylabel(f"дневная доходность {tk}, %")
    _panel_title(ax0, "доходность = бета x рынок + остаток")

    labels = ["тройка\nсверху", "ранг\n4-10", "середина", "ранг\n$n{-}9..n{-}3$",
              "тройка\nснизу"]
    cols = ["top3", "r4_10", "middle", "b4_10", "bottom3"]
    x = np.arange(len(cols))
    wfit = buckets.loc["FIT 2014-2022", cols].to_numpy(dtype=float)
    w26 = buckets.loc["2026", cols].to_numpy(dtype=float)
    ax1.axvspan(-0.5, 0.5, color=Z_BLUE, lw=0, zorder=0)
    ax1.axvspan(3.5, 4.5, color=Z_RED, lw=0, zorder=0)
    ax1.text(0, 16.2, "покупаем", ha="center", fontsize=7.6, color=C_BLUE)
    ax1.text(4, 16.2, "продаём", ha="center", fontsize=7.6, color=C_RED)
    ax1.bar(x - 0.19, wfit, width=0.36, color=C_NAVY, zorder=3,
            label="обучение 2014-2022")
    ax1.bar(x + 0.19, w26, width=0.36, color=C_GREEN, zorder=3,
            label="торговое окно 2026")
    for xi, v, c in ([(xi, v, C_NAVY) for xi, v in zip(x - 0.19, wfit)]
                     + [(xi, v, C_GREEN) for xi, v in zip(x + 0.19, w26)]):
        ax1.annotate(f"{v:+.1f}", (xi, v), xytext=(0, 3 if v >= 0 else -10),
                     textcoords="offset points", ha="center", fontsize=7,
                     color=c)
    ax1.axhline(0, color=MUT, lw=0.8)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=7.6)
    ax1.set_xlim(-0.5, 4.5)
    ax1.set_ylim(-17.5, 18.5)
    ax1.set_ylabel("очищенная доходность, б.п. в день")
    ax1.set_xlabel("место бумаги в рейтинге сигнала")
    ax1.grid(axis="y", alpha=0.55)
    ax1.set_axisbelow(True)
    ax1.legend(frameon=False, fontsize=7.4, loc="lower left")
    _panel_title(ax1, "сигнал предсказывает порядок, не величину")
    fig.tight_layout()
    _save(fig, "fig_predict_2026.pdf")


# ---------------------------------------------------------------------------
def fig_rank_abc() -> None:
    """Условный пример: десять бумаг, рейтинг по сигналу, отбор в портфель."""
    names = list("ABCDEFGHIJ")
    sig = np.array([0.31, -0.24, 0.18, 0.02, -0.05, 0.22, -0.11, -0.19,
                    0.07, -0.28])
    k = 3

    fig, (ax0, ax1, ax2) = plt.subplots(
        1, 3, figsize=(8.9, 3.7),
        gridspec_kw={"width_ratios": [1, 1, 0.92]})

    # шаг 1: сигнал у каждой бумаги, порядок произвольный
    y = np.arange(len(names))[::-1]
    ax0.barh(y, sig, height=0.62, color=(*to_rgb(MUT), 0.55), zorder=3)
    for yi, v, nm in zip(y, sig, names):
        ax0.text(v + (0.012 if v >= 0 else -0.012), yi, f"{v:+.2f}",
                 fontsize=7.0, color=MUT, va="center",
                 ha="left" if v >= 0 else "right")
    ax0.axvline(0, color=MUT, lw=0.8, zorder=2)
    ax0.set_yticks(y)
    ax0.set_yticklabels([f"бумага {n}" for n in names], fontsize=7.8)
    ax0.set_xlim(-0.45, 0.45)
    ax0.set_xlabel("сигнал $s_i$: среднее 347 рангов")
    ax0.set_xticks([-0.3, 0, 0.3])
    ax0.grid(axis="x", alpha=0.5)
    ax0.set_axisbelow(True)
    _panel_title(ax0, "шаг 1: у каждой бумаги свой сигнал", pad=16)
    _note(ax0, "порядок в списке произвольный", MUT, y=1.015)

    # шаг 2: сортировка по сигналу даёт рейтинг дня
    order = np.argsort(-sig)
    s_sorted = sig[order]
    n_sorted = [names[i] for i in order]
    y2 = np.arange(len(names))[::-1]
    ax1.barh(y2, s_sorted, height=0.62, color=(*to_rgb(C_NAVY), 0.85),
             zorder=3)
    for yi, v, nm, r in zip(y2, s_sorted, n_sorted, range(1, len(names) + 1)):
        ax1.text(v + (0.012 if v >= 0 else -0.012), yi, f"{v:+.2f}",
                 fontsize=7.0, color=MUT, va="center",
                 ha="left" if v >= 0 else "right")
    ax1.axvline(0, color=MUT, lw=0.8, zorder=2)
    ax1.set_yticks(y2)
    ax1.set_yticklabels([f"{r}. {n}" for r, n in
                         enumerate(n_sorted, start=1)], fontsize=7.8)
    ax1.set_xlim(-0.45, 0.45)
    ax1.set_xticks([-0.3, 0, 0.3])
    ax1.set_xlabel("сигнал $s_i$")
    ax1.grid(axis="x", alpha=0.5)
    ax1.set_axisbelow(True)
    _panel_title(ax1, "шаг 2: сортируем и получаем рейтинг", pad=16)
    _note(ax1, "место 1 = сильнейший сигнал дня", MUT, y=1.015)

    # шаг 3: отбор троек
    ax2.axhspan(len(names) - k - 0.5, len(names) - 0.5, color=Z_BLUE, lw=0,
                zorder=0)
    ax2.axhspan(-0.5, k - 0.5, color=Z_RED, lw=0, zorder=0)
    cols = ([C_BLUE] * k + [MUT] * (len(names) - 2 * k) + [C_RED] * k)
    cols = cols[::-1]
    bar_c = [(*to_rgb(c), 0.35 if c == MUT else 1.0) for c in
             [C_BLUE if r <= k else (C_RED if r > len(names) - k else MUT)
              for r in range(1, len(names) + 1)]]
    ax2.barh(y2, s_sorted, height=0.62, color=bar_c, zorder=3)
    ax2.axvline(0, color=MUT, lw=0.8, zorder=2)
    ax2.set_yticks(y2)
    ax2.set_yticklabels([f"{r}. {n}" for r, n in
                         enumerate(n_sorted, start=1)], fontsize=7.8)
    for tick, r in zip(ax2.get_yticklabels(), range(1, len(names) + 1)):
        tick.set_color(C_BLUE if r <= k else
                       (C_RED if r > len(names) - k else MUT))
    ax2.set_xlim(-0.45, 0.62)
    ax2.set_xticks([-0.3, 0, 0.3])
    ax2.set_xlabel("сигнал $s_i$")
    ax2.grid(axis="x", alpha=0.5)
    ax2.set_axisbelow(True)
    ax2.text(0.40, len(names) - 2, "покупаем\n" + ", ".join(n_sorted[:k]),
             fontsize=7.4, color=C_BLUE, ha="center", va="center")
    ax2.text(0.40, 1.0, "продаём\n" + ", ".join(n_sorted[-k:]), fontsize=7.4,
             color=C_RED, ha="center", va="center")
    ax2.text(0.09, len(names) / 2 - 0.5,
             f"{len(names) - 2 * k} бумаги середины\nне торгуем", fontsize=7.3,
             color=MUT, ha="left", va="center")
    _panel_title(ax2, "шаг 3: берём края рейтинга", pad=16)
    _note(ax2, "тройка сверху и тройка снизу", MUT, y=1.015)

    fig.tight_layout()
    fig.subplots_adjust(wspace=0.42)
    _gap_arrows(fig, [(ax0, ax1), (ax1, ax2)])
    _save(fig, "fig_rank_abc.pdf")


# ---------------------------------------------------------------------------
def _day_slice(sig_day: pd.Timestamp, hold_day: pd.Timestamp):
    """Рейтинг дня сигнала, состав книги следующего дня, беты и веса."""
    ranks = pd.read_csv(EXPL / "ranks_2026.csv", index_col=0, parse_dates=True)
    pos = pd.read_csv(DATA / "positions_daily.csv", parse_dates=["date"])
    bt = pd.read_csv(DATA / "betas_2026.csv", index_col=0, parse_dates=True)
    comp = pd.read_parquet(COMPOSITE)
    comp.index = pd.to_datetime(comp.index)
    r = ranks.loc[sig_day].dropna().sort_values()
    s = comp.loc[sig_day, r.index]
    book = pos[pos["date"] == hold_day].copy()
    book["rank"] = [float(r.get(t, np.nan)) for t in book["ticker"]]
    book["beta"] = [float(bt.loc[hold_day, t]) if t in bt.columns else np.nan
                    for t in book["ticker"]]
    return r, s, book.sort_values("rank")


def fig_ladder() -> None:
    """Сборка портфеля по рейтингу дня: рейтинг -> тройки -> веса."""
    need = [EXPL / "ranks_2026.csv", DATA / "positions_daily.csv",
            DATA / "betas_2026.csv", COMPOSITE]
    if not all(p.is_file() for p in need):
        warnings.warn("нет данных для fig_ladder")
        return
    sig_day, hold_day = pd.Timestamp("2026-01-08"), pd.Timestamp("2026-01-09")
    r, s, book = _day_slice(sig_day, hold_day)
    n = len(r)

    fig, (ax0, ax1, ax2) = plt.subplots(
        1, 3, figsize=(8.9, 4.4), gridspec_kw={"width_ratios": [1.25, 0.72, 1.0]})

    # панель A: рейтинг всех бумаг дня
    yy = r.values
    vals = s.reindex(r.index).values
    colors = [(*to_rgb(C_BLUE), 1.0) if k <= 3 else
              ((*to_rgb(C_RED), 1.0) if k > n - 3 else (*to_rgb(MUT), 0.45))
              for k in yy]
    ax0.axhspan(0.4, 3.6, color=Z_BLUE, lw=0, zorder=0)
    ax0.axhspan(n - 2.6, n + 0.6, color=Z_RED, lw=0, zorder=0)
    ax0.barh(yy, vals, height=0.7, color=colors, zorder=3)
    for k in list(range(1, 4)) + list(range(n - 2, n + 1)):
        tk = r.index[int(k) - 1]
        v = float(s[tk])
        ax0.text(v + (0.013 if v > 0 else -0.013), k, tk, fontsize=7.4,
                 va="center", ha="left" if v > 0 else "right",
                 color=C_BLUE if k <= 3 else C_RED, zorder=4)
    ax0.text(-0.40, 2.0, "тройка сверху:\nкандидаты в покупку", fontsize=7.4,
             color=C_BLUE, va="center", ha="left")
    ax0.text(0.40, n - 1.0, "тройка снизу:\nкандидаты в продажу",
             fontsize=7.4, color=C_RED, va="center", ha="right")
    ax0.text(0.055, n / 2, f"{n - 6} бумаг середины\nрейтинга не торгуются",
             fontsize=7.3, color=MUT, ha="left", va="center")
    ax0.axvline(0, color=MUT, lw=0.8, zorder=2)
    ax0.set_ylim(n + 1.2, -0.4)
    ax0.set_xlim(-0.44, 0.44)
    ax0.set_xticks([-0.3, 0.0, 0.3])
    ax0.set_yticks([1, 10, 20, 30, 40, n])
    ax0.set_ylabel("место в рейтинге дня (1 = сильнейший сигнал)")
    ax0.set_xlabel("сигнал $s_i$, среднее 347 рангов")
    ax0.grid(axis="x", alpha=0.5)
    ax0.set_axisbelow(True)
    _panel_title(ax0, f"рейтинг вечером {sig_day:%d.%m.%Y}", pad=14)

    # панель B: шесть отобранных имён и их беты
    _clean(ax1)
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 1)
    ax1.text(0.5, 0.99, "состав книги и прогнозные беты", fontsize=9.0,
             color=INK, ha="center", va="center")
    rows = book.sort_values("rank")
    y0, dy = 0.855, 0.125
    for i, (_, tr) in enumerate(rows.iterrows()):
        c = C_BLUE if tr["side"] == "long" else C_RED
        y = y0 - i * dy
        ax1.add_patch(FancyBboxPatch(
            (0.04, y - 0.049), 0.92, 0.098,
            boxstyle="round,pad=0.0,rounding_size=0.02", fc="white", ec=MUT,
            lw=0.7))
        ax1.add_patch(FancyBboxPatch(
            (0.04, y - 0.049), 0.032, 0.098,
            boxstyle="round,pad=0.0,rounding_size=0.02", fc=c, ec="none"))
        ax1.text(0.115, y + 0.017, tr["ticker"], fontsize=7.8, color=INK,
                 va="center", fontweight="bold")
        ax1.text(0.115, y - 0.021, f"место {int(tr['rank'])}", fontsize=6.9,
                 color=MUT, va="center")
        ax1.text(0.93, y, f"бета {tr['beta']:.2f}", fontsize=7.4, color=INK,
                 va="center", ha="right")
    x_eq = np.where(rows["side"].to_numpy() == "long", 1.0, -1.0) / 6.0
    beta_eq = float((x_eq * rows["beta"].to_numpy()).sum())
    ax1.text(0.5, 0.045, f"равные веса $\\pm 1/6$ дали бы бету\nпортфеля "
             f"{beta_eq:+.2f}: скрытая ставка\nна движение рынка",
             fontsize=7.3, color=C_RED, ha="center", va="center",
             linespacing=1.5)

    # панель C: итоговые веса
    rows2 = rows.iloc[::-1]
    ypos = np.arange(len(rows2))
    cols2 = [C_BLUE if w > 0 else C_RED for w in rows2["weight"]]
    ax2.barh(ypos, rows2["weight"] * 100, height=0.62, color=cols2, zorder=3)
    for yi, w in zip(ypos, rows2["weight"] * 100):
        ax2.annotate(f"{w:+.1f}%", (w, yi),
                     xytext=(5 if w > 0 else -5, 0), ha="left" if w > 0 else "right",
                     textcoords="offset points", va="center", fontsize=7.2,
                     color=INK)
    for xv in (-20, 20):
        ax2.axvline(xv, color=C_NAVY, ls="--", lw=0.9, zorder=2)
    ax2.text(0, -0.6, "потолок 20% на бумагу", fontsize=7.0, color=C_NAVY,
             va="center", ha="center")
    ax2.axvline(0, color=MUT, lw=0.8, zorder=2)
    ax2.set_yticks(ypos)
    ax2.set_yticklabels(rows2["ticker"], fontsize=7.6)
    for tick, w in zip(ax2.get_yticklabels(), rows2["weight"]):
        tick.set_color(C_BLUE if w > 0 else C_RED)
    ax2.set_xlim(-34, 34)
    ax2.set_ylim(-1.1, len(rows2) - 0.4)
    ax2.set_xlabel("вес в портфеле, % капитала")
    ax2.grid(axis="x", alpha=0.55)
    ax2.set_axisbelow(True)
    b_real = float((rows["weight"] * rows["beta"]).sum())
    _note(ax2, f"после подгонки: сумма весов {rows['weight'].sum():+.2f}, "
          f"бета портфеля {b_real:+.2f}", C_GREEN, y=1.015)
    _panel_title(ax2, f"веса на {hold_day:%d.%m.%Y}", pad=14)

    fig.tight_layout()
    fig.subplots_adjust(wspace=0.34)
    _gap_arrows(fig, [(ax0, ax1), (ax1, ax2)])
    _save(fig, "fig_ladder_2026.pdf")


# ---------------------------------------------------------------------------
def fig_drop() -> None:
    """Смена состава день к дню и ограничение drop n=2."""
    need = [EXPL / "ranks_2026.csv", EXPL / "n_live_2026.csv",
            DATA / "positions_daily.csv"]
    if not all(p.is_file() for p in need):
        warnings.warn("нет данных для fig_drop")
        return
    ranks = pd.read_csv(EXPL / "ranks_2026.csv", index_col=0, parse_dates=True)
    nlive = pd.read_csv(EXPL / "n_live_2026.csv", index_col=0,
                        parse_dates=True)["n_live"]
    pos = pd.read_csv(DATA / "positions_daily.csv", parse_dates=["date"])

    d0, d1 = pd.Timestamp("2026-02-09"), pd.Timestamp("2026-02-10")
    s0 = _trading_day_before(ranks.index, d0)
    s1 = _trading_day_before(ranks.index, d1)
    n0, n1 = float(nlive.loc[s0]), float(nlive.loc[s1])
    b0 = pos[pos["date"] == d0].set_index("ticker")
    b1 = pos[pos["date"] == d1].set_index("ticker")
    names = list(dict.fromkeys(list(b0.index) + list(b1.index)))

    fig = plt.figure(figsize=(8.9, 4.0))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.5, 1], hspace=0.32,
                          wspace=0.06)
    ax_top, ax_bot = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0])
    axr = fig.add_subplot(gs[:, 1])
    x0, x1 = 0.0, 1.0
    top_lim, bot_lim = (0.3, 10.7), (min(n0, n1) - 9.7, max(n0, n1) + 0.7)

    for a, band, bc in ((ax_top, (0.4, 3.6), Z_BLUE),
                        (ax_bot, (min(n0, n1) - 2.6, max(n0, n1) + 0.6), Z_RED)):
        a.axhspan(band[0], band[1], color=bc, lw=0, zorder=0)
    for tk in names:
        r0 = float(ranks.loc[s0, tk]) if tk in ranks.columns else np.nan
        r1 = float(ranks.loc[s1, tk]) if tk in ranks.columns else np.nan
        in0, in1 = tk in b0.index, tk in b1.index
        sd = (b0.loc[tk, "side"] if in0 else b1.loc[tk, "side"])
        c = C_BLUE if sd == "long" else C_RED
        a = ax_top if sd == "long" else ax_bot
        if np.isfinite(r0) and np.isfinite(r1):
            a.plot([x0, x1], [r0, r1], color=c, lw=1.8 if in1 else 1.0,
                   alpha=0.95 if in1 else 0.5, zorder=3,
                   ls="-" if in1 else "--")
        for xc, rr, inside in ((x0, r0, in0), (x1, r1, in1)):
            if np.isfinite(rr):
                a.scatter([xc], [rr], s=36 if inside else 16, color=c,
                          zorder=4, lw=0)
        if np.isfinite(r0):
            a.text(x0 - 0.04, r0, f"{tk} #{int(r0)}", fontsize=7.2, color=c,
                   ha="right", va="center")
        if np.isfinite(r1):
            a.text(x1 + 0.04, r1, f"{tk} #{int(r1)}", fontsize=7.2, color=c,
                   ha="left", va="center")

    for a, lim, lab in ((ax_top, top_lim, "верх рейтинга: тройка покупок"),
                        (ax_bot, bot_lim, "низ рейтинга: тройка продаж")):
        a.set_xlim(-0.40, 1.40)
        a.set_ylim(lim[1], lim[0])
        a.set_xticks([x0, x1])
        a.grid(axis="y", alpha=0.4)
        a.set_axisbelow(True)
        a.set_yticks([int(lim[0] + 0.7), int(lim[1] - 0.7)])
        _note(a, lab, C_BLUE if a is ax_top else C_RED, y=1.02, fontsize=7.4)
    ax_top.set_xticklabels([])
    ax_bot.set_xticklabels([f"сигнал вечером {s0:%d.%m}",
                            f"сигнал вечером {s1:%d.%m}"], fontsize=7.8)
    ax_top.text(-0.155, -0.12, "место в рейтинге", rotation=90, fontsize=8.2,
                color=INK, transform=ax_top.transAxes, va="center",
                rotation_mode="anchor")
    ax_top.legend(handles=[
        Line2D([], [], color=INK, lw=1.8, label="осталась в портфеле"),
        Line2D([], [], color=INK, lw=1.0, ls="--", alpha=0.5,
               label="вышла из портфеля")],
        frameon=False, fontsize=7.2, loc="lower center", ncol=2,
        bbox_to_anchor=(0.5, 1.16), columnspacing=1.4, handlelength=1.8)

    # правая панель: правило и его срабатывание за год
    _clean(axr)
    axr.set_xlim(0, 1)
    axr.set_ylim(0, 1)
    axr.text(0.0, 0.96, "правило смены состава", fontsize=9.0, color=INK,
             va="center")
    _card_text = [
        ("Держим", "бумага остаётся в портфеле, пока\nостаётся в своей тройке",
         C_BLUE),
        ("Выводим", "покинула тройку: место освобождается,\n"
         "первой уходит бумага со слабейшим сигналом", C_RED),
        ("Ограничение", "не более 2 выходов за день\nс каждой стороны "
         "(drop $n=2$)", C_NAVY),
    ]
    yc = 0.82
    for title, body, c in _card_text:
        axr.add_patch(FancyBboxPatch(
            (0.02, yc - 0.105), 0.96, 0.185,
            boxstyle="round,pad=0.0,rounding_size=0.03", fc="white", ec=MUT,
            lw=0.7))
        axr.add_patch(FancyBboxPatch(
            (0.02, yc - 0.105), 0.030, 0.185,
            boxstyle="round,pad=0.0,rounding_size=0.03", fc=c, ec="none"))
        axr.text(0.085, yc + 0.042, title, fontsize=8.0, color=INK,
                 fontweight="bold", va="center")
        axr.text(0.085, yc - 0.048, body, fontsize=7.2, color=INK, va="center",
                 linespacing=1.4)
        yc -= 0.225
    axr.text(0.02, 0.10, "За 146 торговых дней 2026 года тройку одновременно\n"
             "покидали не более двух бумаг с каждой стороны: предел был\n"
             "достигнут 13 раз и ни разу не удержал в портфеле третью\n"
             "бумагу.", fontsize=7.3, color=C_GREEN, va="center",
             linespacing=1.55)
    _save(fig, "fig_drop_2026.pdf")


# ---------------------------------------------------------------------------
def fig_neutralize() -> None:
    """Скрытая ставка на рынок при равных весах и её снятие подгонкой."""
    need = [EXPL / "ranks_2026.csv", DATA / "positions_daily.csv",
            DATA / "betas_2026.csv", COMPOSITE]
    if not all(p.is_file() for p in need):
        warnings.warn("нет данных для fig_neutralize")
        return
    sig_day, hold_day = pd.Timestamp("2026-03-10"), pd.Timestamp("2026-03-11")
    _, _, book = _day_slice(sig_day, hold_day)
    book = book.sort_values("beta")
    tk = list(book["ticker"])
    beta = book["beta"].to_numpy()
    side = book["side"].to_numpy()
    w = book["weight"].to_numpy()
    x_eq = np.where(side == "long", 1.0, -1.0) / 6.0
    beta_eq = float((x_eq * beta).sum())
    beta_fix = float((w * beta).sum())

    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(8.9, 3.6))
    xx = np.arange(len(tk))

    # панель A: беты состава и результат равных весов
    cols = [C_BLUE if s == "long" else C_RED for s in side]
    ax0.bar(xx, beta, color=cols, width=0.6, zorder=3)
    for xi, b, s in zip(xx, beta, side):
        ax0.annotate(f"{b:.2f}", (xi, b), xytext=(0, 3),
                     textcoords="offset points", ha="center", fontsize=7.2,
                     color=INK)
    ax0.axhline(float(beta.mean()), color=INK, ls=":", lw=1.0, zorder=2)
    ax0.annotate(f"средняя бета состава {beta.mean():.2f}", (-0.42, beta.mean()),
                 xytext=(0, 4), textcoords="offset points", fontsize=7.0,
                 color=INK, ha="left")
    ax0.set_xticks(xx)
    ax0.set_xticklabels(tk, fontsize=7.8)
    for tick, s in zip(ax0.get_xticklabels(), side):
        tick.set_color(C_BLUE if s == "long" else C_RED)
    ax0.set_ylim(0, max(beta) * 1.16)
    ax0.set_xlim(-0.7, len(tk) - 0.3)
    ax0.set_ylabel("прогнозная бета бумаги")
    ax0.grid(axis="y", alpha=0.55)
    ax0.set_axisbelow(True)
    _note(ax0, "синим тройка сверху рейтинга, красным тройка снизу", MUT,
          y=1.175, fontsize=7.0)
    _note(ax0, f"при равных весах $\\pm1/6$ бета портфеля {beta_eq:+.2f}: "
          "купленные бумаги\nспокойнее проданных, и портфель тихо ставит "
          "против рынка", C_RED, y=1.015)
    _panel_title(ax0, f"состав {hold_day:%d.%m.%Y} и его беты", pad=52)

    # панель B: веса после подгонки
    flip = np.where((side == "long") != (w > 0))[0]
    cols2 = [C_BLUE if v > 0 else C_RED for v in w]
    ax1.bar(xx, w * 100, color=cols2, width=0.6, zorder=3)
    for i in flip:
        ax1.bar(xx[i], w[i] * 100, width=0.6, fc="none", ec=C_NAVY, lw=1.3,
                zorder=4)
        ax1.annotate("знак развёрнут", (xx[i], w[i] * 100),
                     xytext=(0, 17 if w[i] > 0 else -25),
                     textcoords="offset points", ha="center", fontsize=6.9,
                     color=C_NAVY)
    for xi, v in zip(xx, w * 100):
        ax1.annotate(f"{v:+.1f}", (xi, v), xytext=(0, 4 if v > 0 else -12),
                     textcoords="offset points", ha="center", fontsize=7.2,
                     color=INK)
    ax1.axhline(0, color=MUT, lw=0.8)
    for yv in (-20, 20):
        ax1.axhline(yv, color=C_NAVY, ls="--", lw=0.9, zorder=2)
    ax1.set_xticks(xx)
    ax1.set_xticklabels(tk, fontsize=7.8)
    for tick, s in zip(ax1.get_xticklabels(), side):
        tick.set_color(C_BLUE if s == "long" else C_RED)
    ax1.set_ylim(-34, 34)
    ax1.set_xlim(-0.7, len(tk) - 0.3)
    ax1.set_ylabel("вес в портфеле, % капитала")
    ax1.grid(axis="y", alpha=0.55)
    ax1.set_axisbelow(True)
    if len(flip):
        _note(ax1, "у " + " и ".join(tk[i] for i in flip)
              + " сторона вышла противоположной месту в рейтинге:\n"
              "иначе бету состава не обнулить", C_NAVY, y=1.175, fontsize=7.0)
    _note(ax1, f"после подгонки бета портфеля {beta_fix:+.2f}: движение "
          "индекса\nбольше не решает результат", C_GREEN, y=1.015)
    _panel_title(ax1, "веса, снимающие бету", pad=52)
    fig.tight_layout()
    _save(fig, "fig_neutralize_2026.pdf")


# ---------------------------------------------------------------------------
def fig_neutral() -> None:
    """Заработок нейтрального портфеля: спред троек, а не рынок."""
    sp_p = EXPL / "spread_2026.csv"
    if not (sp_p.is_file() and BENCH.is_file()):
        warnings.warn("нет spread_2026.csv")
        return
    sp = pd.read_csv(sp_p, parse_dates=["date"], index_col="date")
    bench = pd.read_csv(BENCH, parse_dates=["begin"], index_col="begin")

    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(8.9, 3.5),
                                   gridspec_kw={"width_ratios": [1, 1.32]})

    # панель A: рыночная часть сокращается, остаётся спред
    scen = [-2.0, 0.0, 2.0]
    spread = 1.0
    xs = np.arange(len(scen))
    long_r = [m + spread / 2 for m in scen]
    short_r = [-(m - spread / 2) for m in scen]
    total = [a + b for a, b in zip(long_r, short_r)]
    ax0.bar(xs - 0.24, long_r, width=0.21, color=C_BLUE, zorder=3,
            label="купленные бумаги")
    ax0.bar(xs, short_r, width=0.21, color=C_RED, zorder=3,
            label="проданные бумаги")
    ax0.bar(xs + 0.24, total, width=0.21, color=C_GREEN, zorder=3,
            label="портфель")
    for xi, v in zip(xs + 0.24, total):
        ax0.annotate(f"{v:+.0f}", (xi, v), xytext=(0, 3),
                     textcoords="offset points", ha="center", fontsize=7.4,
                     color=C_GREEN)
    ax0.axhline(1.0, color=C_GREEN, lw=0.9, ls=":", zorder=1)
    ax0.annotate("итог одинаков при любом рынке:\nрыночная часть ног взаимно "
                 "гасится", (1.0, 2.35), fontsize=7.2, color=C_GREEN,
                 ha="center")
    ax0.axhline(0, color=MUT, lw=0.8)
    ax0.set_xticks(xs)
    ax0.set_xticklabels(["рынок $-2\\%$", "рынок $0\\%$", "рынок $+2\\%$"],
                        fontsize=7.8)
    ax0.set_ylabel("вклад в доходность дня, п.п.")
    ax0.grid(axis="y", alpha=0.55)
    ax0.set_axisbelow(True)
    ax0.set_ylim(-2.1, 3.3)
    ax0.legend(frameon=False, fontsize=7.0, ncol=3, loc="lower left",
               bbox_to_anchor=(-0.08, 0.995), columnspacing=0.8,
               handlelength=1.1, handletextpad=0.4)
    _panel_title(ax0, "условный пример: спред отбора 1 п.п.", pad=22)

    # панель B: тот же механизм на данных 2026 года
    cum_top = sp["top3"].cumsum() * 100
    cum_bot = sp["bottom3"].cumsum() * 100
    cum_sp = sp["spread_cum"] * 100
    ru = bench["ruonia_ret"].reindex(sp.index).fillna(0).cumsum() * 100
    mc = bench["mcftrr_ret"].reindex(sp.index).fillna(0).cumsum() * 100
    ax1.plot(cum_top.index, cum_top, color=C_BLUE, lw=1.3,
             label="тройка сверху")
    ax1.plot(cum_bot.index, cum_bot, color=C_RED, lw=1.3, label="тройка снизу")
    ax1.plot(cum_sp.index, cum_sp, color=C_GREEN, lw=2.0,
             label="спред: (верх минус низ) / 2")
    ax1.plot(mc.index, mc, color=MUT, ls="--", lw=1.1,
             label=f"MCFTRR ({mc.iloc[-1]:+.1f})")
    ax1.plot(ru.index, ru, color=MUT, ls=":", lw=1.1,
             label=f"RUONIA ({ru.iloc[-1]:+.1f})")
    for s_, c, dy in ((cum_top, C_BLUE, 6), (cum_bot, C_RED, -8),
                      (cum_sp, C_GREEN, -5)):
        ax1.annotate(f"{s_.iloc[-1]:+.1f}", (s_.index[-1], s_.iloc[-1]),
                     xytext=(3, dy), textcoords="offset points", fontsize=7.2,
                     color=c, va="center")
    d_ragr = pd.Timestamp("2026-07-24")
    if d_ragr in cum_bot.index:
        ax1.annotate("скачок RAGR $+41\\%$ за день",
                     (d_ragr, float(cum_bot.loc[d_ragr])),
                     xytext=(-176, -20), textcoords="offset points",
                     fontsize=7.2, color=C_RED,
                     arrowprops=dict(arrowstyle="->", color=C_RED, lw=0.8))
    ax1.axhline(0, color=MUT, lw=0.8)
    ax1.xaxis.set_major_locator(mdates.MonthLocator())
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%m"))
    ax1.set_ylabel("сумма дневных доходностей, п.п.")
    ax1.set_xlabel("2026 год, месяц")
    ax1.grid(axis="y", alpha=0.55)
    ax1.set_axisbelow(True)
    ax1.legend(frameon=False, fontsize=7.0, loc="upper left", ncol=2,
               columnspacing=1.0, handlelength=1.6)
    _panel_title(ax1, "бэктест: книга B2 k=3, n=2, очищенные доходности,\n"
                      "равные веса троек, до издержек")
    fig.tight_layout()
    _save(fig, "fig_neutral_2026.pdf")


# ---------------------------------------------------------------------------
def fig_bridge() -> None:
    """Разложение результата 2026: длинная нога, короткая, комиссия."""
    lp = DATA / "legs_daily.csv"
    if not (lp.is_file() and BENCH.is_file()):
        warnings.warn("нет legs_daily.csv")
        return
    legs = pd.read_csv(lp, parse_dates=["date"])
    bench = pd.read_csv(BENCH, parse_dates=["begin"], index_col="begin")
    lo, hi = legs["date"].min(), legs["date"].max()
    b = bench.loc[lo:hi]
    mc = float((1 + b["mcftrr_ret"].fillna(0)).prod() - 1) * 100
    ru = float((1 + b["ruonia_ret"].fillna(0)).prod() - 1) * 100

    long_pp = float(legs["long_pnl"].sum()) * 100
    short_pp = float(legs["short_pnl"].sum()) * 100
    fee_pp = -float(legs["fee"].sum()) * 100
    net_pp = long_pp + short_pp + fee_pp

    fig, ax = plt.subplots(figsize=(8.6, 3.5))
    steps = [("длинная нога\n3 бумаги в покупке", long_pp, C_BLUE),
             ("короткая нога\n3 бумаги в продаже", short_pp, C_RED),
             ("комиссия\n3 б.п. с оборота", fee_pp, INK)]
    x = np.arange(len(steps) + 1)
    bottom = 0.0
    for i, (name, val, c) in enumerate(steps):
        ax.bar(i, val, bottom=bottom, width=0.56, color=c, zorder=3)
        ax.annotate(f"{val:+.1f}", (i, bottom + val / 2), ha="center",
                    va="center", fontsize=8.0, color="white",
                    fontweight="bold", zorder=4)
        if i:
            ax.plot([i - 0.72, i - 0.28], [bottom, bottom], color=MUT, lw=0.8,
                    ls=":", zorder=2)
        bottom += val
    ax.bar(len(steps), net_pp, width=0.56, color=C_GREEN, zorder=3)
    ax.annotate(f"{net_pp:+.1f}", (len(steps), net_pp / 2), ha="center",
                va="center", fontsize=8.6, color="white", fontweight="bold",
                zorder=4)
    ax.plot([len(steps) - 0.72, len(steps) - 0.28], [bottom, bottom],
            color=MUT, lw=0.8, ls=":", zorder=2)
    for y, lab, ls in ((mc, f"рынок MCFTRR {mc:+.1f}", "--"),
                       (ru, f"ставка RUONIA {ru:+.1f}", ":")):
        ax.axhline(y, color=MUT, ls=ls, lw=1.0, zorder=1)
        ax.annotate(lab, (len(steps) + 0.52, y), xytext=(0, 4),
                    textcoords="offset points", fontsize=7.2, color=INK,
                    va="bottom", ha="left")
    ax.axhline(0, color=MUT, lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([s[0] for s in steps] + ["результат книги\nза 7 месяцев"],
                       fontsize=7.6)
    ax.set_ylabel("вклад, п.п. капитала")
    ax.grid(axis="y", alpha=0.55)
    ax.set_axisbelow(True)
    ax.set_xlim(-0.6, len(steps) + 1.9)
    _note(ax, "На падающем рынке платит короткая нога: она дала "
          f"{short_pp:+.1f} п.п. против {long_pp:+.1f} п.п. длинной.\n"
          f"Комиссия съела {-fee_pp:.1f} п.п. при обороте 159% годовых.",
          INK, y=1.02)
    _panel_title(ax, "бэктест: книга B2 k=3, n=2, 3 б.п., "
                     "01.2026-07.2026, суммы арифметические", pad=32)
    fig.tight_layout()
    _save(fig, "fig_bridge_2026.pdf")


# ---------------------------------------------------------------------------
def fig_topk() -> None:
    """Механика троек на реальных рангах марта-апреля 2026."""
    rp = EXPL / "ranks_2026.csv"
    if not rp.is_file():
        warnings.warn("нет ranks_2026.csv")
        return
    ranks = pd.read_csv(rp, index_col=0, parse_dates=True)
    trades = pd.read_csv(DATA / "trades.csv",
                         parse_dates=["signal_date_entry", "signal_date_exit"])
    lo, hi = pd.Timestamp("2026-03-02"), pd.Timestamp("2026-04-30")
    rk = ranks.loc[lo:hi]
    n = 50
    show = ["EUTR", "MTLR", "SPBE", "SBER", "SBERP", "PHOR"]
    side = {"EUTR": "short", "MTLR": "short", "SPBE": "short",
            "SBER": "long", "SBERP": "long", "PHOR": "long"}

    fig, ax = plt.subplots(figsize=(8.7, 4.0))
    ax.axhspan(0.5, 3.5, color=Z_BLUE, lw=0, zorder=0)
    ax.axhspan(n - 2.5, n + 0.5, color=Z_RED, lw=0, zorder=0)
    ax.text(mdates.date2num(lo) + 0.6, 7.4, "тройка покупок: ранги 1-3",
            fontsize=7.4, color=C_BLUE, va="center")
    ax.text(mdates.date2num(lo) + 0.6, 43.4, "тройка продаж: ранги 48-50",
            fontsize=7.4, color=C_RED, va="center")

    used: list[float] = []
    for tk in show:
        s = rk[tk].dropna()
        c = C_BLUE if side[tk] == "long" else C_RED
        ax.plot(s.index, s.values, color=c, lw=0.9, alpha=0.32, zorder=2)
        for tr in trades[trades["ticker"] == tk].itertuples():
            a = tr.signal_date_entry
            b = tr.signal_date_exit if pd.notna(tr.signal_date_exit) else hi
            a2, b2 = max(a, lo), min(b, hi)
            if a2 >= b2:
                continue
            seg = s.loc[a2:b2]
            ax.plot(seg.index, seg.values, color=c, lw=2.2, zorder=3)
            if lo <= a <= hi:
                ax.plot([a], [s.reindex([a]).iloc[0]],
                        marker="^" if side[tk] == "long" else "v", ms=6,
                        color=c, zorder=4)
            if pd.notna(tr.signal_date_exit) and lo <= b <= hi:
                ax.plot([b], [s.reindex([b]).iloc[0]], marker="x", ms=6,
                        mew=1.6, color=c, zorder=4)
        ly = float(s.iloc[-1])
        while any(abs(ly - u) < 1.7 for u in used):
            ly += 1.7
        used.append(ly)
        ax.annotate(tk, (s.index[-1], ly), xytext=(4, 0),
                    textcoords="offset points", fontsize=7.4, color=c,
                    va="center")

    ax.annotate("EUTR: 48 дней подряд в тройке продаж, $+9.99$ п.п.",
                (pd.Timestamp("2026-04-09"), 45.3), fontsize=7.4, color=C_RED,
                ha="center")
    ax.annotate("MTLR: сигнал колеблется у границы,\nчетыре коротких захода "
                "за месяц", (pd.Timestamp("2026-03-24"), 37.5), fontsize=7.4,
                color=C_RED, ha="center")
    ax.annotate("SBER: куплен 11 марта, держится,\nпока ранг не выше 3",
                (pd.Timestamp("2026-04-08"), 13.0), fontsize=7.4,
                color=C_BLUE, ha="center")
    ax.set_ylim(n + 1.5, -0.8)
    ax.set_xlim(lo, hi)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0, interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    ax.set_ylabel("место в рейтинге (1 = сильнейший сигнал)")
    ax.set_xlabel("2026 год, дата расчёта сигнала")
    ax.grid(axis="y", alpha=0.45)
    ax.set_axisbelow(True)
    ax.legend(handles=[
        Line2D([], [], color=INK, lw=2.2, label="бумага в портфеле"),
        Line2D([], [], color=INK, lw=0.9, alpha=0.4, label="вне портфеля"),
        Line2D([], [], color=INK, marker="v", ls="none", ms=5, label="вход"),
        Line2D([], [], color=INK, marker="x", ls="none", ms=5, mew=1.5,
               label="выход")],
        frameon=False, fontsize=7.2, ncol=4, loc="lower left",
        bbox_to_anchor=(0.0, 1.005), columnspacing=1.1, handlelength=1.6)
    _panel_title(ax, "бэктест: книга B2 k=3, n=2, 3 б.п., март-апрель 2026",
                 pad=20)
    _save(fig, "fig_topk_2026.pdf")


# ---------------------------------------------------------------------------
def _gate_counts(fs: dict) -> dict[str, int]:
    """Сколько кандидатов не проходит каждый тест поодиночке.

    ГОЧА: знак по годам берётся из ic_year_sign_frac_full (девять лет обучения
    и допуска). Поле ic_year_sign_frac считается на двухлетнем окне допуска и
    принимает всего три значения 0, 0.5 и 1.0, то есть порог 0.6 на нём
    означает «оба года» и мерит не то, что заявлено в отчёте.
    """
    out = {"hlz": 0, "tstat": 0, "tails": 0, "stab9y": 0, "autocorr": 0,
           "roll": 0}
    for f in fs.values():
        out["hlz"] += not f.get("hlz_pass")
        out["tstat"] += not f.get("ic_tstat_pass")
        out["tails"] += not f.get("sign_agreement_pass")
        y = f.get("ic_year_sign_frac_full")
        out["stab9y"] += y is not None and y < 0.6 - 1e-12
        out["autocorr"] += not f.get("autocorr_pass")
        out["roll"] += not f.get("stability_pass")
    return {k: int(v) for k, v in out.items()}


def fig_funnel() -> None:
    """Воронка отбора: 7268 программ -> 734 кандидата -> 347 -> 263."""
    pb, ps = EXP22 / "stage2_report.json", EXP22 / "stage2_report_strong.json"
    if not (pb.is_file() and ps.is_file()):
        warnings.warn("нет stage2-отчётов")
        return
    rb, rs = json.loads(pb.read_text()), json.loads(ps.read_text())
    n_arch = int(rb["params"]["n_trials_archive"])
    # стадия архива лучших: сколько программ дожило в MAP-Elites к концу
    # прогона (выгрузка build_experiment.py); без неё скачок 7268 -> 734
    # ложно приписывался дедупликации, тогда как основную массу вытесняет
    # конкуренция за ниши архива
    n_elite = sum(1 for d in (EXP22 / "all_elites").iterdir()
                  if d.is_dir()) if (EXP22 / "all_elites").is_dir() else 0
    n_cand = len(rs["factors"])
    n_base, n_strong = len(rb["admitted"]), len(rs["admitted"])

    fig, ax = plt.subplots(figsize=(8.6, 4.1))
    _clean(ax)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.65)
    stages = [
        (n_arch, MUT, "испытано эволюцией",
         "448 стартовых программ и 6820 мутаций, исполненных симулятором"),
        (n_elite, "#5B5EA6", "дожили в архиве лучших",
         "MAP-Elites держит лучших по нишам, остальные вытеснены"),
        (n_cand, C_NAVY, "кандидаты статотбора",
         "после склейки дублей кода и контроля утечек"),
        (n_base, C_GREEN, "базовый допуск",
         "t-тест Ньюи-Уэста и контроль ложных открытий FDR"),
        (n_strong, C_BLUE, "строгий допуск",
         "плюс HLZ, знак хвостов, стабильность, автокорреляция"),
    ]
    wmax = 6.4
    for i, (cnt, color, ttl, sub) in enumerate(stages):
        w = max(wmax * cnt / n_arch, 0.55)
        y = 4.67 - i * 1.02
        xc = 3.55
        ax.add_patch(FancyBboxPatch(
            (xc - w / 2, y - 0.28), w, 0.56,
            boxstyle="round,pad=0.0,rounding_size=0.06", fc=color, ec="none",
            zorder=3))
        ax.text(xc, y, f"{cnt}", ha="center", va="center", fontsize=10.5,
                color="white", fontweight="bold", zorder=4)
        ax.text(7.05, y + 0.12, ttl, fontsize=8.2, color=color,
                fontweight="bold", va="center")
        ax.text(7.05, y - 0.14, sub, fontsize=7.3, color=INK, va="center")
        if i:
            pw = max(wmax * stages[i - 1][0] / n_arch, 0.55)
            for sgn in (-1, 1):
                ax.plot([xc + sgn * pw / 2, xc + sgn * w / 2],
                        [y + 1.02 - 0.28, y + 0.28], color=GRID, lw=1.0,
                        zorder=2)
        if i:
            drop = stages[i - 1][0] - cnt
            ax.annotate(f"$-{drop}$", (xc - w / 2 - 0.35, y + 0.51),
                        fontsize=7.2, color=INK, ha="right", va="center")
    ax.text(0.05, 5.47, "ширина блока пропорциональна числу факторов",
            fontsize=7.2, color=MUT)
    _save(fig, "fig_funnel_2026.pdf")


# ---------------------------------------------------------------------------
def fig_tests() -> None:
    """Действующие тесты допуска: точная формулировка, порог, потери.

    Показаны только тесты, которые реально решают допуск. Deflated Sharpe и
    ADF из батареи убраны (первый мёртв: 0 из 734 при максимуме 0.047, второй
    проверял стационарность уровней, которой книга рангов безразлична), поэтому
    их здесь нет.
    """
    pb, ps = EXP22 / "stage2_report.json", EXP22 / "stage2_report_strong.json"
    if not (pb.is_file() and ps.is_file()):
        warnings.warn("нет stage2-отчётов")
        return
    rb, rs = json.loads(pb.read_text()), json.loads(ps.read_text())
    df = pd.DataFrame(rs["factors"]).T
    n = len(df)
    n_base, n_strong = len(rb["admitted"]), len(rs["admitted"])
    q_base = float(rb["params"]["fdr_q"])
    q_strong = float(rs["params"]["fdr_q"])
    roll_base, roll_strong = 0.55, float(rs["params"]["stability_roll_frac"])
    yr_gate = float(rs["params"]["full_span_year_frac"])
    ac_gate = float(rs["thresholds"]["autocorr"])
    t_gate = float(rs["thresholds"]["tstat"])

    t = df["ic_tstat_nw"].astype(float).abs()
    roll = df["ic_roll_pos_frac"].astype(float)
    yr = df["ic_year_sign_frac_full"].astype(float)
    ac = df["rank_autocorr"].astype(float)
    leak_bad = int((~df["leak_ok"].astype(bool)).sum())
    pass_base_fdr = int(pd.DataFrame(rb["factors"]).T["fdr_pass"].sum())
    pass_strong_fdr = int(df["fdr_pass"].sum())

    fig, axes = plt.subplots(3, 3, figsize=(9.0, 9.3))
    ax = axes.ravel()

    def _head(a, num, name, rule, cut, strong_only=False):
        """Шапка панели: четыре строки одним блоком по левому краю.

        Все строки выставлены в координатах осей с равным шагом, поэтому
        блоки соседних панелей стоят на одних и тех же высотах, а длина
        заголовка ни на что не влияет.
        """
        rows = [
            (1.425, "в строгом отборе" if strong_only else "обязательный",
             6.9, C_BLUE if strong_only else C_NAVY),
            (1.285, f"{num}. {name}", 9.4, INK),
            (1.150, rule, 7.6, MUT),
            (1.020, cut, 7.6, C_RED),
        ]
        for y, text, size, color in rows:
            a.text(0.0, y, text, transform=a.transAxes, fontsize=size,
                   color=color, va="bottom", ha="left")

    def _hist(a, vals, bins, xlim, gate, gate2=None):
        """Гистограмма с зоной отсева и запасом сверху под подписи."""
        hard = gate2 if gate2 is not None else gate
        keep = vals >= hard
        a.hist(vals[~keep], bins=bins, color=MUT, alpha=0.5, lw=0, zorder=3)
        a.hist(vals[keep], bins=bins, color=C_NAVY, lw=0, zorder=3)
        cnts, _ = np.histogram(vals, bins=bins)
        top = float(cnts.max()) * 1.62
        a.axvspan(xlim[0], gate, color=Z_RED, lw=0, zorder=0)
        if gate2 is not None:
            a.axvspan(gate, gate2, color=Z_RED_SOFT, lw=0, zorder=0)
            a.axvline(gate2, color=C_RED, ls="--", lw=1.1, zorder=4)
            a.axvline(gate, color=MUT, ls="--", lw=1.0, zorder=4)
        else:
            a.axvline(gate, color=C_RED, ls="--", lw=1.1, zorder=4)
        a.set_xlim(*xlim)
        a.set_ylim(0, top)
        a.set_ylabel("факторов")
        return top

    def _zones(a, xlim, top, chips):
        """Подписи зон по краям и метки порогов у своих линий."""
        lo, hi = xlim
        pad = (hi - lo) * 0.03
        a.text(lo + pad, top * 0.74, "не проходят", fontsize=7.2, color=C_RED,
               ha="left", va="top")
        a.text(hi - pad, top * 0.74, "проходят", fontsize=7.2, color=C_NAVY,
               ha="right", va="top")
        for x, label, color, dy, side in chips:
            # надпись ставится сбоку от своей линии, а не поверх неё:
            # без подложки штрих иначе перечёркивал бы текст
            a.annotate(label, (x, top * dy),
                       xytext=(5 if side == "right" else -5, 0),
                       textcoords="offset points", fontsize=7.2, color=color,
                       ha="left" if side == "right" else "right", va="top",
                       zorder=7)

    # --- 1. значимость связи -------------------------------------------------
    bins_t = np.linspace(0, 9, 37)
    top = _hist(ax[0], t, bins_t, (0, 9), t_gate)
    _zones(ax[0], (0, 9), top,
           [(t_gate, f"порог {t_gate:.1f}", C_RED, 0.995, "right")])
    ax[0].set_xlabel("$|t_{NW}|$ среднего дневного IC")
    _head(ax[0], 1, "t-тест Ньюи-Уэста",
          "$|t_{NW}| \\geq 2.0$ на окне допуска, двусторонний",
          f"снимает {int((t < t_gate).sum())} из {n}")

    # --- 2. поправка на множественность --------------------------------------
    p = df["ic_pval_nw_one_sided"].astype(float).sort_values().to_numpy()
    k = np.arange(1, len(p) + 1)
    a = ax[1]
    a.plot(k, p, color=C_NAVY, lw=1.6, zorder=4,
           label="p-значения по возрастанию")
    a.plot(k, q_base * k / len(p), color=MUT, ls="--", lw=1.1, zorder=3,
           label=f"планка BH, q = {q_base}")
    a.plot(k, q_strong * k / len(p), color=C_RED, ls="--", lw=1.1, zorder=3,
           label=f"планка BH, q = {q_strong}")
    a.set_yscale("log")
    a.set_xlim(0, n)
    a.set_ylim(1e-13, 3.0)
    a.legend(frameon=False, fontsize=6.8, loc="lower right", handlelength=1.8,
             borderaxespad=0.3, labelspacing=0.35)
    # верхняя подпись стоит над кривой, нижняя в пустоте под ней:
    # обе линии BH проходят выше, поэтому надписи ни на что не ложатся
    for cnt, c, ha, dx, yv in ((pass_base_fdr, MUT, "left", 4, 2.2),
                               (pass_strong_fdr, C_RED, "right", -4, 0.75)):
        a.axvline(cnt, color=c, ls=":", lw=0.9, zorder=2)
        a.annotate(f"проходят {cnt}", (cnt, yv), xytext=(dx, 0),
                   textcoords="offset points", fontsize=7.3, color=c,
                   ha=ha, va="center", zorder=6)
    a.set_xlabel("номер фактора в порядке p-значения")
    a.set_ylabel("p-значение (лог)")
    _head(a, 2, "контроль ложных открытий",
          f"BH FDR $q \\leq {q_base}$, ужесточение до {q_strong}",
          f"снимает {n - pass_base_fdr}, при {q_strong} уже "
          f"{n - pass_strong_fdr}")

    # --- 3. стабильность внутри окна допуска ---------------------------------
    bins_r = np.linspace(0, 1, 21)
    top = _hist(ax[2], roll, bins_r, (0, 1), roll_base, roll_strong)
    _zones(ax[2], (0, 1), top,
           [(roll_base, f"было {roll_base}", MUT, 0.995, "left"),
            (roll_strong, f"стало {roll_strong}", C_RED, 0.995, "right")])
    ax[2].set_xticks(np.arange(0, 1.01, 0.2))
    ax[2].set_xlabel("доля 63-дневных окон со знаком большинства")
    _head(ax[2], 3, "стабильность знака в окне",
          f"доля окон $\\geq {roll_base}$, ужесточение до {roll_strong}",
          f"снимает {int((roll < roll_base).sum())}, при {roll_strong} уже "
          f"{int((roll < roll_strong).sum())}")

    # --- 4. stab9y -----------------------------------------------------------
    bins_y = np.linspace(0, 1, 19)
    top = _hist(ax[3], yr, bins_y, (0, 1), yr_gate)
    _zones(ax[3], (0, 1), top,
           [(yr_gate, f"порог {yr_gate:.0%}", C_RED, 0.995, "right")])
    ax[3].set_xticks(np.arange(0, 1.01, 0.2))
    ax[3].set_xlabel("доля лет обучения со знаком окна допуска")
    _head(ax[3], 4, "stab9y: знак по годам",
          "$\\geq 0.6$ лет обучения, то есть 6 из 9",
          f"снимает {int((yr < yr_gate).sum())} из {n}")

    # --- 5. контроль заглядывания вперёд -------------------------------------
    a = ax[4]
    a.barh(0, n - leak_bad, height=0.30, color=C_NAVY, zorder=3)
    a.barh(0, leak_bad, left=n - leak_bad, height=0.30, color=C_RED, zorder=4)
    a.annotate(f"{n - leak_bad} прошли", (n / 2, 0), ha="center", va="center",
               fontsize=8.2, color="white", fontweight="bold", zorder=5)
    a.annotate(f"не прошёл {leak_bad}", (n, 0.17), xytext=(-2, 22),
               textcoords="offset points", fontsize=7.4, color=C_RED,
               ha="right", arrowprops=dict(arrowstyle="-", color=C_RED,
                                           lw=0.8))
    a.set_xlim(0, n)
    a.set_ylim(-2.5, 1.05)
    a.set_xticks([])
    a.set_yticks([])
    for sp in a.spines.values():
        sp.set_visible(False)
    a.text(0.0, 0.52, "Порога нет: проверка бинарная. Статический\n"
           "скан кода ищет обращения к будущему, затем\n"
           "расчёт повторяется на префиксе истории,\n"
           "и значения должны совпасть до бита.",
           transform=a.transAxes, fontsize=7.3, color=INK, va="top",
           linespacing=1.7)
    _head(a, 5, "leak_ok: нет заглядывания",
          "код не использует будущее, повтор совпадает",
          f"снимает {leak_bad} из {n}")

    # --- 6. планка Харви-Лю-Чжу ----------------------------------------------
    top = _hist(ax[5], t, bins_t, (0, 9), 3.0)
    _zones(ax[5], (0, 9), top, [(3.0, "порог 3.0", C_RED, 0.995, "right")])
    ax[5].set_xlabel("$|t_{NW}|$ среднего дневного IC")
    _head(ax[5], 6, "планка Харви-Лю-Чжу",
          "$|t| \\geq 3.0$: поправка на факторы из литературы",
          f"снимает {int((t < 3.0).sum())} из {n}", strong_only=True)

    # --- 7. ранговая автокорреляция ------------------------------------------
    bins_a = np.linspace(-0.05, 1.0, 22)
    top = _hist(ax[6], ac, bins_a, (-0.05, 1.0), ac_gate)
    _zones(ax[6], (-0.05, 1.0), top,
           [(ac_gate, f"порог {ac_gate:.1f}", C_RED, 0.995, "left")])
    ax[6].set_xticks(np.arange(0, 1.01, 0.2))
    ax[6].set_xlabel("автокорреляция ранга, лаг 1 день")
    _head(ax[6], 7, "ранговая автокорреляция",
          f"$\\geq {ac_gate}$: сигнал медленный, оборот терпимый",
          f"снимает {int((ac < ac_gate).sum())} из {n}", strong_only=True)

    # --- 8. совпадение знака хвостов -----------------------------------------
    sign = df["ic_sign"].astype(float).to_numpy()
    tu = df["top_minus_universe"].astype(float).to_numpy() * 1e4 * sign
    ub = df["universe_minus_bottom"].astype(float).to_numpy() * 1e4 * sign
    ok = df["sign_agreement_pass"].astype(bool).to_numpy()
    a = ax[7]
    lim = 17.0
    a.add_patch(FancyBboxPatch((0, 0), lim, lim * 1.95,
                               boxstyle="square,pad=0", fc=Z_BLUE, ec="none",
                               zorder=0))
    a.scatter(tu[~ok], ub[~ok], s=7, color=C_RED, lw=0, alpha=0.75, zorder=3)
    a.scatter(tu[ok], ub[ok], s=7, color=C_NAVY, lw=0, alpha=0.7, zorder=4)
    a.axhline(0, color=MUT, lw=0.8, zorder=2)
    a.axvline(0, color=MUT, lw=0.8, zorder=2)
    a.set_xlim(-lim, lim)
    a.set_ylim(-lim, lim * 1.95)
    a.text(lim * 0.94, lim * 1.90, "оба хвоста в сторону знака:\nтест пройден",
           fontsize=7.5, color=C_NAVY, ha="right", va="top", linespacing=1.4)
    a.text(-lim * 0.94, -lim * 0.74, "хотя бы один хвост\nсмотрит не туда",
           fontsize=7.5, color=C_RED, ha="left", va="center", linespacing=1.4)
    a.set_xlabel("верх рейтинга минус рынок, б.п. в день")
    a.set_ylabel("рынок минус низ, б.п. в день")
    _head(a, 8, "совпадение знака хвостов",
          "знак полного IC совпадает со знаком хвостов",
          f"снимает {int((~ok).sum())} из {n}", strong_only=True)

    # --- 9. расшифровка сокращений -------------------------------------------
    a = ax[8]
    _clean(a)
    a.set_xlim(0, 1)
    a.set_ylim(0, 1)
    # заголовок блока стоит на той же высоте, что заголовки панелей,
    # термины и определения выровнены в две колонки
    a.text(0.0, 1.285, "Что означают сокращения", transform=a.transAxes,
           fontsize=9.4, color=INK, va="bottom")
    rows = [
        ("IC", ["ранговая корреляция фактора",
                "с завтрашней доходностью без рынка"]),
        ("$t_{NW}$", ["t-статистика Ньюи-Уэста: поправка",
                      "на связь дневных ошибок"]),
        ("FDR", ["доля ложных открытий среди допущенных;",
                 "BH это процедура Бенджамини-Хохберга"]),
        ("HLZ", ["Харви, Лю и Чжу: планка $|t| = 3$"]),
        ("stab9y", ["знак связи по девяти годам обучения"]),
    ]
    y, step = 1.020, 0.077   # первая строка на высоте строки «снимает N»
    for term, text_lines in rows:
        a.text(0.0, y, term, fontsize=7.5, color=C_NAVY, va="top",
               fontweight="bold")
        for line in text_lines:
            a.text(0.26, y, line, fontsize=7.2, color=INK, va="top")
            y -= step
        y -= step * 0.55        # межстрочный шаг внутри записи меньше, чем между записями
    a.text(0.0, y - step * 0.55, "розовым зона отсева, синим то, что проходит",
           fontsize=7.0, color=MUT, va="top")

    for i, a in enumerate(ax[:8]):
        if i != 4:                       # у панели leak_ok числовой оси нет
            a.grid(axis="y", alpha=0.4, zorder=1)
        a.set_axisbelow(True)
    fig.tight_layout()
    fig.subplots_adjust(hspace=1.06, wspace=0.34, left=0.075)
    _save(fig, "fig_tests_2026.pdf")

def fig_evolution() -> None:
    """Цикл эволюции и поколения появления факторов библиотеки."""
    if not CATALOG.is_file():
        warnings.warn("нет catalog_exp22.json")
        return
    cat = json.loads(CATALOG.read_text())
    gens = pd.Series([c["generation"] for c in cat])
    srcs = pd.Series([c["source"] for c in cat])

    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(8.9, 3.6),
                                   gridspec_kw={"width_ratios": [1.1, 1]})

    _clean(ax0)
    ax0.set_xlim(0, 10)
    ax0.set_ylim(0, 10)
    _zone(ax0, 0.10, 0.35, 9.8, 8.7, "", Z_PREP)
    cards = [
        (2.55, 6.85, 5.0, 2.05, "Архив ниш (MAP-Elites)",
         "лучшие факторы по нишам поведения", 1),
        (5.35, 3.85, 4.4, 2.05, "Родители мутации",
         "сильный фактор и непохожий", 2),
        (2.55, 0.85, 5.0, 2.05, "LLM переписывает код",
         "новая программа фактора", 3),
        (0.35, 3.85, 4.4, 2.05, "Walk-forward бэктест",
         "фитнес-функция на 2014-2022", 4),
    ]
    for x, y, w, h, ttl, body, step in cards:
        _card(ax0, x, y, w, h, ttl, body, C_NAVY, step=step)
    _flow(ax0, (7.68, 7.10), (8.35, 5.75), color=MUT, rad=-0.24)
    _flow(ax0, (7.10, 3.75), (6.25, 2.55), color=MUT, rad=-0.24)
    _flow(ax0, (2.45, 2.05), (1.70, 3.75), color=MUT, rad=-0.24)
    _flow(ax0, (2.15, 5.80), (3.00, 7.05), color=MUT, rad=-0.24)
    ax0.text(0.40, 6.55, "лучший в нише\nостаётся в архиве", fontsize=7.0,
             color=INK, ha="left", va="center", linespacing=1.5)
    ax0.text(0.35, 9.45, "100 эпох, 7268 испытанных программ", fontsize=7.8,
             color=C_NAVY, ha="left")

    edges = np.arange(0.5, 50.5, 1.0)
    g_seed, g_evo = gens[srcs == "seed"], gens[srcs == "evolved"]
    ax1.hist([g_seed, g_evo], bins=edges, stacked=True, color=[MUT, C_GREEN],
             label=["сиды из опубликованных библиотек", "находки эволюции"])
    ax1.annotate(f"поколение 1: {len(g_seed)} сидов\nAlpha101, Alpha158, "
                 "Alpha191", (2.6, 56), fontsize=7.3, color=INK)
    ax1.annotate(f"эволюция: {len(g_evo)} факторов,\nнаходки вплоть до "
                 f"{int(g_evo.max())}-го поколения", (16, 26), fontsize=7.3,
                 color=C_GREEN)
    med = float(g_evo.median())
    ax1.axvline(med, color=C_GREEN, ls=":", lw=1.0)
    ax1.annotate(f"медиана {med:.0f}-е поколение", (med + 0.7, 44),
                 fontsize=7.2, color=C_GREEN)
    ax1.set_xlabel("поколение, в котором фактор появился")
    ax1.set_ylabel("факторов в библиотеке")
    ax1.set_xlim(0, 50)
    ax1.grid(axis="y", alpha=0.55)
    ax1.set_axisbelow(True)
    ax1.legend(frameon=False, fontsize=7.0, loc="upper right")
    _panel_title(ax1, "когда появились 347 отобранных факторов")
    fig.tight_layout()
    _save(fig, "fig_evolution_2026.pdf")


if __name__ == "__main__":
    # Из отчёта по решению заказчика (14.08) убраны четыре схемы: конвейер
    # (fig_pipeline), сборка сигнала на условных бумагах (fig_signal),
    # механика троек за март-апрель (fig_topk) и воронка отбора
    # (fig_funnel). Код оставлен: если схема понадобится, достаточно вернуть
    # вызов сюда и \includegraphics в main.tex.
    fig_predict()
    fig_rank_abc()
    fig_ladder()
    fig_drop()
    fig_neutralize()
    fig_neutral()
    fig_bridge()
    fig_tests()
    fig_evolution()
