#!/usr/bin/env python
"""Report for the factor-level CatBoost/YetiRank combiner experiment.

Reads the parity walk-forward artifacts produced by ``series_combiners_wf.py`` and
writes presentation-ready tables and figures.  All arms use the same experiment
library, target, windows and portfolio simulator; only the factor combiner changes.

Output: ``experiments/catboost_factor_combiner/``.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "experiments" / "comparison_e3" / "combiners_wf"
OUT = ROOT / "experiments" / "catboost_factor_combiner"
FIGS = OUT / "figs"

EXPS = (22, 23, 24)
ARMS = ("equal_rank", "ic_blend", "lightgbm", "lambdarank", "catboost")
LABEL = {"equal_rank": "EqualRank", "ic_blend": "ICBlend",
         "lightgbm": "LightGBM", "lambdarank": "LambdaRank",
         "catboost": "CatBoost YetiRank"}
COLOR = {"equal_rank": "#20242B", "ic_blend": "#2F6DA3",
         "lightgbm": "#6B3FA0", "lambdarank": "#3A8F8A",
         "catboost": "#D65F32"}
FIT = {22: "F2 IC", 23: "F3 ICIR", 24: "F4 recency-ICIR"}
B1_METRICS = ("net_pnl", "cagr", "calmar", "sharpe", "sortino", "max_drawdown")
B2_METRICS = ("net_pnl", "sharpe", "max_drawdown", "turnover_ann")

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.28, "grid.linewidth": 0.6,
})


def _result(exp: int, arm: str) -> dict | None:
    path = BASE / f"exp_{exp}" / f"{arm}.json"
    return json.loads(path.read_text()) if path.is_file() else None


def _equity(exp: int, arm: str, part: str, book: str) -> pd.Series | None:
    suffix = "[close]" if book == "b1" else "[B2]"
    path = BASE / f"exp_{exp}" / f"daily_{arm}_{part}{suffix}.csv"
    if not path.is_file():
        return None
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    if "equity" in df:
        eq = pd.to_numeric(df["equity"], errors="coerce").dropna()
    elif "ret" in df:
        eq = (1.0 + pd.to_numeric(df["ret"], errors="coerce").fillna(0.0)).cumprod()
    elif "net" in df:
        eq = (1.0 + pd.to_numeric(df["net"], errors="coerce").fillna(0.0)).cumprod()
    else:
        return None
    return eq / eq.iloc[0] if len(eq) else None


def metric_frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    b1_rows, b2_rows = [], []
    for exp in EXPS:
        for arm in ARMS:
            row = _result(exp, arm)
            if row is None:
                continue
            for part in ("val", "test"):
                common = {"exp": exp, "fitness": FIT[exp], "partition": part,
                          "arm": arm, "label": LABEL[arm]}
                b1 = row[f"{part}_b1"]
                b2 = row[f"{part}_b2"]
                b1_rows.append(common | {k: b1.get(k, np.nan) for k in B1_METRICS})
                b2_rows.append(common | {k: b2.get(k, np.nan) for k in B2_METRICS})
    return pd.DataFrame(b1_rows), pd.DataFrame(b2_rows)


def _fmt_table(df: pd.DataFrame, metrics: tuple[str, ...]) -> str:
    header = ["метод"] + list(metrics)
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join(["---"] * len(header)) + "|"]
    best = {m: (df[m].max() if m != "max_drawdown" else df[m].min()) for m in metrics}
    for _, row in df.iterrows():
        vals = [row["label"]]
        for m in metrics:
            v = float(row[m])
            txt = f"{v:+.1%}" if m in ("net_pnl", "cagr", "max_drawdown") else f"{v:+.2f}"
            if np.isfinite(v) and np.isclose(v, best[m]):
                txt = f"**{txt}**"
            vals.append(txt)
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def write_summary(b1: pd.DataFrame, b2: pd.DataFrame) -> None:
    lines = [
        "# CatBoost/YetiRank как комбайнер альфа-факторов",
        "",
        "Постановка: одна строка — акция на баре; группа YetiRank — торговый бар; "
        "признаки — 100 факторов библиотеки эксперимента; relevance — "
        "кросс-секционный ранг будущей резидуальной доходности. Протокол всех "
        "обучаемых методов одинаковый: train 100 / tune 30 / OOS 30, шаг 30, "
        "Optuna 15 trials; портфель и комиссии общие.",
        "",
    ]
    for exp in sorted(b1["exp"].unique()):
        lines += [f"## exp_{exp} — {FIT[int(exp)]}", ""]
        for part, title in (("val", "VAL 2023–2024"), ("test", "TEST 2025+")):
            sub = b1[(b1["exp"] == exp) & (b1["partition"] == part)]
            lines += [f"### B1, {title}", "", _fmt_table(sub, B1_METRICS), ""]
            sub2 = b2[(b2["exp"] == exp) & (b2["partition"] == part)]
            lines += [f"### B2, {title}", "", _fmt_table(sub2, B2_METRICS), ""]

    cat = b1[b1["arm"] == "catboost"]
    if len(cat):
        lines += ["## Короткий вывод", ""]
        for exp in sorted(cat["exp"].unique()):
            for part in ("val", "test"):
                all_rows = b1[(b1["exp"] == exp) & (b1["partition"] == part)]
                c = all_rows[all_rows["arm"] == "catboost"].iloc[0]
                rank = int(all_rows["net_pnl"].rank(ascending=False, method="min")
                           [all_rows["arm"] == "catboost"].iloc[0])
                lines.append(
                    f"- exp_{exp} {part.upper()}: CatBoost PnL {c['net_pnl']:+.1%}, "
                    f"Calmar {c['calmar']:+.2f}, место {rank}/{len(all_rows)} по PnL.")
        lines += ["", "Интерпретировать TEST нужно как подтверждение уже зафиксированного "
                  "протокола, а не как окно для нового подбора параметров."]
    (OUT / "summary.md").write_text("\n".join(lines))


def plot_equity(exp: int, part: str, book: str) -> None:
    fig, ax = plt.subplots(figsize=(10.2, 4.8))
    drawn = 0
    for arm in ARMS:
        eq = _equity(exp, arm, part, book)
        if eq is None:
            continue
        heavy = arm in ("equal_rank", "catboost")
        ax.plot(eq.index, eq.values, color=COLOR[arm], lw=2.2 if heavy else 1.25,
                alpha=1.0 if heavy else 0.82,
                label=f"{LABEL[arm]}: {eq.iloc[-1] - 1:+.1%}")
        drawn += 1
    if not drawn:
        plt.close(fig)
        return
    ax.axhline(1.0, color="#6A7280", lw=0.7)
    ax.set_ylabel("капитал, старт = 1")
    ax.set_title(f"exp_{exp} ({FIT[exp]}), {book.upper()}, {part.upper()} — комбайнер факторов")
    ax.legend(frameon=False, fontsize=8, ncol=2)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIGS / f"equity_exp{exp}_{part}_{book}.{ext}")
    plt.close(fig)


def plot_metrics(exp: int, b1: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(12.2, 7.0))
    metrics = B1_METRICS
    titles = {"net_pnl": "PnL", "cagr": "CAGR", "calmar": "Calmar",
              "sharpe": "Sharpe", "sortino": "Sortino",
              "max_drawdown": "MDD (меньше лучше)"}
    for ax, metric in zip(axes.flat, metrics):
        sub = b1[b1["exp"] == exp]
        x = np.arange(len(ARMS))
        width = 0.36
        for j, part in enumerate(("val", "test")):
            vals = []
            for arm in ARMS:
                hit = sub[(sub["arm"] == arm) & (sub["partition"] == part)]
                vals.append(float(hit[metric].iloc[0]) if len(hit) else np.nan)
            ax.bar(x + (j - 0.5) * width, vals, width, label=part.upper(),
                   color=[COLOR[a] for a in ARMS], alpha=0.95 if part == "val" else 0.45,
                   hatch=None if part == "val" else "//")
        ax.axhline(0, color="#6A7280", lw=0.7)
        ax.set_title(titles[metric])
        ax.set_xticks(x, [LABEL[a] for a in ARMS], rotation=28, ha="right", fontsize=7)
        if metric in ("net_pnl", "cagr", "max_drawdown"):
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.suptitle(f"exp_{exp} ({FIT[exp]}), книга B1: полная карта метрик", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    for ext in ("pdf", "png"):
        fig.savefig(FIGS / f"metrics_exp{exp}_b1.{ext}")
    plt.close(fig)


def plot_window_ic(exp: int) -> None:
    fig, ax = plt.subplots(figsize=(10.2, 4.2))
    drawn = 0
    for arm in ("lightgbm", "lambdarank", "catboost"):
        row = _result(exp, arm)
        if row is None or not row.get("hp_journal"):
            continue
        d = pd.DataFrame(row["hp_journal"])
        if "val_ic" not in d:
            continue
        d["test_start"] = pd.to_datetime(d["test_start"])
        smooth = d.set_index("test_start")["val_ic"].rolling(6, min_periods=1).mean()
        ax.plot(smooth.index, smooth, color=COLOR[arm], lw=1.8,
                label=f"{LABEL[arm]} (медиана {d['val_ic'].median():+.3f})")
        drawn += 1
    if not drawn:
        plt.close(fig)
        return
    ax.axhline(0, color="#6A7280", lw=0.7)
    ax.set_ylabel("mean daily RankIC на tune-окне")
    ax.set_title(f"exp_{exp}: качество подбора по окнам, rolling mean 6 окон")
    ax.legend(frameon=False)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIGS / f"window_val_ic_exp{exp}.{ext}")
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    b1, b2 = metric_frames()
    if b1.empty or "catboost" not in set(b1["arm"]):
        raise SystemExit("нет готового catboost.json; сначала запустите series_combiners_wf.py")
    b1.to_csv(OUT / "metrics_b1.csv", index=False)
    b2.to_csv(OUT / "metrics_b2.csv", index=False)
    write_summary(b1, b2)
    for exp in sorted(b1["exp"].unique()):
        for part in ("val", "test"):
            for book in ("b1", "b2"):
                plot_equity(int(exp), part, book)
        plot_metrics(int(exp), b1)
        plot_window_ic(int(exp))
    manifest = {"experiments": sorted(map(int, b1["exp"].unique())),
                "arms": list(ARMS), "protocol": "wf 100/30/30 step 30, optuna 15",
                "metrics_b1": list(B1_METRICS), "metrics_b2": list(B2_METRICS)}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(b1)} B1 rows, {len(b2)} B2 rows")


if __name__ == "__main__":
    main()
