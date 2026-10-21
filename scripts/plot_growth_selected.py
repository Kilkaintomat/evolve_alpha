#!/usr/bin/env python3
"""Per-experiment growth plot (user spec 2026-07-24):

For one experiment, on each span, draw
  * BRIGHT: the top-5 admitted single factors (ranked by select-span Martin) + the equal-rank
    MIX of ALL admitted factors (bold);
  * FAINT: every other admitted factor (pale grey, low alpha) so the whole admitted set's
    spread is visible without clutter;
  * RUONIA and IMOEX benchmarks.

One figure per span:
  fig_growth_compare_full.pdf   fit + val (+ test if --include-holdout), zones shaded
  fig_growth_compare_val.pdf    отбор (val) 2022-2023 alone
  fig_growth_compare_test.pdf   тест (holdout) 2024+ alone (only with --include-holdout)

Book: top-10/drop-1, 3 bp both sides. Ranking (which factors are the bright top-5) is computed
on the no-holdout panel, so opening the test span can never change which curves are highlighted.
Span labels come from foundation.splits at runtime (FIT-2014-2021 / VAL-2022-2023 scheme).
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
# Embed real TrueType glyphs (Type 42) instead of matplotlib's default Type-3: Type-3 Cyrillic
# renders as blank boxes in many PDF viewers (Preview, Chrome, some Linux viewers). Type 42 +
# the rasterized faint layer make the PDFs light and correctly displayable everywhere.
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
_HELPER = os.environ.get("ALPHA_HELPER_DIR",
                         str(Path(__file__).resolve().parents[1] / "src" / "alpha_factors"))
if _HELPER not in sys.path:
    sys.path.insert(0, _HELPER)
import tk_postproc as tk  # noqa: E402
from plot_tk_mix import (SPANS, build_spans, full_panel, holdout_panel,  # noqa: E402
                         index_series, rank_blend, sim_wide)
from foundation.market_series import ruonia_daily_rate  # noqa: E402

# five distinct bright hues for the top-5 single factors
TOP_COLORS = ["#C0392B", "#1E7A46", "#2F6DA3", "#8E44AD", "#B7950B"]
FIT_LABEL = {"tk_pnl_ulcer": "net_pnl−12.4·Ulcer", "ricir": "RankICIR-recency",
             "rank_ic": "RankIC"}


def eq_of(F, panel, span):
    eq = sim_wide(F, panel, span)["equity"]
    return eq / eq.iloc[0]


def load_exp(exp: int, rank_panel, draw_panel):
    """All admitted factors ranked by select-span Martin (bright top-5 first); + the mix."""
    exp_dir = Path("experiments") / f"exp_{exp}"
    factors, source = tk.load_selected_factors(exp_dir, top_fallback=5)
    items = []
    for f in factors:
        F_rank = tk.factor_wide(f["code"], rank_panel)
        martin = sim_wide(F_rank, rank_panel, SPANS["select"])["martin"]
        F_draw = F_rank if draw_panel is rank_panel else tk.factor_wide(f["code"], draw_panel)
        items.append({"sid": f["short_id"], "F": F_draw, "martin": float(martin)})
    items.sort(key=lambda d: -d["martin"])
    mix_F = rank_blend([it["F"] for it in items]) if items else None
    return items, mix_F, source


def draw(span_key: str, exp: int, fit_metric: str, items, mix_F, panel, out_pdf: Path,
         title_suffix: str) -> None:
    span = SPANS[span_key]
    tk.setup_house_style()
    fig, ax = plt.subplots(figsize=(13.2, 6.6))
    if span_key == "full":
        f0, f1 = SPANS["fit"]; v0, v1 = SPANS["select"]
        ax.axvspan(f0, f1, color="#e8eaf0", alpha=0.8)
        ax.axvspan(v0, v1, color="#f7ecd4", alpha=0.8)
        ax.text(f0 + (f1 - f0) / 2, 0.025, f"подбор (fit)\n{f0.year}–{f1.year}",
                transform=ax.get_xaxis_transform(), ha="center", va="bottom", color="#5a6472", fontsize=9)
        ax.text(v0 + (v1 - v0) / 2, 0.025, f"отбор (val)\n{v0.year}–{v1.year}",
                transform=ax.get_xaxis_transform(), ha="center", va="bottom", color="#8a7340", fontsize=9)
        if "test" in SPANS:
            t0, t1 = SPANS["test"]; ax.axvspan(t0, t1, color="#f7dcd7", alpha=0.8)
            ax.text(t0 + (t1 - t0) / 2, 0.025, f"тест (холдаут) {t0.year}+\nв отборе не участвовал",
                    transform=ax.get_xaxis_transform(), ha="center", va="bottom", color="#9c4a3c", fontsize=9)

    # FAINT: every admitted factor beyond the top-5 (one shared legend entry)
    faint_label = f"прочие отобранные ({max(0, len(items) - 5)})"
    for it in items[5:]:
        eq = eq_of(it["F"], panel, span)
        # rasterized: 40+ faint curves x ~2500 pts as vectors bloat the PDF (1.4 MB) and
        # choke lightweight viewers; rasterizing the faint layer keeps the PDF small and
        # universally openable while the bright/mix lines stay crisp vectors.
        ax.plot(eq.index, eq.values, lw=0.5, color="#c3c9d2", alpha=0.10, zorder=1,
                rasterized=True, label=faint_label)
        faint_label = None  # legend only once
    # BRIGHT: top-5 single factors
    for i, it in enumerate(items[:5]):
        eq = eq_of(it["F"], panel, span)
        ax.plot(eq.index, eq.values, lw=1.35, color=TOP_COLORS[i], alpha=0.95, zorder=3,
                label=f"фактор {it['sid']} (x{eq.iloc[-1]:.2f})")
    # BOLD: equal-rank mix of ALL admitted
    if mix_F is not None:
        mix_eq = eq_of(mix_F, panel, span)
        ax.plot(mix_eq.index, mix_eq.values, lw=3.0, color="#7a1f12", zorder=4,
                label=f"смесь всех {len(items)} отобранных (x{mix_eq.iloc[-1]:.2f})")
    # benchmarks
    ruonia = (1.0 + tk.slice_span(ruonia_daily_rate(panel), span)).cumprod()
    ax.plot(ruonia.index, ruonia.values, ls="--", color="#444444", lw=1.6, zorder=2,
            label=f"RUONIA (x{ruonia.iloc[-1]:.2f})")
    imoex = index_series(panel, "imoex", span)
    ax.plot(imoex.index, imoex.values, ls="-.", color="#7f8790", lw=1.4, zorder=2,
            label=f"IMOEX (x{imoex.iloc[-1]:.2f})")

    ax.set_yscale("log")
    fmt = mticker.FuncFormatter(lambda v, _: f"x{v:g}")
    ax.yaxis.set_major_formatter(fmt)
    lo, hi = ax.get_ylim()
    ax.yaxis.set_minor_formatter(mticker.NullFormatter() if hi / max(lo, 1e-9) > 30 else fmt)
    ax.grid(True, which="major", axis="both", color="#e6e9ed", lw=0.6)
    ax.set_axisbelow(True)
    ax.set_ylabel("рост капитала (лог-шкала)")
    # SHORT title; the top-5 / mix / faint legend below explains the layers.
    ax.set_title(f"exp_{exp} · {title_suffix}", fontsize=13, fontweight="bold")
    ax.annotate(f"топ-5 факторов ярко · смесь всех {len(items)} отобранных жирно · прочие бледно"
                "   ·   книга топ-10/дроп-1, комиссия 3 б.п.",
                (0.0, -0.11), xycoords="axes fraction", fontsize=8.5, color="#7a828c",
                annotation_clip=False)
    ax.legend(loc="upper left", fontsize=7.8, ncol=2, framealpha=0.92, edgecolor="#dfe3e7",
              handlelength=1.7, columnspacing=1.1, labelspacing=0.35)
    ax.margins(x=0.01)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    png_path = out_pdf.with_suffix(".png")
    fig.savefig(png_path, dpi=200)
    # Raster-wrapped PDF (a PNG inside a PDF): no embedded fonts / vector paths, so it opens in
    # ANY viewer — matplotlib's native vector PDF (Type0/CID fonts + many curves) fails to
    # render in Preview/Chrome/some Linux viewers. Vector fallback only if Pillow is missing.
    try:
        from PIL import Image
        Image.open(png_path).convert("RGB").save(out_pdf, "PDF", resolution=200.0)
    except Exception:
        fig.savefig(out_pdf)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--fitness", default="", help="metric name for the title (tk_pnl_ulcer/ricir/rank_ic)")
    ap.add_argument("--include-holdout", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    from foundation.panel_loader import load_panel
    from foundation.holdout_lock import sanction_holdout_open
    rank_panel = full_panel(load_panel)
    if a.include_holdout:
        sanction_holdout_open("plot_growth_selected")
        panel = holdout_panel(load_panel)
        panel_end = panel.index.get_level_values("begin").max()
        build_spans(include_holdout=True, panel_end=panel_end)
        full_suffix = f"весь период {SPANS['fit'][0].year}–{panel_end.year}"
    else:
        build_spans()
        panel = rank_panel
        full_suffix = f"весь период {SPANS['fit'][0].year}–{SPANS['select'][1].year}"

    items, mix_F, source = load_exp(a.exp, rank_panel, panel)
    print(f"exp_{a.exp}: {len(items)} отобранных факторов (источник: {source})")
    out = Path(a.out or f"experiments/exp_{a.exp}/plots")
    out.mkdir(parents=True, exist_ok=True)
    v0, v1 = SPANS["select"]
    # Запасной вариант (стадия 2 никого не допустила, показан топ-5 архива по фитнесу)
    # обязан быть виден в самом заголовке: пометка только в логе уже приводила к тому,
    # что запасные графики читали как отбор (exp_990, 20.10.2026).
    fallback = "ОТБОРА НЕТ, топ-5 архива по фитнесу · " if source else ""
    jobs = [("full", out / "fig_growth_compare_full.pdf", fallback + full_suffix),
            ("select", out / "fig_growth_compare_val.pdf",
             f"{fallback}отбор (val) {v0.year}–{v1.year}")]
    if a.include_holdout:
        jobs.append(("test", out / "fig_growth_compare_test.pdf",
                     f"тест (холдаут) {SPANS['test'][0].year}–{SPANS['test'][1].year}"))
    for span_key, out_pdf, suffix in jobs:
        draw(span_key, a.exp, a.fitness, items, mix_F, panel, out_pdf, suffix)
        print(f"{span_key}: {out_pdf}")


if __name__ == "__main__":
    main()
