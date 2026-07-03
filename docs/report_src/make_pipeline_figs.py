# -*- coding: utf-8 -*-
"""Дидактические фигуры «по шагам»: фактор -> сигнал -> книга -> дневной цикл бэктеста.

Запуск из корня evolve_alpha:  .venv/bin/python docs/report_src/make_pipeline_figs.py
Пишет fig_step_factor / fig_step_signal / fig_step_book / fig_step_backtest (.pdf рядом,
.png-превью в PREVIEW_DIR, если задан).
Шаг 1-3 считаются на реальной панели: механика сида #33 aed26383 (signed trend quality)
и фактические правила весов из factor_portfolio/tz_sim.py.
"""
import os
from pathlib import Path

import matplotlib as mpl
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import ticker
from matplotlib.gridspec import GridSpec
from matplotlib.patches import FancyArrowPatch, Rectangle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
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
AMBER = "#D98A12"; BLUE = "#2F6DA3"
LGREEN = "#DCEDE5"; LAMBER = "#FBEAD0"; LRED = "#F6E0DD"; LGREY = "#EEF0F1"


def despine(ax, keep=("left", "bottom")):
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(s in keep)


def save(fig, name):
    fig.savefig(HERE / f"{name}.pdf")
    if PREVIEW:
        fig.savefig(Path(PREVIEW) / f"{name}.png", dpi=110)
    plt.close(fig)
    print("saved", name)


# ---------------------------------------------------------------- данные
panel = pd.concat([
    pd.read_parquet(ROOT / f"data/panel/{p}.parquet", columns=["adj_close"])
    for p in ("train", "val")
]).sort_index()
adj = panel["adj_close"].unstack("secid").astype(float)
px = np.log(adj)

W = 63
ramp = pd.Series(np.arange(len(px.index), dtype=float), index=px.index)
corr = px.rolling(W).corr(ramp)                    # CORR(лог-цена, время, 63)
slope = px.rolling(W).cov(ramp).div(ramp.rolling(W).var(), axis=0)   # REGBETA
fac = np.sign(slope) * corr ** 2                   # сид #33: sign(наклон) * R^2

D = px.index[px.index.searchsorted(pd.Timestamp("2021-06-01"), side="right") - 1]
row = fac.loc[D].dropna().sort_values()
n = len(row)
K = 10

name_up, name_dn = row.index[-1], row.index[0]
name_mid = row.abs().idxmin()
print(f"date {D.date()}, n={n}: up={name_up} {row[name_up]:+.2f}, "
      f"mid={name_mid} {row[name_mid]:+.2f}, dn={name_dn} {row[name_dn]:+.2f}")

# ================================================================ ШАГ 1: фактор
fig = plt.figure(figsize=(11.5, 4.6))
gs = GridSpec(1, 4, width_ratios=[1, 1, 1, 1.45], wspace=0.34,
              left=0.05, right=0.975, top=0.82, bottom=0.13)
fig.suptitle("Шаг 1. Фактор из панели: одно число на (день, бумага). "
             f"Пример: сид #33, качество тренда, день {D.date()}",
             x=0.05, ha="left", fontsize=13, fontweight="bold")

for j, (name, role, col) in enumerate([
        (name_up, "чистый ап-тренд", GREEN),
        (name_mid, "боковик: тренда нет", GREY),
        (name_dn, "чистый даун-тренд", CRIMS)]):
    ax = fig.add_subplot(gs[0, j])
    w = px[name].loc[:D].iloc[-W:]
    y = (w - w.iloc[0]) * 100.0                       # лог-пункты ~ %
    t = np.arange(len(y), dtype=float)
    b, a = np.polyfit(t, y.values, 1)
    ax.plot(t, y.values, color=col, lw=2.0)
    ax.plot(t, a + b * t, color=INK, lw=1.1, ls="--", alpha=0.75)
    r2 = corr.loc[D, name] ** 2
    ax.set_title(f"{name}: {role}", fontsize=11.5)
    ax.text(0.04, 0.96 if b < 0 else 0.24,
            f"$R^2={r2:.2f}$, наклон {'+' if b >= 0 else chr(0x2212)}\n"
            f"фактор $={row[name]:+.2f}$",
            transform=ax.transAxes, va="top", fontsize=10,
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=col, lw=1.2))
    ax.set_xlabel(f"{W} дней истории до дня t", fontsize=10)
    if j == 0:
        ax.set_ylabel("лог-цена, % от начала окна", fontsize=10)
    despine(ax)

