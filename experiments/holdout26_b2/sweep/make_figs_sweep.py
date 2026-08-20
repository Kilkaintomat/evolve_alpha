#!/usr/bin/env python
"""Фигуры сетки бэктестов holdout26_b2: окна и комбинации top-k/drop-n книги B2.

Данные: sweep/<set>/equity_<win>.csv (equity комбинаций k x n_drop, k имён на
КАЖДУЮ ногу), sweep/<set>/metrics.json, sweep/benchmarks_<win>.csv. Всё пишет
scripts/holdout26_b2_sweep.py; композиты пулов - scripts/pool_composites.py.

Сеты сравнения: exp_22/exp_23/exp_24 и два бенчмарка-пула pool_a158 (Qlib
Alpha158) и pool_a448 (объединённый пул сидов). Окна: full (2014..2026-07,
train+val+test), val (2023-2024), w202501 (2025-01..2026-07, = test), w202601,
w202603.

Фигуры (в figs/):
- period_equity_<win>.pdf x5 (+ вариант k5n1): книга k=10/n_drop=1 пяти сетов
  и бенчмарки; на окне full шкала логарифмическая;
- sweep_equity_<set>_<win>.pdf: все комбинации одного сета (цвет = k,
  штрих = n_drop) и бенчмарки, окна w202501 и full;
- sweep_heatmap.pdf, beta_heatmap.pdf: легаси-решётки отчёта ревизии 1
  (5 экспериментов x 3 холдаут-окна), не менять без пересборки отчёта;
- sweep_heatmap_ext.pdf: PnL, решётка 5 сетов x 5 окон;
- beta_heatmap_ext.pdf: реализованная бета, та же решётка (контроль
  нейтральности);
- kscan_<win>.pdf x5: малые книги k=2,3,5 (+10) drop n=1, пять панелей.

Запуск: .venv/bin/python experiments/holdout26_b2/sweep/make_figs_sweep.py
"""
from __future__ import annotations

import json
import os
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.colors import TwoSlopeNorm
import numpy as np
import pandas as pd

SWEEP = Path(os.environ.get("HO26_SWEEP_DIR",
                            Path(__file__).resolve().parent))
FIGS = SWEEP / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"
C_GREEN = "#1E5631"

SETS = {"exp_22": ("exp_22 (F2 IC)", C_BLUE),
        "exp_23": ("exp_23 (F3 ICIR)", "#B4622B"),
        "exp_24": ("exp_24 (F4 ricir)", C_GREEN),
        "pool_a158": ("alpha158 (пул, бенчмарк)", "#8F7A1E"),
        "pool_a448": ("alpha_448 (пул, бенчмарк)", "#6B3FA0")}
LEGACY_SETS = {22: "exp_22 (F2 IC)", 23: "exp_23 (F3 ICIR)", 24: "exp_24 (F4 ricir)",
               26: "exp_26 (F1, эвол. под B2)", 27: "exp_27 (F5, эвол. под B2)"}
BENCH_STYLE = {"mcftrr_ret": ("MCFTRR", "#444444", "--"),
               "imoex_ret": ("IMOEX ценовой", MUT, "-."),
               "ruonia_ret": ("RUONIA", "#8A8983", ":")}
WINDOWS = {"full": "2014 – июль 2026 (train+val+test)",
           "val": "2023–2024 (val)",
           "w202501": "январь 2025 – июль 2026 (test)",
           "w202601": "январь–июль 2026",
           "w202603": "март–июль 2026"}
LEGACY_WINDOWS = ("w202603", "w202601", "w202501")
KS = (2, 3, 5, 10, 15)
NDROPS = (1, 2, 5)
K_COLORS = {2: "#6B3FA0", 3: "#8F7A1E", 5: C_BLUE, 10: "#B4622B", 15: C_GREEN}
N_LS = {1: "-", 2: (0, (5, 2)), 5: ":"}
TITLE_BOOK = "книга B2 (бета-нейтральная, k имён на ногу, 3 бп)"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT,
    "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})


