#!/usr/bin/env python
r"""Matplotlib-фигуры отчёта docs/ts_method_results_src в одном скрипте.

Ревизия третья (2026-08-10) подключает в main.tex три фигуры: fig_acc_box,
fig_evolved_equity_full, fig_flip_test; остальные генерируются про запас.

Консолидация кода из ts_report_figs.py (fig_tsic, fig_tsic_evolved,
fig_model_window, fig_horizon, fig_acc_box, fig_book),
ts_alpha_evolved_figs.py (fig_evolved_equity_test, fig_evolved_equity_full)
и ts_flip_report_fig.py (fig_flip_test); скрипты-доноры обслуживают свои
отчёты и не тронуты. Выход: docs/ts_method_results_src/figs/.

Отличия от доноров, зафиксированные ревизией отчёта от 2026-08-10:
шрифт PT Serif из fonts/ каталога отчёта (единый с текстом документа),
минимальный размер любого текста 9 pt, текст и оси цветом INK (серый
только для сетки, зон и бенчмарков), серые титульные штампы убраны
(параметры бэктеста живут в LaTeX-подписях), легенды эквити-фигур
вынесены из области данных.

При отсутствии данных фигура пропускается с предупреждением, но main.tex
подключает файлы без \IfFileExists: перед tectonic убедиться, что все
девять PDF на месте.

Запуск: PYTHONPATH=src .venv/bin/python scripts/ts_method_results_figs.py
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import json
import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SRC = ROOT / "docs" / "ts_method_results_src"
FIGS = SRC / "figs"
EXP = ROOT / "experiments"

for _ttf in sorted((SRC / "fonts").glob("PTSerif-*.ttf")):
    font_manager.fontManager.addfont(str(_ttf))

# палитра документа (report_src5)
INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
C_BLUE = "#2F6DA3"
C_RED = "#7A1F12"
C_GREEN = "#1E5631"
C_NAVY = "#1F3A6E"
C_EVO = "#C4652A"
FADE = "#C3C9CE"
ZONE_FIT, ZONE_VAL, ZONE_TEST = "#F2F3F5", "#FBF3DD", "#FBEBEA"

VAL_START, VAL_END = "2023-01-01", "2024-12-31"
TEST_START = "2025-01-01"
FULL_START = "2015-04-01"          # первый торговый квартал портфеля (2015Q2)
TRAIN_END = "2022-12-31"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.family": "PT Serif",
    "mathtext.fontset": "custom",
    "mathtext.rm": "PT Serif", "mathtext.it": "PT Serif:italic",
    "mathtext.bf": "PT Serif:bold", "mathtext.cal": "PT Serif:italic",
    "axes.unicode_minus": False,
    "font.size": 10, "axes.titlesize": 10, "axes.labelsize": 10,
    "legend.fontsize": 9, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "axes.edgecolor": INK, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": INK, "ytick.color": INK,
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
FLIP_RUNS = [run for _, run, _ in RUNS]


def _save(fig, name: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / name)
    plt.close(fig)
    print("wrote", name)


def _skip(name: str, why: str) -> None:
    warnings.warn(f"skip {name}: {why}")


def _bench() -> pd.DataFrame:
    return pd.read_parquet(EXP / "ts_alpha_v1" / "portfolio"
                           / "benchmarks.parquet")


def _cum_pct(s: pd.Series) -> pd.Series:
    return ((1.0 + s).cumprod() - 1.0) * 100.0


# ------------------------------------------------------------ fig_tsic
def fig_tsic() -> None:
    f = EXP / "ts_alpha_tsnative" / "tsn_fit_tsic.csv"
    if not f.exists():
        return _skip("fig_tsic", "нет tsn_fit_tsic.csv")
    tsn = pd.read_csv(f).set_index("feature")["ts_ic_mean"].abs()
    # полосы сравнения абсолютные: средний ts_ic ПО ЗНАКУ (0.0006) на шкале
    # |ts_ic| занижал пул в 13 раз, абсолютные средние взяты из таблицы
    # ранжирования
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
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    bars = ax.barh(labels, vals, color=cols, height=0.62)
    for b, v in zip(bars, vals):
        ax.text(v + 0.0008, b.get_y() + b.get_height() / 2, f"{v:.4f}",
                va="center", fontsize=9, color=INK)
    ax.axvline(0.05, color=C_RED, lw=1.2, ls="--")
    ax.text(0.049, 0.05, "порог монетизации per-stock\n(оценка: ~0.05 при 3 б.п.)",
            transform=ax.get_xaxis_transform(), fontsize=9, color=C_RED,
            ha="right")
    ax.set_xlim(0, 0.062)
    ax.set_xlabel("|time-series IC| на FIT (Spearman к ret$_{t+2}$)")
    ax.grid(axis="x", alpha=0.7)
    ax.set_axisbelow(True)
    _save(fig, "fig_tsic.pdf")


# --------------------------------------------------- fig_tsic_evolved
def fig_tsic_evolved() -> None:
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
    fig, ax = plt.subplots(figsize=(7.2, 0.36 * len(rows) + 1.2))
    bars = ax.barh(labels, vals, color=cols, height=0.66)
    for b, v in zip(bars, vals):
        ax.text(v + 0.0008, b.get_y() + b.get_height() / 2, f"{v:.4f}",
                va="center", fontsize=9, color=INK)
    ax.axvline(0.05, color=C_RED, lw=1.2, ls="--")
    ax.text(0.049, 0.03, "порог монетизации per-stock\n(оценка: ~0.05 при 3 б.п.)",
            transform=ax.get_xaxis_transform(), fontsize=9, color=C_RED,
            ha="right")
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
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.3), sharey=True)
    vmax = 0.8
    for ax, which, title in zip(axes, ("val", "test"),
                                ("VAL 2023–2024", "TEST 2025–2026")):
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
                            fontsize=9,
                            color="white" if abs(v) > 0.55 else INK)
        ax.set_title(title)
        ax.set_xlabel("окно обучения, баров")
    cb = fig.colorbar(im, ax=axes, shrink=0.85, pad=0.015)
    cb.set_label("медианный сырой Sharpe по акциям", fontsize=9)
    cb.ax.tick_params(labelsize=9)
    _save(fig, "fig_model_window.pdf")


# --------------------------------------------------------- fig_horizon
def fig_horizon() -> None:
    f = EXP / "ts_alpha_hbench" / "hbench_metrics.csv"
    if not f.exists():
        return _skip("fig_horizon", "нет hbench_metrics.csv")
    df = pd.read_csv(f)
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.0), sharey=True)
    for ax, which, title in zip(axes, ("val", "test"),
                                ("VAL 2023–2024", "TEST 2025–2026")):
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
    axes[0].legend(frameon=False, loc="upper right")
    _save(fig, "fig_horizon.pdf")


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
    fig, ax = plt.subplots(figsize=(7.6, 2.8))
    ax.boxplot(data, tick_labels=[MODEL_RU[m] for m in models],
               showfliers=False, widths=0.55, patch_artist=True,
               medianprops=dict(color=C_RED, lw=1.6),
               boxprops=dict(facecolor="#DCE7F0", edgecolor=MUT, lw=0.8),
               whiskerprops=dict(color=MUT, lw=0.8),
               capprops=dict(color=MUT, lw=0.8))
    ax.axhline(0.5, color=INK, lw=1.0, ls="--")
    ax.text(0.995, 0.505, "случайное угадывание",
            transform=ax.get_yaxis_transform(), ha="right",
            fontsize=9, color=INK,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.2))
    ax.set_ylabel("точность лонг-сигналов, TEST")
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    _save(fig, "fig_acc_box.pdf")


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
    fig, ax = plt.subplots(figsize=(8.4, 3.5))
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
                    fontsize=9, color=color, va="center")
    ax.set_yscale("log")
    ax.set_yticks([1, 2, 5, 10, 20], ["1", "2", "5", "10", "20"])
    for x, lab in ((pd.Timestamp("2018-06-01"), "подбор"),
                   (pd.Timestamp("2023-07-01"), "VAL"),
                   (pd.Timestamp("2025-09-01"), "TEST")):
        ax.text(x, 0.02, lab, transform=ax.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=9, color=INK)
    ax.legend(frameon=False, loc="upper left")
    ax.set_ylabel("рост капитала, раз (лог)")
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    ax.margins(x=0.02)
    _save(fig, "fig_book.pdf")


# ------------------------------------------- fig_evolved_equity_{test,full}
def equity_fig(start: str, stop: str | None, fname: str,
               *, zones: bool = False) -> None:
    for _, run, _ in RUNS:
        if not (EXP / run / "portfolio" / "mddew_daily.parquet").exists():
            return _skip(fname, f"нет mddew_daily.parquet прогона {run}")
    bench = _bench()
    idx = bench.index[(bench.index >= start)
                      & (True if stop is None else (bench.index <= stop))]
    fig, ax = plt.subplots(figsize=(8.6, 4.3))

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
                        fontsize=9, color=INK, ha="center", va="top")

    fade_seed = fade_evo = None
    hilite_handles = []
    for label, run, grp in RUNS:
        s = pd.read_parquet(EXP / run / "portfolio"
                            / "mddew_daily.parquet")["combined"]
        eq = _cum_pct(s.astype(float).reindex(idx).fillna(0.0))
        if run in HILITE:
            color = C_BLUE if grp == "seed" else C_EVO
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
                                 ("mcftrr", (0, (5, 2, 1, 2)), MUT,
                                  "IMOEX (MCFTRR)")):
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
    ax.set_ylabel("накопленная доходность, %")
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    # легенда над областью данных: кривые не перекрываются подписями
    ax.legend(handles=hilite_handles, frameon=False, ncol=2,
              loc="lower left", bbox_to_anchor=(0, 1.01), columnspacing=1.4)
    _save(fig, fname)


# -------------------------------------------------------- fig_flip_test
def _flip_test_equity(run: str) -> pd.Series | None:
    f = EXP / run / "portfolio" / "mddew_daily.parquet"
    if not f.exists():
        warnings.warn(f"нет {f}, прогон пропущен")
        return None
    s = pd.read_parquet(f)["combined"].astype(float)
    s = s[s.ne(0).cummax()].fillna(0.0)
    s = s[s.index >= TEST_START]
    if not len(s):
        return None
    return _cum_pct(s)


def fig_flip_test() -> None:
    fig, ax1 = plt.subplots(figsize=(8.6, 4.1))

    # эквити TEST, исходный знак против перевёрнутого
    span_lo = span_hi = None
    for run in FLIP_RUNS:
        for suffix, color in (("", C_BLUE), ("_flip", C_RED)):
            eq = _flip_test_equity(run + suffix)
            if eq is None:
                continue
            ax1.plot(eq.index, eq.values, color=color, lw=0.8, alpha=0.55,
                     zorder=2)
            span_lo = eq.index[0] if span_lo is None else min(span_lo,
                                                              eq.index[0])
            span_hi = eq.index[-1] if span_hi is None else max(span_hi,
                                                               eq.index[-1])

    bench = _bench()
    bench = bench[(bench.index >= span_lo) & (bench.index <= span_hi)].copy()
    bench.iloc[0] = 0.0
    handles = [plt.Line2D([], [], color=C_BLUE, lw=1.4,
                          label="исходный знак (10 наборов)"),
               plt.Line2D([], [], color=C_RED, lw=1.4,
                          label="перевёрнутый знак (10 наборов)")]
    for col, name, ls in (("ruonia", "RUONIA", (0, (4, 2))),
                          ("mcftrr", "IMOEX (MCFTRR)", (0, (5, 2, 1, 2)))):
        eq = _cum_pct(bench[col].fillna(0.0))
        (h,) = ax1.plot(eq.index, eq.values, color=MUT, ls=ls, lw=1.3,
                        zorder=3, label=f"{name}: {eq.iloc[-1]:+.1f}%")
        handles.append(h)

    ax1.axhline(0, color=MUT, lw=0.6)
    ax1.set_ylabel("накопленная доходность, %")
    ax1.set_xlabel("TEST 2025–2026")
    ax1.grid(axis="y", alpha=0.7)
    ax1.set_axisbelow(True)
    ax1.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4,
                                                       maxticks=7))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%m.%y"))
    ax1.legend(handles=handles, frameon=False, ncol=2, loc="lower left",
               bbox_to_anchor=(0, 1.01), columnspacing=1.4)

    fig.tight_layout()
    _save(fig, "fig_flip_test.pdf")


# ------------------------------------------------ fig_flip_stock_{slice}
def fig_flip_stock() -> None:
    """Равновзвешенная книга режима A по 10 наборам: исходный знак против
    перевёрнутого, панель на набор, три фигуры по срезам full/val/test."""
    books: list[tuple[str, pd.Series, pd.Series]] = []
    for label, run, _ in RUNS:
        orig_dir = EXP / run / "backtest"
        flip_dir = EXP / f"{run}_flip" / "backtest"
        names = sorted(f.name for f in orig_dir.glob("stream_*.parquet"))
        names = [n for n in names if (flip_dir / n).exists()]
        if not names:
            return _skip("fig_flip_stock", f"нет флип-потоков {run}")
        a = pd.concat([pd.read_parquet(orig_dir / n)["pnl_a"].astype(float)
                       for n in names], axis=1).fillna(0.0).mean(axis=1)
        b = pd.concat([pd.read_parquet(flip_dir / n)["pnl_a"].astype(float)
                       for n in names], axis=1).fillna(0.0).mean(axis=1)
        books.append((label, a, b))

    bench = _bench()
    slices = (("full", FULL_START, None, "полный период 2015–2026"),
              ("val", VAL_START, VAL_END, "VAL 2023–2024"),
              ("test", TEST_START, None, "TEST 2025–2026"))
    for which, start, stop, sub in slices:
        idx = bench.index[(bench.index >= start)
                          & (True if stop is None else (bench.index <= stop))]
        fig, axes = plt.subplots(5, 2, figsize=(9.0, 11.6), sharex=True,
                                 sharey=True)
        ruo = _cum_pct(bench["ruonia"].reindex(idx).fillna(0.0))
        mcf = _cum_pct(bench["mcftrr"].reindex(idx).fillna(0.0))
        for ax, (label, a, b) in zip(axes.ravel(), books):
            ea = _cum_pct(a.reindex(idx).fillna(0.0))
            eb = _cum_pct(b.reindex(idx).fillna(0.0))
            ax.plot(idx, ruo.values, color=MUT, ls=(0, (4, 2)), lw=1.0,
                    zorder=2)
            ax.plot(idx, mcf.values, color=MUT, ls=(0, (5, 2, 1, 2)), lw=1.0,
                    zorder=2)
            ax.plot(idx, ea.values, color=C_BLUE, lw=1.2, zorder=3)
            ax.plot(idx, eb.values, color=C_RED, lw=1.2, zorder=3)
            ax.axhline(0, color=MUT, lw=0.5)
            ax.set_title(label, loc="left", fontsize=10, color=INK, pad=3)
            ax.text(0.02, 0.94, f"исходный: {ea.iloc[-1]:+.1f}%",
                    transform=ax.transAxes, fontsize=9, color=C_BLUE,
                    va="top")
            ax.text(0.02, 0.82, f"перевёрнутый: {eb.iloc[-1]:+.1f}%",
                    transform=ax.transAxes, fontsize=9, color=C_RED,
                    va="top")
            ax.grid(axis="y", alpha=0.7)
            ax.set_axisbelow(True)
            ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=3,
                                                              maxticks=5))
            ax.xaxis.set_major_formatter(
                mdates.DateFormatter("%Y" if which == "full" else "%m.%y"))
        for ax in axes[:, 0]:
            ax.set_ylabel("доходность, %")
        handles = [
            plt.Line2D([], [], color=C_BLUE, lw=1.4, label="исходный знак"),
            plt.Line2D([], [], color=C_RED, lw=1.4,
                       label="перевёрнутый знак"),
            plt.Line2D([], [], color=MUT, ls=(0, (4, 2)), lw=1.2,
                       label=f"RUONIA: {ruo.iloc[-1]:+.1f}%"),
            plt.Line2D([], [], color=MUT, ls=(0, (5, 2, 1, 2)), lw=1.2,
                       label=f"IMOEX (MCFTRR): {mcf.iloc[-1]:+.1f}%"),
        ]
        fig.legend(handles=handles, frameon=False, ncol=4,
                   loc="upper center", bbox_to_anchor=(0.5, 1.0))
        fig.suptitle(sub, x=0.02, ha="left", fontsize=11, color=INK)
        fig.tight_layout(rect=(0, 0, 1, 0.965))
        _save(fig, f"fig_flip_stock_{which}.pdf")


# ----------------------------------------------------------- fig_modes
def fig_modes() -> None:
    """Сравнение режимов исполнения A и B на потоках backtest/stream_*."""
    run = "ts_alpha_exp23"
    files = sorted((EXP / run / "backtest").glob("stream_*.parquet"))
    if not files:
        return _skip("fig_modes", f"нет потоков {run}")

    fig, ax1 = plt.subplots(figsize=(8.6, 4.1))

    # равновзвешенный портфель 69 акций, режим A против B
    a_parts, b_parts = [], []
    for f in files:
        df = pd.read_parquet(f)
        a_parts.append(df["pnl_a"].astype(float))
        b_parts.append(df["pnl_b"].astype(float))
    A = pd.concat(a_parts, axis=1).fillna(0.0).mean(axis=1)
    B = pd.concat(b_parts, axis=1).fillna(0.0).mean(axis=1)
    bench = _bench()
    idx = bench.index[bench.index >= VAL_START]
    for a, b, col in ((idx[0], VAL_END, ZONE_VAL),
                      (TEST_START, idx[-1], ZONE_TEST)):
        ax1.axvspan(pd.Timestamp(a), pd.Timestamp(b), color=col, zorder=0)
    for x, t in ((pd.Timestamp("2023-12-01"), "VAL"),
                 (pd.Timestamp("2025-09-01"), "TEST")):
        ax1.text(x, 0.985, t, transform=ax1.get_xaxis_transform(),
                 fontsize=9, color=INK, ha="center", va="top")
    handles = []
    for s, color, name in ((A, C_BLUE, "режим A (перестановка)"),
                           (B, C_EVO, "режим B (брекет-ордера)")):
        eq = _cum_pct(s.reindex(idx).fillna(0.0))
        (h,) = ax1.plot(idx, eq.values, color=color, lw=1.6,
                        label=f"{name}: {eq.iloc[-1]:+.1f}%")
        handles.append(h)
    for col, name, ls, color in (("ruonia", "RUONIA", (0, (4, 2)), INK),
                                 ("mcftrr", "IMOEX (MCFTRR)",
                                  (0, (5, 2, 1, 2)), MUT)):
        eq = _cum_pct(bench[col].reindex(idx).fillna(0.0))
        (h,) = ax1.plot(idx, eq.values, color=color, ls=ls, lw=1.3,
                        label=f"{name}: {eq.iloc[-1]:+.1f}%")
        handles.append(h)
    ax1.axhline(0, color=MUT, lw=0.6)
    ax1.set_ylabel("накопленная доходность, %")
    ax1.set_xlabel("чистые срезы 2023–2026, набор exp_23")
    ax1.grid(axis="y", alpha=0.7)
    ax1.set_axisbelow(True)
    ax1.legend(handles=handles, frameon=False, ncol=2, loc="lower left",
               bbox_to_anchor=(0, 1.01), columnspacing=1.4)

    fig.tight_layout()
    _save(fig, "fig_modes.pdf")


def main() -> None:
    fig_tsic()
    fig_tsic_evolved()
    fig_model_window()
    fig_horizon()
    fig_acc_box()
    equity_fig(TEST_START, None, "fig_evolved_equity_test.pdf")
    equity_fig(FULL_START, None, "fig_evolved_equity_full.pdf", zones=True)
    fig_flip_test()
    fig_flip_stock()
    fig_modes()
    fig_book()


if __name__ == "__main__":
    main()