ax = fig.add_subplot(gs[0, 3])
ax.set_title("кросс-секция дня: все бумаги", fontsize=11.5)
colors = [GREEN if v > 0 else CRIMS for v in row.values]
ax.bar(np.arange(n), row.values, color=colors, width=0.82)
for nm, lab_dy in [(name_up, 0.07), (name_mid, 0.10), (name_dn, -0.12)]:
    i = int(np.flatnonzero(row.index == nm)[0])
    ax.annotate(nm, xy=(i, row.iloc[i]), xytext=(i, row.iloc[i] + lab_dy),
                ha="center", fontsize=9.5,
                arrowprops=dict(arrowstyle="-", lw=0.7, color=INK))
ax.axhline(0, color=INK, lw=0.7, alpha=0.4)
ax.set_ylim(-1.15, 1.15)
ax.set_yticks([-1, 0, 1])
ax.set_xlabel(f"{n} бумаг, отсортированы по значению", fontsize=10)
ax.text(0.97, 0.05, "диапазон здесь $[-1,+1]$; в общем случае\nшкала фактора любая: "
                    "дальше работает\nтолько порядок (ранг)",
        transform=ax.transAxes, va="bottom", ha="right", fontsize=9.5,
        bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=GREY, lw=1.1))
despine(ax)
save(fig, "fig_step_factor")

# ================================================================ ШАГ 2: сигнал
r_pct = (np.arange(n, dtype=float) + 1.0) / n          # ранг-перцентиль (0,1]
s = 2.0 * r_pct - 1.0
s -= s.mean()
w_sig = s / np.abs(s).sum() * 100.0
w_long = np.where(r_pct > 1.0 - K / n, 100.0 / K, 0.0)
w_short = np.where(r_pct <= K / n, -100.0 / K, 0.0)

fig = plt.figure(figsize=(11.5, 4.6))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.06, right=0.70, top=0.85, bottom=0.14)
ax.set_title("Шаг 2. Из фактора в целевые веса: ранг-нормализация и две схемы",
             loc="left")

# зоны крайних рангов: слева нижние K бумаг, справа верхние K
ax.axvspan(0, K / n, color=LRED, alpha=0.45, lw=0)
ax.axvspan(1.0 - K / n, 1.0, color=LGREEN, alpha=0.55, lw=0)
ax.text(K / (2 * n), 15.3, "нижние K\nбумаг", ha="center", fontsize=9.5, color=CRIMS)
ax.text(1.0 - K / (2 * n), 15.3, "верхние K\nбумаг", ha="center", fontsize=9.5, color=GREEN)

ax.step(r_pct, w_long, where="post", color=GREEN, lw=2.2)
ax.step(r_pct, w_short, where="post", color=CRIMS, lw=2.2)
ax.plot(r_pct, w_sig, color=BLUE, lw=2.2)
ax.axhline(0, color=INK, lw=0.8, alpha=0.45)
for yv in (20, -20):
    ax.axhline(yv, color=GREY, lw=1.0, ls=(0, (4, 3)))
ax.text(0.015, 20.7, "кап 20% на имя (п.10)", fontsize=9.5, color="#555")

# подписи линий с выносками, без наложений
ax.annotate(f"top-K книга: купить верхние K\nравными долями, $+1/K = +{100 // K}\%$",
            xy=(0.86, 10.0), xytext=(0.40, 11.5), fontsize=10, color=GREEN,
            arrowprops=dict(arrowstyle="-|>", lw=1.1, color=GREEN))
