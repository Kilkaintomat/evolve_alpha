#!/usr/bin/env python
"""Presentation report for the dual long/short factor-ranking experiment."""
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
DUAL = ROOT / "experiments" / "dual_rank_factor_combiner" / "series"
OUT = ROOT / "experiments" / "dual_rank_factor_combiner"
FIGS = OUT / "figs"

EXPS = (22, 23, 24)
ARMS = ("equal_rank", "ic_blend", "catboost", "dual_catboost",
        "dual_catboost_eq50")
LABEL = {
    "equal_rank": "EqualRank",
    "ic_blend": "ICBlend",
    "catboost": "Single CatBoost",
    "dual_catboost": "Dual CatBoost",
    "dual_catboost_eq50": "Dual + 50% EQ",
}
COLOR = {
    "equal_rank": "#20242B",
    "ic_blend": "#2F6DA3",
    "catboost": "#D65F32",
    "dual_catboost": "#2B8C6B",
    "dual_catboost_eq50": "#D49A24",
}
FIT = {22: "F2 IC", 23: "F3 ICIR", 24: "F4 recency-ICIR"}
B1_METRICS = ("net_pnl", "cagr", "calmar", "sharpe", "sortino", "max_drawdown")
B2_METRICS = ("net_pnl", "sharpe", "max_drawdown", "turnover_ann")
LEG_METRICS = ("long_excess_ann", "short_excess_ann", "realized_beta",
               "raw_overlap_frac")

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.bbox": "tight",
    "pdf.fonttype": 42,
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.28,
    "grid.linewidth": 0.6,
})


def _arm_dir(exp: int, arm: str) -> Path:
    root = DUAL if arm.startswith("dual_") else BASE
    return root / f"exp_{exp}"


def _result(exp: int, arm: str) -> dict | None:
    path = _arm_dir(exp, arm) / f"{arm}.json"
    return json.loads(path.read_text()) if path.is_file() else None


def _equity(exp: int, arm: str, part: str, book: str) -> pd.Series | None:
    suffix = "[close]" if book == "b1" else "[B2]"
    path = _arm_dir(exp, arm) / f"daily_{arm}_{part}{suffix}.csv"
    if not path.is_file():
        return None
    frame = pd.read_csv(path, index_col=0, parse_dates=True)
    if "equity" in frame:
        equity = pd.to_numeric(frame["equity"], errors="coerce").dropna()
    elif "ret" in frame:
        equity = (1.0 + pd.to_numeric(frame["ret"], errors="coerce").fillna(0.0)).cumprod()
    elif "net" in frame:
        equity = (1.0 + pd.to_numeric(frame["net"], errors="coerce").fillna(0.0)).cumprod()
    else:
        return None
    return equity / equity.iloc[0] if len(equity) else None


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
                b1_rows.append(common | {key: b1.get(key, np.nan) for key in B1_METRICS})
                b2_rows.append(common | {
                    key: b2.get(key, np.nan) for key in B2_METRICS + LEG_METRICS
                })
    return pd.DataFrame(b1_rows), pd.DataFrame(b2_rows)


def _fmt_value(metric: str, value: float) -> str:
    if not np.isfinite(value):
        return "—"
    if metric in ("net_pnl", "cagr", "max_drawdown", "long_excess_ann",
                  "short_excess_ann", "raw_overlap_frac"):
        return f"{value:+.1%}"
    if metric == "turnover_ann":
        return f"{value:.1f}"
    return f"{value:+.2f}"