def _save(fig, name: str) -> None:
    fig.savefig(FIGS / name)
    plt.close(fig)
    print(f"wrote {name}")


def _path(equity: pd.Series) -> pd.Series:
    return equity / equity.iloc[0]


def _bench_paths(win: str) -> dict[str, tuple[pd.Series, str, str]]:
    bench = pd.read_csv(SWEEP / f"benchmarks_{win}.csv", index_col=0, parse_dates=True)
    return {label: ((1 + bench[col].fillna(0)).cumprod(), c, ls)
            for col, (label, c, ls) in BENCH_STYLE.items()}


def _equity(set_name: str, win: str) -> pd.DataFrame:
    return pd.read_csv(SWEEP / f"{set_name}/equity_{win}.csv",
                       index_col=0, parse_dates=True)


def _datefmt(ax, win: str) -> None:
    fmt = {"w202603": "%d.%m", "full": "%Y"}.get(win, "%m.%y")
    ax.xaxis.set_major_formatter(mdates.DateFormatter(fmt))


def _yscale(ax, win: str) -> None:
    if win == "full":
        ax.set_yscale("log")
        ax.set_ylabel("капитал, старт = 1 (лог)")




def _headroom(ax, frac: float = 0.25) -> None:
    """Резерв места под легенду сверху панели, лог-шкала учитывается."""
    lo, hi = ax.get_ylim()
    if ax.get_yscale() == "log":
        ax.set_ylim(lo, lo * (hi / lo) ** (1 + frac))
    else:
        ax.set_ylim(lo, hi + (hi - lo) * frac)

def period_equity(combo: str = "k10n1") -> None:
    k, nd = combo[1:].split("n")
    suffix = "" if combo == "k10n1" else f"{combo}_"
    for win, label_win in WINDOWS.items():
        try:
            bpaths = _bench_paths(win)
        except FileNotFoundError:
            warnings.warn(f"period_equity: нет бенчмарков {win}, фигура пропущена")
            continue
        fig, ax = plt.subplots(figsize=(8.4, 4.2))
        ax.grid(axis="y", alpha=0.7)
        ax.set_axisbelow(True)
        for s, (label, c) in SETS.items():
            try:
                eq = _path(_equity(s, win)[combo])
            except (FileNotFoundError, KeyError):
                warnings.warn(f"period_equity {win}: нет {s} {combo}")
                continue
            ax.plot(eq.index, eq, color=c, lw=1.9,
                    ls=":" if s.startswith("pool_") else "-",
                    label=f"{label}: {eq.iloc[-1]-1:+.1%}", solid_capstyle="round")
        for label, (eq, c, ls) in bpaths.items():
            ax.plot(eq.index, eq, color=c, lw=1.2, ls=ls,
                    label=f"{label}: {eq.iloc[-1]-1:+.1%}")
        ax.axhline(1.0, color=MUT, lw=0.7)
        ax.set_ylabel("капитал, старт = 1")
        _yscale(ax, win)
        ax.set_title(f"{TITLE_BOOK}, k={k} drop n={nd}, {label_win}",
                     fontsize=9, loc="left")
        _datefmt(ax, win)
        ax.legend(loc="best", frameon=False, fontsize=7, ncol=2)
        _save(fig, f"period_equity_{suffix}{win}.pdf")