ax.annotate(f"long-short вариант: продать\nнижние K, $-1/K = -{100 // K}\%$",
            xy=(0.14, -10.0), xytext=(0.33, -17.5), fontsize=10, color=CRIMS,
            arrowprops=dict(arrowstyle="-|>", lw=1.1, color=CRIMS))
ax.annotate("signal-схема: вес растёт\nнепрерывно с уверенностью",
            xy=(0.70, float(w_sig[int(0.70 * n)])), xytext=(0.47, -9.5),
            fontsize=10, color=BLUE,
            arrowprops=dict(arrowstyle="-|>", lw=1.1, color=BLUE))

ax.set_xlim(0, 1)
ax.set_ylim(-23, 23)
ax.set_xlabel("ранг бумаги в сечении дня, $r\in(0,1]$: слева худшие, справа лучшие")
ax.set_ylabel("целевой вес имени, % капитала")
ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%"))
despine(ax)
fig.text(0.725, 0.82,
         "Цепочка приведения:\n"
         "значение фактора (любая шкала)\n"
         "$\\;\\to\\;$ ранг $r\\in(0,1]$ в сечении дня\n"
         "$\\;\\to\\;$ уверенность $s=2r-1\\in[-1,+1]$,\n"
         "$\\;\\;\\;\\;$ центрируется: $\\Sigma s=0$\n"
         "$\\;\\to\\;$ вес $w=s/\\Sigma|s|$, клип $\\pm20\\%$\n\n"
         "Гарантии signal-схемы:\n"
         "куплено = продано ($\\Sigma w = 0$),\n"
         "объём позиций $\\Sigma|w| = 100\\%$\n\n"
         "top-K схема: вес min(1/K, 20%),\n"
         "K тюнится на val из {10, 20, 30}",
         fontsize=10.5, va="top",
         bbox=dict(boxstyle="round,pad=0.55", fc="white", ec=GREY, lw=1.2))
save(fig, "fig_step_signal")

# ================================================================ ШАГ 3: книга
order = np.arange(n)      # row уже отсортирован по значению фактора
w_books = [
    ("long-only top-K: канон ТЗ", np.where(order >= n - K, 100.0 / K, 0.0),
     "все 100% капитала в покупках,\nостаток денег в RUONIA"),
    ("long-short top-K: книга exp_9", np.where(order >= n - K, 100.0 / K, 0.0)
     + np.where(order < K, -100.0 / K, 0.0),
     "куплено 100% и продано в шорт 100%,\nденьги при этом лежат в RUONIA"),
    ("long-short signal: непрерывные веса", w_sig,
     "куплено 50% и продано 50%,\nвес бумаги пропорционален сигналу"),
]
fig = plt.figure(figsize=(11.5, 4.4))
gs = GridSpec(1, 3, wspace=0.28, left=0.075, right=0.98, top=0.80, bottom=0.15)
fig.suptitle(f"Шаг 3. Целевая книга на реальный день {D.date()} (фактор шага 1, "
             f"{n} бумаг, K={K})", x=0.055, ha="left",
             fontsize=13, fontweight="bold")
for j, (title, w, note) in enumerate(w_books):
    ax = fig.add_subplot(gs[0, j])
    ax.bar(order, w, color=[GREEN if v > 0 else (CRIMS if v < 0 else LGREY)
                            for v in w], width=0.84)
    ax.axhline(0, color=INK, lw=0.8, alpha=0.45)
    ax.set_title(title, fontsize=11.5)
    ax.set_ylim(-13, 13)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%"))
    ax.set_xlabel("бумаги по рангу фактора", fontsize=10)
    if j == 0:
        ax.set_ylabel("вес, % капитала", fontsize=10)
    ax.text(0.04, 0.955, note, transform=ax.transAxes, va="top", fontsize=9.5,
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=GREY, lw=1.1))
    despine(ax)
