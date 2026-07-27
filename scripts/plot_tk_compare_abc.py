#!/usr/bin/env python3
"""A/B/C growth comparison for exp_17/18/19 on one chart.

The three runs share the seed pool, the MAP-Elites contour and the LLM; they
differ only in the fitness objective:
    exp_17  tk_pnl_ulcer (net_pnl - 12.4*Ulcer)
    exp_18  ricir        (RankICIR-recency)
    exp_19  rank_ic      (RankIC)

Each experiment contributes its equal-rank mix of admitted factors (bold) and
its single best factor by select-span Martin (thin). RUONIA and IMOEX are the
benchmarks. Book: top-10/drop-1, 3 bp both sides (the runs' own backtest).

Ranking is computed on the no-holdout panel, so opening the 2024+ test span can
never change which curves are drawn.

Three figures per invocation:
    fig_growth_compare_full.pdf   fit + val (+ test if unlocked)
    fig_growth_compare_val.pdf    2022-2023 alone
    fig_growth_compare_test.pdf   2024+ alone (only with --include-holdout)

Span labels are derived from foundation.splits at runtime (no hardcoded years),
so they stay correct under the 2026-07-23 FIT-2014-2021 / VAL-2022-2023 scheme.

Output goes to experiments/exp_tk_abc/ with copies into each exp's plots dir.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Archive factor code does `from helper import *`; put the helper dir on the path.
# The exp_17/18/19 snapshots ship helpers byte-identical to the base, so the base
# helper is correct for all of them; ALPHA_HELPER_DIR overrides if set.
_HELPER = os.environ.get("ALPHA_HELPER_DIR",
                         str(Path(__file__).resolve().parents[1] / "src" / "alpha_factors"))
if _HELPER not in sys.path:
    sys.path.insert(0, _HELPER)
import tk_postproc as tk  # noqa: E402
from plot_tk_mix import (SPANS, build_spans, full_panel, holdout_panel,  # noqa: E402
                         index_series, rank_blend, sim_wide)

from foundation.market_series import ruonia_daily_rate  # noqa: E402

# One colour family per experiment: (singles, mix). Warm / green / blue.
EXP_STYLE: dict[int, dict] = {
    17: {"fitness": "tk_pnl_ulcer (net_pnl−12.4·Ulcer)",
         "singles": ["#C0392B", "#D96C48", "#E89B77"], "mix": "#7a1f12"},
    18: {"fitness": "ricir (RankICIR-recency)",
         "singles": ["#1E7A46", "#4FA372", "#8FC7A6"], "mix": "#0f3d22"},
    19: {"fitness": "rank_ic (RankIC)",
         "singles": ["#2F6DA3", "#5B93C4", "#8FB8DC"], "mix": "#16324f"},
}
# Fallback families for any other exp id (keeps the script usable for smoke tests
# and future A/B/C sets without editing EXP_STYLE).
_FALLBACK = [
    {"singles": ["#8E44AD", "#A569BD", "#C39BD3"], "mix": "#4a235a"},
    {"singles": ["#B7950B", "#D4AC0D", "#F1C40F"], "mix": "#7d6608"},
    {"singles": ["#616A6B", "#839192", "#AAB7B8"], "mix": "#2c3435"},
]


def style_for(exp: int, idx: int) -> dict:
    if exp in EXP_STYLE:
        return EXP_STYLE[exp]
    st = dict(_FALLBACK[idx % len(_FALLBACK)])
    st["fitness"] = f"exp_{exp}"
    return st


def load_exp(exp: int, idx: int, rank_panel: pd.DataFrame,
             draw_panel: pd.DataFrame | None = None) -> dict:
    """Rank on rank_panel (no holdout); draw on draw_panel."""
    if draw_panel is None:
        draw_panel = rank_panel
    style = style_for(exp, idx)
    exp_dir = Path("experiments") / f"exp_{exp}"
    factors, _ = tk.load_selected_factors(exp_dir, top_fallback=5)
    singles: dict[str, dict] = {}
    draw_wides: list[pd.DataFrame] = []
    for f in factors:
        F_rank = tk.factor_wide(f["code"], rank_panel)
        martin = sim_wide(F_rank, rank_panel, SPANS["select"])["martin"]
        F_draw = F_rank if draw_panel is rank_panel else tk.factor_wide(f["code"], draw_panel)
        draw_wides.append(F_draw)
        singles[f["short_id"]] = {"F": F_draw, "select_martin": float(martin)}
    best = sorted(singles, key=lambda sid: -singles[sid]["select_martin"])[:1]
    return {"exp": exp, "name": f"exp_{exp}", "style": style,
            "fitness": style["fitness"],
            "singles": singles, "best": best,
            "mix_F": rank_blend(draw_wides), "n": len(draw_wides)}


def eq_of(F: pd.DataFrame, panel: pd.DataFrame, span) -> pd.Series:
    eq = sim_wide(F, panel, span)["equity"]
    return eq / eq.iloc[0]


def _zone(ax, span, color, label):
    ax.axvspan(span[0], span[1], color=color, alpha=0.8)
    mid = span[0] + (span[1] - span[0]) / 2
    ax.text(mid, 0.025, label, transform=ax.get_xaxis_transform(),
            ha="center", va="bottom", color="#5a6472", fontsize=9)


def draw(span_key: str, exps: list[dict], panel: pd.DataFrame, out_pdf: Path,
         title_suffix: str) -> None:
    span = SPANS[span_key]
    tk.setup_house_style()
    fig, ax = plt.subplots(figsize=(13.2, 6.6))
    if span_key == "full":
        f0, f1 = SPANS["fit"]
        v0, v1 = SPANS["select"]
        _zone(ax, (f0, f1), "#e8eaf0", f"подбор (fit)\n{f0.year}–{f1.year}")
        _zone(ax, (v0, v1), "#f7ecd4", f"отбор (val)\n{v0.year}–{v1.year}")
        if "test" in SPANS:
            t0, t1 = SPANS["test"]
            ax.axvspan(t0, t1, color="#f7dcd7", alpha=0.8)
            mid = t0 + (t1 - t0) / 2
            ax.text(mid, 0.025, f"тест (холдаут) {t0.year}+\nв отборе не участвовал",
                    transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                    color="#9c4a3c", fontsize=9)

    for e in exps:
        st = e["style"]
        for i, sid in enumerate(e["best"]):
            eq = eq_of(e["singles"][sid]["F"], panel, span)
            ax.plot(eq.index, eq.values, lw=1.1, color=st["singles"][i], alpha=0.9,
                    label=f"{e['name']} лучший фактор {sid} (x{eq.iloc[-1]:.2f})")
        mix_eq = eq_of(e["mix_F"], panel, span)
        ax.plot(mix_eq.index, mix_eq.values, lw=2.8, color=st["mix"],
                label=f"{e['name']} · {e['fitness']} · смесь {e['n']} факт. (x{mix_eq.iloc[-1]:.2f})")

    ruonia = (1.0 + tk.slice_span(ruonia_daily_rate(panel), span)).cumprod()
    ax.plot(ruonia.index, ruonia.values, ls="--", color="#444444", lw=1.6,
            label=f"RUONIA (x{ruonia.iloc[-1]:.2f})")
    imoex = index_series(panel, "imoex", span)
    ax.plot(imoex.index, imoex.values, ls="-.", color="#9aa3ad", lw=1.4,
            label=f"IMOEX (x{imoex.iloc[-1]:.2f})")

    ax.set_yscale("log")
    fmt = mticker.FuncFormatter(lambda v, _: f"x{v:g}")
    ax.yaxis.set_major_formatter(fmt)
    lo, hi = ax.get_ylim()
    if hi / max(lo, 1e-9) > 30:
        ax.yaxis.set_minor_formatter(mticker.NullFormatter())
    else:
        ax.yaxis.set_minor_formatter(fmt)
    ax.set_ylabel("рост капитала, во сколько раз (лог-шкала)")
    ax.set_title("A/B/C по цели эволюции: exp_17 (tk_pnl_ulcer) · exp_18 (ricir) · "
                 f"exp_19 (rank_ic)\nсмесь допущенных факторов каждого, {title_suffix}",
                 fontsize=11)
    holdout_note = ("Тест (холдаут) 2024+ вскрыт однократно; состав кривых зафиксирован "
                    "по val и по холдауту не пересматривался."
                    if "test" in SPANS else "Холдаут 2024+ не используется.")
    ax.annotate("Книга топ-10/дроп-1. Смесь: равные веса кросс-секционных рангов всех допущенных "
                f"факторов. Комиссия 3 б.п. с каждой сделки.\n{holdout_note}",
                (0.0, -0.16), xycoords="axes fraction", fontsize=8, color="#5a6472",
                annotation_clip=False)
    ax.legend(loc="upper left", fontsize=8, ncol=2, framealpha=0.95,
              edgecolor="#d7dbdd")
    ax.margins(x=0.01)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(out_pdf)
    fig.savefig(out_pdf.with_suffix(".png"), dpi=150)  # PNG twin: always previewable
    plt.close(fig)


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--exps", type=int, nargs="+", default=[17, 18, 19])
    ap.add_argument("--include-holdout", action="store_true",
                    help="вскрыть тест 2024+ (нужен ALPHA_HOLDOUT_OK=1; только по явной команде)")
    ap.add_argument("--out-dir", default="experiments/exp_tk_abc")
    ap.add_argument("--no-copy", action="store_true",
                    help="не копировать PDF в experiments/exp_N/plots (для смоук-тестов)")
    a = ap.parse_args()

    from foundation.panel_loader import load_panel
    from foundation.holdout_lock import sanction_holdout_open
    rank_panel = full_panel(load_panel)          # ранжирование всегда БЕЗ холдаута
    if a.include_holdout:
        sanction_holdout_open("plot_tk_compare_abc")   # fail-closed: needs ALPHA_HOLDOUT_OK=1
        panel = holdout_panel(load_panel)
        panel_end = panel.index.get_level_values("begin").max()
        build_spans(include_holdout=True, panel_end=panel_end)
        full_suffix = f"весь период {SPANS['fit'][0].year}–{panel_end.year}"
    else:
        build_spans()
        panel = rank_panel
        full_suffix = f"весь период {SPANS['fit'][0].year}–{SPANS['select'][1].year}"

    exps = [load_exp(e, i, rank_panel, panel) for i, e in enumerate(a.exps)]

    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    v0, v1 = SPANS["select"]
    jobs = [("full", out_dir / "fig_growth_compare_full.pdf", full_suffix),
            ("select", out_dir / "fig_growth_compare_val.pdf", f"отбор (val) {v0.year}–{v1.year}")]
    if a.include_holdout:
        jobs.append(("test", out_dir / "fig_growth_compare_test.pdf",
                     f"тест (холдаут) {SPANS['test'][0].year}–{SPANS['test'][1].year}"))
    for span_key, out_pdf, suffix in jobs:
        draw(span_key, exps, panel, out_pdf, suffix)
        if not a.no_copy:
            for e in a.exps:
                dst = Path(f"experiments/exp_{e}/plots")
                dst.mkdir(parents=True, exist_ok=True)
                shutil.copy2(out_pdf, dst / out_pdf.name)
        print(f"{span_key}: {out_pdf}")


if __name__ == "__main__":
    main()