def sweep_equity(wins: tuple[str, ...] = ("w202501", "full")) -> None:
    for win in wins:
        for s, (label, _c) in SETS.items():
            try:
                eqs = _equity(s, win)
                bpaths = _bench_paths(win)
            except FileNotFoundError:
                warnings.warn(f"sweep_equity: нет данных {s} {win}, фигура пропущена")
                continue
            fig, ax = plt.subplots(figsize=(8.4, 4.6))
            ax.grid(axis="y", alpha=0.7)
            ax.set_axisbelow(True)
            for k in KS:
                for nd in NDROPS:
                    tag = f"k{k}n{nd}"
                    if tag not in eqs.columns:
                        continue
                    eq = _path(eqs[tag])
                    ax.plot(eq.index, eq, color=K_COLORS[k], ls=N_LS[nd],
                            lw=1.9 if (k, nd) == (10, 1) else 1.1,
                            label=f"k={k} drop={nd}: {eq.iloc[-1]-1:+.1%}")
            for blabel, (eq, cb, ls) in bpaths.items():
                ax.plot(eq.index, eq, color=cb, lw=1.5, ls=ls,
                        label=f"{blabel}: {eq.iloc[-1]-1:+.1%}")
            ax.axhline(1.0, color=MUT, lw=0.7)
            ax.set_ylabel("капитал, старт = 1")
            _yscale(ax, win)
            ax.set_title(f"{label}: варианты книги B2, {WINDOWS[win]}",
                         fontsize=9, loc="left")
            _datefmt(ax, win)
            ax.legend(loc="best", frameon=False, fontsize=6, ncol=3)
            _save(fig, f"sweep_equity_{s}_{win}.pdf")


KSCAN = (2, 3, 5)


def kscan() -> None:
    for win, label_win in WINDOWS.items():
        try:
            bpaths = _bench_paths(win)
            eqs = {s: _equity(s, win) for s in SETS}
        except FileNotFoundError:
            warnings.warn(f"kscan: нет данных {win}, фигура пропущена")
            continue
        missing = [f"k{k}n1" for k in KSCAN if f"k{k}n1" not in eqs["exp_22"].columns]
        if missing:
            warnings.warn(f"kscan {win}: нет колонок {missing}, фигура пропущена")
            continue
        fig, axes = plt.subplots(len(SETS), 1, figsize=(8.4, 3.0 * len(SETS)),
                                 sharex=True)
        for ax, (s, (label, _c)) in zip(axes, SETS.items()):
            ax.grid(axis="y", alpha=0.7)
            ax.set_axisbelow(True)
            for k in KSCAN:
                eq = _path(eqs[s][f"k{k}n1"])
                ax.plot(eq.index, eq, color=K_COLORS[k], lw=1.4,
                        label=f"k={k}: {eq.iloc[-1]-1:+.1%}")
            eq10 = _path(eqs[s]["k10n1"])
            ax.plot(eq10.index, eq10, color=K_COLORS[10], lw=1.9,
                    label=f"k=10: {eq10.iloc[-1]-1:+.1%}")
            for blabel, (beq, cb, ls) in bpaths.items():
                ax.plot(beq.index, beq, color=cb, lw=1.2, ls=ls,
                        label=f"{blabel}: {beq.iloc[-1]-1:+.1%}")
            ax.axhline(1.0, color=MUT, lw=0.7)
            ax.set_ylabel("капитал, старт = 1")
            _yscale(ax, win)
            ax.set_title(label, fontsize=9, loc="left")
            _headroom(ax, 0.22)
            ax.legend(loc="upper left", frameon=False, fontsize=6.5,
                      ncol=4, columnspacing=1.2)
        _datefmt(axes[-1], win)
        fig.suptitle(f"{TITLE_BOOK}: k=2,3,5,10 drop n=1 и бенчмарки, {label_win}",
                     fontsize=10, y=0.995)
        fig.tight_layout(rect=(0, 0, 1, 0.99))
        _save(fig, f"kscan_{win}.pdf")


def _cell(ax, grid: np.ndarray, norm, fmt: str, fs: float = 6.5) -> None:
    ax.imshow(grid, cmap="RdBu", norm=norm, aspect="auto")
    for a in range(grid.shape[0]):
        for b in range(grid.shape[1]):
            dark_bg = abs(float(norm(grid[a, b])) - 0.5) > 0.30
            ax.text(b, a, format(grid[a, b], fmt), ha="center", va="center",
                    fontsize=fs, color="#F4F4F2" if dark_bg else INK)
    ax.set_xticks(range(len(NDROPS)), [f"drop={n}" for n in NDROPS], fontsize=6.5)
    ax.set_yticks(range(len(KS)), [f"k={k}" for k in KS], fontsize=6.5)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)


