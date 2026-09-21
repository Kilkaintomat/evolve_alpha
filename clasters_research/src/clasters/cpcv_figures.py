"""Figures and a summary for one CPCV run of the cluster-selection study.

Inputs:  artifacts/cpcv/<run-id>/ — path_metrics.csv, paths/*/*/P*/daily.parquet,
         groups.parquet, run_manifest.json, checks_report.json; optionally the identity
         control run artifacts/cpcv/<baseline-run-id>/ produced by cpcv_identity.
Outputs: artifacts/cpcv/<run-id>/figures/ — png+pdf figures, config_summary.csv,
         period_metrics.csv, summary.md, figures_manifest.json.
Contract: AGENT_PLAN.md §8 (benchmark always shown; equity lines chosen by RankIC,
          never by PNL) and the CPCV amendment. Nothing here selects a model: every
          figure shows the whole grid, or a subset fixed by a rule stated in its title.

Reading the figures. Every CPCV path is one full 2014–2024 out-of-sample history glued
from test groups of different splits, so a metric per path is a whole-history metric,
and the spread across the phi paths is the sampling spread of one configuration, not a
confidence interval (paths share fitted models and are dependent). Per-period metrics
cut each path at the eight group boundaries, so a period has phi values per configuration.

Usage (after `source clasters_research/env.sh`):
    python -m clasters.cpcv_figures --run-id cpcv_eq_01 --baseline-run-id cpcv_identity_01
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from . import grid, paths  # noqa: E402
from .cpcv_runner import read_json, run_root  # noqa: E402

# --- palette: dataviz reference palette; slots 1-3 validated for all pairs -----------
SERIES = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948")
INK, INK2, MUTED, GRIDLINE, SURFACE = "#0b0b0b", "#52514e", "#8b8a84", "#e4e3df", "#fcfcfb"
DIVERGING = LinearSegmentedColormap.from_list("red_gray_blue", ["#e34948", "#f0efec", "#2a78d6"])
SEQ_BLUE = LinearSegmentedColormap.from_list("blue", ["#cde2fb", "#3987e5", "#0d366b"])
SEQ_ORANGE = LinearSegmentedColormap.from_list("orange", ["#fdf1ea", "#eb6834", "#7a2e10"])

REPRESENTATIVES = ("medoid", "best_fit", "cluster_mean")
REP_LABEL = {"medoid": "медоид", "best_fit": "best_fit", "cluster_mean": "среднее кластера"}
REP_MARKER = {"medoid": "o", "best_fit": "s", "cluster_mean": "^"}
ALGO_LABEL = {"average": "average linkage", "spectral": "spectral", "kmeans": "k-means",
              "gmm": "GMM", "kmedoids": "k-medoids"}
COMBINER_LABEL = {"equal_rank": "equal_rank: равные веса", "ic_blend": "ic_blend: веса по ICIR"}
METRIC_LABEL = {"pnl": "накопленная доходность, доли капитала",
                "sharpe": "Sharpe, годовой",
                "max_drawdown": "максимальная просадка, доля",
                "mean_rankic": "средний дневной RankIC",
                "calmar": "Calmar"}
HIGHER_BETTER = {"pnl": True, "sharpe": True, "max_drawdown": False, "mean_rankic": True,
                 "calmar": True}
BASELINE_LABEL = "без кластеризации: все 263 фактора"
SUMMARY_METRICS = ("mean_rankic", "sharpe", "max_drawdown", "pnl", "calmar")

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9, "legend.fontsize": 9,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRIDLINE, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "legend.frameon": False,
})


# ---------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------

def annual_bars() -> float:
    from foundation.annualization import ANNUAL_BARS
    return float(ANNUAL_BARS)


def load_run(run_id: str) -> dict:
    root = run_root(run_id)
    manifest = read_json(root / "run_manifest.json")
    metrics_file = root / "path_metrics.csv"
    if not metrics_file.exists():
        raise FileNotFoundError(f"{run_id}: path_metrics.csv missing; run cpcv-report first")
    metrics = pd.read_csv(paths.guard_read(metrics_file))
    parsed = pd.DataFrame([grid.parse_config_id(c) for c in metrics.config_id])
    metrics = pd.concat([metrics, parsed], axis=1)
    for name in SUMMARY_METRICS:
        metrics[name] = pd.to_numeric(metrics[name], errors="coerce")
    groups = pd.read_parquet(paths.guard_read(root / "groups.parquet"))
    groups["begin"] = pd.to_datetime(groups["begin"])
    checks = read_json(root / "checks_report.json") if (root / "checks_report.json").exists() else {}
    return {"run_id": run_id, "root": root, "manifest": manifest, "metrics": metrics,
            "groups": groups, "checks": checks}


def load_baseline(run_id: str | None) -> dict | None:
    if not run_id:
        return None
    root = run_root(run_id)
    if not (root / "path_metrics.csv").exists():
        print(f"baseline {run_id}: no path_metrics.csv yet, figures go without the control")
        return None
    run = load_run(run_id)
    identity = run["metrics"][run["metrics"].algorithm == "identity"]
    if identity.empty:
        raise ValueError(f"baseline {run_id} has no identity__* cell")
    run["metrics"] = identity.reset_index(drop=True)
    return run


def daily_series(root: Path, config_id: str, combiner: str, path: int) -> pd.DataFrame:
    file = root / "paths" / config_id / combiner / f"P{path:05d}" / "daily.parquet"
    daily = pd.read_parquet(paths.guard_read(file))
    daily.index = pd.to_datetime(daily.index)
    return daily


# ---------------------------------------------------------------------------
# per-period metrics: cut every path at the eight group boundaries
# ---------------------------------------------------------------------------

def period_rows(daily: pd.DataFrame, groups: pd.DataFrame, bars_per_year: float) -> list[dict]:
    membership = groups.set_index("begin")["group"].reindex(daily.index)
    if membership.isna().any():
        raise ValueError("daily dates outside the group calendar")
    rows = []
    for group, part in daily.groupby(membership.astype(int)):
        net = part["net"].astype(float)
        equity = (1 + net).cumprod()
        peak = equity.cummax().clip(lower=1.0)
        drawdown = 1 - equity / peak
        vol = float(net.std(ddof=1))
        n = len(net)
        rows.append({
            "group": int(group),
            "start": part.index.min().date().isoformat(),
            "end": part.index.max().date().isoformat(),
            "n_days": n,
            "sharpe": float(net.mean() / vol * math.sqrt(bars_per_year)) if vol > 1e-12 else float("nan"),
            "max_drawdown": float(drawdown.max()),
            "ann_return": float(equity.iloc[-1] ** (bars_per_year / n) - 1) if equity.iloc[-1] > 0 else float("nan"),
            "pnl": float(equity.iloc[-1] - 1),
            "mean_rankic": float(part["rankic"].mean()),
        })
    return rows


def period_table(run: dict, bars_per_year: float, *, progress=print) -> pd.DataFrame:
    rows = []
    metrics = run["metrics"]
    for i, r in enumerate(metrics.itertuples(index=False), 1):
        daily = daily_series(run["root"], r.config_id, r.combiner, int(r.path))
        for row in period_rows(daily, run["groups"], bars_per_year):
            rows.append(dict(config_id=r.config_id, combiner=r.combiner, path=int(r.path),
                             algorithm=r.algorithm, representative=r.representative, k=int(r.k), **row))
        if i % 100 == 0:
            progress(f"periods: {i}/{len(metrics)} paths")
    return pd.DataFrame(rows)


def period_labels(groups: pd.DataFrame) -> dict[int, str]:
    span = groups.groupby("group")["begin"].agg(["min", "max"])
    return {int(g): f"П{g + 1}: {row['min'].strftime('%Y-%m')} … {row['max'].strftime('%Y-%m')}"
            for g, row in span.iterrows()}


# ---------------------------------------------------------------------------
# tables
# ---------------------------------------------------------------------------

def config_summary(metrics: pd.DataFrame, baseline: pd.DataFrame | None) -> pd.DataFrame:
    rows = []
    for (config_id, combiner), part in metrics.groupby(["config_id", "combiner"], sort=True):
        first = part.iloc[0]
        row = {"config_id": config_id, "combiner": combiner, "algorithm": first.algorithm,
               "representative": first.representative, "k": int(first.k), "n_paths": len(part)}
        for name in SUMMARY_METRICS:
            values = part[name].dropna()
            row[f"{name}_median"] = values.median() if len(values) else np.nan
            row[f"{name}_min"] = values.min() if len(values) else np.nan
            row[f"{name}_max"] = values.max() if len(values) else np.nan
        if baseline is not None and combiner in set(baseline.combiner):
            b = baseline[baseline.combiner == combiner].set_index("path")
            p = part.set_index("path")
            common = p.index.intersection(b.index)
            row["n_paths_vs_baseline"] = len(common)
            row["paths_sharpe_above_baseline"] = int((p.loc[common, "sharpe"] > b.loc[common, "sharpe"]).sum())
            row["paths_maxdd_below_baseline"] = int((p.loc[common, "max_drawdown"] < b.loc[common, "max_drawdown"]).sum())
            row["paths_rankic_above_baseline"] = int((p.loc[common, "mean_rankic"] > b.loc[common, "mean_rankic"]).sum())
            row["paths_pnl_above_baseline"] = int((p.loc[common, "pnl"] > b.loc[common, "pnl"]).sum())
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# figure helpers
# ---------------------------------------------------------------------------

def _save(fig, out: Path, stem: str) -> list[Path]:
    files = []
    for suffix in ("png", "pdf"):
        target = paths.guard_write(out / f"{stem}.{suffix}")
        fig.savefig(target, dpi=150 if suffix == "png" else None, bbox_inches="tight")
        files.append(target)
    plt.close(fig)
    return files


def _legend_below(fig, handles: list, ncol: int) -> None:
    """One figure-level legend under the axes, offset by inches so short figures do not overlap it."""
    fig.legend(handles=handles, loc="lower center", ncol=ncol,
               bbox_to_anchor=(0.5, -0.5 / fig.get_figheight()))


def _baseline_values(baseline: dict | None, combiner: str, metric: str) -> pd.Series | None:
    if baseline is None:
        return None
    part = baseline["metrics"][baseline["metrics"].combiner == combiner]
    if part.empty:
        return None
    return part[metric].dropna()


def _range_band(ax, x, values: pd.Series, color: str, label: str | None = None) -> None:
    """Median line plus a min–max band across paths (a spread, not an interval)."""
    ax.fill_between(x, values["min"], values["max"], color=color, alpha=0.13, linewidth=0)
    ax.plot(x, values["median"], color=color, lw=1.8, marker="o", ms=4.5, label=label)


def _baseline_marks(ax, values: pd.Series | None, x_position: float) -> None:
    if values is None or values.empty:
        return
    median = float(values.median())
    ax.axhline(median, color=INK, lw=1.1, ls=(0, (4, 3)), zorder=1)
    ax.errorbar([x_position], [median],
                yerr=[[median - float(values.min())], [float(values.max()) - median]],
                fmt="D", color=INK, ms=5, capsize=3, lw=1.1, zorder=3)


def _k_axis(ax, k_grid: list[int], with_baseline: bool) -> float:
    x = list(range(len(k_grid)))
    labels = [str(k) for k in k_grid]
    x_baseline = len(k_grid) + 0.5
    if with_baseline:
        x.append(x_baseline)
        labels.append("все\n263")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.5, (x_baseline if with_baseline else len(k_grid) - 1) + 0.5)
    ax.tick_params(axis="x", length=0)
    return x_baseline


# ---------------------------------------------------------------------------
# figures
# ---------------------------------------------------------------------------

def fig_k_curves(run: dict, baseline: dict | None, combiner: str, algorithms: list[str],
                 k_grid: list[int], metric_rows: tuple[str, ...], out: Path, stem: str) -> list[Path]:
    """Metric against K, one column per algorithm, one line per representative."""
    metrics = run["metrics"][run["metrics"].combiner == combiner]
    n_rows, n_cols = len(metric_rows), len(algorithms)
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(4.0 * n_cols, 3.1 * n_rows), dpi=150,
                             sharey="row", squeeze=False, constrained_layout=True)
    x = np.arange(len(k_grid))
    for i, metric in enumerate(metric_rows):
        base_values = _baseline_values(baseline, combiner, metric)
        for j, algorithm in enumerate(algorithms):
            ax = axes[i][j]
            sub = metrics[metrics.algorithm == algorithm]
            for r, rep in enumerate(REPRESENTATIVES):
                agg = (sub[sub.representative == rep].groupby("k")[metric]
                       .agg(["median", "min", "max"]).reindex(k_grid))
                _range_band(ax, x, agg, SERIES[r], REP_LABEL[rep])
            x_baseline = _k_axis(ax, k_grid, base_values is not None)
            _baseline_marks(ax, base_values, x_baseline)
            if i == 0:
                ax.set_title(ALGO_LABEL.get(algorithm, algorithm))
            if j == 0:
                ax.set_ylabel(METRIC_LABEL[metric])
            if i == n_rows - 1:
                ax.set_xlabel("K: число кластеров = число входов композита")
    handles = [Line2D([], [], color=SERIES[r], lw=1.8, marker="o", ms=4.5, label=REP_LABEL[rep])
               for r, rep in enumerate(REPRESENTATIVES)]
    if baseline is not None:
        handles.append(Line2D([], [], color=INK, lw=1.1, ls=(0, (4, 3)), marker="D", ms=5,
                              label=BASELINE_LABEL))
    _legend_below(fig, handles, len(handles))
    m = run["manifest"]
    fig.suptitle(f"CPCV {m['config']['cpcv']['start'][:4]}–{m['config']['cpcv']['end'][:4]}, "
                 f"{COMBINER_LABEL.get(combiner, combiner)}: линия — медиана по {m['phi']} путям, "
                 f"полоса — размах min…max (это разброс, не доверительный интервал)", fontsize=10)
    return _save(fig, out, stem)


def fig_periods(period: pd.DataFrame, base_period: pd.DataFrame | None, combiner: str,
                algorithms: list[str], k_grid: list[int], labels: dict[int, str], metric: str,
                out: Path, stem: str) -> list[Path]:
    """Metric against K inside each of the eight periods; rows = representatives."""
    sub = period[period.combiner == combiner]
    groups_ = sorted(labels)
    n_rows, n_cols = len(REPRESENTATIVES), len(groups_)
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(2.9 * n_cols, 2.9 * n_rows), dpi=150,
                             sharey=True, squeeze=False, constrained_layout=True)
    x = np.arange(len(k_grid))
    base_by_group = None
    if base_period is not None:
        b = base_period[base_period.combiner == combiner]
        base_by_group = b.groupby("group")[metric] if not b.empty else None
    for i, rep in enumerate(REPRESENTATIVES):
        for j, group in enumerate(groups_):
            ax = axes[i][j]
            cell = sub[(sub.representative == rep) & (sub.group == group)]
            for a, algorithm in enumerate(algorithms):
                agg = (cell[cell.algorithm == algorithm].groupby("k")[metric]
                       .agg(["median", "min", "max"]).reindex(k_grid))
                _range_band(ax, x, agg, SERIES[a], ALGO_LABEL.get(algorithm, algorithm))
            base_values = base_by_group.get_group(group) if base_by_group is not None and group in base_by_group.groups else None
            x_baseline = _k_axis(ax, k_grid, base_values is not None)
            _baseline_marks(ax, base_values, x_baseline)
            if i == 0:
                ax.set_title(labels[group], fontsize=9)
            if j == 0:
                ax.set_ylabel(f"{REP_LABEL[rep]}\n{METRIC_LABEL[metric]}")
            if i == n_rows - 1:
                ax.set_xlabel("K")
            ax.tick_params(labelsize=8)
    handles = [Line2D([], [], color=SERIES[a], lw=1.8, marker="o", ms=4.5,
                      label=ALGO_LABEL.get(algorithm, algorithm)) for a, algorithm in enumerate(algorithms)]
    if base_by_group is not None:
        handles.append(Line2D([], [], color=INK, lw=1.1, ls=(0, (4, 3)), marker="D", ms=5,
                              label=BASELINE_LABEL))
    _legend_below(fig, handles, len(handles))
    fig.suptitle(f"{METRIC_LABEL[metric]} по периодам, {COMBINER_LABEL.get(combiner, combiner)}: "
                 "каждая панель — один период, срезанный из всех путей; медиана и размах по путям",
                 fontsize=10)
    return _save(fig, out, stem)


def fig_period_heatmap(period: pd.DataFrame, base_period: pd.DataFrame | None, combiner: str,
                       k_grid: list[int], labels: dict[int, str], out: Path, stem: str) -> list[Path]:
    """K x period, averaged over algorithms, representatives and paths; values printed."""
    sub = period[period.combiner == combiner]
    groups_ = sorted(labels)
    specs = [("sharpe", DIVERGING, True), ("max_drawdown", SEQ_ORANGE, False),
             ("mean_rankic", SEQ_BLUE, False)]
    fig, axes = plt.subplots(1, len(specs), figsize=(5.6 * len(specs), 0.45 * (len(k_grid) + 2) + 2.0),
                             dpi=150, constrained_layout=True)
    span = None
    for ax, (metric, cmap, diverging) in zip(axes, specs):
        table = sub.groupby(["k", "group"])[metric].mean().unstack("group").reindex(index=k_grid, columns=groups_)
        row_labels = [f"K={k}" for k in k_grid]
        if base_period is not None:
            b = base_period[base_period.combiner == combiner]
            if not b.empty:
                base_row = b.groupby("group")[metric].mean().reindex(groups_)
                table = pd.concat([base_row.to_frame("все 263").T, table])
                row_labels = ["все 263"] + row_labels
        values = table.to_numpy(dtype=float)
        if diverging:
            limit = float(np.nanmax(np.abs(values))) or 1.0
            norm = TwoSlopeNorm(vmin=-limit, vcenter=0.0, vmax=limit)
        else:
            norm = None
        ax.imshow(values, cmap=cmap, norm=norm, aspect="auto")
        ax.set_xticks(range(len(groups_)))
        ax.set_xticklabels([labels[g].replace(": ", "\n").replace(" … ", "\n") for g in groups_], fontsize=7)
        ax.set_yticks(range(len(row_labels)))
        ax.set_yticklabels(row_labels)
        ax.grid(False)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
        fmt = "{:.2f}" if metric != "mean_rankic" else "{:.3f}"
        top = float(np.nanmax(values)) if not diverging else None
        bottom = float(np.nanmin(values)) if not diverging else None
        for r in range(values.shape[0]):
            for c in range(values.shape[1]):
                v = values[r, c]
                if np.isfinite(v):
                    if diverging:
                        dark_text = abs(v) < 0.6 * limit
                    else:
                        dark_text = (v - bottom) < 0.6 * ((top - bottom) or 1.0)
                    ax.text(c, r, fmt.format(v), ha="center", va="center", fontsize=7,
                            color=INK if dark_text else SURFACE)
        if base_period is not None and row_labels and row_labels[0] == "все 263":
            ax.axhline(0.5, color=INK, lw=0.8)
        direction = "выше — лучше" if HIGHER_BETTER[metric] else "ниже — лучше"
        ax.set_title(f"{METRIC_LABEL[metric]} ({direction})", fontsize=9)
    fig.suptitle(f"Зависит ли лучшее K от периода? {COMBINER_LABEL.get(combiner, combiner)}; "
                 "в клетке — среднее по алгоритмам, представителям и путям", fontsize=10)
    return _save(fig, out, stem)


def top_by_rankic(metrics: pd.DataFrame, combiner: str, n: int = 5) -> list[str]:
    """Rule fixed by the plan (§8.5): equity lines are chosen by RankIC, never by PNL."""
    sub = metrics[metrics.combiner == combiner]
    ranked = sub.groupby("config_id")["mean_rankic"].median().sort_values(ascending=False)
    return list(ranked.index[:n])


def fig_equity(run: dict, baseline: dict | None, combiner: str, labels: dict[int, str],
               out: Path, stem: str) -> tuple[list[Path], list[str]]:
    chosen = top_by_rankic(run["metrics"], combiner)
    fig, (ax_eq, ax_dd) = plt.subplots(2, 1, figsize=(13, 7.6), dpi=150, sharex=True,
                                        gridspec_kw={"height_ratios": [2.2, 1]}, constrained_layout=True)
    handles = []

    def draw(root: Path, config_id: str, color: str, label: str, ls="-"):
        part = run["metrics"] if root == run["root"] else baseline["metrics"]
        part = part[(part.config_id == config_id) & (part.combiner == combiner)]
        equities, drawdowns = [], []
        for p in sorted(part.path.astype(int)):
            daily = daily_series(root, config_id, combiner, p)
            equities.append(daily["equity"].rename(p))
            drawdowns.append(daily["drawdown"].rename(p))
            ax_eq.plot(daily.index, daily["equity"], color=color, lw=0.6, alpha=0.28, ls=ls)
        equity = pd.concat(equities, axis=1).median(axis=1)
        drawdown = pd.concat(drawdowns, axis=1).median(axis=1)
        ax_eq.plot(equity.index, equity, color=color, lw=2.0, ls=ls)
        ax_dd.plot(drawdown.index, -drawdown, color=color, lw=1.4, ls=ls)
        handles.append(Line2D([], [], color=color, lw=2.0, ls=ls, label=label))

    for i, config_id in enumerate(chosen):
        c = grid.parse_config_id(config_id)
        draw(run["root"], config_id, SERIES[i],
             f"{ALGO_LABEL.get(c['algorithm'], c['algorithm'])}, {REP_LABEL.get(c['representative'], c['representative'])}, K={c['k']}")
    if baseline is not None and combiner in set(baseline["metrics"].combiner):
        draw(baseline["root"], baseline["metrics"].config_id.iloc[0], INK, BASELINE_LABEL, ls=(0, (4, 3)))

    span = run["groups"].groupby("group")["begin"].agg(["min", "max"])
    for g, row in span.iterrows():
        for ax in (ax_eq, ax_dd):
            ax.axvline(row["min"], color=GRIDLINE, lw=0.8)
        ax_eq.text(row["min"] + (row["max"] - row["min"]) / 2, 0.985, f"П{g + 1}", ha="center",
                   va="top", transform=ax_eq.get_xaxis_transform(), color=MUTED, fontsize=8)
    ax_eq.set_ylabel("капитал, старт = 1 (сеть B2 после комиссий)")
    ax_dd.set_ylabel("просадка от пика")
    ax_dd.set_ylim(top=0)
    _legend_below(fig, handles, 3)
    m = run["manifest"]
    fig.suptitle(f"Кривые капитала на CPCV-путях, {COMBINER_LABEL.get(combiner, combiner)}: "
                 f"топ-5 конфигураций по медианному RankIC (правило плана §8.5, не по PNL); "
                 f"тонкие линии — {m['phi']} путей, жирная — их поточечная медиана", fontsize=10)
    files = _save(fig, out, stem)
    return files, chosen


def fig_weighting(summary: pd.DataFrame, baseline_summary: pd.DataFrame | None, algorithms: list[str],
                  out: Path, stem: str) -> list[Path]:
    """Learned ICIR weights against equal weights, config by config (same paths)."""
    left = summary[summary.combiner == "equal_rank"].set_index("config_id")
    right = summary[summary.combiner == "ic_blend"].set_index("config_id")
    common = left.index.intersection(right.index)
    specs = ("sharpe", "max_drawdown", "mean_rankic")
    fig, axes = plt.subplots(1, len(specs), figsize=(4.6 * len(specs), 4.4), dpi=150, constrained_layout=True)
    for ax, metric in zip(axes, specs):
        col = f"{metric}_median"
        xs, ys = left.loc[common, col], right.loc[common, col]
        for a, algorithm in enumerate(algorithms):
            for rep in REPRESENTATIVES:
                mask = (left.loc[common, "algorithm"] == algorithm) & (left.loc[common, "representative"] == rep)
                ax.scatter(xs[mask], ys[mask], s=34, color=SERIES[a], marker=REP_MARKER[rep],
                           edgecolors=SURFACE, linewidths=0.8, zorder=3)
        if baseline_summary is not None:
            b_left = baseline_summary[baseline_summary.combiner == "equal_rank"]
            b_right = baseline_summary[baseline_summary.combiner == "ic_blend"]
            if not b_left.empty and not b_right.empty:
                ax.scatter(b_left[col].iloc[0], b_right[col].iloc[0], s=60, color=INK, marker="D", zorder=4)
        lo = float(min(xs.min(), ys.min())); hi = float(max(xs.max(), ys.max()))
        pad = 0.05 * (hi - lo or 1.0)
        ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], color=MUTED, lw=1.0, ls=(0, (4, 3)), zorder=1)
        ax.set_xlim(lo - pad, hi + pad); ax.set_ylim(lo - pad, hi + pad)
        ax.set_xlabel(f"equal_rank: медиана по путям")
        ax.set_ylabel(f"ic_blend: медиана по путям")
        ax.set_title(METRIC_LABEL[metric] + (", ниже диагонали — ic_blend лучше" if not HIGHER_BETTER[metric]
                                             else ", выше диагонали — ic_blend лучше"), fontsize=9)
        ax.grid(True, axis="both")
    handles = [Line2D([], [], color=SERIES[a], marker="o", ls="", ms=6, label=ALGO_LABEL.get(al, al))
               for a, al in enumerate(algorithms)]
    handles += [Line2D([], [], color=INK2, marker=REP_MARKER[rep], ls="", ms=6, label=REP_LABEL[rep])
                for rep in REPRESENTATIVES]
    if baseline_summary is not None:
        handles.append(Line2D([], [], color=INK, marker="D", ls="", ms=6, label=BASELINE_LABEL))
    _legend_below(fig, handles, len(handles))
    fig.suptitle("Взвешивание: обучаемые веса ICIR против равных, одна точка — одна конфигурация "
                 "на одних и тех же путях", fontsize=10)
    return _save(fig, out, stem)


# ---------------------------------------------------------------------------
# summary text
# ---------------------------------------------------------------------------

def _fmt(value, digits=2) -> str:
    return "—" if value is None or (isinstance(value, float) and not np.isfinite(value)) else f"{value:.{digits}f}"


def write_summary(run: dict, baseline: dict | None, summary: pd.DataFrame, period: pd.DataFrame,
                  base_period: pd.DataFrame | None, labels: dict[int, str], k_grid: list[int],
                  chosen: dict[str, list[str]], out: Path, files: list[Path], bars_per_year: float) -> Path:
    m = run["manifest"]
    cp = m["config"]["cpcv"]
    combiners = list(dict.fromkeys(run["metrics"].combiner))
    lines = [f"# CPCV `{run['run_id']}`: сводка для графиков", ""]
    lines += [f"Сгенерировано {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} модулем "
              f"`clasters.cpcv_figures`; baseline: `{baseline['run_id'] if baseline else 'нет'}`.", ""]
    lines += ["## Что это за оценка", "",
              f"- Геометрия: N={m['n']} групп, k={m['k']} тестовых, {m['splits']} разбиений, "
              f"φ={m['phi']} путей, embargo {m['embargo_bars']} бара, горизонт {m['label_horizon_bars']} бара, "
              f"{cp['start']} … {cp['end']}.",
              "- Один путь — полная история 2014–2024 вне выборки, склеенная из тестовых групп разных разбиений. "
              "Пути делят обученные модели и зависимы: размах по путям — разброс, не доверительный интервал.",
              "- Это сценарная OOS-оценка, не исполняемый walk-forward: модель для периода П1 обучена на данных после него.",
              f"- Годовые метрики считаны с {bars_per_year:g} барами в году; книга B2 после комиссий.",
              f"- Предупреждение самого прогона: **{m.get('library_selection_warning', '')}**. "
              "Библиотека из 263 факторов отобрана на 2023–2024, поэтому абсолютные значения на путях, "
              "задевающих П7–П8, завышены отбором; сравнение конфигураций между собой этим не искажено, "
              "потому что все они видят одну библиотеку.", ""]
    lines += ["## Периоды", "", "| период | даты | торговых дней |", "|---|---|---|"]
    span = run["groups"].groupby("group")["begin"].agg(["min", "max", "count"])
    for g, row in span.iterrows():
        lines.append(f"| П{g + 1} | {row['min'].date()} … {row['max'].date()} | {int(row['count'])} |")
    lines.append("")
    for combiner in combiners:
        s = summary[summary.combiner == combiner]
        lines += [f"## {COMBINER_LABEL.get(combiner, combiner)}", ""]
        if baseline is not None and combiner in set(baseline["metrics"].combiner):
            b = baseline["metrics"][baseline["metrics"].combiner == combiner]
            lines += [f"Baseline без кластеризации (все 263 фактора, {combiner}), медиана по путям и размах:", "",
                      "| метрика | медиана | min | max |", "|---|---|---|---|"]
            for metric in SUMMARY_METRICS:
                v = b[metric].dropna()
                lines.append(f"| {METRIC_LABEL[metric]} | {_fmt(v.median(), 3)} | {_fmt(v.min(), 3)} | {_fmt(v.max(), 3)} |")
            lines.append("")
            spread = float(b["sharpe"].max() - b["sharpe"].min())
            if combiner == "equal_rank" and spread < 0.05:
                lines += ["Размах baseline по путям почти нулевой, и это не ошибка: equal_rank без кластеризации "
                          "берёт из обучающей выборки только знаки факторов, а знаки в разных разбиениях одинаковые, "
                          "поэтому все пути дают один и тот же композит.", ""]
            both = s[(s.paths_sharpe_above_baseline >= 6) & (s.paths_maxdd_below_baseline >= 6)]
            lines += [f"Конфигураций, которые бьют baseline и по Sharpe, и по просадке не менее чем на 6 путях из 7: "
                      f"**{len(both)} из {len(s)}**."]
            if len(both):
                lines += ["", "| config | Sharpe медиана | просадка медиана | RankIC медиана | путей лучше по Sharpe | по просадке |",
                          "|---|---|---|---|---|---|"]
                for r in both.sort_values("sharpe_median", ascending=False).itertuples():
                    lines.append(f"| `{r.config_id}` | {_fmt(r.sharpe_median)} | {_fmt(r.max_drawdown_median)} | "
                                 f"{_fmt(r.mean_rankic_median, 4)} | {r.paths_sharpe_above_baseline}/{r.n_paths_vs_baseline} | "
                                 f"{r.paths_maxdd_below_baseline}/{r.n_paths_vs_baseline} |")
            lines.append("")
            worse = s[(s.paths_sharpe_above_baseline <= 1)]
            lines += [f"Конфигураций, которые проигрывают baseline по Sharpe на 6+ путях: **{len(worse)} из {len(s)}** "
                      f"(из них с K≤15: {int((worse.k <= 15).sum())}).", ""]
        lines += ["Лучшая клетка по медианному Sharpe в каждом представителе (описание, не выбор модели):", "",
                  "| представитель | config | Sharpe | просадка | RankIC | PNL |", "|---|---|---|---|---|---|"]
        for rep in REPRESENTATIVES:
            part = s[s.representative == rep]
            if part.empty:
                continue
            r = part.sort_values("sharpe_median", ascending=False).iloc[0]
            lines.append(f"| {REP_LABEL[rep]} | `{r.config_id}` | {_fmt(r.sharpe_median)} | {_fmt(r.max_drawdown_median)} | "
                         f"{_fmt(r.mean_rankic_median, 4)} | {_fmt(r.pnl_median)} |")
        lines.append("")
        by_k = s.groupby("k")[["sharpe_median", "max_drawdown_median", "mean_rankic_median"]].median().reindex(k_grid)
        lines += ["Медиана по всем 12 клеткам каждого K (4 алгоритма × 3 представителя):", "",
                  "| K | Sharpe | просадка | RankIC |", "|---|---|---|---|"]
        for k, row in by_k.iterrows():
            lines.append(f"| {k} | {_fmt(row.sharpe_median)} | {_fmt(row.max_drawdown_median)} | {_fmt(row.mean_rankic_median, 4)} |")
        lines.append("")
        p = period[period.combiner == combiner]
        sharpe_by_k = p.groupby(["group", "k"])["sharpe"].mean().unstack("k").reindex(columns=k_grid)
        dd_by_k = p.groupby(["group", "k"])["max_drawdown"].mean().unstack("k").reindex(columns=k_grid)
        lines += ["Лучшее K в каждом периоде (среднее по алгоритмам, представителям и путям) и цена ошибки в K:", "",
                  "| период | K по Sharpe | Sharpe: лучшее K … худшее K | K по просадке | просадка: лучшее … худшее | baseline Sharpe | baseline просадка |",
                  "|---|---|---|---|---|---|---|"]
        for g in sorted(labels):
            bs = bd = None
            if base_period is not None:
                bp = base_period[(base_period.combiner == combiner) & (base_period.group == g)]
                if not bp.empty:
                    bs, bd = bp.sharpe.mean(), bp.max_drawdown.mean()
            s_row, d_row = sharpe_by_k.loc[g], dd_by_k.loc[g]
            lines.append(f"| {labels[g]} | {s_row.idxmax()} | {_fmt(s_row.max())} … {_fmt(s_row.min())} | "
                         f"{d_row.idxmin()} | {_fmt(d_row.min())} … {_fmt(d_row.max())} | {_fmt(bs)} | {_fmt(bd)} |")
        lines.append("")
        lines += [f"Кривые капитала (топ-5 по медианному RankIC, правило §8.5): " +
                  ", ".join(f"`{c}`" for c in chosen.get(combiner, [])), ""]
    lines += ["## Файлы", ""] + [f"- `{f.name}`" for f in files] + [""]
    target = paths.guard_write(out / "summary.md")
    paths.atomic_write_text(target, "\n".join(lines))
    return target


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------

def build(run_id: str, baseline_run_id: str | None, *, progress=print) -> Path:
    run = load_run(run_id)
    baseline = load_baseline(baseline_run_id)
    out = paths.ensure_dir(run["root"] / "figures")
    bars = annual_bars()
    metrics = run["metrics"]
    combiners = list(dict.fromkeys(metrics.combiner))
    algorithms = [a for a in ("average", "spectral", "kmeans", "gmm", "kmedoids") if a in set(metrics.algorithm)]
    k_grid = sorted(set(metrics.k))
    labels = period_labels(run["groups"])

    progress("period metrics: main run")
    period = period_table(run, bars, progress=progress)
    base_period = None
    if baseline is not None:
        progress("period metrics: baseline")
        base_period = period_table(baseline, bars, progress=progress)
    summary = config_summary(metrics, baseline["metrics"] if baseline else None)
    baseline_summary = config_summary(baseline["metrics"], None) if baseline else None

    paths.atomic_write_text(out / "config_summary.csv", summary.to_csv(index=False, float_format="%.6g"))
    period_out = pd.concat([period, base_period]) if base_period is not None else period
    paths.atomic_write_text(out / "period_metrics.csv", period_out.to_csv(index=False, float_format="%.6g"))
    if baseline_summary is not None:
        paths.atomic_write_text(out / "baseline_summary.csv", baseline_summary.to_csv(index=False, float_format="%.6g"))

    files: list[Path] = []
    chosen: dict[str, list[str]] = {}
    for combiner in combiners:
        progress(f"figures: {combiner}")
        files += fig_k_curves(run, baseline, combiner, algorithms, k_grid, ("pnl", "sharpe", "max_drawdown"),
                              out, f"fig01_k_return_risk__{combiner}")
        files += fig_k_curves(run, baseline, combiner, algorithms, k_grid, ("mean_rankic",),
                              out, f"fig02_k_rankic__{combiner}")
        files += fig_periods(period, base_period, combiner, algorithms, k_grid, labels, "sharpe",
                             out, f"fig03_periods_sharpe__{combiner}")
        files += fig_periods(period, base_period, combiner, algorithms, k_grid, labels, "max_drawdown",
                             out, f"fig04_periods_maxdd__{combiner}")
        files += fig_period_heatmap(period, base_period, combiner, k_grid, labels,
                                    out, f"fig05_period_heatmap__{combiner}")
        eq_files, chosen[combiner] = fig_equity(run, baseline, combiner, labels, out, f"fig06_equity__{combiner}")
        files += eq_files
    if {"equal_rank", "ic_blend"} <= set(combiners):
        progress("figures: weighting")
        files += fig_weighting(summary, baseline_summary, algorithms, out, "fig07_weighting")

    summary_file = write_summary(run, baseline, summary, period, base_period, labels, k_grid, chosen,
                                 out, files, bars)
    manifest = {
        "run_id": run_id, "run_fingerprint": run["manifest"]["fingerprint"],
        "baseline_run_id": baseline["run_id"] if baseline else None,
        "baseline_fingerprint": baseline["manifest"]["fingerprint"] if baseline else None,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "annual_bars": bars, "combiners": combiners, "algorithms": algorithms, "k_grid": k_grid,
        "equity_lines_by_rankic": chosen,
        "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "files": {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                  for f in sorted(files + [summary_file, out / "config_summary.csv", out / "period_metrics.csv"])},
    }
    paths.atomic_write_text(out / "figures_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    progress(f"done: {out}")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--baseline-run-id", default=None,
                        help="identity control run from clasters.cpcv_identity (optional)")
    args = parser.parse_args(argv)
    build(args.run_id, args.baseline_run_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
