#!/usr/bin/env python
r"""Графики для docs/ts_report_src (понятный отчёт по timeseries-альфе).

Каждая фигура читает готовые артефакты серии и пишет PDF в
docs/ts_report_src/figs/. При отсутствии данных фигура пропускается с
предупреждением, но main.tex подключает файлы без \IfFileExists, поэтому
пропущенная фигура ломает сборку: перед tectonic убедиться, что все PDF на месте.
Запуск повторяемый: перед финальной сборкой перегенерировать все фигуры.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))
FIGS = ROOT / "docs" / "ts_report_src" / "figs"
EXP = ROOT / "experiments"

# палитра документа (report_src5): категориальные в фиксированном порядке
INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"     # основная серия
C_RED = "#7A1F12"      # вторая серия
C_GREEN = "#1E5631"    # третья серия
C_NAVY = "#1F3A6E"     # четвёртая серия
ZONE_FIT = "#F2F3F5"
ZONE_VAL = "#FBF3DD"
ZONE_TEST = "#FBEBEA"

VAL_START, TEST_START = "2023-01-01", "2025-01-01"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight",
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT,
    "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})

MODEL_ORDER = ["lgbm", "xgb", "catboost", "rf", "logreg",
               "lstm", "gru", "alstm"]
MODEL_RU = {"lgbm": "LightGBM", "xgb": "XGBoost", "catboost": "CatBoost",
            "rf": "Rand.Forest", "logreg": "LogReg",
            "lstm": "LSTM", "gru": "GRU", "alstm": "ALSTM"}
WINDOW_ORDER = ["w252", "w504", "w756", "w1008", "expanding"]
WINDOW_RU = {"w252": "252", "w504": "504", "w756": "756",
             "w1008": "1008", "expanding": "эксп."}


def _save(fig, name: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / name)
    plt.close(fig)
    print("wrote", name)


def _skip(name: str, why: str) -> None:
    warnings.warn(f"skip {name}: {why}")


# ------------------------------------------------------------ fig_tsic
def fig_tsic() -> None:
    f = EXP / "ts_alpha_tsnative" / "tsn_fit_tsic.csv"
    if not f.exists():
        return _skip("fig_tsic", "нет tsn_fit_tsic.csv")
    tsn = pd.read_csv(f).set_index("feature")["ts_ic_mean"].abs()
    # ось абсолютная, поэтому и ссылочные полосы абсолютные: 0.0006 это средний
    # ts_ic ПО ЗНАКУ (знаки по пулу гасятся, 45% признаков отрицательны), и на
    # шкале |ts_ic| он занижал пул в 13 раз. Абсолютные средние берём из таблицы
    # ранжирования: весь валидный пул 0.0081, топ-100 по |RankICIR| 0.0146,
    # топ-100 по |ts_ic| 0.0177
    rows = [("пул alpha_448 целиком, средний", 0.0081, MUT),
            ("топ-100 по |RankICIR| (v1), средний", 0.0146, C_NAVY),
            ("топ-100 по |ts_ic| (v3), средний", 0.0177, C_NAVY)]
    for name in ["tsn_rev1", "tsn_volofvol", "tsn_amihud_z", "tsn_gap"]:
        if name in tsn.index:
            rows.append((name.replace("tsn_", "TS-native: "),
                         float(tsn[name]), C_BLUE))
    labels = [r[0] for r in rows][::-1]
    vals = [r[1] for r in rows][::-1]
    cols = [r[2] for r in rows][::-1]
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    bars = ax.barh(labels, vals, color=cols, height=0.62)
    for b, v in zip(bars, vals):
        ax.text(v + 0.0008, b.get_y() + b.get_height() / 2, f"{v:.4f}",
                va="center", fontsize=8, color=INK)
    ax.axvline(0.05, color=C_RED, lw=1.2, ls="--")
    ax.text(0.0505, 0.05, "порог монетизации per-stock\n(оценка: ~0.05 при 3 б.п.)",
            transform=ax.get_xaxis_transform(), fontsize=8, color=C_RED)
    ax.set_xlim(0, 0.062)
    ax.set_xlabel("|time-series IC| на FIT (Spearman к ret$_{t+2}$)")
    ax.grid(axis="x", alpha=0.7)
    ax.set_axisbelow(True)
    _save(fig, "fig_tsic.pdf")


# --------------------------------------------------- fig_tsic_evolved
def fig_tsic_evolved() -> None:
    """|ts_ic| наборов, отобранных эволюцией, против наборов из сидов пула.

    Рисует то, что уже сведено в experiments/comparison_ts_exp/summary.json
    скриптом ts_alpha_exp_compare.py, поэтому числа в фигуре и в таблицах
    отчёта приходят из одного места.
    """
    import json
    f = EXP / "comparison_ts_exp" / "summary.json"
    if not f.exists():
        return _skip("fig_tsic_evolved", "нет comparison_ts_exp/summary.json")
    runs = json.loads(f.read_text())["runs"]

    base, evolved = [], []
    for r in runs:
        feat = r.get("features") or {}
        val = feat.get("ts_ic_abs_mean")
        if val is None:
            continue
        n = feat.get("n_features")
        if feat.get("source") == "alpha_448":
            base.append((f"сиды {r['label']}, $n$={n}", float(val), C_NAVY))
        else:
            evolved.append((f"{r['label']} {feat.get('fitness')} / "
                            f"{feat.get('fitness_book')}, $n$={n}",
                            float(val), C_BLUE))
    if not evolved:
        return _skip("fig_tsic_evolved", "нет прогонов на признаках эволюции")
    evolved.sort(key=lambda t: t[1])
    rows = evolved + sorted(base, key=lambda t: t[1])

    labels = [r[0] for r in rows]
    vals = [r[1] for r in rows]
    cols = [r[2] for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 0.34 * len(rows) + 1.1))
    bars = ax.barh(labels, vals, color=cols, height=0.66)
    for b, v in zip(bars, vals):
        ax.text(v + 0.0008, b.get_y() + b.get_height() / 2, f"{v:.4f}",
                va="center", fontsize=8, color=INK)
    ax.axvline(0.05, color=C_RED, lw=1.2, ls="--")
    ax.text(0.0505, 0.03, "порог монетизации per-stock\n(оценка: ~0.05 при 3 б.п.)",
            transform=ax.get_xaxis_transform(), fontsize=8, color=C_RED)
    ax.set_xlim(0, 0.062)
    ax.set_xlabel("средний |time-series IC| набора на FIT (Spearman к ret$_{t+2}$)")
    ax.grid(axis="x", alpha=0.7)
    ax.set_axisbelow(True)
    _save(fig, "fig_tsic_evolved.pdf")


# --------------------------------------------------- fig_model_window
def fig_model_window() -> None:
    f = EXP / "ts_alpha_bench" / "bench_metrics.csv"
    if not f.exists():
        return _skip("fig_model_window", "нет bench_metrics.csv")
    df = pd.read_csv(f)
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.1), sharey=True)
    vmax = 0.8
    for ax, which, title in zip(axes, ("val", "test"),
                                ("VAL 2023--2024", "TEST 2025--2026")):
        sub = df[df["slice"] == which]
        piv = (sub.groupby(["model", "window"])["sharpe_raw"].median()
               .unstack("window"))
        # недосчитанные ячейки (меньше 30 акций) не показываем
        counts = (sub.groupby(["model", "window"])["secid"].nunique()
                  .unstack("window").reindex_like(piv))
        piv = piv.where(counts >= 30)
        piv = piv.reindex(index=[m for m in MODEL_ORDER if m in piv.index],
                          columns=[w for w in WINDOW_ORDER if w in piv.columns])
        im = ax.imshow(piv.values, cmap="RdBu", vmin=-vmax, vmax=vmax,
                       aspect="auto")
        ax.set_xticks(range(len(piv.columns)),
                      [WINDOW_RU[w] for w in piv.columns])
        ax.set_yticks(range(len(piv.index)),
                      [MODEL_RU[m] for m in piv.index])
        for i in range(piv.shape[0]):
            for j in range(piv.shape[1]):
                v = piv.values[i, j]
                if np.isfinite(v):
                    ax.text(j, i, f"{v:+.2f}", ha="center", va="center",
                            fontsize=7.5,
                            color="white" if abs(v) > 0.55 else INK)
        ax.set_title(title)
        ax.set_xlabel("окно обучения, баров")
    cb = fig.colorbar(im, ax=axes, shrink=0.85, pad=0.015)
    cb.set_label("медианный сырой Sharpe по акциям", fontsize=8)
    _save(fig, "fig_model_window.pdf")


# --------------------------------------------------------- fig_horizon
def fig_horizon() -> None:
    f = EXP / "ts_alpha_hbench" / "hbench_metrics.csv"
    if not f.exists():
        return _skip("fig_horizon", "нет hbench_metrics.csv")
    df = pd.read_csv(f)
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 2.9), sharey=True)
    for ax, which, title in zip(axes, ("val", "test"),
                                ("VAL 2023--2024", "TEST 2025--2026")):
        sub = df[df["slice"] == which]
        g = sub.groupby(["scheme", "h"])["sharpe_raw"].median().reset_index()
        for scheme, color, ru in (("cls", C_BLUE, "классификация"),
                                  ("reg", C_RED, "регрессия величины")):
            s = g[g["scheme"] == scheme].sort_values("h")
            ax.plot(s["h"], s["sharpe_raw"], marker="o", ms=4.5, lw=1.8,
                    color=color, label=ru)
        ax.axhline(0, color=MUT, lw=0.8)
        ax.set_xscale("log")
        ax.set_xticks([1, 5, 10, 21, 42], ["1", "5", "10", "21", "42"])
        ax.set_xlabel("горизонт H, баров")
        ax.set_title(title)
        ax.grid(alpha=0.7)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("медианный сырой Sharpe")
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    _save(fig, "fig_horizon.pdf")


# ------------------------------------------------------------ fig_book
def fig_book() -> None:
    wfile = EXP / "ts_alpha_meta" / "weights.parquet"
    efile = EXP / "ts_alpha_meta" / "episodes_scored.parquet"
    if not (wfile.exists() and efile.exists()):
        return _skip("fig_book", "нет артефактов ts_alpha_meta")
    os.environ.setdefault("ALPHA_PARTITION", "test")
    from foundation.panel_loader import load_panel
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "meta", ROOT / "scripts" / "ts_alpha_meta_label.py")
    meta = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(meta)

    panel = load_panel("train_val_test", include_warmup=True)
    ret_wide = panel["ret"].unstack("secid")
    w = pd.read_parquet(wfile)
    ep = pd.read_parquet(efile)
    base = meta.book_pnl(w, ret_wide)
    filt = meta.filtered_book_pnl(w, ep, ret_wide)
    mkt = panel["mkt_ret"].groupby(level=0).first().reindex(base.index)
    ruo = panel["ruonia"].groupby(level=0).first().reindex(base.index)
    ruo_daily = (1.0 + ruo.fillna(0.0) / 100.0) ** (1 / 252.0) - 1.0

    start = base.index[base.index >= "2014-01-01"][0]
    curves = {
        "книга B1' (16 факторов, топ-10)": (base, C_BLUE),
        "с мета-фильтром сделок": (filt, C_NAVY),
        "IMOEX": (mkt.fillna(0.0), MUT),
        "RUONIA": (ruo_daily, C_GREEN),
    }
    fig, ax = plt.subplots(figsize=(8.4, 3.4))
    idx = base.index[base.index >= start]
    ax.axvspan(idx[0], pd.Timestamp(VAL_START), color=ZONE_FIT, zorder=0)
    ax.axvspan(pd.Timestamp(VAL_START), pd.Timestamp(TEST_START),
               color=ZONE_VAL, zorder=0)
    ax.axvspan(pd.Timestamp(TEST_START), idx[-1], color=ZONE_TEST, zorder=0)
    for label, (pnl, color) in curves.items():
        path = (1.0 + pnl.loc[idx].fillna(0.0)).cumprod()
        ax.plot(path.index, path.values, lw=1.6, color=color, label=label)
        ax.annotate(f"×{path.iloc[-1]:.1f}", (path.index[-1], path.iloc[-1]),
                    xytext=(4, 0), textcoords="offset points",
                    fontsize=8, color=color, va="center")
    ax.set_yscale("log")
    ax.set_yticks([1, 2, 5, 10, 20], ["1", "2", "5", "10", "20"])
    for x, lab in ((pd.Timestamp("2018-06-01"), "подбор"),
                   (pd.Timestamp("2023-07-01"), "VAL"),
                   (pd.Timestamp("2025-09-01"), "TEST")):
        ax.text(x, 0.02, lab, transform=ax.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=8, color=MUT)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.set_ylabel("рост капитала, раз (лог)")
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    ax.margins(x=0.02)
    _save(fig, "fig_book.pdf")


# --------------------------------------------------------- fig_acc_box
def fig_acc_box() -> None:
    f = EXP / "ts_alpha_bench" / "bench_metrics.csv"
    if not f.exists():
        return _skip("fig_acc_box", "нет bench_metrics.csv")
    df = pd.read_csv(f)
    sub = df[(df["slice"] == "test") & (df["window"] == "w504")]
    models = [m for m in MODEL_ORDER if m in sub["model"].unique()]
    data = [sub[sub["model"] == m]["acc_long"].dropna().values
            for m in models]
    if not data:
        return _skip("fig_acc_box", "пусто")
    fig, ax = plt.subplots(figsize=(7.6, 2.7))
    bp = ax.boxplot(data, tick_labels=[MODEL_RU[m] for m in models],
                    showfliers=False, widths=0.55, patch_artist=True,
                    medianprops=dict(color=C_RED, lw=1.6),
                    boxprops=dict(facecolor="#DCE7F0", edgecolor=MUT, lw=0.8),
                    whiskerprops=dict(color=MUT, lw=0.8),
                    capprops=dict(color=MUT, lw=0.8))
    ax.axhline(0.5, color=INK, lw=1.0, ls="--")
    ax.text(0.995, 0.505, "случайное угадывание",
            transform=ax.get_yaxis_transform(), ha="right",
            fontsize=8, color=INK)
    ax.set_ylabel("точность лонг-сигналов, TEST")
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    _save(fig, "fig_acc_box.pdf")


if __name__ == "__main__":
    fig_tsic()
    fig_tsic_evolved()
    fig_model_window()
    fig_horizon()
    fig_acc_box()
    fig_book()
