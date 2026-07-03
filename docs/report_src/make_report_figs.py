# -*- coding: utf-8 -*-
"""Фигуры текущей методологии: партиции + walk-forward и equity чемпиона exp_3.

Запуск из корня evolve_alpha:  .venv/bin/python docs/report_src/make_report_figs.py
Пишет fig_tz_walkforward.pdf и fig_champion_equity.pdf рядом с собой.
"""
from pathlib import Path

import matplotlib as mpl
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import dates as mdates
from matplotlib import ticker
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # evolve_alpha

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
AMBER = "#D98A12"; LGREEN = "#DCEDE5"; LAMBER = "#FBEAD0"; LRED = "#F6E0DD"
LGREY = "#EEF0F1"; PANEL = "#F1F3F4"


def despine(ax, keep=("left", "bottom")):
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(s in keep)


# =====================================================================
# 1. fig_tz_walkforward: партиции данных + скользящее окно 70/30/30
# =====================================================================
fig = plt.figure(figsize=(11.5, 5.2))
gs = GridSpec(2, 1, height_ratios=[1.0, 1.5], hspace=0.52,
              left=0.045, right=0.975, top=0.90, bottom=0.06)

# --- верх: партиции по календарю ---
ax = fig.add_subplot(gs[0, 0])
ax.set_title("Партиции данных", loc="left")
parts = [
    (2013.23, 2014.0, PANEL,  GREY,  ""),
    (2014.0, 2020.0, LGREEN, GREEN, "fit 2014–2019\nфитнес эволюции (walk-forward)"),
    (2020.0, 2024.0, LAMBER, AMBER, "select 2020–2023\nгейты V1 20–22, гонка V2 23"),
    (2024.0, 2026.45, LRED,   CRIMS, "deferred 2024-01…2026-06\nхолдаут, вскрывается один раз"),
]
for x0, x1, fc, ec, lab in parts:
    ax.add_patch(Rectangle((x0, 0.16), x1 - x0, 0.62, fc=fc, ec=ec, lw=1.4))
    if lab:
        ax.text((x0 + x1) / 2, 0.47, lab, ha="center", va="center", fontsize=10.5)
ax.annotate("прогрев с 2013-03: только история для факторов",
            xy=(2013.62, 0.78), xytext=(2013.25, 1.02), fontsize=9.5, va="bottom",
            arrowprops=dict(arrowstyle="-", lw=0.8, color=GREY))
for x in [2014, 2020, 2024]:
    ax.axvline(x, color=INK, lw=0.8, ymin=0.06, ymax=0.90, alpha=0.55)
ax.set_xlim(2013.0, 2026.7); ax.set_ylim(0, 1.28)
ax.set_xticks([2014, 2020, 2024, 2026])
ax.set_yticks([]); despine(ax, keep=("bottom",))

# --- низ: скользящее окно 70/30/30 ---
ax = fig.add_subplot(gs[1, 0])
ax.set_title("Скользящее окно внутри партиции: 70 mini-train / 30 val / 30 minitest, шаг 30",
             loc="left")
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
ax.text(217, 0.86, "тюнинг top-K и порога: по метрике val\n"
                   "(одна сетка {10, 20, 30} × {1%})",
        fontsize=10.5, va="top",
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=AMBER, lw=1.4))
ax.text(217, 0.44, "minitest идёт в отчёт: дневные серии\n"
                   "окон сшиваются в одну непрерывную,\n"
                   "решение в день t, сделка в день t+1",
        fontsize=10.5, va="top",
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=GREEN, lw=1.4))
ax.set_xlim(-4, 340); ax.set_ylim(0.14, 1.02)
ax.set_xticks([0, 70, 100, 130, 160, 190])
ax.set_xlabel("торговые дни", fontsize=10.5)
ax.set_yticks([]); despine(ax, keep=("bottom",))
fig.savefig(HERE / "fig_tz_walkforward.pdf")
plt.close(fig)

# =====================================================================
# 2. fig_champion_equity: чемпион exp_3 против IMOEX и RUONIA
# =====================================================================
import math

import numpy as np


def load(path):
    df = pd.read_csv(path, parse_dates=["date"]).set_index("date")
    return df["equity"] / df["equity"].iloc[0]


ch = ROOT / "experiments/exp_3/champion"
res_c = load(ch / "daily_research[close].csv")
res_v = load(ch / "daily_research[vwap].csv")
hd_c = load(ch / "daily_holdout[close].csv")
hd_v = load(ch / "daily_holdout[vwap].csv")

# рыночные ряды из панели: IMOEX (ценовой индекс), MCFTRR (полная доходность), ставка RUONIA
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


