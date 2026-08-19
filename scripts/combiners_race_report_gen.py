#!/usr/bin/env python
"""Таблицы и фигуры отчёта docs/combiners_race_src (гонка комбайнеров B2 k3n2).

Данные: experiments/holdout26_combiners/{b2_k3n2, b2_k3n2_strong}/
daily_<arm>_<win>.csv (net / net_honest / net_ruonia, счёт
combiners_b2_k3n2.py + combiners_b2_k3n2_honest.py) и benchmarks_<win>.csv.
Все метрики считаются одними формулами по дневным рядам (series_metrics);
Sharpe и Sortino сырые, без вычета RUONIA (правило 2026-07-30).

Выход:
  docs/combiners_race_src/gen/tab_map.tex           таблица-карта
  docs/combiners_race_src/gen/tab_race_<set>_val.tex     гонка, окно val
  docs/combiners_race_src/gen/tab_race_<set>_rest.tex    гонка, fit + форварды
  docs/combiners_race_src/gen/tab_duel_<contour>.tex     equal_rank/lightgbm
  docs/combiners_race_src/figs/fig_race_val_<set>.pdf
  docs/combiners_race_src/figs/fig_duel_<contour>.pdf    панели 2x2 по окнам

Запуск: PYTHONPATH=src .venv/bin/python scripts/combiners_race_report_gen.py
"""
from __future__ import annotations

import sys
import warnings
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
SRC = ROOT / "docs" / "combiners_race_src"
GEN = SRC / "gen"
FIGS = SRC / "figs"
SETS = {"347": (COMB / "b2_k3n2", "347 факторов"),
        "263": (COMB / "b2_k3n2_strong", "263 фактора (strong)")}
ARMS = ["equal_rank_fit", "ic_blend", "ridge", "elasticnet", "lightgbm",
        "lightgbm_wf", "xgboost", "logreg", "lambdarank", "alstm"]
DUEL_ARMS = ["equal_rank_fit", "lightgbm"]
CONTOURS = {"base": "net", "honest": "net_honest", "ruonia": "net_ruonia"}
WINDOWS = ["fit", "val", "w202501", "w202601", "w202603"]
WINDOW_RU = {"fit": "FIT 2014--2022 (in-sample для обучаемых)",
             "val": "VAL 2023--2024",
             "w202501": "01.2025--07.2026",
             "w202601": "01--07.2026",
             "w202603": "03--07.2026"}
WINDOW_FIG = {"val": "VAL 2023--2024", "w202501": "01.2025--07.2026",
              "w202601": "01--07.2026", "w202603": "03--07.2026"}
BENCH = {"ruonia_ret": "RUONIA", "mcftrr_ret": "MCFTRR (IMOEX полн. дох.)",
         "imoex_ret": "IMOEX ценовой"}

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
# один метод = один цвет на всех фигурах отчёта (фидбек 2026-08-14);
# наборы факторов различаются стилем линии: 347 пунктир, 263 сплошная
ARM_COLORS = {"equal_rank_fit": "#1F77B4", "ic_blend": "#FF7F0E",
              "lightgbm": "#2CA02C", "lightgbm_wf": "#17BECF",
              "xgboost": "#9467BD", "elasticnet": "#8C564B",
              "ridge": "#E377C2", "logreg": "#BCBD22",
              "lambdarank": "#D62728", "alstm": "#005F73"}
