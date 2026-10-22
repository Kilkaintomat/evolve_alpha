#!/usr/bin/env python3
"""Mix-vs-best figure and metrics table for the tk experiments (fig_growth_exp14 style).

The mix is the equal-weight blend of the cross-sectional percentile ranks of ALL
admitted factors of the experiment (transparent research blend, not the stage-3
combiner), traded through the same top-10/drop-1 book as the experiments.

Outputs per experiment:
  plots/fig_growth_mix.pdf       growth of mix + top-3 singles vs RUONIA and IMOEX,
                                 full 2014-2023 timeline, fit/select zones shaded
                                 (holdout 2024+ stays locked and is not drawn)
  plots/metrics_mix_vs_best.md   pnl / sharpe / calmar / sortino (+mdd, martin)
  plots/metrics_mix_vs_best.json for the best single factor and the mix on
                                 fit (train), select (test) and the full sample

Best single factor = highest Martin on the select span among admitted factors
(out-of-sample criterion; the rule is printed in the table caption).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk_postproc as tk  # noqa: E402

from factor_portfolio.topk_sim import simulate_topk_dropout  # noqa: E402
from foundation.market_series import ruonia_daily_rate  # noqa: E402

FEE = float(os.environ.get("ALPHA_TK_FEE_BPS", "3")) / 10000
SPANS: dict[str, tuple[pd.Timestamp, pd.Timestamp]] = {}


from foundation.splits import TEST_START


def build_spans(include_holdout: bool = False,
                panel_end: pd.Timestamp | None = None) -> None:
    SPANS.clear()
    SPANS.update({"fit": tk.FIT_SPAN, "select": tk.SELECT_SPAN,
                  "full": (tk.FIT_SPAN[0], tk.SELECT_SPAN[1])})
    if include_holdout:
        end = panel_end if panel_end is not None else pd.Timestamp("2026-12-31")
        SPANS["test"] = (TEST_START, end)
        SPANS["full"] = (tk.FIT_SPAN[0], end)


def holdout_panel(load_panel) -> pd.DataFrame:
    """Warmup + fit + select + test (2024+). Requires ALPHA_PARTITION=test:
    the holdout is opened ONLY on the user's explicit order (2026-07-17)."""
    return load_panel("train_val_test", include_warmup=True)


def full_panel(load_panel) -> pd.DataFrame:
    train = load_panel("train", include_warmup=True)
    val = load_panel("val", include_warmup=True)
    t_end = train.index.get_level_values("begin").max()
    tail = val[val.index.get_level_values("begin") > t_end]
    return pd.concat([train, tail]).sort_index()


def rank_blend(wides: list[pd.DataFrame]) -> pd.DataFrame:
    ranked = [w.rank(axis=1, pct=True) for w in wides]
    return sum(ranked) / len(ranked)


def sim_wide(F: pd.DataFrame, panel: pd.DataFrame,
             span: tuple[pd.Timestamp, pd.Timestamp], *, cost_mode=None) -> dict:
    # simulate_topk_dropout bounds only the left edge (sim_start); cut the right
    # edge here so per-span metrics stop at the span end, not at the panel end
    dates = panel.index.get_level_values("begin")
    panel_cut = panel[dates <= span[1]]
    F_cut = F[F.index <= span[1]]
    return simulate_topk_dropout(F_cut, panel_cut, k=int(os.environ.get("ALPHA_TK_TOPK", "10")),
                                 n_drop=int(os.environ.get("ALPHA_TK_NDROP", "1")), fee=FEE,
                                 sim_start=span[0], cost_mode=cost_mode)


def row(sim: dict) -> dict:
    return {"pnl": float(sim["net_pnl"]), "sharpe": float(sim["sharpe"]),
            "calmar": float(sim["calmar"]), "sortino": float(sim["sortino"]),
            "mdd": float(sim["max_drawdown"]), "martin": float(sim["martin"]),
            "days": int(sim["days"])}


def index_series(panel: pd.DataFrame, col: str,
                 span: tuple[pd.Timestamp, pd.Timestamp]) -> pd.Series:
    s = panel[col].groupby(level="begin").first().sort_index()
    s = tk.slice_span(s, span).dropna()
    return s / s.iloc[0]