save(fig, "fig_step_book")

# ================================================================ ШАГ 4: дневной цикл
fig = plt.figure(figsize=(11.5, 6.1))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.015, right=0.985, top=0.90, bottom=0.02)
ax.set_title("Шаг 4. Дневной цикл симулятора: решение в день t, сделка в день t+1 "
             "(порядок событий как в коде)", loc="left")
ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.axis("off")


def box(x, y, w, h, text, fc="white", ec=GREY, fs=10.2, lw=1.3, weight="normal"):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw))
    ax.text(x + 1.6, y + h / 2, text, ha="left", va="center", fontsize=fs,
            fontweight=weight)


def num(x, y, k):
    ax.add_patch(plt.Circle((x, y), 1.65, fc=GREEN, ec="none"))
    ax.text(x, y, str(k), ha="center", va="center", fontsize=9.5, color="white",
            fontweight="bold")


# столбец дня t
ax.add_patch(Rectangle((1.5, 8), 33.5, 82, fc=LGREEN, ec=GREEN, lw=1.4))
ax.text(3, 86.5, "день t, после закрытия торгов: решение", fontsize=11.5,
        fontweight="bold")
box(3.5, 67, 29.5, 16,
    "фактор видит данные только до дня $t$\n"
    "(взгляд в будущее блокируется\n"
    "автоматической проверкой)\n"
    "$\\to$ рейтинг дня $\\to$ веса $w_t$ (шаг 2)", fs=10)
box(3.5, 48, 29.5, 17,
    "п.8: top-K книга торгует только в дни,\n"
    "когда меняется список бумаг в портфеле\n"
    "(кто-то вошёл в топ рейтинга или вылетел);\n"
    "signal-схема пересматривает веса каждый день", fs=10)
box(3.5, 28.5, 29.5, 17.5,
    "число бумаг K подбирается по val-блоку\n"
    "окна из {10, 20, 30}; параметры меняются\n"
    "только при явном преимуществе:\n"
    "защита от частых переключений", fs=10)
box(3.5, 11, 29.5, 14.5,
    "бумаги с приостановленными торгами:\n"
    "позиция заморожена по последней цене,\n"
    "новые сделки по ним не ставятся", fs=10)

ax.add_patch(FancyArrowPatch((36.5, 50), (43.5, 50), arrowstyle="-|>",
                             mutation_scale=26, color=INK, lw=2.0))
ax.text(40.0, 53.2, "ночь", ha="center", fontsize=10.5)

# столбец дня t+1
ax.add_patch(Rectangle((44.5, 8), 54, 82, fc="#FDF7EC", ec=AMBER, lw=1.4))
ax.text(46, 86.5, "день t+1: сделки и учёт, события по порядку", fontsize=11.5,
        fontweight="bold")
steps = [
    ("сплит: количество акций в позиции умножается на\n"
     "коэффициент дробления, стоимость не меняется (п.12)", 76.5, 8),
    ("дивиденды на экс-дату: по купленным бумагам приходит\n"
     "0.87 дивиденда (после налога), по проданным в шорт\n"
     "уходит полный дивиденд (п.11)", 64.5, 10),
    ("свободные деньги: процент по ставке RUONIA;\n"
     "за позиции в шорт платится RUONIA$+2\\%$ годовых (п.10)", 54.5, 8),
    ("сделки по ценам дня $t{+}1$ (close или vwap): сначала\n"
     "продажи, затем покупки в пределах свободных денег,\n"
     "плечо не возникает; поправка веса меньше 1% капитала\n"
     "не исполняется, входы и выходы исполняются всегда;\n"
     "комиссия 0.03% с оборота (п.9, п.14)", 35.5, 17),
    ("новое решение $w_{t+1}$ по итогам дня $t{+}1$ (снова столбец слева)", 27.5, 6),
    ("стоимость портфеля на конец дня идёт в отчёт:\n"
     "переоценка по рыночным ценам, позиции не продаются;\n"
     "из дневных серий считаются PnL, Calmar и метрики п.7", 15, 10.5),
]
for k, (text, y, h) in enumerate(steps, start=1):
    box(49, y, 47, h, text, fs=10)
    num(47.2, y + h - 2.2, k)
