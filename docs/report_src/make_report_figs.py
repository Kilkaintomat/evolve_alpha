# -*- coding: utf-8 -*-
"""Фигуры отчёта: партиции + walk-forward, факторы exp_9/exp_10, hero-график лидера.

Запуск из корня evolve_alpha:  .venv/bin/python docs/report_src/make_report_figs.py
Серии факторов пишет scripts/dump_factor_series.py (exp_9: book long_short weights topk,
exp_10: book long_short weights signal). PREVIEW_DIR=<dir> дополнительно кладёт png-превью.
"""
import json
import math
import os
from pathlib import Path

import matplotlib as mpl
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import dates as mdates
from matplotlib import ticker
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # evolve_alpha
PREVIEW = os.environ.get("PREVIEW_DIR")

for p in ["PTSerif-Regular.ttf", "PTSerif-Bold.ttf", "PTSerif-Italic.ttf"]:
    fm.fontManager.addfont(str(HERE / "fonts" / p))
mpl.rcParams.update({
    "font.family": "PT Serif", "font.size": 12,
    "axes.edgecolor": "#9AA0A6", "axes.linewidth": 1.0,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlecolor": "#1A1A1A",
    "axes.labelcolor": "#1A1A1A", "xtick.color": "#444", "ytick.color": "#444",
    "xtick.labelsize": 10.5, "ytick.labelsize": 10.5,
    "text.color": "#1A1A1A", "axes.grid": False,
})
INK = "#1A1A1A"; GREEN = "#2E7D5B"; CRIMS = "#C0392B"; GREY = "#9AA0A6"
AMBER = "#D98A12"; BLUE = "#2F6DA3"; LGREEN = "#DCEDE5"; LAMBER = "#FBEAD0"
LRED = "#F6E0DD"; LGREY = "#EEF0F1"; PANEL = "#F1F3F4"


def despine(ax, keep=("left", "bottom")):
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(s in keep)


def save(fig, name):
    fig.savefig(HERE / f"{name}.pdf")
    if PREVIEW:
        fig.savefig(Path(PREVIEW) / f"{name}.png", dpi=110)
    plt.close(fig)


# =====================================================================
# 1. fig_tz_walkforward: партиции данных + скользящее окно 70/30/30.
#    Подписи короткие: роль каждого куска в 2-4 словах.
# =====================================================================
fig = plt.figure(figsize=(11.5, 5.2))
gs = GridSpec(2, 1, height_ratios=[1.0, 1.5], hspace=0.52,
              left=0.045, right=0.975, top=0.90, bottom=0.06)

ax = fig.add_subplot(gs[0, 0])
ax.set_title("Партиции данных", loc="left")
parts = [
    (2013.23, 2014.0, PANEL,  GREY,  ""),
    (2014.0, 2020.0, LGREEN, GREEN, "fit 2014–2019\nфитнес эволюции"),
    (2020.0, 2024.0, LAMBER, AMBER, "select 2020–2023\nстатистический отбор"),
    (2024.0, 2026.45, LRED,   CRIMS, "отложенная выборка 2024+\nоднократная оценка"),
]
for x0, x1, fc, ec, lab in parts:
    ax.add_patch(Rectangle((x0, 0.16), x1 - x0, 0.62, fc=fc, ec=ec, lw=1.4))
    if lab:
        ax.text((x0 + x1) / 2, 0.47, lab, ha="center", va="center", fontsize=10.5)
ax.annotate("прогрев: только история",
            xy=(2013.62, 0.78), xytext=(2013.25, 1.02), fontsize=9.5, va="bottom",
            arrowprops=dict(arrowstyle="-", lw=0.8, color=GREY))
for x in [2014, 2020, 2024]:
    ax.axvline(x, color=INK, lw=0.8, ymin=0.06, ymax=0.90, alpha=0.55)
ax.set_xlim(2013.0, 2026.7); ax.set_ylim(0, 1.28)
ax.set_xticks([2014, 2020, 2024, 2026])
ax.set_yticks([]); despine(ax, keep=("bottom",))

