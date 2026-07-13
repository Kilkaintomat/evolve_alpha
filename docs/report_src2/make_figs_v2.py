# -*- coding: utf-8 -*-
"""Фигуры отчёта v2 (exp_11/exp_12): по картинке на каждый этап конвейера.

Запуск из корня evolve_alpha:  .venv/bin/python docs/report_src2/make_figs_v2.py
Пишет 12 фигур: .pdf рядом со скриптом, .png-превью в PREVIEW_DIR (если задан).

Реальные данные: панель data/panel/{train,val}.parquet, обрезанная по окну фитнеса
(begin <= 2021-12-31). Иллюстративный фактор всюду один: качество тренда
(сид #33: sign(наклон 63 дней) * R^2). Математика весов, очистки от рынка,
IC-серий, упрощённой книги и блоков Мартина повторяет validate.py / tz_sim.py /
ic_metrics.py бит-в-бит по формулам (без импорта проектного кода).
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
AMBER = "#D98A12"; BLUE = "#2F6DA3"; DARK = "#264653"
LGREEN = "#DCEDE5"; LAMBER = "#FBEAD0"; LRED = "#F6E0DD"; LGREY = "#EEF0F1"
PANEL = "#F1F3F4"

FIT_END = pd.Timestamp("2021-12-31")   # ALPHA_FITNESS_END
TAIL = 0.2                             # ALPHA_SIGNAL_TAIL
HL_BARS = 252.0                        # FITNESS_HALFLIFE
MBLOCK = 126                           # MARTIN_BLOCK
MHL = 2.0                              # MARTIN_HALFLIFE_BLOCKS
MLAM = 0.5                             # MARTIN_LAMBDA_D
FEE = 0.0003                           # OVERLAY_FEE
SPREAD = 0.02                          # BORROW_SPREAD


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
    pd.read_parquet(ROOT / f"data/panel/{p}.parquet",
                    columns=["adj_close", "ret", "mkt_ret"])
    for p in ("train", "val")
]).sort_index()
panel = panel[panel.index.get_level_values("begin") <= FIT_END]

adj = panel["adj_close"].unstack("secid").astype(float)
ret_wide = panel["ret"].unstack("secid").astype(float)
mkt = panel["mkt_ret"].groupby(level="begin").first().astype(float)
px = np.log(adj)
listed = ret_wide.notna()

W = 63
ramp = pd.Series(np.arange(len(px.index), dtype=float), index=px.index)
corr = px.rolling(W).corr(ramp)                                       # CORR(лог-цена, время, 63)
slope = px.rolling(W).cov(ramp).div(ramp.rolling(W).var(), axis=0)    # наклон регрессии
fac = np.sign(slope) * corr ** 2                                      # сид #33

D = px.index[px.index.searchsorted(pd.Timestamp("2021-06-01"), side="right") - 1]
row = fac.loc[D].dropna().sort_values()
n = len(row)
name_up, name_dn = row.index[-1], row.index[0]
name_mid = row.abs().idxmin()
print(f"день {D.date()}, n={n}: up={name_up} {row[name_up]:+.2f}, "
      f"mid={name_mid} {row[name_mid]:+.2f}, dn={name_dn} {row[name_dn]:+.2f}")


def tail_weights_1d(values: np.ndarray, tail: float = TAIL) -> tuple[np.ndarray, np.ndarray]:
    """Веса одного дня по математике validate._signal_weights_wide (значения без NaN)."""
    order = np.argsort(np.argsort(values))            # ранги 0..n-1
    p = (order + 1.0) / len(values)                   # ранг-перцентиль (0,1]
    s = 2.0 * p - 1.0
    s -= s.mean()
    keep = (p <= tail) | (p > 1.0 - tail)
    s = np.where(keep, s, np.nan)
    s = s - np.nanmean(s)
    s = np.nan_to_num(s)
    w = s / np.abs(s).sum()
    return p, w


def signal_weights_wide(factor: pd.DataFrame, tail: float = TAIL) -> pd.DataFrame:
    """Копия validate._signal_weights_wide (до порога и капа симулятора)."""
    ranks = factor.where(listed).rank(axis=1, pct=True)
    s = 2.0 * ranks - 1.0
    s = s.sub(s.mean(axis=1), axis=0)
    if tail < 1.0 - 1e-12:
        keep = (ranks <= tail) | (ranks > 1.0 - tail)
        s = s.where(keep)
        s = s.sub(s.mean(axis=1), axis=0)
    s = s.fillna(0.0)
    denom = s.abs().sum(axis=1)
    return s.div(denom.where(denom > 1e-12), axis=0).fillna(0.0)


def xs_spearman(a: pd.DataFrame, b: pd.DataFrame, min_names: int = 10) -> pd.Series:
    """Спирмен по срезу дня для каждой даты (векторно: Пирсон по рангам)."""
    both = a.notna() & b.notna()
    ra = a.where(both).rank(axis=1)
    rb = b.where(both).rank(axis=1)
    ra = ra.sub(ra.mean(axis=1), axis=0)
    rb = rb.sub(rb.mean(axis=1), axis=0)
    num = (ra * rb).sum(axis=1)
    den = np.sqrt((ra ** 2).sum(axis=1) * (rb ** 2).sum(axis=1))
    out = num / den.where(den > 1e-12)
    return out.where(both.sum(axis=1) >= min_names).dropna()


# очистка от рынка: ic_metrics.residualize_returns (окно 250, минимум 125, лаг беты 1 бар)
_rc = ret_wide.clip(-1.0, 1.0)
_cov = _rc.rolling(250, min_periods=125).cov(mkt)
_var = mkt.rolling(250, min_periods=125).var()
beta = _cov.div(_var, axis=0)
resid = _rc.sub(beta.shift(1).mul(mkt, axis=0))

# ================================================================ ШАГ 1: фактор
fig = plt.figure(figsize=(11.5, 4.6))
gs = GridSpec(1, 4, width_ratios=[1, 1, 1, 1.45], wspace=0.34,
              left=0.05, right=0.975, top=0.82, bottom=0.13)
fig.suptitle("Шаг 1. Фактор из панели: одно число на пару (день, бумага). "
             f"Пример: качество тренда, день {D.date()}",
             x=0.05, ha="left", fontsize=13, fontweight="bold")

for j, (name, role, col) in enumerate([
        (name_up, "чистый рост", GREEN),
        (name_mid, "боковик, тренда нет", GREY),
        (name_dn, "чистое падение", CRIMS)]):
    ax = fig.add_subplot(gs[0, j])
    w = px[name].loc[:D].iloc[-W:]
    y = (w - w.iloc[0]) * 100.0
    t = np.arange(len(y), dtype=float)
    b, a = np.polyfit(t, y.values, 1)
    ax.plot(t, y.values, color=col, lw=2.0)
    ax.plot(t, a + b * t, color=INK, lw=1.1, ls="--", alpha=0.75)
    r2 = corr.loc[D, name] ** 2
    ax.set_title(f"{name}: {role}", fontsize=11.5)
    ax.margins(y=0.30)
    # рамка в углу, свободном от линии: при падении верх-право, иначе верх-лево
    bx, ha = (0.95, "right") if b < -0.02 else (0.05, "left")
    ax.text(bx, 0.975,
            f"$R^2={r2:.2f}$, наклон {'+' if b >= 0 else chr(0x2212)}\n"
            f"фактор $={row[name]:+.2f}$",
            transform=ax.transAxes, va="top", ha=ha, fontsize=10,
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=col, lw=1.2))
    ax.set_xlabel(f"{W} дней истории до дня t", fontsize=10)
    if j == 0:
        ax.set_ylabel("лог-цена, % от начала окна", fontsize=10)
    despine(ax)

ax = fig.add_subplot(gs[0, 3])
ax.set_title("срез дня: все бумаги сразу", fontsize=11.5)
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

# ================================================================ ШАГ 2: хвостовые веса
p_day, w_day = tail_weights_1d(row.values)
w_day_pct = w_day * 100.0
long_sum = w_day_pct[w_day_pct > 0].sum()
short_sum = w_day_pct[w_day_pct < 0].sum()
print(f"веса дня: куплено {long_sum:+.1f}%, продано {short_sum:+.1f}%, "
      f"макс |вес| {np.abs(w_day_pct).max():.1f}%")

fig = plt.figure(figsize=(11.5, 4.8))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.06, right=0.70, top=0.85, bottom=0.145)
ax.set_title("Шаг 2. Из рейтинга дня в целевые веса: хвосты 20/60/20", loc="left")

ax.axvspan(0, TAIL, color=LRED, alpha=0.55, lw=0)
ax.axvspan(TAIL, 1.0 - TAIL, color=LGREY, alpha=0.6, lw=0)
ax.axvspan(1.0 - TAIL, 1.0, color=LGREEN, alpha=0.65, lw=0)
ymax = np.abs(w_day_pct).max() * 1.45
ax.text(TAIL / 2, ymax * 0.86, "нижние 20%:\nпродажа в шорт",
        ha="center", fontsize=10, color=CRIMS)
ax.text(0.5, ymax * 0.86, "середина 60%:\nбез позиции, вес 0",
        ha="center", fontsize=10, color="#555")
ax.text(1.0 - TAIL / 2, ymax * 0.86, "верхние 20%:\nпокупка",
        ha="center", fontsize=10, color=GREEN)

order_p = np.argsort(p_day)
ax.plot(p_day[order_p], w_day_pct[order_p], color=BLUE, lw=2.4, zorder=4)
ax.scatter(p_day, w_day_pct, s=26,
           color=[GREEN if v > 0 else (CRIMS if v < 0 else GREY) for v in w_day_pct],
           zorder=5)
ax.axhline(0, color=INK, lw=0.8, alpha=0.45)

i_top = int(np.argmax(w_day_pct)); i_bot = int(np.argmin(w_day_pct))
ax.annotate(f"лучшая бумага дня:\nвес {w_day_pct[i_top]:+.1f}%",
            xy=(p_day[i_top], w_day_pct[i_top]),
            xytext=(0.60, w_day_pct[i_top] * 0.75), fontsize=10, color=GREEN,
            arrowprops=dict(arrowstyle="-|>", lw=1.1, color=GREEN))
ax.annotate(f"худшая бумага дня:\nвес {w_day_pct[i_bot]:+.1f}%",
            xy=(p_day[i_bot], w_day_pct[i_bot]),
            xytext=(0.24, w_day_pct[i_bot] * 0.80), fontsize=10, color=CRIMS,
            arrowprops=dict(arrowstyle="-|>", lw=1.1, color=CRIMS))

ax.set_xlim(0, 1.0)
ax.set_ylim(-ymax, ymax)
ax.set_xlabel("ранг бумаги в срезе дня, $p\\in(0,1]$: слева худшие по фактору, справа лучшие")
ax.set_ylabel("целевой вес бумаги, % капитала")
ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%"))
despine(ax)
fig.text(0.725, 0.84,
         "Цепочка приведения (по коду):\n"
         "значение фактора (любая шкала)\n"
         "$\\to$ ранг $p\\in(0,1]$ в срезе дня\n"
         "$\\to$ уверенность $s=2p-1$,\n"
         "$\\quad$ центрируется: $\\Sigma s=0$\n"
         "$\\to$ середина 60% обнуляется,\n"
         "$\\quad$ хвосты центрируются заново\n"
         "$\\to$ вес $w=s/\\Sigma|s|$, кап 20%\n\n"
         "Гарантии построения:\n"
         f"куплено $=$ {long_sum:+.0f}%, продано $=$ {short_sum:+.0f}%,\n"
         "объём позиций $\\Sigma|w| = 100\\%$.\n"
         f"Кап не достигается: макс {np.abs(w_day_pct).max():.1f}%.\n"
         "Веса пересчитываются из фактора\n"
         "каждый день, отдельно не хранятся.",
         fontsize=10.2, va="top",
         bbox=dict(boxstyle="round,pad=0.55", fc="white", ec=BLUE, lw=1.2))
save(fig, "fig_step_signal")

# ================================================================ доллар-нейтральность
fig = plt.figure(figsize=(11.5, 4.4))
gs = GridSpec(1, 2, wspace=0.25, left=0.07, right=0.73, top=0.80, bottom=0.14)
fig.suptitle("Доллар-нейтральность: итог книги не зависит от направления рынка",
             x=0.055, ha="left", fontsize=13, fontweight="bold")
# купленный хвост движется на 1 п.п. лучше рынка, шортовый на 1 п.п. хуже
scen = [("рынок упал на 10%", -10.0), ("рынок вырос на 10%", +10.0)]
for j, (title, m) in enumerate(scen):
    ax = fig.add_subplot(gs[0, j])
    long_pnl = 0.5 * (m + 1.0)          # куплено 50% капитала, бумаги лучше рынка на 1 п.п.
    short_pnl = -0.5 * (m - 1.0)        # продано 50%, бумаги хуже рынка на 1 п.п.
    total = long_pnl + short_pnl
    bars = [("купленная\nчасть", long_pnl, GREEN if long_pnl >= 0 else CRIMS),
            ("шортовая\nчасть", short_pnl, GREEN if short_pnl >= 0 else CRIMS),
            ("итог\nкниги", total, BLUE)]
    for k, (lab, v, c) in enumerate(bars):
        ax.bar(k, v, color=c, width=0.62)
        ax.text(k, v + (0.45 if v >= 0 else -0.75), f"{v:+.1f}%",
                ha="center", fontsize=11, fontweight="bold", color=c)
    ax.axhline(0, color=INK, lw=0.8, alpha=0.5)
    ax.set_xticks(range(3)); ax.set_xticklabels([b[0] for b in bars], fontsize=10)
    ax.set_ylim(-7.2, 7.2)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%"))
    if j == 0:
        ax.set_ylabel("вклад в капитал за период, %", fontsize=10.5)
    ax.set_title(title, fontsize=11.5)
    despine(ax)
fig.text(0.755, 0.78,
         "Условия примера: куплено 50%\nкапитала, продано в шорт 50%.\n"
         "Купленные бумаги прошли период\nна 1 п.п. лучше рынка, шортовые\nна 1 п.п. хуже.\n\n"
         "Рынок $-10\\%$: покупки теряют,\nшорт зарабатывает, итог $+1\\%$.\n"
         "Рынок $+10\\%$: наоборот,\nитог снова $+1\\%$.\n\n"
         "Книга зарабатывает разницу\nхвостов рейтинга в обоих случаях.",
         fontsize=10.2, va="top",
         bbox=dict(boxstyle="round,pad=0.55", fc="white", ec=BLUE, lw=1.2))
save(fig, "fig_dollar_neutral")

# ================================================================ окна данных
fig = plt.figure(figsize=(11.5, 3.1))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.045, right=0.975, top=0.84, bottom=0.16)
ax.set_title("Окна данных v2: фитнес с весами по давности, отбор на нетронутых годах",
             loc="left")
parts = [
    (2013.23, 2014.0, PANEL, GREY, "", 10.5),
    (2014.0, 2022.0, LGREEN, GREEN, "окно фитнеса 2014–2021\nоценка в эволюции", 10.5),
    (2022.0, 2024.0, LAMBER, AMBER, "окно отбора\n2022–2023:\nпороги качества", 9.4),
    (2024.0, 2026.45, LRED, CRIMS, "отложенная выборка\n2024+: закрыта\nдо финала", 9.4),
]
for x0, x1, fc, ec, lab, fs in parts:
    ax.add_patch(Rectangle((x0, 0.16), x1 - x0, 0.62, fc=fc, ec=ec, lw=1.4))
    if lab:
        ax.text((x0 + x1) / 2, 0.47, lab, ha="center", va="center", fontsize=fs)
# кривая весов по давности внутри окна фитнеса: полураспад 252 бара = 1 год
xs = np.linspace(2014.0, 2022.0, 200)
wrec = 0.5 ** ((2022.0 - xs))
ax.plot(xs, 0.16 + 0.62 * (0.12 + 0.80 * wrec), color=GREEN, lw=2.2, zorder=5)
ax.annotate("вес наблюдения в фитнесе: год назад 0.5, два года назад 0.25",
            xy=(2019.9, 0.16 + 0.62 * (0.12 + 0.80 * 0.5 ** 2.1)),
            xytext=(2016.2, 1.00), fontsize=9.5, va="bottom",
            arrowprops=dict(arrowstyle="-|>", lw=1.0, color=GREEN))
ax.annotate("прогрев:\nтолько история",
            xy=(2013.62, 0.78), xytext=(2013.05, 1.00), fontsize=9.5, va="bottom",
            arrowprops=dict(arrowstyle="-", lw=0.8, color=GREY))
for x in [2014, 2022, 2024]:
    ax.axvline(x, color=INK, lw=0.8, ymin=0.06, ymax=0.90, alpha=0.55)
ax.set_xlim(2013.0, 2026.7); ax.set_ylim(0, 1.30)
ax.set_xticks([2014, 2018, 2022, 2024, 2026])
ax.set_yticks([]); despine(ax, keep=("bottom",))
save(fig, "fig_v2_windows_roll")

# ================================================================ очистка от беты
fig = plt.figure(figsize=(11.5, 4.7))
gs = GridSpec(1, 2, width_ratios=[1.0, 1.15], wspace=0.28,
              left=0.065, right=0.97, top=0.76, bottom=0.185)
fig.suptitle("Очистка от рынка: из движения бумаги вычитается рыночная часть, "
             "фактор оценивается по остатку",
             x=0.065, ha="left", fontsize=14, fontweight="bold")

# левая панель: что такое бета, три обычных дня + день 4, который разбираем справа
axa = fig.add_subplot(gs[0, 0]); despine(axa)
mkt_days = np.array([1.0, -2.0, 0.5, 1.5])
stk_days = np.array([1.2, -2.4, 0.6, 2.0])
xd = np.arange(4)
axa.axvspan(2.55, 3.45, color=LGREEN, alpha=0.7, lw=0, zorder=0)
axa.bar(xd - 0.19, mkt_days, width=0.36, color=GREY, label="рынок (индекс IMOEX)")
axa.bar(xd + 0.19, stk_days, width=0.36, color=DARK, label="бумага")
for x0, v in zip(xd - 0.19, mkt_days):
    axa.text(x0, v + (0.13 if v >= 0 else -0.32), f"{v:+.1f}%", ha="center",
             fontsize=9.5, color="#555")
for x0, v in zip(xd + 0.19, stk_days):
    axa.text(x0, v + (0.13 if v >= 0 else -0.32), f"{v:+.1f}%", ha="center",
             fontsize=9.5, color=DARK, fontweight="bold")
axa.axhline(0, color=INK, lw=0.8, alpha=0.5)
axa.set_xticks(xd)
axa.set_xticklabels(["день 1", "день 2", "день 3", "день 4\n(разбираем справа)"],
                    fontsize=10)
axa.set_ylabel("доходность за день, %")
axa.set_ylim(-4.9, 4.4)
axa.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.95,
           edgecolor="#CCCCCC", fontsize=9.5)
axa.set_title("Бета: насколько бумага повторяет рынок", loc="left", fontsize=12, pad=12)
axa.text(0.03, 0.045, "в дни 1--3 бумага двигается ровно в 1.2 раза сильнее рынка:"
                      " её бета $\\beta = 1.2$.\nВ день 4 рынок дал $+1.5\\%$, а бумага"
                      " $+2.0\\%$: больше, чем предсказывает бета",
         transform=axa.transAxes, ha="left", va="bottom", fontsize=9.6,
         bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=GREY, lw=1.1))

# правая панель: waterfall-разложение дня 4
axb = fig.add_subplot(gs[0, 1]); despine(axb)
total, mkt_part = 2.0, 1.8
res_part = total - mkt_part
axb.bar(0, total, width=0.55, color=DARK)
axb.bar(1, mkt_part, width=0.55, color=GREY)
axb.bar(2, res_part, bottom=mkt_part, width=0.55, color=GREEN)
axb.plot([0.28, 2.28], [total, total], color=INK, lw=0.9, ls=(0, (4, 3)), alpha=0.6)
axb.plot([1.28, 1.72], [mkt_part, mkt_part], color=INK, lw=0.9, ls=(0, (4, 3)), alpha=0.6)
axb.text(0, total + 0.09, "+2.0%", ha="center", fontsize=11, fontweight="bold", color=DARK)
axb.text(1, mkt_part + 0.09, "+1.8%", ha="center", fontsize=11, fontweight="bold", color="#555")
axb.text(2, total + 0.09, "+0.2%", ha="center", fontsize=11, fontweight="bold", color=GREEN)
axb.text(1, 0.42, "рыночная часть дня 4:\nбета $\\times$ доходность рынка\n"
                  "$= 1.2 \\times 1.5\\% = 1.8\\%$",
         ha="center", va="center", fontsize=9.8, color=INK,
         bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=GREY, lw=1.1))
axb.annotate("residual (остаток):\n$2.0\\% - 1.8\\% = +0.2\\%$;\nфактор оценивается\nтолько по этой части",
             xy=(2.0, mkt_part + 0.02), xytext=(2.0, 1.52),
             fontsize=10, color=GREEN, fontweight="bold", ha="center", va="top",
             arrowprops=dict(arrowstyle="-|>", lw=1.4, color=GREEN))
axb.axhline(0, color=INK, lw=0.8, alpha=0.5)
axb.set_xticks(range(3))
axb.set_xticklabels(["доходность бумаги\nв день 4", "рыночная часть", "residual\n(остаток)"],
                    fontsize=10)
axb.set_ylabel("доходность за день, %")
axb.set_xlim(-0.55, 2.6)
axb.set_ylim(0, 2.5)
axb.set_title("Разложение дня 4: $+2.0\\% = 1.8\\% + 0.2\\%$", loc="left",
              fontsize=12, pad=12)
save(fig, "fig_residualization")

# ================================================================ RankIC вручную
names6 = ["SBER", "GAZP", "LKOH", "ROSN", "MGNT", "VTBR"]
fvals = np.array([+0.80, +0.35, +0.10, -0.20, -0.45, -0.70])
rvals = np.array([+1.2, +0.3, +0.6, -0.4, -0.9, -0.1])
rf = np.argsort(np.argsort(fvals)) + 1          # ранги фактора: 6..1
rr_ = np.argsort(np.argsort(rvals)) + 1         # ранги доходности
dvec = rf - rr_
rho = 1.0 - 6.0 * float((dvec ** 2).sum()) / (6 * (36 - 1))
print(f"пример RankIC: ранги фактора {rf}, ранги доходности {rr_}, "
      f"d={dvec}, сумма d^2={int((dvec**2).sum())}, rho={rho:+.2f}")

fig = plt.figure(figsize=(11.5, 4.4))
gs = GridSpec(1, 3, width_ratios=[1.30, 0.85, 0.95], wspace=0.30,
              left=0.045, right=0.975, top=0.78, bottom=0.15)
fig.suptitle("RankIC одного дня: расчёт вручную на 6 бумагах и устойчивость к выбросам",
             x=0.045, ha="left", fontsize=13, fontweight="bold")

axt = fig.add_subplot(gs[0, 0]); axt.axis("off")
cols = ["бумага", "фактор", "ранг\nфактора", "доходность\nчерез 2 дня",
        "ранг\nдоходности", "$d$", "$d^2$"]
colx = [0.02, 0.16, 0.30, 0.46, 0.67, 0.85, 0.94]
axt.text(0.5, 1.02, "", transform=axt.transAxes)
for cx, c in zip(colx, cols):
    axt.text(cx, 0.94, c, transform=axt.transAxes, fontsize=9, fontweight="bold",
             ha="left", va="center")
axt.plot([0.0, 1.0], [0.865, 0.865], transform=axt.transAxes, color=INK, lw=1.0)
for i in range(6):
    yy = 0.80 - i * 0.115
    vals = [names6[i], f"{fvals[i]:+.2f}", str(rf[i]), f"{rvals[i]:+.1f}%",
            str(rr_[i]), f"{dvec[i]:+d}", str(dvec[i] ** 2)]
    for cx, v in zip(colx, vals):
        axt.text(cx, yy, v, transform=axt.transAxes, fontsize=9.5, ha="left",
                 va="center")
axt.plot([0.0, 1.0], [0.115, 0.115], transform=axt.transAxes, color=INK, lw=1.0)
axt.text(0.70, 0.05, "сумма $d^2$:", transform=axt.transAxes, fontsize=9.5,
         fontweight="bold", ha="left")
axt.text(0.95, 0.05, str(int((dvec ** 2).sum())), transform=axt.transAxes,
         fontsize=9.5, fontweight="bold", ha="left")

axs = fig.add_subplot(gs[0, 1]); despine(axs)
axs.plot([0.5, 6.5], [0.5, 6.5], color=GREY, lw=1.2, ls=(0, (4, 3)))
axs.scatter(rf, rr_, s=95, color=BLUE, zorder=4, edgecolor="white", lw=1.0)
for i in range(6):
    axs.annotate(names6[i], (rf[i], rr_[i]), textcoords="offset points",
                 xytext=(6, 5), fontsize=9)
axs.set_xlabel("ранг по фактору"); axs.set_ylabel("ранг по будущей доходности")
axs.set_xticks(range(1, 7)); axs.set_yticks(range(1, 7))
axs.set_xlim(0.4, 6.9); axs.set_ylim(0.4, 7.4)
axs.set_title("порядок почти совпал", fontsize=11.5)
axs.text(0.03, 0.975,
         "$\\rho = 1 - \\dfrac{6\\Sigma d^2}{n(n^2-1)} = 1 - \\dfrac{48}{210} = +0.77$",
         transform=axs.transAxes, fontsize=10, ha="left", va="top",
         bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=BLUE, lw=1.2))

# третья панель: устойчивость к выбросу (Pearson против RankIC)
from scipy.stats import pearsonr, spearmanr  # noqa: E402

N = 12; rr2 = np.random.default_rng(3)
f1 = rr2.normal(0, 1, N); fwd1 = 0.8 * f1 + rr2.normal(0, 0.4, N)
ic1, ric1 = pearsonr(f1, fwd1)[0], spearmanr(f1, fwd1)[0]
f2 = f1.copy(); jo = int(np.argmin(np.abs(fwd1))); f2[jo] = 6.0
ic2, ric2 = pearsonr(f2, fwd1)[0], spearmanr(f2, fwd1)[0]

axo = fig.add_subplot(gs[0, 2]); despine(axo)
axo.axhline(0, color=LGREY, lw=1); axo.axvline(0, color=LGREY, lw=1)
axo.scatter(f2, fwd1, s=60, color=DARK, alpha=0.85, edgecolor="white", lw=0.8, zorder=3)
xs_ = np.linspace(f2.min(), f2.max(), 50)
b1_, b0_ = np.polyfit(f2, fwd1, 1)
axo.plot(xs_, b1_ * xs_ + b0_, color=AMBER, lw=2.4, zorder=2)
axo.scatter(f2[jo], fwd1[jo], s=150, color=AMBER, edgecolor="#222", lw=1.2, zorder=6)
axo.annotate("выброс", (f2[jo], fwd1[jo]), xytext=(-10, 16),
             textcoords="offset points", fontsize=10.5, color="#8a5a00",
             fontweight="bold", ha="right",
             bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
axo.set_xlabel("значение фактора")
axo.set_ylabel("будущая очищенная доходность, %")
axo.set_title("срез с одним выбросом", fontsize=11.5)
axo.text(0.03, 0.975,
         f"без выброса: Pearson $ {ic1:+.2f}$, RankIC $ {ric1:+.2f}$\n"
         f"с выбросом: Pearson $ {ic2:+.2f}$, RankIC $ {ric2:+.2f}$",
         transform=axo.transAxes, va="top", fontsize=9.5,
         bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=AMBER, lw=1.2))
save(fig, "fig_rankic")

# ================================================================ IC-серия + веса давности
ics = xs_spearman(fac, resid.shift(-2))
ics = ics[ics.index >= pd.Timestamp("2014-01-01")]
v = ics.values
age = np.arange(len(v), dtype=float)[::-1]
wrec = 0.5 ** (age / HL_BARS)
mu_w = float(np.average(v, weights=wrec))
sd_w = float(np.sqrt(np.average((v - mu_w) ** 2, weights=wrec)))
icir_rec = mu_w / sd_w * np.sqrt(252.0)
icir_plain = float(v.mean() / v.std() * np.sqrt(252.0))
print(f"IC-серия: {len(v)} дней, ICIR_rec={icir_rec:+.2f}, ICIR обычный={icir_plain:+.2f}")

from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

q_ic = ics.resample("QE").mean()                       # средний дневной RankIC за квартал
w_ser = pd.Series(wrec, index=ics.index)
q_w = w_ser.resample("QE").mean()                      # средний вес квартала

fig = plt.figure(figsize=(11.5, 4.8))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.06, right=0.93, top=0.84, bottom=0.14)
ax.set_title("Качество фактора по кварталам и веса по давности: из чего собирается "
             "фитнес exp_11", loc="left")
ax.bar(q_ic.index, q_ic.values, width=70,
       color=[GREEN if x >= 0 else CRIMS for x in q_ic.values], alpha=0.85)
ax.axhline(0, color=INK, lw=0.9, alpha=0.6)
ax.set_ylabel("средний дневной RankIC за квартал")
ylim_ic = max(abs(q_ic.min()), abs(q_ic.max())) * 1.7
ax.set_ylim(-ylim_ic, ylim_ic)
ax2 = ax.twinx()
ax2.plot(q_w.index, q_w.values, color=AMBER, lw=2.4, ls=(0, (5, 2)))
ax2.set_ylabel("вес наблюдения по давности (от 0 до 1)", color=AMBER)
ax2.tick_params(labelcolor=AMBER)
ax2.set_ylim(0, 1.06)
ax2.spines["top"].set_visible(False)
ax.legend(handles=[
    Patch(fc=GREEN, alpha=0.85, label="квартал, где фактор в среднем угадывал порядок бумаг"),
    Patch(fc=CRIMS, alpha=0.85, label="квартал, где фактор в среднем ошибался"),
    Line2D([0], [0], color=AMBER, lw=2.4, ls=(0, (5, 2)),
           label="вес наблюдения: год назад 0.5, два года назад 0.25 (правая ось)")],
    loc="lower left", frameon=True, facecolor="white", framealpha=0.94,
    edgecolor="#CCCCCC", fontsize=9.5)
ax.text(0.015, 0.965,
        "фитнес считается по дневной серии; кварталы здесь только для наглядности\n"
        f"итог: взвешенное среднее делить на взвешенный разброс, годовое: "
        f"$\\mathrm{{ICIR^{{rec}}}}\\times\\sqrt{{252}} = {icir_rec:+.2f}$\n"
        f"тот же ряд без весов по давности даёт {icir_plain:+.2f}: "
        "недавние кварталы важнее давних",
        transform=ax.transAxes, va="top", fontsize=10,
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=BLUE, lw=1.2))
despine(ax, keep=("left", "bottom", "right"))
save(fig, "fig_ic_series_recency")

# ================================================================ блоки Мартина
w_sig_full = signal_weights_wide(fac)
exec_w = w_sig_full.shift(2).fillna(0.0)
gross = (exec_w * ret_wide.fillna(0.0)).sum(axis=1)
dw = (exec_w - exec_w.shift(1).fillna(0.0)).abs().sum(axis=1)
gap_frac = pd.Series(gross.index, index=gross.index).diff().dt.days.clip(lower=1.0).fillna(0.0) / 365.0
short_g = exec_w.clip(upper=0.0).abs().sum(axis=1)
carry = SPREAD * gap_frac * short_g
net = (gross - FEE * dw - carry).loc["2014-01-01":]

vv = net.dropna().values
n_blocks = len(vv) // MBLOCK
vv = vv[len(vv) - n_blocks * MBLOCK:]
net_idx = net.dropna().index[-n_blocks * MBLOCK:]
upis, paths = [], []
for b in range(n_blocks):
    r = vv[b * MBLOCK:(b + 1) * MBLOCK]
    path = np.cumprod(1.0 + r)
    ann = path[-1] ** (252.0 / MBLOCK) - 1.0
    peak = np.maximum.accumulate(path)
    ulcer = float(np.sqrt(np.mean(((path - peak) / peak) ** 2)))
    upis.append(float(np.clip(ann / ulcer, -10, 10)) if ulcer > 1e-6 else 0.0)
    paths.append(path)
upis = np.asarray(upis)
age_b = np.arange(n_blocks, dtype=float)[::-1]
w_b = 0.5 ** (age_b / MHL)
mu_b = float(np.average(upis, weights=w_b))
sd_b = float(np.sqrt(np.average((upis - mu_b) ** 2, weights=w_b)))
m_rec = mu_b - MLAM * sd_b
print(f"Мартин: {n_blocks} блоков, UPI={np.round(upis, 2)}, M_rec={m_rec:+.2f}")

equity = pd.Series(np.cumprod(1.0 + vv), index=net_idx)
mids = [net_idx[b * MBLOCK + MBLOCK // 2] for b in range(n_blocks)]
dd_pct = pd.concat([
    pd.Series((paths[b] / np.maximum.accumulate(paths[b]) - 1.0) * 100.0,
              index=net_idx[b * MBLOCK:(b + 1) * MBLOCK])
    for b in range(n_blocks)
])
b_best, b_worst = int(np.argmax(upis)), int(np.argmin(upis))

fig = plt.figure(figsize=(11.5, 5.4))
gs = GridSpec(2, 1, height_ratios=[1.3, 0.85], hspace=0.42,
              left=0.06, right=0.975, top=0.91, bottom=0.075)

# панель 1: капитал
axp = fig.add_subplot(gs[0, 0])
axp.set_title("Шаг 1. Капитал стратегии (реальный фактор, 2014–2021): "
              "история режется на полугодия", loc="left")
axp.plot(equity.index, equity.values, color=INK, lw=1.6)
for b in range(n_blocks + 1):
    i = min(b * MBLOCK, len(net_idx) - 1)
    axp.axvline(net_idx[i], color=GREY, lw=0.8, alpha=0.55)
# выделяем лучшее и худшее полугодия цветными полосами на обеих панелях
span_best = (net_idx[b_best * MBLOCK], net_idx[min((b_best + 1) * MBLOCK, len(net_idx)) - 1])
span_worst = (net_idx[b_worst * MBLOCK], net_idx[min((b_worst + 1) * MBLOCK, len(net_idx)) - 1])
axp.axvspan(*span_best, color=LGREEN, alpha=0.75, zorder=0)
axp.axvspan(*span_worst, color=LRED, alpha=0.75, zorder=0)
axp.annotate("лучшее полугодие (зелёная полоса):\nровный рост без провалов",
             xy=(mids[b_best], float(equity.iloc[b_best * MBLOCK + MBLOCK // 2])),
             xytext=(0.66, 0.26), textcoords="axes fraction",
             fontsize=9.8, color=GREEN, ha="center",
             arrowprops=dict(arrowstyle="-|>", lw=1.2, color=GREEN),
             bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=GREEN, lw=1.1))
axp.annotate("худшее полугодие (красная полоса):\nпадение с глубокой просадкой",
             xy=(mids[b_worst], float(equity.iloc[b_worst * MBLOCK + MBLOCK // 2])),
             xytext=(0.24, 0.13), textcoords="axes fraction",
             fontsize=9.8, color=CRIMS, ha="center",
             arrowprops=dict(arrowstyle="-|>", lw=1.2, color=CRIMS),
             bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=CRIMS, lw=1.1))
axp.set_ylabel("капитал, х от старта")
despine(axp)

# панель 2: просадка внутри полугодия
axd = fig.add_subplot(gs[1, 0], sharex=axp)
axd.set_title("Шаг 2. Просадка: насколько капитал ниже своего пика внутри полугодия",
              loc="left", fontsize=11.5)
axd.axvspan(*span_best, color=LGREEN, alpha=0.75, zorder=0)
axd.axvspan(*span_worst, color=LRED, alpha=0.75, zorder=0)
axd.fill_between(dd_pct.index, dd_pct.values, 0.0, color=CRIMS, alpha=0.45, lw=0)
axd.plot(dd_pct.index, dd_pct.values, color=CRIMS, lw=0.6, alpha=0.8)
axd.axhline(0, color=INK, lw=0.8, alpha=0.5)
for b in range(n_blocks + 1):
    i = min(b * MBLOCK, len(net_idx) - 1)
    axd.axvline(net_idx[i], color=GREY, lw=0.8, alpha=0.55)
axd.set_ylabel("просадка, %")
axd.set_ylim(float(dd_pct.min()) * 1.55, 1.5)
axd.text(0.988, 0.06,
         "ноль = капитал на пике своего полугодия; Ulcer index полугодия = "
         "среднеквадратичная глубина этой кривой",
         transform=axd.transAxes, ha="right", va="bottom", fontsize=9.6,
         bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=GREY, lw=1.1))
despine(axd)
save(fig, "fig_martin_blocks")

# ================================================================ комбайнер: скользящие веса
mom = adj.shift(21) / adj.shift(252) - 1.0
rev = -(adj / adj.shift(21) - 1.0)
factors3 = [("качество тренда", fac, BLUE),
            ("моментум 12-1", mom, GREEN),
            ("разворот месяца", rev, AMBER)]
ic3 = {nm: xs_spearman(f, resid.shift(-2)) for nm, f, _ in factors3}
w3 = {}
for nm, _, _ in factors3:
    s_ = ic3[nm]
    w3[nm] = (s_.rolling(250, min_periods=125).mean()
              / s_.rolling(250, min_periods=125).std()).shift(2)

fig = plt.figure(figsize=(11.5, 4.8))
gs = GridSpec(1, 2, width_ratios=[1.5, 1.0], wspace=0.30,
              left=0.055, right=0.965, top=0.82, bottom=0.15)
fig.suptitle("Сборка смеси: вес фактора = его скользящая надёжность (ICIR за 250 дней)",
             x=0.055, ha="left", fontsize=13, fontweight="bold")
axl = fig.add_subplot(gs[0, 0]); despine(axl)
for nm, _, c in factors3:
    ww = w3[nm].loc["2016-01-01":]
    axl.plot(ww.index, ww.values, color=c, lw=1.8, label=nm)
axl.axhline(0, color=INK, lw=0.8, alpha=0.5)
axl.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.92,
           edgecolor="#CCCCCC", fontsize=10)
axl.set_ylabel("вес фактора в смеси\n(rolling ICIR за 250 дней, сдвиг 2 дня)")
axl.set_xlabel("время")
axl.set_title("веса пересчитываются во времени: слабеющий фактор\nавтоматически получает меньший вес", fontsize=11.5)

axr = fig.add_subplot(gs[0, 1]); despine(axr)
D2 = w3["качество тренда"].dropna().index[-1]
wk = np.array([float(w3[nm].loc[D2]) for nm, _, _ in factors3])
picks = [nm_ for nm_ in ["SBER", "GAZP", "LKOH", "GMKN", "MGNT"] if nm_ in adj.columns][:5]
zmat = []
for nm, f, _ in factors3:
    rowv = f.loc[D2]
    z = (rowv - rowv.mean()) / rowv.std()
    zmat.append(z.reindex(picks).fillna(0.0).values)
zmat = np.asarray(zmat)                      # (3 фактора, 5 бумаг)
contrib = (wk[:, None] * zmat) / np.abs(wk).sum()
total = contrib.sum(axis=0)
xpos = np.arange(len(picks))
bw = 0.24
for k, (nm, _, c) in enumerate(factors3):
    axr.bar(xpos + (k - 1) * bw, contrib[k], width=bw, color=c, alpha=0.9)
axr.hlines(total, xpos - 0.38, xpos + 0.38, color=INK, lw=2.4, zorder=5)
axr.axhline(0, color=INK, lw=0.8, alpha=0.5)
axr.set_xticks(xpos); axr.set_xticklabels(picks, fontsize=10)
axr.set_ylabel("вклад в итоговый скор бумаги")
axr.set_ylim(float(min(contrib.min(), total.min())) * 1.5,
             float(max(contrib.max(), total.max())) * 2.1)
axr.set_title(f"один день ({D2.date()}): вклады трёх факторов\nи итоговый скор (чёрная отметка)",
              fontsize=11.5)
axr.text(0.02, 0.98, "каждый столбик = вклад одного фактора в скор бумаги\n"
                     "(цвета как слева); чёрная отметка = сумма вкладов,\nитоговый скор бумаги",
         transform=axr.transAxes, fontsize=9.5, va="top",
         bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=GREY, lw=1.1))
save(fig, "fig_combiner")

# ================================================================ дневной цикл симулятора
fig = plt.figure(figsize=(11.5, 4.9))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.02)
ax.set_title("Один торговый цикл: решение вечером дня t, исполнение в день t+1, "
             "первый заработанный день t+2", loc="left")
ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.axis("off")

# заголовки трёх дней на одной оси времени
headers = [(1.5, 23.0, LGREEN, GREEN, "день t (вечер)"),
           (28.0, 48.0, LAMBER, AMBER, "день t+1 (торговый день)"),
           (80.5, 18.0, LRED, CRIMS, "день t+2")]
for x0, w, fc, ec, lab in headers:
    ax.add_patch(Rectangle((x0, 84), w, 11, fc=fc, ec=ec, lw=1.5))
    ax.text(x0 + w / 2, 89.5, lab, ha="center", va="center",
            fontsize=12, fontweight="bold")
for x0, x1, lab in [(24.5, 28.0, "ночь"), (76.0, 80.5, "")]:
    ax.add_patch(FancyArrowPatch((x0, 89.5), (x1, 89.5), arrowstyle="-|>",
                                 mutation_scale=20, color=INK, lw=1.8))
    if lab:
        ax.text((x0 + x1) / 2, 96.5, lab, ha="center", fontsize=9.5)

# день t: одна карточка
ax.add_patch(Rectangle((1.5, 30), 23, 50, fc="white", ec=GREEN, lw=1.4))
ax.text(13, 71, "после закрытия торгов:", ha="center", fontsize=10.5,
        fontweight="bold")
ax.text(13, 55, "свежий срез фактора\n$\\downarrow$\nрейтинг дня\n$\\downarrow$\n"
                "целевые веса $w_t$", ha="center", va="center", fontsize=10.5)
ax.text(13, 36, "(данные будущего\nнедоступны по построению)", ha="center",
        va="center", fontsize=9.5, color="#666")

# день t+1: шесть событий, по одному на строку
events = [
    ("сплиты акций", "пересчёт количества бумаг в позициях"),
    ("дивиденды", "зачисление по купленным, списание по short"),
    ("проценты", "ставка на свободные деньги; плата за удержание short"),
    ("сделки", "книга приводится к весам $w_t$; комиссия 0.03%"),
    ("новое решение", "расчёт весов $w_{t+1}$ по свежему рейтингу"),
    ("переоценка", "стоимость портфеля за день $\\to$ дневная доходность"),
]
y0 = 73.0
for k, (head, detail) in enumerate(events, start=1):
    yy = y0 - (k - 1) * 8.6
    ax.add_patch(plt.Circle((30.3, yy), 1.85, fc=AMBER, ec="none"))
    ax.text(30.3, yy, str(k), ha="center", va="center", fontsize=10,
            color="white", fontweight="bold")
    ax.text(33.2, yy, head, ha="left", va="center", fontsize=10.8,
            fontweight="bold")
    ax.text(46.5, yy, detail, ha="left", va="center", fontsize=10.3)
ax.plot([29.2, 29.2], [y0 - 5 * 8.6 - 2.2, y0 + 2.2], color=AMBER, lw=1.0,
        alpha=0.45, zorder=0)

# день t+2: одна карточка
ax.add_patch(Rectangle((80.5, 30), 18, 50, fc="white", ec=CRIMS, lw=1.4))
ax.text(89.5, 62, "позиции, набранные\nпо весам $w_t$,\nзарабатывают первый\nполный день",
        ha="center", va="center", fontsize=10.5)
ax.text(89.5, 39, "поэтому фактор\nсравнивается с доходностью\nчерез два дня",
        ha="center", va="center", fontsize=9.5, color="#666")

ax.text(50, 12, "цикл повторяется каждый торговый день", ha="center",
        fontsize=10, style="italic")
save(fig, "fig_step_backtest")

# ================================================================ walk-forward 70/30/30
fig = plt.figure(figsize=(11.5, 4.6))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.045, right=0.975, top=0.87, bottom=0.11)
ax.set_title("Скользящее окно 70/30/30: подсчёт по окнам в протоколе симулятора",
             loc="left")
wf_blocks = [(0, 70, LGREY, GREY, "mini-train 70"),
             (70, 100, LAMBER, AMBER, "val 30"),
             (100, 130, LGREEN, GREEN, "minitest 30")]
NROW = 3
for row_i in range(NROW):
    off = row_i * 30
    y0 = 0.84 - row_i * 0.22
    for b0, b1, fc, ec, lab in wf_blocks:
        ax.add_patch(Rectangle((b0 + off, y0), b1 - b0, 0.15, fc=fc, ec=ec, lw=1.3))
        if row_i == 0:
            ax.text((b0 + b1) / 2 + off, y0 + 0.075, lab, ha="center", va="center",
                    fontsize=9.6)
ax.add_patch(FancyArrowPatch((0, 0.36), (30, 0.36), arrowstyle="-|>",
                             mutation_scale=18, color=INK, lw=1.6))
ax.text(15, 0.30, "шаг 30 дней", ha="center", va="top", fontsize=10)
# склейка minitest-отрезков в отчётную серию
for k in range(4):
    x0 = 100 + k * 30
    if x0 + 30 <= 220:
        ax.add_patch(Rectangle((x0, 0.06), 30, 0.10, fc=LGREEN, ec=GREEN, lw=1.2))
ax.text(222, 0.11, "$\\dots$", fontsize=13, va="center")
ax.text(232, 0.11, "minitest-отрезки стыкуются\nв отчётную серию",
        fontsize=10, va="center")
ax.annotate("", xy=(115, 0.17), xytext=(115, 0.34),
            arrowprops=dict(arrowstyle="-|>", lw=1.4, color=GREEN))
ax.text(228, 0.99, "mini-train: разгон скользящих величин;\n"
                   "val: подбор параметров торговой обёртки;\n"
                   "minitest: только эти дни идут в отчёт",
        fontsize=10, va="top",
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=GREY, lw=1.2))
ax.text(228, 0.72, "смысл: каждый отчётный день получен\n"
                   "настройкой строго на прошлом",
        fontsize=10, va="top",
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=GREEN, lw=1.3))
ax.text(228, 0.50, "во второй версии подбираемых параметров\n"
                   "нет: val-блок ничего не выбирает,\n"
                   "симуляция идёт одним сквозным прогоном",
        fontsize=10, va="top",
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=AMBER, lw=1.3))
ax.set_xlim(-4, 345)
ax.set_ylim(0.0, 1.06)
ax.set_xticks([0, 70, 100, 130, 160, 190, 220])
ax.set_xlabel("торговые дни", fontsize=10.5)
ax.set_yticks([])
despine(ax, keep=("bottom",))
save(fig, "fig_walkforward")

# ================================================================ применение к новым данным
fig = plt.figure(figsize=(11.5, 4.4))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.03)
ax.set_title("Применение готовой смеси к новым данным: от свежей панели до списка сделок",
             loc="left")
ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.axis("off")


def ablock(x, y, w, h, num_k, head, detail, ec=GREY):
    ax.add_patch(Rectangle((x, y), w, h, fc="white", ec=ec, lw=1.4))
    ax.add_patch(plt.Circle((x + 2.6, y + h - 3.4), 1.9, fc=BLUE, ec="none"))
    ax.text(x + 2.6, y + h - 3.4, str(num_k), ha="center", va="center",
            fontsize=10, color="white", fontweight="bold")
    ax.text(x + 5.4, y + h - 3.4, head, ha="left", va="center", fontsize=10.6,
            fontweight="bold")
    ax.text(x + 2.0, y + (h - 7.0) / 2, detail, ha="left", va="center", fontsize=9.6)


row1 = [
    ("панель данных", "бары по вчерашний\nторговый день"),
    ("факторы библиотеки", "каждый из $k$ факторов даёт\nчисло на каждую бумагу"),
    ("z-оценки", "по бумагам дня: обрезка на\nмед.$\\pm$3MAD, затем $(x-\\mu)/\\sigma$"),
    ("скор", "$S = \\Sigma w_k z_k / \\Sigma |w_k|$;\n$w_k$ = rolling ICIR за 250 дней,\nсдвиг 2 дня, обучения нет"),
]
row2 = [
    ("рейтинг дня", "бумаги сортируются\nпо скору"),
    ("хвостовые веса", "верхние 20% в покупку,\nнижние 20% в шорт, кап 20%"),
    ("сделки на завтра", "разница с текущими позициями,\nправки меньше 1% откладываются"),
]
BW, BH = 22.0, 26.0
xs_row = [1.5, 26.5, 51.5, 76.5]
for k, (x0, (head, det)) in enumerate(zip(xs_row, row1), start=1):
    ablock(x0, 62, BW, BH, k, head, det)
    if k < 4:
        ax.add_patch(FancyArrowPatch((x0 + BW, 75), (x0 + BW + 3.0, 75),
                                     arrowstyle="-|>", mutation_scale=16,
                                     color=INK, lw=1.6))
ax.add_patch(FancyArrowPatch((87.5, 62), (87.5, 48), arrowstyle="-|>",
                             mutation_scale=16, color=INK, lw=1.6))
for k, (x0, (head, det)) in enumerate(zip([76.5, 51.5, 26.5], row2), start=5):
    ec = AMBER if k == 7 else GREY
    ablock(x0, 22, BW, BH, k, head, det, ec=ec)
    if k < 7:
        ax.add_patch(FancyArrowPatch((x0, 35), (x0 - 3.0, 35),
                                     arrowstyle="-|>", mutation_scale=16,
                                     color=INK, lw=1.6))
ax.text(50, 8, "цепочка идентична исследовательской: те же формулы, что "
               "проверялись на окне отбора", ha="center", fontsize=10,
        style="italic")
save(fig, "fig_apply")

# ================================================================ финальный отбор и смесь
fig = plt.figure(figsize=(11.5, 5.6))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.01, right=0.99, top=0.90, bottom=0.02)
ax.set_title("Путь фактора после эволюции: тесты, кластеризация похожих, смесь "
             "(всё на окне отбора 2022–2023)", loc="left")
ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.axis("off")

# вход: стопка карточек
for k3 in range(2, -1, -1):
    ax.add_patch(Rectangle((3 + k3 * 1.4, 50 - k3 * 1.4), 13, 26,
                           fc="white", ec=GREY, lw=1.2))
ax.text(9.5, 63, "архив\nэволюции\n+ 60 стартовых:\nвсе факторы", ha="center",
        va="center", fontsize=9.8)
ax.text(11, 84, "вход", fontsize=11.5, fontweight="bold", ha="center")
ax.text(11, 44, "код каждого фактора\nисполняется на 2022--2023:\nдневные серии IC\nи доходностей",
        ha="center", va="top", fontsize=9.2, color="#555")
ax.add_patch(FancyArrowPatch((19, 63), (25, 63), arrowstyle="-|>",
                             mutation_scale=16, color=INK, lw=1.6))

# этап 1: тесты (сетка кандидатов)
ax.text(36.5, 84, "1. статистические тесты", fontsize=11.5, fontweight="bold",
        ha="center")
admitted = {2, 7, 10, 13, 18}
for idx in range(20):
    r5, c5 = divmod(idx, 4)
    x0 = 28.5 + c5 * 4.4
    y0 = 74 - r5 * 4.4
    good = idx in admitted
    ax.add_patch(Rectangle((x0, y0), 3.4, 3.4,
                           fc=GREEN if good else "#D7DADD",
                           ec=GREEN if good else GREY, lw=1.0))
ax.text(36.5, 47, "зелёный = допущен, серый = отклонён\n"
                  "тесты: $t \\geq 1.0$, FDR, знак, DSR,\nавтокорреляция, согласованность",
        ha="center", va="top", fontsize=9.2, color="#555")
ax.add_patch(FancyArrowPatch((46.5, 63), (52.5, 63), arrowstyle="-|>",
                             mutation_scale=16, color=INK, lw=1.6))

# этап 2: кластеризация допущенных
from matplotlib.patches import Ellipse  # noqa: E402

ax.text(63.5, 84, "2. кластеризация похожих", fontsize=11.5, fontweight="bold",
        ha="center")
ax.add_patch(Ellipse((59.5, 66), 8.5, 18, fc=LGREEN, ec=GREEN, lw=1.4, alpha=0.55))
ax.add_patch(Ellipse((69.5, 62), 7.5, 13, fc=LGREEN, ec=GREEN, lw=1.4, alpha=0.55))
c1 = [(58, 70.5), (58, 65.5), (58, 60.5)]
c2 = [(68, 63.5), (68, 58.5)]
for kk, (xx, yy) in enumerate(c1):
    rep = kk == 0
    ax.add_patch(Rectangle((xx, yy), 3.2, 3.2, fc=GREEN, ec=INK if rep else GREEN,
                           lw=2.0 if rep else 1.0))
for kk, (xx, yy) in enumerate(c2):
    rep = kk == 0
    ax.add_patch(Rectangle((xx, yy), 3.2, 3.2, fc=GREEN, ec=INK if rep else GREEN,
                           lw=2.0 if rep else 1.0))
ax.text(63.5, 47, "похожие (корреляция доходностей $\\geq 0.70$)\nобъединяются в кластер; "
                  "от кластера один\nпредставитель (чёрная рамка): лучшая t-статистика",
        ha="center", va="top", fontsize=9.2, color="#555")
ax.add_patch(FancyArrowPatch((74.5, 63), (79.5, 63), arrowstyle="-|>",
                             mutation_scale=16, color=INK, lw=1.6))

# этап 3: смесь
ax.text(89, 84, "3. смесь", fontsize=11.5, fontweight="bold", ha="center")
ax.add_patch(Rectangle((80.5, 62), 17, 15, fc="white", ec=BLUE, lw=1.5))
ax.text(89, 69.5, "комбайнер:\nвеса $w_k$ = rolling ICIR\nза 250 дней", ha="center",
        va="center", fontsize=9.6)
ax.add_patch(FancyArrowPatch((89, 62), (89, 56), arrowstyle="-|>",
                             mutation_scale=16, color=INK, lw=1.6))
ax.add_patch(Rectangle((80.5, 42), 17, 14, fc="white", ec=AMBER, lw=1.5))
ax.text(89, 49, "один рейтинг\n$\\to$ книга\n(хвосты 20/60/20)", ha="center",
        va="center", fontsize=9.6)
ax.text(89, 38, "выход: библиотека факторов\nи карточка смеси на 2022--2023:\nбазовое ожидание дохода",
        ha="center", va="top", fontsize=9.2, color="#555")

# таймлайн внизу
ax.add_patch(Rectangle((3, 8), 57, 9.5, fc=LAMBER, ec=AMBER, lw=1.3))
ax.text(31.5, 12.8, "окно отбора 2022--2023: все серии для тестов, корреляций и "
                    "оценки смеси считаются здесь", ha="center", va="center",
        fontsize=9.4)
ax.add_patch(Rectangle((60, 8), 37, 9.5, fc=LRED, ec=CRIMS, lw=1.3))
ax.text(78.5, 12.8, "отложенная выборка 2024+:\nзакрыта до финальной приёмки",
        ha="center", va="center", fontsize=9.4)
save(fig, "fig_selection")

# ================================================================ сравнение трёх методов
fig = plt.figure(figsize=(11.5, 10.2))
ax = fig.add_subplot(111)
fig.subplots_adjust(left=0.005, right=0.995, top=0.955, bottom=0.005)
ax.set_title("Три метода поиска альфа-факторов: наш конвейер против QuantaAlpha "
             "и Chain-of-Alpha", loc="left")
ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.axis("off")

CW = 29.0
COLX = [10.0, 40.5, 71.0]
COL_EC = [GREEN, GREY, GREY]
HEADS = ["Наш метод (exp_11/12)", "QuantaAlpha", "Chain-of-Alpha"]
for cx, hd, ec in zip(COLX, HEADS, COL_EC):
    ax.text(cx + CW / 2, 97.3, hd, ha="center", va="center", fontsize=12.5,
            fontweight="bold", color=DARK if ec is GREY else GREEN)

# (метка ряда, высота, [текст трёх колонок], зелёная заливка нашего блока)
ROWS = [
    ("данные и цель\nпрогноза", 9.4, [
        "MOEX, ~50 бумаг, 2014–2026;\nцель: очищенная от рынка\nдоходность за день t+2\n(сделка по закрытию t+1)",
        "Китай, CSI 300 (300 бумаг);\nцель: доходность от закрытия\nt+1 до закрытия t+2\n(конвенция совпадает с нашей)",
        "Китай, CSI 500 / CSI 1000;\nцель: доходность\nза 10 дней вперёд"], False),
    ("генерация\n(LLM и цикл\nобратной связи)", 13.4, [
        "gemini-3.5-flash;\n50 эпох $\\times$ 20 мутаций:\n1238 (exp_11) и 1199 (exp_12)\nкандидатов; 2 родителя из архива;\nв LLM: карточки метрик\nродителей и родословная",
        "DeepSeek-V3.2, цепочка агентов:\nгипотеза $\\to$ формула $\\to$ код;\nмутация (правка одного шага)\nи скрещивание цепочек;\nв LLM: метрики и разбор ошибки",
        "GPT-4o, две цепочки:\nгенерация новых факторов\nи доводка каждого (до 5 шагов);\nв LLM: метрики, примеры\nпринятых и отвергнутых"], False),
    ("форма\nфактора", 6.4, [
        "свободный python-код\nиз скользящих операций",
        "формула из фиксированного\nнабора операторов",
        "текстовая формула $\\to$ код,\nоператоры из списка"], False),
    ("оценка\nкандидата", 9.0, [
        "фитнес на 2014–2021:\nICIR либо Martin ratio,\nминус штраф за оборот",
        "RankIC и бэктест\nдоходности,\nконтроль сложности формулы",
        "4 оценки: RankIC, RankICIR,\nоборот, несхожесть\nс уже принятыми"], False),
    ("память\nпоиска", 9.0, [
        "архив MAP-Elites: 60 ниш\nпо механизму, ёмкость 75;\nдубликаты (corr $\\geq 0.95$) не входят",
        "пул цепочек поиска;\nповтор структуры формулы:\nотказ и переписывание",
        "два пула примеров:\nпринятые (образцы) и\nотвергнутые (антипримеры)"], False),
    ("финальный\nотбор", 10.6, [
        "7 статтестов на нетронутых\n2022–2023 (допущено 6 и 21);\nкластеризация 0.70, один\nпредставитель: библиотеки\nиз 6 и 10 факторов",
        "фильтр корреляций на 2021:\nиз пары похожих остаётся\nсильнейший по RankIC;\nв пул ~150 факторов",
        "пороги приёма (RankIC $\\geq 0.015$,\nнесхожесть $\\geq 0.2$);\ntop-100 из ~1000 кандидатов"], True),
    ("комбинация\nфакторов:\nвход, модель,\nвыход", 12.0, [
        "вход: z-оценки факторов\nбиблиотеки за день;\nвеса = rolling ICIR за 250 дней,\nобучения нет;\nвыход: скор на бумагу в день",
        "вход: значения ~150 факторов;\nLightGBM обучается на 2016–2020\nпредсказывать доходность\nt+1 $\\to$ t+2;\nвыход: скор на бумагу в день",
        "вход: значения 100 факторов;\nLightGBM обучается на 2010–2019\nпредсказывать доходность\nза 10 дней;\nвыход: скор на бумагу в день"], True),
    ("портфель", 8.0, [
        "long-short, доллар-нейтральный:\nверхние 20% куплены,\nнижние 20% в шорте",
        "long-only: top-k лучших,\nравные веса,\nзамена ~10% в день",
        "long-only: top-k лучших\n(~10% универса),\nравные веса"], True),
]

GAP = 1.5
y_top = 95.4
row_bounds = []
for label, h, texts, ours_diff in ROWS:
    y0 = y_top - h
    row_bounds.append((y0, y_top))
    ax.text(4.8, y0 + h / 2, label, ha="center", va="center", fontsize=10.0,
            fontweight="bold", color=DARK)
    for ci, (cx, txt) in enumerate(zip(COLX, texts)):
        ours = ci == 0
        fc = LGREEN if (ours and ours_diff) else "white"
        ax.add_patch(Rectangle((cx, y0), CW, h, fc=fc,
                               ec=GREEN if ours else GREY,
                               lw=1.6 if ours else 1.2))
        ax.text(cx + CW / 2, y0 + h / 2, txt, ha="center", va="center",
                fontsize=9.6, linespacing=1.26)
    y_top = y0 - GAP

# тонкие разделители между рядами (вместо стрелок)
for (y0_a, _), (_, yt_b) in zip(row_bounds[:-1], row_bounds[1:]):
    ym = (y0_a + yt_b) / 2
    ax.plot([10.0, 100.0], [ym, ym], color="#D7DADD", lw=0.9, zorder=0)

# итоговая строка
y_sum0 = row_bounds[-1][0] - 5.4
ax.add_patch(Rectangle((10.0, y_sum0), 90.0, 4.6, fc=LGREY, ec=GREY, lw=1.1))
ax.text(55.0, y_sum0 + 2.3,
        "главное отличие: в статьях оценка кандидатов и обучение LightGBM идут "
        "по одним данным; у нас оценка (2014–2021), отбор (2022–2023) и "
        "финальная проверка (2024+)\nразведены по непересекающимся окнам, а "
        "смесь не обучается (зелёная заливка = принципиальные отличия нашего метода)",
        ha="center", va="center", fontsize=9.4, linespacing=1.3)
ax.set_ylim(y_sum0 - 1.2, 100)
save(fig, "fig_compare_methods")

print("figs v2 done")