ax.text(50, 10.5, "цикл повторяется каждый торговый день в каждом "
                  "minitest-блоке окна ($\\S$3)",
        fontsize=9.8, style="italic")
save(fig, "fig_step_backtest")

print("pipeline figs done")

# ==================================================== вход по уверенности
# fig_signal_logic: непрерывный сигнал s in [-1,+1] и вес позиции по уверенности.
# Использует тот же реальный день и фактор, что шаги 1-3 (r_pct, s, w_sig посчитаны выше).
fig = plt.figure(figsize=(11.5, 4.6))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.065, right=0.71, top=0.86, bottom=0.145)
ax.set_title("Вход по уверенности: непрерывный сигнал s и вес позиции "
             "$w = s/\\Sigma|s|$", loc="left")

order_s = np.argsort(s)
s_sorted, w_sorted = s[order_s], w_sig[order_s]
colors = [GREEN if v > 0 else CRIMS for v in w_sorted]
ax.vlines(s_sorted, 0, w_sorted, color=colors, lw=2.4, alpha=0.85)
ax.plot(s_sorted, w_sorted, color=INK, lw=1.0, alpha=0.45)
ax.axhline(0, color=INK, lw=0.8, alpha=0.5)
ax.axvline(0, color=GREY, lw=0.8, ls=":")

# два примера: сильная уверенность в росте и слабая в падении
i_hi = int(np.argmax(s_sorted))
i_lo = int(np.argmin(np.abs(s_sorted + 0.2)))
for i, dx, dy, txt in [
        (i_hi, -0.62, -1.3,
         f"уверенность s = {s_sorted[i_hi]:+.2f}:\nпокупка с весом {w_sorted[i_hi]:+.1f}%"),
        (i_lo, -0.28, -1.5,
         f"уверенность s = {s_sorted[i_lo]:+.2f}:\nшорт с весом всего {w_sorted[i_lo]:+.1f}%")]:
    ax.annotate(txt, xy=(s_sorted[i], w_sorted[i]),
                xytext=(s_sorted[i] + dx, w_sorted[i] + dy),
                fontsize=10, va="top",
                arrowprops=dict(arrowstyle="-|>", lw=1.2, color=INK),
                bbox=dict(boxstyle="round,pad=0.4", fc="white",
                          ec=GREEN if w_sorted[i] > 0 else CRIMS, lw=1.2))

ax.set_xlim(-1.06, 1.06)
ax.set_xlabel("уверенность s = 2r − 1: от −1 (сильнейший сигнал вниз) "
              "до +1 (сильнейший вверх)")
ax.set_ylabel("вес позиции, % капитала")
ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:+.1f}%"))
despine(ax)
fig.text(0.735, 0.80,
         "Как строится вес:\n"
         "1. фактор даёт каждой бумаге число;\n"
         "2. по сечению дня число $\\to$ ранг $r\\in(0,1]$;\n"
         "3. уверенность $s = 2r-1 \\in [-1,+1]$,\n"
         "$\;\;\;$ центрируется до $\\Sigma s = 0$;\n"
         "4. вес $w = s/\\Sigma|s|$, кап $\\pm20\\%$.\n\n"
         "Сильный сигнал вверх - крупная покупка,\n"
         "слабый сигнал вниз - маленький шорт.\n"
         "Куплено = продано, объём позиций 100%.\n"
         "Веса пересматриваются каждый день.",
         fontsize=10.3, va="top",
         bbox=dict(boxstyle="round,pad=0.55", fc="white", ec=BLUE, lw=1.2))
save(fig, "fig_signal_logic")