ax = fig.add_subplot(gs[1, 0])
ax.set_title("Скользящее окно: 70 / 30 / 30, шаг 30 дней", loc="left")
blocks = [(0, 70, LGREY, GREY, "mini-train 70"),
          (70, 100, LAMBER, AMBER, "val 30"),
          (100, 130, LGREEN, GREEN, "minitest 30")]
NROW = 3
for row in range(NROW):
    off = row * 30
    y0 = 0.78 - row * 0.26
    for b0, b1, fc, ec, lab in blocks:
        ax.add_patch(Rectangle((b0 + off, y0), b1 - b0, 0.17, fc=fc, ec=ec, lw=1.3))
        if row == 0:
            ax.text((b0 + b1) / 2 + off, y0 + 0.085, lab, ha="center", va="center",
                    fontsize=10.5)
ax.annotate("", xy=(30, 0.30), xytext=(0, 0.30),
            arrowprops=dict(arrowstyle="-|>", lw=1.6, color=INK))
ax.text(15, 0.245, "шаг 30", ha="center", va="top", fontsize=10.5)
ax.text(217, 0.86, "тюнинг top-K и порога\nребаланса по val-блоку",
        fontsize=10.5, va="top",
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=AMBER, lw=1.4))
ax.text(217, 0.44, "в отчёт только minitest-дни;\nрешение t, исполнение t+1",
        fontsize=10.5, va="top",
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=GREEN, lw=1.4))
ax.set_xlim(-4, 340); ax.set_ylim(0.14, 1.02)
ax.set_xticks([0, 70, 100, 130, 160, 190])
ax.set_xlabel("торговые дни", fontsize=10.5)
ax.set_yticks([]); despine(ax, keep=("bottom",))
save(fig, "fig_tz_walkforward")

# =====================================================================
# Хелперы серий: рыночные ряды, нормировка, капитализация RUONIA, подписи концов.
# =====================================================================
def load(path):
    df = pd.read_csv(path, parse_dates=["date"]).set_index("date")
    return df["equity"] / df["equity"].iloc[0]


mkt = pd.concat([
    pd.read_parquet(ROOT / f"data/panel/{p}.parquet", columns=["imoex", "mcftrr", "ruonia"])
      .groupby(level="begin").first()
    for p in ("train", "val", "test")
]).sort_index()
mkt = mkt[~mkt.index.duplicated()]


def norm_window(level, dates):
    s = level.reindex(dates).ffill()
    return s / s.iloc[0]


def ruonia_curve(dates):
    """Капитализация RUONIA (годовых %) ACT/365 по календарным разрывам, как в симуляторе."""
    rate = (mkt["ruonia"] / 100.0).reindex(dates).ffill().values
    d = pd.DatetimeIndex(dates)
    gaps = np.r_[0, (d[1:] - d[:-1]).days]
    prev = np.r_[rate[0], rate[:-1]]
    return pd.Series(np.cumprod(1 + prev * gaps / 365.0), index=dates)


def label_ends(ax, items, log=False, gap=0.062):
    """Подписи у концов линий: точка на конце + разнесение наложений по вертикали."""
    lo, hi = ax.get_ylim()
    tf = (lambda y: (math.log10(y) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))) \
        if log else (lambda y: (y - lo) / (hi - lo))
    fi = (lambda f: 10 ** (math.log10(lo) + f * (math.log10(hi) - math.log10(lo)))) \
        if log else (lambda f: lo + f * (hi - lo))
    its = sorted(items, key=lambda it: tf(float(it[1].iloc[-1])))
    fr = [tf(float(it[1].iloc[-1])) for it in its]
    for i in range(1, len(fr)):
        fr[i] = max(fr[i], fr[i - 1] + gap)
    shift = max(0.0, fr[-1] - 0.99)
    fr = [f - shift for f in fr]
    for (text, s, c), f in zip(its, fr):
        ax.plot([s.index[-1]], [s.iloc[-1]], marker="o", ms=5, color=c,
                zorder=6, clip_on=False)
        ax.text(s.index[-1], fi(f), "  " + text, va="center", fontsize=10, color=INK)