imoex_res, imoex_hd = norm_window(mkt["imoex"], res_c.index), norm_window(mkt["imoex"], hd_c.index)
mcftrr_hd = norm_window(mkt["mcftrr"], hd_c.index)
ruo_res, ruo_hd = ruonia_curve(res_c.index), ruonia_curve(hd_c.index)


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


fig = plt.figure(figsize=(11.5, 4.8))
gs = GridSpec(1, 2, width_ratios=[1.42, 1.0], wspace=0.17,
              left=0.058, right=0.968, top=0.87, bottom=0.12)

# --- research 2014–2023 ---
axl = fig.add_subplot(gs[0, 0])
axl.set_title("Research 2014–2023: капитал, множитель от старта", loc="left")
axl.plot(res_c.index, res_c, color=GREEN, lw=2.1)
axl.plot(res_v.index, res_v, color=GREEN, lw=1.3, ls="--", alpha=0.7)
axl.plot(imoex_res.index, imoex_res, color=GREY, lw=1.8)
axl.plot(ruo_res.index, ruo_res, color=AMBER, lw=1.4, ls=":")
axl.set_yscale("log")
axl.set_yticks([1, 2, 4, 8, 12])
axl.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"×{v:g}"))
axl.grid(axis="y", color=LGREY, lw=0.9)
axl.set_xlim(res_c.index[0], res_c.index[-1] + pd.DateOffset(days=1180))
axl.xaxis.set_major_locator(mdates.YearLocator(2))
axl.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
label_ends(axl, [
    (f"чемпион close ×{res_c.iloc[-1]:.1f}", res_c, GREEN),
    (f"чемпион vwap ×{res_v.iloc[-1]:.1f}", res_v, GREEN),
    (f"IMOEX ×{imoex_res.iloc[-1]:.1f}", imoex_res, GREY),
    (f"RUONIA ×{ruo_res.iloc[-1]:.1f}", ruo_res, AMBER),
], log=True)
axl.text(0.025, 0.955, "Calmar 0.63 · Sharpe 0.85 · комиссия 3 б.п. (close)",
         transform=axl.transAxes, va="top", fontsize=10,
         bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=GREEN, lw=1.3))
despine(axl)

# --- холдаут 2024-01…2026-06 ---
axr = fig.add_subplot(gs[0, 1])
axr.set_title("Холдаут 2024-01…2026-06", loc="left")
axr.plot(ruo_hd.index, ruo_hd, color=AMBER, lw=1.6, ls=":")
axr.plot(imoex_hd.index, imoex_hd, color=GREY, lw=1.8)
axr.plot(hd_c.index, hd_c, color=GREEN, lw=2.1)
axr.plot(hd_v.index, hd_v, color=GREEN, lw=1.3, ls="--", alpha=0.7)
axr.axhline(1.0, color=INK, lw=0.7, alpha=0.35)
axr.grid(axis="y", color=LGREY, lw=0.9)
axr.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"×{v:g}"))
axr.set_xlim(ruo_hd.index[0], ruo_hd.index[-1] + pd.DateOffset(days=430))
axr.set_ylim(0.63, 1.62)
axr.xaxis.set_major_locator(mdates.YearLocator(1))
axr.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
label_ends(axr, [
    (f"RUONIA {ruo_hd.iloc[-1]-1:+.0%}", ruo_hd, AMBER),
    (f"чемпион close {hd_c.iloc[-1]-1:+.0%}", hd_c, GREEN),
    (f"чемпион vwap {hd_v.iloc[-1]-1:+.0%}", hd_v, GREEN),
    (f"IMOEX {imoex_hd.iloc[-1]-1:+.0%}", imoex_hd, GREY),
])
despine(axr)

fig.savefig(HERE / "fig_champion_equity.pdf")
plt.close(fig)
print("done:", HERE / "fig_tz_walkforward.pdf", HERE / "fig_champion_equity.pdf")
print(f"research: close x{res_c.iloc[-1]:.2f} vwap x{res_v.iloc[-1]:.2f} "
      f"imoex x{imoex_res.iloc[-1]:.2f} ruonia x{ruo_res.iloc[-1]:.2f}")
print(f"holdout: close {hd_c.iloc[-1]-1:+.1%} vwap {hd_v.iloc[-1]-1:+.1%} "
      f"imoex {imoex_hd.iloc[-1]-1:+.1%} mcftrr {mcftrr_hd.iloc[-1]-1:+.1%} "
      f"ruonia {ruo_hd.iloc[-1]-1:+.1%} (csv-эталон 1.528)")