def bench_stats(panel: pd.DataFrame,
                span: tuple[pd.Timestamp, pd.Timestamp]) -> dict[str, dict]:
    """RUONIA and IMOEX metric rows on the span (IMOEX excess metrics over RUONIA)."""
    import numpy as np
    rate = tk.slice_span(ruonia_daily_rate(panel), span)
    r_eq = (1.0 + rate).cumprod()
    n_r = max(len(r_eq), 1)
    r_cagr = float(r_eq.iloc[-1] ** (252.0 / n_r) - 1.0) if len(r_eq) else 0.0
    ruonia = {"pnl": float(r_eq.iloc[-1] - 1.0) if len(r_eq) else 0.0,
              "sharpe": 0.0, "calmar": None, "sortino": None,
              "mdd": 0.0, "martin": None, "days": int(n_r)}

    lvl = panel["imoex"].groupby(level="begin").first().sort_index()
    lvl = tk.slice_span(lvl, span).dropna()
    ret = lvl.pct_change().fillna(0.0)
    excess = (ret - rate.reindex(ret.index).fillna(0.0)).to_numpy()
    path = (lvl / lvl.iloc[0]).to_numpy()
    peak = np.maximum.accumulate(path)
    mdd = float((1.0 - path / peak).max()) if path.size else 0.0
    dd = path / peak - 1.0
    ulcer = float(np.sqrt(np.mean(dd * dd))) if path.size else 0.0
    n = max(len(path), 1)
    cagr = float(path[-1] ** (252.0 / n) - 1.0) if path.size else 0.0
    sd = float(np.std(excess, ddof=1)) if excess.size > 2 else 0.0
    sharpe = float(np.mean(excess) / sd * np.sqrt(252.0)) if sd > 1e-12 else 0.0
    downside = excess[excess < 0]
    dsd = float(np.std(downside, ddof=1)) if downside.size > 2 else 0.0
    sortino = float(np.mean(excess) / dsd * np.sqrt(252.0)) if dsd > 1e-12 else 0.0
    imoex = {"pnl": float(path[-1] - 1.0) if path.size else 0.0,
             "sharpe": sharpe, "calmar": float(cagr / mdd) if mdd > 1e-9 else None,
             "sortino": sortino, "mdd": mdd,
             "martin": float((cagr - r_cagr) / max(ulcer, 1e-3)), "days": int(n)}
    return {"ruonia": ruonia, "imoex": imoex}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    a = ap.parse_args()
    build_spans()

    from foundation.panel_loader import load_panel

    exp_dir = Path("experiments") / f"exp_{a.exp}"
    out_dir = exp_dir / "plots"
    exp_name = f"exp_{a.exp}"

    factors, research_only = tk.load_selected_factors(exp_dir, top_fallback=5)
    panel = full_panel(load_panel)

    wides, singles = [], {}
    for f in factors:
        F = tk.factor_wide(f["code"], panel)
        wides.append(F)
        singles[f["short_id"]] = {"F": F,
                                  "select": row(sim_wide(F, panel, SPANS["select"]))}
    best_id = max(singles, key=lambda sid: singles[sid]["select"]["martin"])
    top3 = sorted(singles, key=lambda sid: -singles[sid]["select"]["martin"])[:3]

    mix_F = rank_blend(wides)
    result: dict[str, dict[str, dict]] = {"mix": {}, "best": {}}
    sims_full: dict[str, dict] = {}
    for span_key, span in SPANS.items():
        m = sim_wide(mix_F, panel, span)
        b = sim_wide(singles[best_id]["F"], panel, span)
        result["mix"][span_key] = row(m)
        result["best"][span_key] = row(b)
        if span_key == "full":
            sims_full["mix"] = m
            sims_full["best"] = b

    # --- figure: full-span growth, fig_growth_exp14 style ---
    tk.setup_house_style()
    span = SPANS["full"]
    fig, ax = plt.subplots(figsize=(12.6, 6.2))
    ax.axvspan(SPANS["fit"][0], SPANS["fit"][1], color="#e8eaf0", alpha=0.8)
    ax.axvspan(SPANS["select"][0], SPANS["select"][1], color="#f7ecd4", alpha=0.8)
    ax.text(pd.Timestamp("2017-01-01"), 0.025, "подбор (fit)\n2014–2019",
            transform=ax.get_xaxis_transform(), ha="center", va="bottom",
            color="#5a6472", fontsize=9)
    ax.text(pd.Timestamp("2022-01-01"), 0.025, "отбор (select)\n2020–2023",
            transform=ax.get_xaxis_transform(), ha="center", va="bottom",
            color="#8a7340", fontsize=9)

    for i, sid in enumerate(top3):
        eq = sim_wide(singles[sid]["F"], panel, span)["equity"]
        eq = eq / eq.iloc[0]
        ax.plot(eq.index, eq.values, lw=1.1, color=tk.COLORS[i % len(tk.COLORS)],
                label=f"фактор {sid} (x{eq.iloc[-1]:.2f})")
    mix_eq = sims_full["mix"]["equity"] / sims_full["mix"]["equity"].iloc[0]
    ax.plot(mix_eq.index, mix_eq.values, lw=2.6, color="black",
            label=f"смесь {exp_name}, {len(wides)} факторов (x{mix_eq.iloc[-1]:.2f})")

    ruonia = (1.0 + tk.slice_span(ruonia_daily_rate(panel), span)).cumprod()
    ax.plot(ruonia.index, ruonia.values, ls="--", color="#444444", lw=1.6,
            label=f"RUONIA (x{ruonia.iloc[-1]:.2f})")
    imoex = index_series(panel, "imoex", span)
    ax.plot(imoex.index, imoex.values, ls="-.", color="#9aa3ad", lw=1.4,
            label=f"IMOEX (x{imoex.iloc[-1]:.2f})")

    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"x{v:g}"))
    ax.set_ylabel("рост капитала, во сколько раз (лог-шкала)")
    ax.set_title(f"{exp_name}: смесь допущенных факторов и топ-3 одиночных\n"
                 "против RUONIA и IMOEX, 2014–2023 (книга топ-10/дроп-1)", fontsize=11)
    note = ("Смесь: равные веса кросс-секционных рангов всех допущенных факторов. "
            "Комиссия 3 б.п. с каждой сделки.\nХолдаут 2024+ не используется.")
    if research_only:
        note += " Статистические гейты отбора не пройдены, результат исследовательский."
    ax.annotate(note, (0.0, -0.16), xycoords="axes fraction", fontsize=8,
                color="#5a6472", annotation_clip=False)
    ax.legend(loc="upper left", fontsize=8, ncol=2, framealpha=0.95, edgecolor="#d7dbdd")
    ax.margins(x=0.01)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    out_pdf = out_dir / "fig_growth_mix.pdf"
    fig.savefig(out_pdf)
    plt.close(fig)

    # --- table ---
    benches = {span_key: bench_stats(panel, span) for span_key, span in SPANS.items()}
    span_names = {"fit": "трейн (fit 2014-2019)", "select": "тест (select 2020-2023)",
                  "full": "общая (2014-2023)"}

    def _n(v, spec="+.2f"):
        return format(v, spec) if v is not None else "-"

    lines = [f"# {exp_name}: лучший одиночный фактор против смеси (книга топ-10/дроп-1)", "",
             f"Лучший одиночный фактор: {best_id} (максимальный Martin на select среди допущенных). "
             f"Смесь: равновзвешенные кросс-секционные ранги всех {len(wides)} допущенных факторов. "
             "Sharpe и Sortino на доходностях сверх RUONIA (для строки RUONIA они равны нулю по построению). "
             "«Сверх RUONIA/IMOEX» = разница накопленного PnL с бенчмарком на той же выборке, "
             "в процентных пунктах. Холдаут 2024+ не используется.", "",
             "| Портфель | Выборка | PnL, % | сверх RUONIA, п.п. | сверх IMOEX, п.п. | Sharpe | Calmar | Sortino | MDD, % | Martin |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for label, key in ((f"фактор {best_id}", "best"), (f"смесь ({len(wides)})", "mix")):
        for span_key in ("fit", "select", "full"):
            r = result[key][span_key]
            b = benches[span_key]
            lines.append(
                f"| {label} | {span_names[span_key]} | {r['pnl']*100:+.1f} | "
                f"{(r['pnl']-b['ruonia']['pnl'])*100:+.1f} | {(r['pnl']-b['imoex']['pnl'])*100:+.1f} | "
                f"{r['sharpe']:+.2f} | {r['calmar']:+.2f} | {r['sortino']:+.2f} | "
                f"{r['mdd']*100:.1f} | {r['martin']:+.2f} |")
    for bench_key, bench_label in (("ruonia", "RUONIA (бенчмарк)"), ("imoex", "IMOEX (бенчмарк)")):
        for span_key in ("fit", "select", "full"):
            b = benches[span_key][bench_key]
            lines.append(
                f"| {bench_label} | {span_names[span_key]} | {b['pnl']*100:+.1f} | - | - | "
                f"{_n(b['sharpe'])} | {_n(b['calmar'])} | {_n(b['sortino'])} | "
                f"{b['mdd']*100:.1f} | {_n(b['martin'])} |")
    (out_dir / "metrics_mix_vs_best.md").write_text("\n".join(lines) + "\n")
    (out_dir / "metrics_mix_vs_best.json").write_text(json.dumps(
        {"exp": exp_name, "best_id": best_id, "n_mix": len(wides),
         "rule": "best single = max Martin on select among admitted",
         "result": result, "benchmarks": benches}, indent=1))
    print("\n".join(lines))
    print(f"\n{exp_name}: {out_pdf} + metrics_mix_vs_best.md/json")


if __name__ == "__main__":
    main()