# =====================================================================
# 2. fig_top3_exp9 / fig_top3_exp10: топ-3 каждого прогона, equity + просадка.
#    Research 2014-2023, long-short книги, комиссия 3 б.п.
# =====================================================================
def top3_fig(name, trio, title):
    if not all((HERE / f"data_factor_{f}.csv").exists() for f, _ in trio):
        print(name, "нет серий, пропуск"); return
    ser = {f: load(HERE / f"data_factor_{f}.csv") for f, _ in trio}
    first = ser[trio[0][0]]
    imoex_n = norm_window(mkt["imoex"], first.index)
    ruo_n = ruonia_curve(first.index)

    fig = plt.figure(figsize=(11.5, 6.4))
    gs = GridSpec(2, 1, height_ratios=[2.4, 1.0], hspace=0.13,
                  left=0.055, right=0.972, top=0.93, bottom=0.075)

    ax = fig.add_subplot(gs[0, 0])
    ax.set_title(title, loc="left")
    for f, c in trio:
        ax.plot(ser[f].index, ser[f], color=c, lw=2.0)
    ax.plot(imoex_n.index, imoex_n, color=GREY, lw=1.6)
    ax.plot(ruo_n.index, ruo_n, color=AMBER, lw=1.4, ls=":")
    ax.axhline(1.0, color=INK, lw=0.7, alpha=0.35)
    ax.grid(axis="y", color=LGREY, lw=0.9)
    ax.set_ylabel("equity, × к старту", fontsize=10.5)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"×{v:g}"))
    ax.set_xlim(first.index[0], first.index[-1] + pd.DateOffset(days=560))
    ax.xaxis.set_major_locator(mdates.YearLocator(1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.tick_params(labelbottom=False)
    label_ends(ax, [(f"{f} ×{ser[f].iloc[-1]:.1f}", ser[f], c) for f, c in trio] + [
        (f"IMOEX ×{imoex_n.iloc[-1]:.1f}", imoex_n, GREY),
        (f"RUONIA ×{ruo_n.iloc[-1]:.1f}", ruo_n, AMBER),
    ])
    despine(ax)

    axd = fig.add_subplot(gs[1, 0], sharex=ax)
    axd.set_title("Просадка от пика", loc="left", fontsize=11.5)
    for f, c in trio:
        dd = ser[f] / ser[f].cummax() - 1.0
        axd.plot(dd.index, dd, color=c, lw=1.2)
    axd.grid(axis="y", color=LGREY, lw=0.9)
    axd.set_ylabel("просадка", fontsize=10.5)
    axd.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:.0%}"))
    dmin = min((ser[f] / ser[f].cummax() - 1.0).min() for f, _ in trio)
    axd.set_ylim(dmin * 1.12, 0.01)
    axd.xaxis.set_major_locator(
        ticker.FixedLocator([mdates.date2num(pd.Timestamp(f"{y}-01-01"))
                             for y in range(2015, 2025)]))
    axd.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    mdd = {f: (ser[f] / ser[f].cummax() - 1.0).min() for f, _ in trio}
    axd.text(0.012, 0.09,
             ", ".join(f"{f}: max {v:.0%}" for f, v in mdd.items()),
             transform=axd.transAxes, fontsize=9.7, color="#555")
    despine(axd)
    save(fig, name)
    print(name, {f: round(float(ser[f].iloc[-1]), 2) for f, _ in trio})


VIOL = "#7B5EA7"; TEAL = "#0F7B8E"
top3_fig("fig_top5_exp9",
         [("c5be2ca0", GREEN), ("1da41778", BLUE), ("170dbf01", CRIMS),
          ("9ac694c3", VIOL), ("f9baffb6", TEAL)],
         "Топ-5 exp_9 (фитнес Calmar, top-K long-short): equity walk-forward "
         "2014–2023, комиссия 3 б.п.")

# =====================================================================
# 3. fig_champion_test: финальный прогон чемпиона exp_9 на отложенной
#    выборке 2024-01..2026-06, обе оценки исполнения (close и vwap).
# =====================================================================
CH = ROOT / "experiments/exp_9/champion"
if (CH / "daily_holdout[close].csv").exists():
    eq_c = load(CH / "daily_holdout[close].csv")
    eq_v = load(CH / "daily_holdout[vwap].csv")
    imoex_n = norm_window(mkt["imoex"], eq_c.index)
    ruo_n = ruonia_curve(eq_c.index)

    fig = plt.figure(figsize=(11.5, 6.0))
    gs = GridSpec(2, 1, height_ratios=[2.4, 1.0], hspace=0.13,
                  left=0.055, right=0.972, top=0.93, bottom=0.075)

    ax = fig.add_subplot(gs[0, 0])
    ax.set_title("Финальный прогон на тесте: чемпион exp_9, отложенная выборка "
                 "2024-01 – 2026-06, комиссия 3 б.п.", loc="left")
    ax.plot(eq_c.index, eq_c, color=GREEN, lw=2.0)
    ax.plot(eq_v.index, eq_v, color=BLUE, lw=2.0)
    ax.plot(imoex_n.index, imoex_n, color=GREY, lw=1.6)
    ax.plot(ruo_n.index, ruo_n, color=AMBER, lw=1.4, ls=":")
    ax.axhline(1.0, color=INK, lw=0.7, alpha=0.35)
    ax.grid(axis="y", color=LGREY, lw=0.9)
    ax.set_ylabel("equity, × к старту", fontsize=10.5)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"×{v:g}"))
    ax.set_xlim(eq_c.index[0], eq_c.index[-1] + pd.DateOffset(days=190))
    ax.xaxis.set_major_locator(mdates.MonthLocator((1, 7)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax.tick_params(labelbottom=False)
    label_ends(ax, [
        (f"исполнение close ×{eq_c.iloc[-1]:.2f}", eq_c, GREEN),
        (f"исполнение vwap ×{eq_v.iloc[-1]:.2f}", eq_v, BLUE),
        (f"IMOEX ×{imoex_n.iloc[-1]:.2f}", imoex_n, GREY),
        (f"RUONIA ×{ruo_n.iloc[-1]:.2f}", ruo_n, AMBER),
    ], gap=0.075)
    despine(ax)

    axd = fig.add_subplot(gs[1, 0], sharex=ax)
    axd.set_title("Просадка от пика", loc="left", fontsize=11.5)
    for s, c in ((eq_c, GREEN), (eq_v, BLUE)):
        axd.plot(s.index, s / s.cummax() - 1.0, color=c, lw=1.2)
    axd.grid(axis="y", color=LGREY, lw=0.9)
    axd.set_ylabel("просадка", fontsize=10.5)
    axd.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:.0%}"))
    dmin = min((s / s.cummax() - 1.0).min() for s in (eq_c, eq_v))
    axd.set_ylim(dmin * 1.12, 0.01)
    axd.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    mddc = (eq_c / eq_c.cummax() - 1.0).min()
    mddv = (eq_v / eq_v.cummax() - 1.0).min()
    axd.text(0.012, 0.09, f"close: max {mddc:.0%}, vwap: max {mddv:.0%}",
             transform=axd.transAxes, fontsize=9.7, color="#555")
    despine(axd)
    save(fig, "fig_champion_test")
    print("fig_champion_test ends:",
          {"close": round(float(eq_c.iloc[-1]), 3),
           "vwap": round(float(eq_v.iloc[-1]), 3),
           "imoex": round(float(imoex_n.iloc[-1]), 3),
           "ruonia": round(float(ruo_n.iloc[-1]), 3)})
else:
    print("fig_champion_test: нет champion-серий, пропуск")