def _fmt_table(frame: pd.DataFrame, metrics: tuple[str, ...]) -> str:
    header = ["метод", *metrics]
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join(["---"] * len(header)) + "|"]
    smaller = {"max_drawdown", "turnover_ann"}
    best = {metric: (frame[metric].min() if metric in smaller else frame[metric].max())
            for metric in metrics}
    for _, row in frame.iterrows():
        values = [str(row["label"])]
        for metric in metrics:
            value = float(row[metric])
            text = _fmt_value(metric, value)
            if np.isfinite(value) and np.isclose(value, best[metric]):
                text = f"**{text}**"
            values.append(text)
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def write_summary(b1: pd.DataFrame, b2: pd.DataFrame) -> None:
    lines = [
        "# Двойное ранжирование лонгов и шортов",
        "",
        "Постановка совпадает с экспериментом D по данным и внешнему walk-forward: "
        "train 100 / tune 30 / OOS 30, шаг 30. В Dual CatBoost два YetiRank-head: "
        "лонговый максимизирует top-10 будущей резидуальной доходности, шортовый — "
        "top-10 её отрицания. Гиперпараметры подбираются отдельно. Dual + 50% EQ "
        "смешивает percentile-rank каждого head с соответствующим ранжированием EqualRank.",
        "",
    ]
    for exp in sorted(b1["exp"].unique()):
        lines += [f"## exp_{exp} — {FIT[int(exp)]}", ""]
        for part, title in (("val", "VAL 2023–2024"), ("test", "TEST 2025+")):
            sub1 = b1[(b1["exp"] == exp) & (b1["partition"] == part)]
            sub2 = b2[(b2["exp"] == exp) & (b2["partition"] == part)]
            lines += [f"### B1 long-head, {title}", "", _fmt_table(sub1, B1_METRICS), "",
                      f"### B2 long–short, {title}", "", _fmt_table(sub2, B2_METRICS), "",
                      f"### Разложение B2, {title}", "", _fmt_table(sub2, LEG_METRICS), ""]

    lines += ["## Короткий вывод", ""]
    for exp in sorted(b2["exp"].unique()):
        for part in ("val", "test"):
            sub = b2[(b2["exp"] == exp) & (b2["partition"] == part)]
            eq = sub[sub["arm"] == "equal_rank"]
            if eq.empty:
                continue
            eq_row = eq.iloc[0]
            for arm in ("dual_catboost", "dual_catboost_eq50"):
                hit = sub[sub["arm"] == arm]
                if hit.empty:
                    continue
                row = hit.iloc[0]
                lines.append(
                    f"- exp_{exp} {part.upper()}, {LABEL[arm]}: PnL {row['net_pnl']:+.1%} "
                    f"против EqualRank {eq_row['net_pnl']:+.1%} "
                    f"(Δ {row['net_pnl'] - eq_row['net_pnl']:+.1%}); Sharpe "
                    f"{row['sharpe']:+.2f} против {eq_row['sharpe']:+.2f}.")
    test = b2[b2["partition"] == "test"].pivot(index="exp", columns="arm")
    dual = test["net_pnl"]["dual_catboost"]
    equal = test["net_pnl"]["equal_rank"]
    ic = test["net_pnl"]["ic_blend"]
    anchored = test["net_pnl"]["dual_catboost_eq50"]
    turn_delta = (test["turnover_ann"]["dual_catboost"]
                  - test["turnover_ann"]["equal_rank"])
    overlap = test["raw_overlap_frac"]["dual_catboost"]
    lines += [
        "",
        "### Вердикт по гипотезе",
        "",
        f"Чистый Dual CatBoost обошёл EqualRank на TEST в {int((dual > equal).sum())}/"
        f"{len(dual)} библиотек и ICBlend в {int((dual > ic).sum())}/{len(dual)}. "
        f"Однако средняя разница PnL против EqualRank равна {(dual - equal).mean():+.1%}: "
        "большой провал exp_23 перевешивает два выигрыша. Поэтому текущая версия не может "
        "считаться устойчивой заменой EqualRank.",
        "",
        f"Фиксированный 50% EqualRank-якорь не обошёл EqualRank ни в одной TEST-библиотеке "
        f"({int((anchored > equal).sum())}/{len(anchored)}). У чистого dual средний прирост "
        f"turnover составляет {turn_delta.mean():+.1f} оборота в год, а сырое пересечение "
        f"кандидатов голов невелико — в среднем {overlap.mean():.1%}. Значит, главный риск "
        "не в разрешении конфликтов, а в нестабильном переносе отдельно обученных хвостов.",
        "",
        "TEST используется только для проверки переноса заранее зафиксированного "
        "dual-протокола. Победа на VAL сама по себе не считается подтверждением гипотезы.",
    ]
    (OUT / "summary.md").write_text("\n".join(lines))


def plot_equity(exp: int, part: str, book: str) -> None:
    fig, ax = plt.subplots(figsize=(10.2, 4.8))
    drawn = 0
    for arm in ARMS:
        equity = _equity(exp, arm, part, book)
        if equity is None:
            continue
        result = _result(exp, arm) or {}
        reported_pnl = (result.get(f"{part}_{book}") or {}).get("net_pnl",
                                                                      equity.iloc[-1] - 1.0)
        heavy = arm in ("equal_rank", "dual_catboost", "dual_catboost_eq50")
        ax.plot(equity.index, equity.values, color=COLOR[arm],
                lw=2.1 if heavy else 1.25, alpha=1.0 if heavy else 0.78,
                label=f"{LABEL[arm]}: {float(reported_pnl):+.1%}")
        drawn += 1
    if not drawn:
        plt.close(fig)
        return
    ax.axhline(1.0, color="#6A7280", lw=0.7)
    ax.set_ylabel("капитал, старт = 1")
    ax.set_title(f"exp_{exp} ({FIT[exp]}), {book.upper()}, {part.upper()} — single vs dual rank")
    ax.legend(frameon=False, fontsize=8, ncol=2)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIGS / f"equity_exp{exp}_{part}_{book}.{ext}")
    plt.close(fig)