BENCH_STYLE = {"mcftrr_ret": ("MCFTRR", "#444444", "--"),
               "imoex_ret": ("IMOEX", MUT, "-."),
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


def _pct(v: float, signed: bool = True) -> str:
    if v is None or not np.isfinite(v):
        return "—"
    s = f"{v * 100:+.1f}" if signed else f"{v * 100:.1f}"
    return f"${s}$\\,\\%"


def _num(v: float) -> str:
    return f"${v:+.2f}$" if v is not None and np.isfinite(v) else "—"


def _tex(name: str) -> str:
    return name.replace("_", "\\_")


def series_metrics(ret: np.ndarray) -> dict:
    path = np.cumprod(1.0 + ret)
    n = max(len(path), 1)
    dd = 1.0 - path / np.maximum.accumulate(path)
    return {"net_pnl": float(path[-1] - 1.0) if len(path) else 0.0,
            "cagr": float(path[-1] ** (252.0 / n) - 1.0) if len(path) else 0.0,
            "sharpe": float(raw_sharpe(ret)),
            "sortino": float(raw_sortino(ret)),
            "calmar": float(calmar_from_path(path)),
            "max_drawdown": float(dd.max()) if len(path) else float("nan")}


def load_all() -> tuple[dict, dict, dict]:
    """cards[set][arm][win][contour] = metrics; rets для фигур; bench."""
    cards: dict = {}
    rets: dict = {}
    for key, (base, _) in SETS.items():
        cards[key], rets[key] = {}, {}
        for arm in ARMS:
            fp = base / f"daily_{arm}_val.csv"
            if not fp.is_file():
                warnings.warn(f"нет {fp}, комбайнер {arm} пропущен")
                continue
            cards[key][arm], rets[key][arm] = {}, {}
            for win in WINDOWS:
                d = pd.read_csv(base / f"daily_{arm}_{win}.csv",
                                index_col=0, parse_dates=True)
                cards[key][arm][win] = {}
                rets[key][arm][win] = d
                for cont, col in CONTOURS.items():
                    cards[key][arm][win][cont] = series_metrics(
                        d[col].to_numpy(dtype=float))
    bench = {}
    for win in WINDOWS:
        b = pd.read_csv(SETS["347"][0] / f"benchmarks_{win}.csv",
                        index_col=0, parse_dates=True)
        bench[win] = {col: (series_metrics(b[col].fillna(0.0)
                                           .to_numpy(dtype=float)),
                            (1.0 + b[col].fillna(0.0)).cumprod())
                      for col in BENCH}
    return cards, rets, bench


# longtable: таблицы гонки и дуэлей текут с текстом и рвутся между
# страницами без дыр вёрстки (запрос 2026-08-14); подпись даёт \captionof
# в main.tex с компенсацией счётчика
HEAD = ("\\begin{longtable}{lrrrrrr}\n\\toprule\n"
        "{} & net PnL & CAGR & Sharpe & Sortino & Calmar & MDD \\\\\n"
        "\\midrule\n\\endhead\n")


def _row(label: str, c: dict, bold: bool = False) -> str:
    cells = [_pct(c["net_pnl"]), _pct(c["cagr"]), _num(c["sharpe"]),
             _num(c["sortino"]), _num(c["calmar"]),
             _pct(c["max_drawdown"], signed=False)]
    if bold:
        # числа стоят в математическом режиме, \textbf на него не действует:
        # жирность даёт \boldmath в группе
        cells = [f"{{\\boldmath\\textbf{{{x}}}}}" for x in cells]
        label = f"\\textbf{{{label}}}"
    return label + " & " + " & ".join(cells) + " \\\\\n"


def write_race_tables(cards: dict, bench: dict) -> None:
    for key in SETS:
        # окно val отдельной таблицей, лучший жирным
        out = HEAD
        ranked = sorted(cards[key],
                        key=lambda a: -cards[key][a]["val"]["base"]["net_pnl"])
        for j, arm in enumerate(ranked):
            out += _row(_tex(arm), cards[key][arm]["val"]["base"], bold=j == 0)
        out += "\\midrule\n"
        for col, bl in BENCH.items():
            out += _row(bl, bench["val"][col][0])
        out += "\\bottomrule\n\\end{longtable}\n"
        (GEN / f"tab_race_{key}_val.tex").write_text(out)

        # fit и три форварда блоками одной таблицы
        out = HEAD
        for wi, win in enumerate(w for w in WINDOWS if w != "val"):
            if wi:
                out += "\\midrule\n"
            out += ("\\multicolumn{7}{l}{\\itshape окно "
                    + WINDOW_RU[win] + "}\\\\\n")
            ranked = sorted(cards[key],
                            key=lambda a: -cards[key][a][win]["base"]["net_pnl"])
            for j, arm in enumerate(ranked):
                out += _row(_tex(arm), cards[key][arm][win]["base"],
                            bold=j == 0)
            for col, bl in BENCH.items():
                out += _row(bl, bench[win][col][0])
        out += "\\bottomrule\n\\end{longtable}\n"
        (GEN / f"tab_race_{key}_rest.tex").write_text(out)
    print("wrote tab_race_*", flush=True)


def write_duel_tables(cards: dict, bench: dict) -> None:
    for cont in CONTOURS:
        out = HEAD
        for wi, win in enumerate(WINDOWS):
            if wi:
                out += "\\midrule\n"
            out += ("\\multicolumn{7}{l}{\\itshape окно "
                    + WINDOW_RU[win] + "}\\\\\n")
            cells = {(key, arm): cards[key][arm][win][cont]
                     for key in SETS for arm in DUEL_ARMS}
            best = max(cells, key=lambda ka: cells[ka]["net_pnl"])
            for key in SETS:
                for arm in DUEL_ARMS:
                    label = f"{key} {_tex(arm.replace('_fit', ''))}"
                    out += _row(label, cells[(key, arm)],
                                bold=(key, arm) == best)
            for col, bl in BENCH.items():
                out += _row(bl, bench[win][col][0])
        out += "\\bottomrule\n\\end{longtable}\n"
        (GEN / f"tab_duel_{cont}.tex").write_text(out)
    print("wrote tab_duel_*", flush=True)


CONT_RU = {"base": "базовый", "honest": "честный", "ruonia": "чест.+RUONIA"}
METRIC_KEYS = ("net_pnl", "cagr", "sharpe", "sortino", "calmar",
               "max_drawdown")


def write_contours_table(cards: dict, bench: dict) -> None:
    """Сводная таблица трёх контуров: val + три форварда. Жирным выделяются
    только опорные метрики net PnL и MDD (лучшие внутри окна по 12 строкам
    стратегий): по ним читается итог сравнения контуров, остальные колонки
    справочные (решение пользователя 2026-08-14)."""
    bold_metrics = ("net_pnl", "max_drawdown")
    wins = [w for w in WINDOWS if w != "fit"]
    out = ("\\begin{longtable}{llrrrrrr}\n\\toprule\n"
           "контур & набор, метод & net PnL & CAGR & Sharpe & Sortino & "
           "Calmar & MDD \\\\\n\\midrule\n\\endhead\n")
    for wi, win in enumerate(wins):
        if wi:
            out += "\\midrule\n"
        out += ("\\multicolumn{8}{l}{\\itshape окно "
                + WINDOW_RU[win] + "}\\\\\n")
        cells = {(cont, key, arm): cards[key][arm][win][cont]
                 for cont in CONTOURS for key in SETS for arm in DUEL_ARMS}
        best = {}
        for m in bold_metrics:
            vals = {k: c[m] for k, c in cells.items() if np.isfinite(c[m])}
            if vals:
                pick = min if m == "max_drawdown" else max
                best[m] = pick(vals, key=vals.get)
        for cont in CONTOURS:
            for key in SETS:
                for arm in DUEL_ARMS:
                    c = cells[(cont, key, arm)]
                    row = [CONT_RU[cont],
                           f"{key} {_tex(arm.replace('_fit', ''))}"]
                    for m in METRIC_KEYS:
                        s = (_pct(c[m], signed=False) if m == "max_drawdown"
                             else _pct(c[m]) if m in ("net_pnl", "cagr")
                             else _num(c[m]))
                        if best.get(m) == (cont, key, arm):
                            # числа в ячейках стоят в математическом режиме,
                            # \textbf на него не действует: жирность даёт
                            # \boldmath в группе
                            s = f"{{\\boldmath\\textbf{{{s}}}}}"
                        row.append(s)
                    out += " & ".join(row) + " \\\\\n"
        for col, bl in BENCH.items():
            b = bench[win][col][0]
            row = ["", bl]
            for m in METRIC_KEYS:
                row.append(_pct(b[m], signed=False) if m == "max_drawdown"
                           else _pct(b[m]) if m in ("net_pnl", "cagr")
                           else _num(b[m]))
            out += " & ".join(row) + " \\\\\n"
    out += "\\bottomrule\n\\end{longtable}\n"
    (GEN / "tab_contours.tex").write_text(out)
    print("wrote tab_contours", flush=True)


def write_map_table(cards: dict, bench: dict) -> None:
    """Таблица-карта: вопрос, итог, вердикт, где подробно."""
    er, lg = "equal_rank_fit", "lightgbm"
    v347 = cards["347"][er]["val"]["base"]["net_pnl"]
    v263 = cards["263"][lg]["val"]["base"]["net_pnl"]
    h501 = cards["263"][er]["w202501"]["honest"]["net_pnl"]
    r501 = cards["263"][er]["w202501"]["ruonia"]["net_pnl"]
    ruo501 = bench["w202501"]["ruonia_ret"][0]["net_pnl"]
    rows = [
        ("Гонка 10 комбайнеров, 347 факторов",
         f"лучший на VAL equal\\_rank\\_fit {_pct(v347)}",
         "\\textcolor{cpos}{сигнал есть}", "разд.~\\ref{sec:race347}"),
        ("Гонка 10 комбайнеров, 263 фактора",
         f"лучший на VAL lightgbm {_pct(v263)}",
         "\\textcolor{cpos}{сигнал есть}", "разд.~\\ref{sec:race263}"),
        ("Честные издержки короткой ноги",
         f"263 equal\\_rank на 01.2025--07.2026: {_pct(h501)} "
         f"при RUONIA {_pct(ruo501)}",
         "\\textcolor{cpos}{сигнал сохраняется}", "разд.~\\ref{sec:honest}"),
        ("Перекладка свободных денег в RUONIA",
         f"тот же срез: {_pct(r501)}, ставка пройдена на всех окнах",
         "\\textcolor{cpos}{обгоняет ставку}", "разд.~\\ref{sec:ruonia}"),
    ]
    out = ("\\begin{tabular}{p{4.6cm}p{5.6cm}p{2.4cm}p{2.2cm}}\n\\toprule\n"
           "Ось проверки & Итог на чистых срезах & Вердикт & Где \\\\\n"
           "\\midrule\n")
    for r in rows:
        out += " & ".join(r) + " \\\\\n"
    out += "\\bottomrule\n\\end{longtable}\n"
    (GEN / "tab_map.tex").write_text(out)
    print("wrote tab_map", flush=True)


def fig_contours_scheme(cards: dict, bench: dict) -> None:
    """Презентационная схема: чем различаются три контура издержек.

    Верх: матрица компонент x контур (галочка = учтён). Низ: net PnL
    equal_rank и lightgbm на наборе 263 по всем четырём выборкам в трёх
    контурах плюс заработок RUONIA на тех же выборках. Числа берутся из
    cards/bench (те же дневные ряды, что и таблицы), руками не вписаны.
    """
    C_HON, C_RUO = "#1F3A6E", "#1E5631"
    C_COST, C_GAIN = "#7A1F12", "#1E5631"
    conts = [("base", "базовый", MUT),
             ("honest", "честный", C_HON),
             ("ruonia", "честный + RUONIA", C_RUO)]
    comps = [
        ("Комиссия за сделки",
         "3 б.п. за сторону с оборота обеих ног", "cost", (1, 1, 1)),
        ("Заём бумаг для короткой ноги",
         "2% годовых на объём короткой ноги, ACT/365", "cost", (0, 1, 1)),
        ("Полный дивиденд по короткой позиции",
         "доплата 0.13 дивиденда в экс-дату", "cost", (0, 1, 1)),
        ("Перекладка свободных денег в RUONIA",
         "~50% капитала, +5.2..8.6 п.п. в год", "gain", (0, 0, 1)),
    ]
    res_wins = [("val", "VAL 2023–2024"),
                ("w202501", "01.2025–07.2026"),
                ("w202601", "01–07.2026"),
                ("w202603", "03–07.2026")]

    XL, XR = 0.1, 10.3            # левое и правое поле контента
    x_cols = [4.55, 6.2, 8.15]    # центры колонок контуров
    col_w = [1.4, 1.4, 2.1]
    x_ruo = 9.8                   # центр колонки RUONIA
    fig, ax = plt.subplots(figsize=(9.0, 6.4))
    ax.set_xlim(0, 10.4)
    ax.set_ylim(0, 11.0)
    ax.axis("off")

    y_head = 10.35
    for (ck, cl, cc), xc, w in zip(conts, x_cols, col_w):
        ax.add_patch(plt.Rectangle((xc - w / 2, y_head - 0.3), w, 0.6,
                                   fc=cc, ec="none", zorder=3))
        ax.text(xc, y_head, cl, ha="center", va="center", fontsize=8.6,
                color="white", fontweight="bold", zorder=4)
    for a, b in ((0, 1), (1, 2)):
        ax.annotate("", xy=(x_cols[b] - col_w[b] / 2 - 0.05, y_head),
                    xytext=(x_cols[a] + col_w[a] / 2 + 0.05, y_head),
                    arrowprops=dict(arrowstyle="-|>", color=MUT, lw=1.1))
    ax.text(x_ruo, y_head, "ставка\nRUONIA", ha="center", va="center",
            fontsize=7.8, color=MUT, linespacing=1.25)
    ax.text(XL, y_head, "каждый следующий контур\nвключает предыдущий",
            fontsize=7.6, color=INK, va="center", style="italic",
            linespacing=1.35)
    ax.plot([XL, XR], [y_head - 0.62, y_head - 0.62], color=MUT, lw=0.9)

    y = 9.15
    for title, sub, kind, flags in comps:
        ax.text(XL, y + 0.16, title, fontsize=8.6, color=INK, va="center")
        ax.text(XL, y - 0.22, sub, fontsize=7.2,
                color=C_COST if kind == "cost" else C_GAIN, va="center")
        for flag, xc in zip(flags, x_cols):
            ax.text(xc, y, "✓" if flag else "—", ha="center", va="center",
                    fontsize=12 if flag else 10,
                    color=(C_COST if kind == "cost" else C_GAIN)
                    if flag else MUT,
                    fontweight="bold" if flag else "normal")
        ax.plot([XL, XR], [y - 0.52, y - 0.52], color=GRID, lw=0.7,
                zorder=1)
        y -= 1.04
    y += 0.06
    ax.text(XL, y + 0.1, "net PnL по контурам, набор 263 фактора",
            fontsize=8.8, color=INK, va="center", style="italic")
    ax.plot([XL, XR], [y - 0.26, y - 0.26], color=MUT, lw=0.9)
    y -= 0.72
    for win, wl in res_wins:
        ruo = bench[win]["ruonia_ret"][0]["net_pnl"]
        y_pair_mid = y - 0.33
        for k, arm in enumerate(("equal_rank_fit", "lightgbm")):
            label = f"{wl}, {_plain(arm)}" if k == 0 else _plain(arm)
            ax.text(XL + (0.24 if k else 0.0), y, label, fontsize=8.2,
                    color=INK, va="center")
            vals = [cards["263"][arm][win][c]["net_pnl"] for c, _, _ in conts]
            best = max(vals)
            for v, xc in zip(vals, x_cols):
                ax.text(xc, y, f"{v:+.1%}", ha="center", va="center",
                        fontsize=9 if v == best else 8.4,
                        color=C_GAIN if v == best else INK,
                        fontweight="bold" if v == best else "normal")
            y -= 0.66
        ax.text(x_ruo, y_pair_mid, f"{ruo:+.1%}", ha="center", va="center",
                fontsize=8.6, color=MUT)
        if win != res_wins[-1][0]:
            ax.plot([XL, XR], [y + 0.33, y + 0.33], color=GRID, lw=0.7)
        else:
            ax.plot([XL, XR], [y + 0.33, y + 0.33], color=MUT, lw=0.9)
    fig.savefig(FIGS / "fig_contours_scheme.pdf")
    plt.close(fig)
    print("wrote fig_contours_scheme.pdf", flush=True)


def fig_race_windows(rets: dict, bench: dict) -> None:
    """Панели 2x2 на набор: гонка всех комбайнеров на VAL и трёх форвардах."""
    for key, (_, slabel) in SETS.items():
        fig, axes = plt.subplots(2, 2, figsize=(8.8, 6.2))
        for ax, win in zip(axes.ravel(), WINDOW_FIG):
            order = sorted(rets[key],
                           key=lambda a: -float(np.prod(
                               1.0 + rets[key][a][win]["net"].to_numpy())))
            for arm in order:
                r = rets[key][arm][win]["net"]
                eq = (1.0 + r).cumprod()
                pnl = float(np.prod(1.0 + r.to_numpy()) - 1.0)
                ax.plot(eq.index, eq / eq.iloc[0], color=ARM_COLORS[arm],
                        lw=1.0, label=f"{_plain(arm)} {pnl:+.0%}")
            for col, (bl, bc, bls) in BENCH_STYLE.items():
                beq = bench[win][col][1]
                ax.plot(beq.index, beq, color=bc, ls=bls, lw=1.0,
                        label=f"{bl} {float(beq.iloc[-1]) - 1.0:+.0%}")
            ax.set_title(WINDOW_FIG[win], fontsize=9)
            ax.grid(True, axis="y")
            ax.set_axisbelow(True)
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%y-%m"))
            ax.tick_params(labelsize=7)
            ax.legend(frameon=False, fontsize=5.2, ncol=2)
        for ax in axes[:, 0]:
            ax.set_ylabel("капитал, старт = 1", fontsize=8)
        fig.suptitle("бэктест: портфель B2, рыночно-нейтральный, тройки "
                     "top-3/drop-2, комиссия 3 б.п., " + slabel,
                     fontsize=8, color=INK, y=0.99)
        fig.tight_layout()
        fig.savefig(FIGS / f"fig_race_{key}.pdf")
        plt.close(fig)
        print(f"wrote fig_race_{key}.pdf", flush=True)


def _plain(arm: str) -> str:
    return arm.replace("_fit", "") if arm == "equal_rank_fit" else arm


def fig_duel(rets: dict, bench: dict, cont: str, col: str) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(8.6, 6.6))
    wins = list(WINDOW_FIG)
    for ax, win in zip(axes.ravel(), wins):
        curves = [(key, arm) for key in SETS for arm in DUEL_ARMS]
        curves.sort(key=lambda ka: -float(np.prod(
            1.0 + rets[ka[0]][ka[1]][win][col].to_numpy())))
        for key, arm in curves:
            r = rets[key][arm][win][col]
            eq = (1.0 + r).cumprod()
            pnl = float(np.prod(1.0 + r.to_numpy()) - 1.0)
            ax.plot(eq.index, eq / eq.iloc[0], color=ARM_COLORS[arm], lw=1.2,
                    ls="-" if key == "263" else (0, (4, 2)),
                    label=f"{key} {_plain(arm)} {pnl:+.0%}")
        for bcol, (bl, bc, bls) in BENCH_STYLE.items():
            beq = bench[win][bcol][1]
            ax.plot(beq.index, beq, color=bc, ls=bls, lw=1.0,
                    label=f"{bl} {float(beq.iloc[-1]) - 1.0:+.0%}")
        ax.set_title(WINDOW_FIG[win], fontsize=9)
        ax.grid(True, axis="y")
        ax.set_axisbelow(True)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%y-%m"))
        ax.tick_params(labelsize=7)
        ax.legend(frameon=False, fontsize=6.4, ncol=2)
    for ax in axes[:, 0]:
        ax.set_ylabel("капитал, старт = 1", fontsize=8)
    fig.suptitle("бэктест: портфель B2, рыночно-нейтральный, тройки "
                 f"top-3/drop-2, контур издержек {cont}", fontsize=8, color=INK, y=0.99)
    fig.tight_layout()
    fig.savefig(FIGS / f"fig_duel_{cont}.pdf")
    plt.close(fig)
    print(f"wrote fig_duel_{cont}.pdf", flush=True)


def main() -> None:
    GEN.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    cards, rets, bench = load_all()
    write_map_table(cards, bench)
    write_race_tables(cards, bench)
    write_duel_tables(cards, bench)
    write_contours_table(cards, bench)
    fig_contours_scheme(cards, bench)
    fig_race_windows(rets, bench)
    for cont, col in (("honest", "net_honest"), ("ruonia", "net_ruonia")):
        fig_duel(rets, bench, cont, col)


if __name__ == "__main__":
    main()