def _heatmap(sets: dict[str, str], windows: tuple[str, ...], metric_key: str,
             fmt: str, name: str, title: str, figsize: tuple[float, float],
             per_window_norm: bool = False) -> None:
    metrics = {}
    for s in sets:
        p = SWEEP / f"{s}/metrics.json"
        if not p.exists():
            warnings.warn(f"{name}: нет metrics.json {s}, фигура пропущена")
            return
        metrics[s] = json.loads(p.read_text())
    # per_window_norm: масштабы full и коротких окон различаются на порядок,
    # общая шкала оставила бы короткие окна белыми
    norms = {}
    try:
        for win in windows:
            vals = [metrics[s]["windows"][win]["combos"][f"k{k}n{n}"][metric_key]
                    for s in sets for k in KS for n in NDROPS]
            norms[win] = vals
        if not per_window_norm:
            allv = [v for vals in norms.values() for v in vals]
            lim = max(abs(min(allv)), abs(max(allv)), 1e-9)
            shared = TwoSlopeNorm(vmin=-lim, vcenter=0.0, vmax=lim)
            norms = {win: shared for win in windows}
        else:
            norms = {win: TwoSlopeNorm(
                vmin=-max(abs(min(v)), abs(max(v)), 1e-9), vcenter=0.0,
                vmax=max(abs(min(v)), abs(max(v)), 1e-9))
                for win, v in norms.items()}
    except KeyError as err:
        warnings.warn(f"{name}: нет комбинации {err}, фигура пропущена")
        return

    fig, axes = plt.subplots(len(sets), len(windows), figsize=figsize)
    for i, (s, row_label) in enumerate(sets.items()):
        for j, win in enumerate(windows):
            ax = axes[i][j]
            grid = np.array([[metrics[s]["windows"][win]["combos"]
                              [f"k{k}n{n}"][metric_key] for n in NDROPS] for k in KS])
            _cell(ax, grid, norms[win], fmt)
            if i == 0:
                bm = json.loads((SWEEP / f"benchmarks_{win}.json").read_text())
                ax.set_title(f"{WINDOWS[win]}\nMCFTRR {bm['mcftrr']['net_pnl']:+.1%}, "
                             f"RUONIA {bm['ruonia']['net_pnl']:+.1%}", fontsize=7.5)
            if j == 0:
                ax.set_ylabel(row_label, fontsize=7)
    fig.suptitle(title, fontsize=10, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    _save(fig, name)


def main() -> None:
    period_equity()
    period_equity("k5n1")
    sweep_equity()
    legacy = {f"exp_{e}": lbl for e, lbl in LEGACY_SETS.items()}
    # легаси-решётки отчёта ревизии 1: состав и имена файлов не менять
    _heatmap(legacy, LEGACY_WINDOWS, "net_pnl", "+.1%", "sweep_heatmap.pdf",
             f"PnL вариантов книги B2 на трёх окнах, {TITLE_BOOK}",
             (8.4, 2.2 * len(legacy)))
    _heatmap(legacy, LEGACY_WINDOWS, "b2_realized_beta", "+.2f", "beta_heatmap.pdf",
             "Реализованная бета вариантов книги B2 (контроль нейтральности)",
             (8.4, 2.2 * len(legacy)))
    ext = {s: lbl for s, (lbl, _c) in SETS.items()}
    _heatmap(ext, tuple(WINDOWS), "net_pnl", "+.1%", "sweep_heatmap_ext.pdf",
             f"PnL вариантов книги: 5 сетов x 5 окон, {TITLE_BOOK}",
             (12.5, 12.0), per_window_norm=True)
    _heatmap(ext, tuple(WINDOWS), "b2_realized_beta", "+.2f", "beta_heatmap_ext.pdf",
             "Реализованная бета: 5 сетов x 5 окон (контроль нейтральности)",
             (12.5, 12.0))
    kscan()


if __name__ == "__main__":
    main()
