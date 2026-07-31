#!/usr/bin/env python
"""Сводные PnL-фигуры подробного отчёта ts-альфы: 10 наборов признаков на одном поле.

Читает дневные ряды портфеля MDDEW всех десяти прогонов контура
(experiments/<run>/portfolio/mddew_daily.parquet), бенчмарки
(benchmarks.parquet, у всех прогонов одинаковы: панель одна) и сводку
experiments/comparison_ts_exp/summary.json. Пишет в
docs/timeseries_alpha_src/figs/:

    fig_evolved_equity_test.pdf   10 кривых на TEST + RUONIA + IMOEX
    fig_evolved_equity_val.pdf    то же на VAL
    fig_evolved_equity_full.pdf   полный период с зонами FIT/VAL/TEST
    fig_evolved_pnl_bars.pdf      бары PnL по наборам, панели VAL и TEST

Цвета: категориальная пара проверена валидатором палитры (сиды #2F6DA3,
эволюция #C4652A; CVD ΔE 18.8, норма 25.9); вторичное кодирование группы:
у сидов линии штриховые, у эволюции сплошные. Невыделенные прогоны серые с
коллективной записью в легенде: десять именованных линий не читаются.

    PYTHONPATH=src .venv/bin/python scripts/ts_alpha_evolved_figs.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"
FIGS = ROOT / "docs" / "timeseries_alpha_src" / "figs"
SUMMARY = EXP / "comparison_ts_exp" / "summary.json"

# границы выборок контура (foundation.splits; продублированы здесь, чтобы фигуры
# строились без панели и её замка ALPHA_PARTITION)
VAL_START, VAL_END = "2023-01-01", "2024-12-31"
TEST_START = "2025-01-01"
FULL_START = "2015-04-01"          # первый торговый квартал портфеля (2015Q2)
TRAIN_END = "2022-12-31"

# палитра документа (как в ts_report_figs.py) + категориальная пара групп
INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
FADE = "#C3C9CE"                   # невыделенные прогоны (контекст, не категория)
C_SEED = "#2F6DA3"                 # до эволюции: сид-пул
C_EVO = "#C4652A"                  # после эволюции: наборы selected
ZONE_FIT, ZONE_VAL, ZONE_TEST = "#F2F3F5", "#FBF3DD", "#FBEBEA"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight",
    "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT,
    "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})

# (метка, каталог прогона, группа); порядок фиксирован, цвет следует группе
RUNS = [
    ("v1, сиды по |RankICIR|", "ts_alpha_v1", "seed"),
    ("v3, сиды по |ts_ic|", "ts_alpha_v3_tsic", "seed"),
    ("v2, все 436 сидов", "ts_alpha_v2_all448", "seed"),
    ("exp_21, f1_net_pnl/b1", "ts_alpha_exp21", "evo"),
    ("exp_22, f2_ic/b1", "ts_alpha_exp22", "evo"),
    ("exp_23, f3_icir/b1", "ts_alpha_exp23", "evo"),
    ("exp_24, f4_ricir/b1", "ts_alpha_exp24", "evo"),
    ("exp_25, f5_martin/b1", "ts_alpha_exp25", "evo"),
    ("exp_26, f1_net_pnl/b2", "ts_alpha_exp26", "evo"),
    ("exp_27, f5_martin/b2", "ts_alpha_exp27", "evo"),
]
HILITE = {"ts_alpha_v2_all448", "ts_alpha_exp23"}   # лучший до и лучший после

STAMP = ("Бэктест: портфель MDDEW (обе ноги, топ-10 на сторону), per-stock "
         "LightGBM, сигнал −1/0/+1, режим B, 3 б.п. за ногу, T+1, доход с T+2")


def _combined(run: str) -> pd.Series:
    s = pd.read_parquet(EXP / run / "portfolio" / "mddew_daily.parquet")["combined"]
    return s.astype(float).fillna(0.0)


def _bench() -> pd.DataFrame:
    return pd.read_parquet(EXP / "ts_alpha_v1" / "portfolio" / "benchmarks.parquet")


def _cum_pct(s: pd.Series) -> pd.Series:
    return ((1.0 + s).cumprod() - 1.0) * 100.0


def _save(fig, name: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / name)
    plt.close(fig)
    print("wrote", name)


def _stamp(ax, sample_label: str) -> None:
    ax.set_title(f"{STAMP}; {sample_label}", loc="left", fontsize=7.5,
                 color=MUT, pad=8)


def equity_fig(start: str, stop: str | None, sample_label: str, fname: str,
               *, zones: bool = False) -> None:
    bench = _bench()
    idx = bench.index[(bench.index >= start)
                      & (True if stop is None else (bench.index <= stop))]
    fig, ax = plt.subplots(figsize=(8.6, 3.9))

    if zones:
        for a, b, col in ((idx[0], TRAIN_END, ZONE_FIT),
                          (VAL_START, VAL_END, ZONE_VAL),
                          (TEST_START, idx[-1], ZONE_TEST)):
            ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color=col, zorder=0)
        for x, t in ((pd.Timestamp("2016-06-01"), "FIT"),
                     (pd.Timestamp("2023-11-01"), "VAL"),
                     (pd.Timestamp("2025-08-01"), "TEST")):
            if idx[0] <= x <= idx[-1]:
                ax.text(x, 0.985, t, transform=ax.get_xaxis_transform(),
                        fontsize=7.5, color=MUT, ha="center", va="top")

    fade_seed = fade_evo = None
    hilite_handles = []
    for label, run, grp in RUNS:
        eq = _cum_pct(_combined(run).reindex(idx).fillna(0.0))
        if run in HILITE:
            color = C_SEED if grp == "seed" else C_EVO
            ls = "--" if grp == "seed" else "-"
            tag = "до эволюции" if grp == "seed" else "после эволюции"
            (h,) = ax.plot(idx, eq.values, color=color, ls=ls, lw=1.8,
                           label=f"{label} ({tag}): {eq.iloc[-1]:+.1f}%")
            hilite_handles.append(h)
        else:
            ls = "--" if grp == "seed" else "-"
            (h,) = ax.plot(idx, eq.values, color=FADE, ls=ls, lw=0.9, zorder=1)
            if grp == "seed":
                fade_seed = h
            else:
                fade_evo = h

    for col, ls, color, name in (("ruonia", (0, (4, 2)), INK, "RUONIA"),
                                 ("mcftrr", (0, (5, 2, 1, 2)), MUT, "IMOEX (MCFTRR)")):
        eq = _cum_pct(bench[col].reindex(idx).fillna(0.0))
        (h,) = ax.plot(idx, eq.values, color=color, ls=ls, lw=1.3,
                       label=f"{name}: {eq.iloc[-1]:+.1f}%")
        hilite_handles.append(h)

    if fade_seed is not None:
        fade_seed.set_label("остальные наборы до эволюции (v1, v3)")
        hilite_handles.append(fade_seed)
    if fade_evo is not None:
        fade_evo.set_label("остальные наборы после эволюции (6)")
        hilite_handles.append(fade_evo)

    ax.axhline(0, color=MUT, lw=0.6)
    ax.set_ylabel("Накопленная доходность, %")
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    ax.legend(handles=hilite_handles, fontsize=7.3, loc="upper left",
              framealpha=0.9)
    _stamp(ax, sample_label)
    _save(fig, fname)


def bars_fig() -> None:
    runs = {r["run"]: r for r in json.loads(SUMMARY.read_text())["runs"]}

    def pnl(run: str, sl: str) -> float:
        return runs[run]["portfolio"]["mddew"][sl]["combined"]["net_pnl"] * 100.0

    bench = {sl: {k: runs["ts_alpha_v1"]["portfolio"]["benchmarks"][sl][k]["net_pnl"] * 100.0
                  for k in ("ruonia", "mcftrr")} for sl in ("val", "test")}

    order = sorted(RUNS, key=lambda r: pnl(r[1], "test"), reverse=True)
    labels = [f"{lab}, n={runs[run]['features']['n_features']}"
              for lab, run, _ in order]
    colors = [C_SEED if grp == "seed" else C_EVO for _, _, grp in order]

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.6), sharey=True)
    for ax, sl, sub in zip(axes, ("val", "test"),
                           ("VAL 2023-01-03..2024-12-30",
                            "TEST 2025-01-03..2026-06-01")):
        vals = [pnl(run, sl) for _, run, _ in order]
        y = range(len(order))
        ax.barh(y, vals, color=colors, height=0.62)
        for yi, v in zip(y, vals):
            ax.text(v + (0.4 if v >= 0 else -0.4), yi, f"{v:+.1f}",
                    va="center", ha="left" if v >= 0 else "right",
                    fontsize=7, color=INK)
        for name, x, color in (("RUONIA", bench[sl]["ruonia"], INK),
                               ("IMOEX", bench[sl]["mcftrr"], MUT)):
            ax.axvline(x, color=color, lw=1.0, ls="--")
            # подпись вверху внутри осей: верхняя строка после инверсии это
            # лучший набор с коротким баром, зона у линий там пустая
            ax.text(x, 0.98, f"{name} {x:+.0f}%", fontsize=7, color=color,
                    ha="center", va="top", transform=ax.get_xaxis_transform())
        ax.axvline(0, color=MUT, lw=0.6)
        ax.set_yticks(list(y))
        ax.set_yticklabels(labels, fontsize=7.5)
        ax.set_title(sub, fontsize=8.5, color=INK)
        ax.grid(axis="x", alpha=0.7)
        ax.set_axisbelow(True)
        ax.set_xlabel("PnL, %")
        x0, x1 = ax.get_xlim()
        ax.set_xlim(x0 - (x1 - x0) * 0.07, x1)   # запас под подписи значений слева
    # ось y общая (sharey): инверсию делать один раз, второй вызов вернул бы
    # порядок обратно
    axes[0].invert_yaxis()
    handles = [plt.Rectangle((0, 0), 1, 1, color=C_SEED),
               plt.Rectangle((0, 0), 1, 1, color=C_EVO)]
    axes[0].legend(handles, ["признаки до эволюции (сид-пул)",
                             "признаки после эволюции (selected)"],
                   fontsize=7.3, loc="lower right")
    fig.suptitle(STAMP, x=0.02, ha="left", fontsize=7.5, color=MUT)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    _save(fig, "fig_evolved_pnl_bars.pdf")


def main() -> None:
    equity_fig(TEST_START, None, "срез TEST 2025-01-03..2026-06-01",
               "fig_evolved_equity_test.pdf")
    equity_fig(VAL_START, VAL_END, "срез VAL 2023-01-03..2024-12-30",
               "fig_evolved_equity_val.pdf")
    equity_fig(FULL_START, None,
               "полный период 2015-04..2026-06 (портфель активен с 2015Q2)",
               "fig_evolved_equity_full.pdf", zones=True)
    bars_fig()


if __name__ == "__main__":
    main()