def plot_metric_grid(exp: int, frame: pd.DataFrame, book: str,
                     metrics: tuple[str, ...]) -> None:
    ncols = 3 if len(metrics) > 4 else 2
    nrows = int(np.ceil(len(metrics) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(12.2, 3.5 * nrows), squeeze=False)
    titles = {"net_pnl": "PnL", "cagr": "CAGR", "calmar": "Calmar",
              "sharpe": "Sharpe", "sortino": "Sortino",
              "max_drawdown": "MDD (меньше лучше)",
              "turnover_ann": "Turnover/год (меньше лучше)"}
    sub = frame[frame["exp"] == exp]
    for ax, metric in zip(axes.flat, metrics):
        x = np.arange(len(ARMS))
        width = 0.36
        for j, part in enumerate(("val", "test")):
            values = []
            for arm in ARMS:
                hit = sub[(sub["arm"] == arm) & (sub["partition"] == part)]
                values.append(float(hit[metric].iloc[0]) if len(hit) else np.nan)
            ax.bar(x + (j - 0.5) * width, values, width, label=part.upper(),
                   color=[COLOR[arm] for arm in ARMS],
                   alpha=0.95 if part == "val" else 0.45,
                   hatch=None if part == "val" else "//")
        ax.axhline(0, color="#6A7280", lw=0.7)
        ax.set_title(titles[metric])
        ax.set_xticks(x, [LABEL[arm] for arm in ARMS], rotation=28, ha="right", fontsize=7)
        if metric in ("net_pnl", "cagr", "max_drawdown"):
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda value, _: f"{value:.0%}"))
    for ax in axes.flat[len(metrics):]:
        ax.axis("off")
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.suptitle(f"exp_{exp} ({FIT[exp]}), книга {book.upper()}: полная карта метрик",
                 y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    for ext in ("pdf", "png"):
        fig.savefig(FIGS / f"metrics_exp{exp}_{book}.{ext}")
    plt.close(fig)


def plot_window_tail(exp: int) -> None:
    row = _result(exp, "dual_catboost")
    if row is None or not row.get("hp_journal"):
        return
    frame = pd.DataFrame(row["hp_journal"])
    frame["test_start"] = pd.to_datetime(frame["test_start"])
    fig, ax = plt.subplots(figsize=(10.2, 4.2))
    for metric, label, color in (("long_val_tail", "long-head", "#2B8C6B"),
                                 ("short_val_tail", "short-head", "#A23B5A")):
        smooth = frame.set_index("test_start")[metric].rolling(6, min_periods=1).mean()
        ax.plot(smooth.index, 10_000 * smooth, color=color, lw=1.8,
                label=f"{label} (медиана {10_000 * frame[metric].median():+.2f} bp)")
    ax.axhline(0, color="#6A7280", lw=0.7)
    ax.set_ylabel("top-10 residual utility на tune, bp/бар")
    ax.set_title(f"exp_{exp}: отдельный тюнинг long/short, rolling mean 6 окон")
    ax.legend(frameon=False)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIGS / f"window_val_tail_exp{exp}.{ext}")
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    b1, b2 = metric_frames()
    if b1.empty or "dual_catboost" not in set(b1["arm"]):
        raise SystemExit("нет dual_catboost.json; сначала запустите dual_rank_combiners_wf.py")
    b1.to_csv(OUT / "metrics_b1.csv", index=False)
    b2.to_csv(OUT / "metrics_b2.csv", index=False)
    write_summary(b1, b2)
    for exp in sorted(map(int, b1["exp"].unique())):
        for part in ("val", "test"):
            for book in ("b1", "b2"):
                plot_equity(exp, part, book)
        plot_metric_grid(exp, b1, "b1", B1_METRICS)
        plot_metric_grid(exp, b2, "b2", B2_METRICS)
        plot_window_tail(exp)
    manifest = {
        "experiments": sorted(map(int, b1["exp"].unique())),
        "arms": list(ARMS),
        "protocol": "dual CatBoost wf 100/30/30 step 30, 8 Optuna trials per head",
        "metrics_b1": list(B1_METRICS),
        "metrics_b2": list(B2_METRICS),
        "leg_diagnostics": list(LEG_METRICS),
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(b1)} B1 rows, {len(b2)} B2 rows")


if __name__ == "__main__":
    main()
