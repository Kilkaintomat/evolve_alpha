#!/usr/bin/env python
"""Отчёт exp30_extended_rankers: статические руки Яны против новых walk-forward рук.

Входы (ТОЛЬКО чтение):
  experiments/holdout26_combiners/b2_k3n2/        статические руки, набор base
  experiments/holdout26_combiners/b2_k3n2_strong/ статические руки, набор strong
  experiments/holdout26_combiners/exp30_extended_rankers/{base,strong}/
                                                  новые walk-forward руки
Ничего из результатов Яны не пересчитывается: карты берутся из её json (авторитет
симулятора), дневные ряды из её daily_*.csv.

Что делает отчёт:
  * сверяет соглашения панели и дат: индексы daily_*.csv и benchmarks_*.csv новых
    рук обязаны совпадать с рядами Яны на каждом окне (иначе сравнение бессмысленно);
  * metrics.csv: длинная таблица набор x окно x рука x метрики, с колонкой source
    (static = гонка 19 августа, wf = новые руки) и признаком in_sample;
  * paired_bootstrap.csv: парный moving-block bootstrap разностей ДНЕВНЫХ чистых
    доходностей, блок 21 торговый день, 5000 выборок, доверительный интервал 90%,
    фиксированный сид. Даты выравниваются inner join, n_days пишется явно,
    пропущенные дни НЕ заполняются нулями;
  * summary.md: таблицы по окнам, диагностика двух ног, проверка правила успеха;
  * figs/: кривые капитала и накопленная разность против equal_rank_fit, вклад ног
    и перекрытие голов у dual.

Все окна 2025+ помечены как ретроспективное расширение уже вскрытой отложенной
выборки, а не как новый холдаут.

Запуск: PYTHONPATH=src .venv/bin/python scripts/exp30_extended_rankers_report.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from foundation.scoring import calmar_from_path  # noqa: E402

COMB_ROOT = ROOT / "experiments" / "holdout26_combiners"
PRESENTATION_ID = "exp30_extended_rankers"
STATIC_DIRS = {"base": COMB_ROOT / "b2_k3n2", "strong": COMB_ROOT / "b2_k3n2_strong"}
LIBRARIES = ("base", "strong")

STATIC_ARMS = ("equal_rank_fit", "ic_blend", "ridge", "elasticnet", "lightgbm",
               "lightgbm_wf", "xgboost", "logreg", "lambdarank", "alstm")
WF_ARMS = ("equal_rank_wf", "ic_blend_wf", "lambdarank_wf", "catboost_yetirank_wf",
           "dual_catboost_yetirank_wf", "dual_catboost_yetirank_eq50_wf")
# руки гонки Яны, обученные один раз на TRAIN: окно fit для них внутривыборочное
STATIC_IN_SAMPLE_ON_FIT = frozenset(STATIC_ARMS) - {"equal_rank_fit", "lightgbm_wf"}
DUAL_WF_ARMS = ("dual_catboost_yetirank_wf", "dual_catboost_yetirank_eq50_wf")

ANCHOR = "equal_rank_fit"
WINDOWS = {"fit": "2014–2022",
           "val": "2023–2024",
           "w202501": "январь 2025 – июль 2026",
           "w202601": "январь – июль 2026",
           "w202603": "март – июль 2026"}
RETROSPECTIVE_WINDOWS = ("w202501", "w202601", "w202603")
METRICS = ("net_pnl", "cagr", "sharpe", "sortino", "calmar", "max_drawdown",
           "turnover_ann")

PRIMARY = {"library": "strong", "window": "w202501",
           "arm": "dual_catboost_yetirank_wf", "vs": ANCHOR}
COMPARISONS = (
    ("dual_catboost_yetirank_wf", ANCHOR),
    ("catboost_yetirank_wf", ANCHOR),
    ("dual_catboost_yetirank_wf", "catboost_yetirank_wf"),
    ("dual_catboost_yetirank_eq50_wf", "dual_catboost_yetirank_wf"),
    ("catboost_yetirank_wf", "lambdarank_wf"),
    ("equal_rank_wf", ANCHOR),
)

BLOCK_LEN = 21
N_BOOT = 5000
CI = 0.90
BOOTSTRAP_SEED = 20260820

# правило успеха, объявленное в docs/protocol/exp30_extended_rankers.md
TURNOVER_TOLERANCE = 0.25       # оборот не более чем на 25% выше якоря
MDD_TOLERANCE = 0.02            # просадка не хуже более чем на 2 п.п.

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
ARM_COLORS = {
    ANCHOR: INK,
    "ic_blend": "#2F6DA3",
    "lambdarank": "#3A8F8A",
    "lightgbm_wf": "#7A1F12",
    "equal_rank_wf": "#8A8983",
    "ic_blend_wf": "#4E8FC7",
    "lambdarank_wf": "#B4622B",
    "catboost_yetirank_wf": "#D65F32",
    "dual_catboost_yetirank_wf": "#2B8C6B",
    "dual_catboost_yetirank_eq50_wf": "#D49A24",
}
BENCH_STYLE = {"mcftrr_ret": ("MCFTRR", "#444444", "--"),
               "imoex_ret": ("IMOEX ценовой", MUT, "-."),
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


# ---------------------------------------------------------------------------
# Загрузка (только чтение)
# ---------------------------------------------------------------------------

def load_static(library: str) -> dict[str, dict]:
    """Карты статических рук гонки 19 августа. Каталог Яны только читается."""
    base = STATIC_DIRS[library]
    rows: dict[str, dict] = {}
    for arm in STATIC_ARMS:
        path = base / f"{arm}__b2k3n2.json"
        if path.is_file():
            rows[arm] = json.loads(path.read_text())
    return rows


def load_wf(out_root: Path, library: str) -> dict[str, dict]:
    """Карты новых walk-forward рук."""
    base = out_root / library
    rows: dict[str, dict] = {}
    for arm in WF_ARMS:
        path = base / f"{arm}.json"
        if path.is_file():
            rows[arm] = json.loads(path.read_text())
    return rows


def daily_path(out_root: Path, library: str, arm: str, win: str) -> Path | None:
    for base, pattern in ((STATIC_DIRS[library], f"daily_{arm}_{win}.csv"),
                          (out_root / library, f"daily_{arm}_{win}.csv")):
        path = base / pattern
        if path.is_file():
            return path
    return None


def daily_net(out_root: Path, library: str, arm: str, win: str) -> pd.Series | None:
    """Дневная чистая доходность руки на окне (колонка net, без пересчёта)."""
    path = daily_path(out_root, library, arm, win)
    if path is None:
        return None
    frame = pd.read_csv(path, index_col=0, parse_dates=True)
    return frame["net"].rename(arm)


def benchmarks(library: str, win: str, out_root: Path) -> pd.DataFrame | None:
    for base in (STATIC_DIRS[library], out_root / library):
        path = base / f"benchmarks_{win}.csv"
        if path.is_file():
            return pd.read_csv(path, index_col=0, parse_dates=True)
    return None


# ---------------------------------------------------------------------------
# Сверка соглашений панели и дат
# ---------------------------------------------------------------------------

def check_conventions(out_root: Path) -> list[dict]:
    """Индексы новых рук обязаны совпадать с рядами Яны на каждом окне."""
    checks: list[dict] = []
    for library in LIBRARIES:
        anchor_idx_by_win = {}
        for win in WINDOWS:
            net = daily_net(out_root, library, ANCHOR, win)
            if net is not None:
                anchor_idx_by_win[win] = net.index
        for win, ref_idx in anchor_idx_by_win.items():
            for arm in WF_ARMS:
                net = daily_net(out_root, library, arm, win)
                if net is None:
                    continue
                same = ref_idx.equals(net.index)
                checks.append({
                    "library": library, "window": win, "arm": arm,
                    "check": "daily_index_vs_anchor",
                    "ok": bool(same),
                    "n_days_static": int(len(ref_idx)),
                    "n_days_wf": int(len(net.index)),
                    "detail": "" if same else
                              f"{ref_idx[0].date()}..{ref_idx[-1].date()} против "
                              f"{net.index[0].date()}..{net.index[-1].date()}",
                })
            static_bench = STATIC_DIRS[library] / f"benchmarks_{win}.csv"
            wf_bench = out_root / library / f"benchmarks_{win}.csv"
            if static_bench.is_file() and wf_bench.is_file():
                a = pd.read_csv(static_bench, index_col=0, parse_dates=True)
                b = pd.read_csv(wf_bench, index_col=0, parse_dates=True)
                same_idx = a.index.equals(b.index)
                cols = list(BENCH_STYLE)
                close = (same_idx and np.allclose(a[cols].to_numpy(), b[cols].to_numpy(),
                                                  rtol=1e-9, atol=1e-12, equal_nan=True))
                checks.append({"library": library, "window": win, "arm": "-",
                               "check": "benchmarks_match", "ok": bool(close),
                               "n_days_static": int(len(a)), "n_days_wf": int(len(b)),
                               "detail": "" if close else "ряды бенчмарков разошлись"})
    return checks


# ---------------------------------------------------------------------------
# Таблица метрик
# ---------------------------------------------------------------------------

def bench_metrics(path: pd.Series) -> dict:
    arr = path.dropna().to_numpy(dtype=float)
    ret = pd.Series(arr).pct_change().dropna().to_numpy(dtype=float)
    n = max(len(arr), 1)
    dd = 1.0 - arr / np.maximum.accumulate(arr)
    sd = ret.std(ddof=1) if len(ret) > 2 else 0.0
    downside = ret[ret < 0]
    sdn = downside.std(ddof=1) if len(downside) > 2 else 0.0
    return {
        "net_pnl": float(arr[-1] - 1.0),
        "cagr": float(arr[-1] ** (252.0 / n) - 1.0),
        "sharpe": float(ret.mean() / sd * np.sqrt(252)) if sd > 1e-14 else float("nan"),
        "sortino": float(ret.mean() / sdn * np.sqrt(252)) if sdn > 1e-14 else float("nan"),
        "calmar": float(calmar_from_path(arr)),
        "max_drawdown": float(dd.max()) if len(arr) else float("nan"),
        "turnover_ann": float("nan"),
    }


def metrics_table(out_root: Path) -> pd.DataFrame:
    recs: list[dict] = []
    for library in LIBRARIES:
        for source, rows in (("static", load_static(library)),
                             ("wf", load_wf(out_root, library))):
            for arm, row in rows.items():
                for win, card in row["windows"].items():
                    if win not in WINDOWS:
                        continue
                    recs.append({
                        "library": library, "window": win, "arm": arm,
                        "source": source, "start": card["start"], "stop": card["stop"],
                        "n_days": card["n_days"],
                        **{m: card.get(m) for m in METRICS},
                        "in_sample": bool(source == "static" and win == "fit"
                                          and arm in STATIC_IN_SAMPLE_ON_FIT),
                        "retrospective": win in RETROSPECTIVE_WINDOWS,
                    })
        for win in WINDOWS:
            bench = benchmarks(library, win, out_root)
            if bench is None:
                continue
            for col, (label, _c, _ls) in BENCH_STYLE.items():
                path = (1 + bench[col].fillna(0)).cumprod()
                recs.append({
                    "library": library, "window": win, "arm": label,
                    "source": "benchmark", "start": str(path.index[0].date()),
                    "stop": str(path.index[-1].date()), "n_days": len(path),
                    **bench_metrics(path), "in_sample": False,
                    "retrospective": win in RETROSPECTIVE_WINDOWS,
                })
    frame = pd.DataFrame(recs)
    if frame.empty:
        return frame
    order = {w: i for i, w in enumerate(WINDOWS)}
    return frame.sort_values(
        ["library", "window", "net_pnl"],
        key=lambda s: s.map(order) if s.name == "window" else s,
        ascending=[True, True, False])


# ---------------------------------------------------------------------------
# Парный moving-block bootstrap
# ---------------------------------------------------------------------------

def moving_block_bootstrap(diff: np.ndarray, *, block: int = BLOCK_LEN,
                           n_boot: int = N_BOOT, ci: float = CI,
                           seed: int = BOOTSTRAP_SEED) -> dict:
    """Доверительный интервал среднего разности по moving-block bootstrap.

    Блок в 21 торговый день держит автокорреляцию дневных рядов книги: независимая
    перетасовка дней сузила бы интервал примерно вдвое и объявила бы значимым то,
    что значимым не является.
    """
    n = len(diff)
    if n < 2:
        return {"mean": float("nan"), "ci_low": float("nan"), "ci_high": float("nan"),
                "p_le_zero": float("nan"), "n_blocks": 0}
    block = min(block, n)
    n_blocks = int(np.ceil(n / block))
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n - block + 1, size=(n_boot, n_blocks))
    offsets = np.arange(block)
    idx = (starts[:, :, None] + offsets[None, None, :]).reshape(n_boot, -1)[:, :n]
    means = diff[idx].mean(axis=1)
    lo, hi = np.quantile(means, [(1 - ci) / 2, 1 - (1 - ci) / 2])
    return {"mean": float(diff.mean()), "ci_low": float(lo), "ci_high": float(hi),
            "p_le_zero": float(np.mean(means <= 0.0)), "n_blocks": n_blocks,
            "block_len": block}


def paired_table(out_root: Path) -> pd.DataFrame:
    recs: list[dict] = []
    for library in LIBRARIES:
        for win in WINDOWS:
            for arm_a, arm_b in COMPARISONS:
                a = daily_net(out_root, library, arm_a, win)
                b = daily_net(out_root, library, arm_b, win)
                if a is None or b is None:
                    continue
                # inner join по датам, без заполнения пропусков нулями
                joined = pd.concat([a, b], axis=1, join="inner").dropna()
                if joined.empty:
                    continue
                diff = (joined.iloc[:, 0] - joined.iloc[:, 1]).to_numpy(dtype=float)
                boot = moving_block_bootstrap(diff)
                recs.append({
                    "library": library, "window": win,
                    "arm": arm_a, "reference": arm_b,
                    "n_days": int(len(diff)),
                    "n_days_arm": int(len(a)), "n_days_reference": int(len(b)),
                    "start": str(joined.index[0].date()),
                    "stop": str(joined.index[-1].date()),
                    "mean_daily_diff": boot["mean"],
                    "ci_low": boot["ci_low"], "ci_high": boot["ci_high"],
                    "p_le_zero": boot["p_le_zero"],
                    "block_len": boot["block_len"], "n_blocks": boot["n_blocks"],
                    "n_boot": N_BOOT, "ci": CI, "seed": BOOTSTRAP_SEED,
                    "primary": bool(library == PRIMARY["library"]
                                    and win == PRIMARY["window"]
                                    and arm_a == PRIMARY["arm"]
                                    and arm_b == PRIMARY["vs"]),
                    "retrospective": win in RETROSPECTIVE_WINDOWS,
                })
    return pd.DataFrame(recs)


def success_rule(metrics: pd.DataFrame, paired: pd.DataFrame) -> dict:
    """Проверка объявленного правила успеха на первичном сравнении."""
    def _card(library: str, window: str, arm: str) -> dict | None:
        sub = metrics[(metrics.library == library) & (metrics.window == window)
                      & (metrics.arm == arm)]
        return None if sub.empty else sub.iloc[0].to_dict()

    out: dict = {"primary": PRIMARY, "checks": {}, "verdict": "недостаточно данных"}
    row = paired[paired["primary"]] if "primary" in paired.columns else paired
    arm = _card(PRIMARY["library"], PRIMARY["window"], PRIMARY["arm"])
    ref = _card(PRIMARY["library"], PRIMARY["window"], PRIMARY["vs"])
    if row.empty or arm is None or ref is None:
        return out
    row = row.iloc[0].to_dict()
    base_sign = paired[(paired.library == "base") & (paired.window == PRIMARY["window"])
                       & (paired.arm == PRIMARY["arm"])
                       & (paired.reference == PRIMARY["vs"])]
    checks = {
        "mean_daily_diff>0": bool(row["mean_daily_diff"] > 0),
        "ci_low>0": bool(row["ci_low"] > 0),
        "sharpe>anchor": bool(arm["sharpe"] > ref["sharpe"]),
        "turnover<=anchor*1.25": bool(
            arm["turnover_ann"] <= ref["turnover_ann"] * (1 + TURNOVER_TOLERANCE)),
        "mdd<=anchor+2pp": bool(
            arm["max_drawdown"] <= ref["max_drawdown"] + MDD_TOLERANCE),
        "base_sign>0": bool(not base_sign.empty
                            and base_sign.iloc[0]["mean_daily_diff"] > 0),
    }
    out["checks"] = checks
    out["values"] = {
        "mean_daily_diff": row["mean_daily_diff"], "ci_low": row["ci_low"],
        "ci_high": row["ci_high"], "n_days": row["n_days"],
        "sharpe": arm["sharpe"], "sharpe_anchor": ref["sharpe"],
        "turnover_ann": arm["turnover_ann"], "turnover_anchor": ref["turnover_ann"],
        "max_drawdown": arm["max_drawdown"], "mdd_anchor": ref["max_drawdown"],
        "base_mean_daily_diff": (float(base_sign.iloc[0]["mean_daily_diff"])
                                 if not base_sign.empty else float("nan")),
    }
    out["verdict"] = "успех" if all(checks.values()) else "гипотеза не подтверждена"
    return out


# ---------------------------------------------------------------------------
# Фигуры
# ---------------------------------------------------------------------------

def _plot_arms(out_root: Path, figs: Path) -> None:
    for library in LIBRARIES:
        for win, wlabel in WINDOWS.items():
            arms = [a for a in (ANCHOR, "ic_blend", "lambdarank", "lightgbm_wf")
                    + WF_ARMS if daily_path(out_root, library, a, win)]
            if len(arms) < 2:
                continue
            fig, ax = plt.subplots(figsize=(8.4, 3.8))
            ax.grid(axis="y", alpha=0.7)
            ax.set_axisbelow(True)
            for arm in arms:
                net = daily_net(out_root, library, arm, win)
                eq = (1.0 + net).cumprod()
                ax.plot(eq.index, eq, color=ARM_COLORS.get(arm, MUT),
                        lw=1.9 if arm == ANCHOR else 1.2,
                        ls="-" if arm in WF_ARMS or arm == ANCHOR else "--",
                        label=f"{arm}: {eq.iloc[-1] - 1:+.1%}")
            bench = benchmarks(library, win, out_root)
            if bench is not None:
                for col, (label, c, ls) in BENCH_STYLE.items():
                    path = (1 + bench[col].fillna(0)).cumprod()
                    ax.plot(path.index, path, color=c, lw=1.0, ls=ls,
                            label=f"{label}: {path.iloc[-1] - 1:+.1%}")
            ax.axhline(1.0, color=MUT, lw=0.7)
            ax.set_ylabel("капитал, старт = 1")
            if win == "fit":
                ax.set_yscale("log")
                ax.set_ylabel("капитал, старт = 1 (лог)")
            note = " — ретроспективное расширение" if win in RETROSPECTIVE_WINDOWS else ""
            ax.set_title(f"{PRESENTATION_ID} / {library}, окно {win}: {wlabel}{note}, "
                         "книга B2 (k=3, drop=2, 3 бп)", fontsize=9, loc="left")
            ax.xaxis.set_major_formatter(mdates.DateFormatter(
                {"w202603": "%d.%m", "fit": "%Y"}.get(win, "%m.%y")))
            lo, hi = ax.get_ylim()
            ax.set_ylim(lo, lo * (hi / lo) ** 1.45 if ax.get_yscale() == "log"
                        else hi + (hi - lo) * 0.45)
            ax.legend(loc="upper left", frameon=False, fontsize=6.5, ncol=3,
                      columnspacing=1.2)
            for ext in ("pdf", "png"):
                fig.savefig(figs / f"fig_equity_{library}_{win}.{ext}")
            plt.close(fig)
            print(f"wrote fig_equity_{library}_{win}.pdf|png")


def _plot_differential(out_root: Path, figs: Path) -> None:
    """Накопленная разность дневных чистых доходностей против equal_rank_fit."""
    for library in LIBRARIES:
        for win, wlabel in WINDOWS.items():
            anchor_net = daily_net(out_root, library, ANCHOR, win)
            if anchor_net is None:
                continue
            series = {}
            for arm in WF_ARMS:
                net = daily_net(out_root, library, arm, win)
                if net is None:
                    continue
                joined = pd.concat([net, anchor_net], axis=1, join="inner").dropna()
                if joined.empty:
                    continue
                series[arm] = (joined.iloc[:, 0] - joined.iloc[:, 1]).cumsum()
            if not series:
                continue
            fig, ax = plt.subplots(figsize=(8.4, 3.4))
            ax.grid(axis="y", alpha=0.7)
            ax.set_axisbelow(True)
            for arm, cum in series.items():
                ax.plot(cum.index, cum, color=ARM_COLORS.get(arm, MUT), lw=1.3,
                        label=f"{arm}: {cum.iloc[-1]:+.1%} ({len(cum)} дн.)")
            ax.axhline(0.0, color=INK, lw=1.0)
            ax.set_ylabel("накопленная разность дневных net")
            note = " — ретроспективное расширение" if win in RETROSPECTIVE_WINDOWS else ""
            ax.set_title(f"{PRESENTATION_ID} / {library}: WF-руки минус {ANCHOR}, "
                         f"окно {win}: {wlabel}{note}", fontsize=9, loc="left")
            ax.xaxis.set_major_formatter(mdates.DateFormatter(
                {"w202603": "%d.%m", "fit": "%Y"}.get(win, "%m.%y")))
            ax.legend(loc="upper left", frameon=False, fontsize=7, ncol=2)
            for ext in ("pdf", "png"):
                fig.savefig(figs / f"fig_diff_{library}_{win}.{ext}")
            plt.close(fig)
            print(f"wrote fig_diff_{library}_{win}.pdf|png")


def _plot_dual_diagnostics(out_root: Path, figs: Path) -> None:
    """Вклад ног и перекрытие голов у dual-рук."""
    fields = ("long_excess_ann", "short_excess_ann", "raw_overlap_frac")
    recs = []
    for library in LIBRARIES:
        rows = load_wf(out_root, library)
        for arm in DUAL_WF_ARMS:
            row = rows.get(arm)
            if row is None:
                continue
            for win, card in row["windows"].items():
                if win in WINDOWS:
                    recs.append({"library": library, "arm": arm, "window": win,
                                 **{f: card.get(f, float("nan")) for f in fields},
                                 "realized_beta": card.get("realized_beta")})
    if not recs:
        return
    frame = pd.DataFrame(recs)
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.4))
    wins = [w for w in WINDOWS if w in set(frame.window)]
    x = np.arange(len(wins))
    for ax, field in zip(axes, fields):
        keys = [(lib, arm) for lib in LIBRARIES for arm in DUAL_WF_ARMS
                if not frame[(frame.library == lib) & (frame.arm == arm)].empty]
        width = 0.8 / max(len(keys), 1)
        for i, (lib, arm) in enumerate(keys):
            sub = frame[(frame.library == lib) & (frame.arm == arm)].set_index("window")
            vals = [sub.loc[w, field] if w in sub.index else np.nan for w in wins]
            ax.bar(x + i * width - 0.4 + width / 2, vals, width,
                   color=ARM_COLORS.get(arm, MUT),
                   alpha=1.0 if lib == "strong" else 0.55,
                   label=f"{lib}/{arm.replace('dual_catboost_yetirank_', '')}")
        ax.axhline(0.0, color=MUT, lw=0.7)
        ax.set_xticks(x)
        ax.set_xticklabels(wins, fontsize=7.5, rotation=20)
        ax.set_title(field, fontsize=9, loc="left")
        ax.grid(axis="y", alpha=0.7)
        ax.set_axisbelow(True)
    axes[0].legend(frameon=False, fontsize=6.5, loc="best")
    fig.suptitle(f"{PRESENTATION_ID}: вклад ног и перекрытие голов dual-рук",
                 fontsize=10, y=1.02)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(figs / f"fig_dual_diagnostics.{ext}")
    plt.close(fig)
    print("wrote fig_dual_diagnostics.pdf|png")
    frame.to_csv(figs.parent / "dual_diagnostics.csv", index=False,
                 float_format="%.6g")


# ---------------------------------------------------------------------------
# summary.md
# ---------------------------------------------------------------------------

def _f(value, spec: str) -> str:
    try:
        return format(float(value), spec) if value is not None and np.isfinite(
            float(value)) else "n/a"
    except (TypeError, ValueError):
        return "n/a"


def write_summary(out_root: Path, metrics: pd.DataFrame, paired: pd.DataFrame,
                  checks: list[dict], rule: dict) -> None:
    lines = [f"# {PRESENTATION_ID}: расширение гонки комбайнеров B2 k=3/n_drop=2", "",
             "Статические руки взяты из сохранённой гонки 19 августа "
             "(`experiments/holdout26_combiners/b2_k3n2[_strong]`) без пересчёта. "
             "Новые walk-forward руки посчитаны `scripts/exp30_extended_rankers.py` "
             "в скользящем контуре train-100 / tune-30 / OOS-30 шаг 30: каждый их "
             "прогноз вневыборочный, включая окно fit.", "",
             "Книга B2: бета-нейтральные хвосты, k=3 имени на ногу, drop-n=2, "
             "комиссия 3 бп за сторону, исполнение close t+1, панель "
             "`data/panel_holdout_202603_202607`.", "",
             "**Статус окон 2025+.** Отложенная выборка exp_22 была вскрыта раньше "
             "(`experiments/exp_22/test/UNLOCKED_ONCE.flag`), поэтому окна w202501 / "
             "w202601 / w202603 здесь это РЕТРОСПЕКТИВНОЕ РАСШИРЕНИЕ уже открытых "
             "данных, а не новый холдаут. Ни одно решение о модели по ним не "
             "принималось: подбор гиперпараметров живёт только на tune-30.", ""]

    bad = [c for c in checks if not c["ok"]]
    lines += ["## Сверка соглашений панели и дат", "",
              f"Проверок: {len(checks)}, расхождений: {len(bad)}."]
    if bad:
        lines += ["", "| набор | окно | рука | проверка | детали |",
                  "|---|---|---|---|---|"]
        lines += [f"| {c['library']} | {c['window']} | {c['arm']} | {c['check']} "
                  f"| {c['detail']} |" for c in bad]
    lines.append("")

    for library in LIBRARIES:
        lines += [f"## Набор {library}", ""]
        for win, wlabel in WINDOWS.items():
            sub = metrics[(metrics.library == library) & (metrics.window == win)]
            if sub.empty:
                continue
            note = (" (ретроспективное расширение)" if win in RETROSPECTIVE_WINDOWS
                    else "")
            lines += [f"### Окно {win}: {wlabel}{note}", ""]
            for source, title in (("wf", "Новые walk-forward руки"),
                                  ("static", "Статические руки гонки 19 августа"),
                                  ("benchmark", "Бенчмарки")):
                part = sub[sub.source == source]
                if part.empty:
                    continue
                lines += [f"**{title}**", "",
                          "| рука | net_pnl | cagr | sharpe | sortino | calmar | mdd "
                          "| оборот | дней |", "|---|---|---|---|---|---|---|---|---|"]
                for _, r in part.iterrows():
                    mark = " *(in-sample)*" if r["in_sample"] else ""
                    lines.append(
                        f"| {r['arm']}{mark} | {_f(r['net_pnl'], '+.1%')} "
                        f"| {_f(r['cagr'], '+.1%')} | {_f(r['sharpe'], '+.2f')} "
                        f"| {_f(r['sortino'], '+.2f')} | {_f(r['calmar'], '+.2f')} "
                        f"| {_f(r['max_drawdown'], '.1%')} "
                        f"| {_f(r['turnover_ann'], '.0f')} | {int(r['n_days'])} |")
                lines.append("")

    lines += ["## Парный moving-block bootstrap", "",
              f"Разность ДНЕВНЫХ чистых доходностей, блок {BLOCK_LEN} торговых дней, "
              f"{N_BOOT} выборок, доверительный интервал {CI:.0%}, сид "
              f"{BOOTSTRAP_SEED}. Даты выравниваются inner join, пропущенные дни не "
              "заполняются нулями, n_days показан явно.", ""]
    if not paired.empty:
        lines += ["| набор | окно | рука | против | дней | средняя разность "
                  "| нижняя 90% | верхняя 90% | P(средн.<=0) |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for _, r in paired.iterrows():
            mark = " **<-- первичное**" if r["primary"] else ""
            lines.append(
                f"| {r['library']} | {r['window']} | {r['arm']}{mark} "
                f"| {r['reference']} | {int(r['n_days'])} "
                f"| {_f(r['mean_daily_diff'], '+.5f')} | {_f(r['ci_low'], '+.5f')} "
                f"| {_f(r['ci_high'], '+.5f')} | {_f(r['p_le_zero'], '.3f')} |")
        lines.append("")

    lines += ["## Правило успеха (первичное сравнение)", "",
              f"`{PRIMARY['arm']}` против `{PRIMARY['vs']}`, набор "
              f"{PRIMARY['library']}, окно {PRIMARY['window']}.", ""]
    if rule.get("checks"):
        lines += ["| условие | выполнено |", "|---|---|"]
        lines += [f"| {k} | {'да' if v else 'нет'} |" for k, v in rule["checks"].items()]
        lines += ["", f"**Вердикт: {rule['verdict']}.**", ""]
        vals = rule.get("values", {})
        lines += ["Значения: "
                  + ", ".join(f"{k}={_f(v, '+.5g')}" for k, v in vals.items()), ""]
    else:
        lines += ["Данных для проверки недостаточно: нет одной из рук первичного "
                  "сравнения.", ""]

    (out_root / "summary.md").write_text("\n".join(lines))
    print("wrote summary.md")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="отчёт exp30_extended_rankers")
    ap.add_argument("--out", default=str(COMB_ROOT / PRESENTATION_ID),
                    help="корень исследования (он же корень отчёта)")
    args = ap.parse_args(argv)
    out_root = Path(args.out) if Path(args.out).is_absolute() else ROOT / args.out
    if not out_root.is_dir():
        raise SystemExit(f"нет каталога исследования {out_root}: сначала "
                         "scripts/exp30_extended_rankers.py")
    figs = out_root / "figs"
    figs.mkdir(parents=True, exist_ok=True)

    checks = check_conventions(out_root)
    bad = [c for c in checks if not c["ok"]]
    for c in bad:
        print(f"РАСХОЖДЕНИЕ {c['library']}/{c['window']}/{c['arm']}: "
              f"{c['check']} {c['detail']}")
    pd.DataFrame(checks).to_csv(out_root / "convention_checks.csv", index=False)

    metrics = metrics_table(out_root)
    if metrics.empty:
        raise SystemExit("нет ни одной карты: сначала посчитайте руки")
    metrics.to_csv(out_root / "metrics.csv", index=False, float_format="%.6g")
    print("wrote metrics.csv")

    paired = paired_table(out_root)
    paired.to_csv(out_root / "paired_bootstrap.csv", index=False, float_format="%.6g")
    print("wrote paired_bootstrap.csv")

    rule = success_rule(metrics, paired)
    (out_root / "success_rule.json").write_text(
        json.dumps(rule, indent=2, ensure_ascii=False, default=float))

    _plot_arms(out_root, figs)
    _plot_differential(out_root, figs)
    _plot_dual_diagnostics(out_root, figs)
    write_summary(out_root, metrics, paired, checks, rule)
    print(f"выход: {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
