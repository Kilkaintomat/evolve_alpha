#!/usr/bin/env python3
"""Cross-experiment growth comparison: exp_15 vs exp_16 on one chart.

Curves: top-3 single factors of each experiment (by Martin on the select span
among admitted), the equal-rank mix of each experiment, RUONIA and IMOEX.
Two figures: the full sample 2014-2023 (fit/select zones shaded) and the test
span 2020-2023 alone. Book: top-10/drop-1, 3 bp both sides (the experiments'
own backtest). Holdout 2024+ is not used.

Output: experiments/exp_tk/fig_growth_compare_full.pdf and _select.pdf
(copies in both experiments' plots dirs).
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk_postproc as tk  # noqa: E402
from plot_tk_mix import (SPANS, build_spans, full_panel, holdout_panel,  # noqa: E402
                         index_series, rank_blend, sim_wide)

from foundation.market_series import ruonia_daily_rate  # noqa: E402

E15_COLORS = ["#2F6DA3", "#5B93C4", "#8FB8DC"]   # cool family
E16_COLORS = ["#C0392B", "#D96C48", "#E89B77"]   # warm family


def load_exp(exp: int, rank_panel: pd.DataFrame,
             draw_panel: pd.DataFrame | None = None) -> dict:
    """Ranking (top-3 by select-Martin) is computed on rank_panel WITHOUT the
    holdout, so opening 2024+ can never change which curves are shown; the
    curves themselves are then built on draw_panel."""
    if draw_panel is None:
        draw_panel = rank_panel
    exp_dir = Path("experiments") / f"exp_{exp}"
    factors, _ = tk.load_selected_factors(exp_dir, top_fallback=5)
    singles = {}
    draw_wides = []
    for f in factors:
        F_rank = tk.factor_wide(f["code"], rank_panel)
        martin = sim_wide(F_rank, rank_panel, SPANS["select"])["martin"]
        F_draw = F_rank if draw_panel is rank_panel else tk.factor_wide(f["code"], draw_panel)
        draw_wides.append(F_draw)
        singles[f["short_id"]] = {"F": F_draw, "select_martin": float(martin)}
    top3 = sorted(singles, key=lambda sid: -singles[sid]["select_martin"])[:3]
    return {"name": f"exp_{exp}", "singles": singles, "top3": top3,
            "mix_F": rank_blend(draw_wides), "n": len(draw_wides)}


def eq_of(F: pd.DataFrame, panel: pd.DataFrame, span) -> pd.Series:
    eq = sim_wide(F, panel, span)["equity"]
    return eq / eq.iloc[0]


def draw(span_key: str, exps: list[dict], panel: pd.DataFrame, out_pdf: Path,
         title_suffix: str) -> None:
    span = SPANS[span_key]
    tk.setup_house_style()
    fig, ax = plt.subplots(figsize=(13.2, 6.6))
    if span_key == "full":
        # подписи зон внизу, легенда вверху слева: не пересекаются
        ax.axvspan(SPANS["fit"][0], SPANS["fit"][1], color="#e8eaf0", alpha=0.8)
        ax.axvspan(SPANS["select"][0], SPANS["select"][1], color="#f7ecd4", alpha=0.8)
        ax.text(pd.Timestamp("2017-01-01"), 0.025, "подбор (fit)\n2014–2019",
                transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                color="#5a6472", fontsize=9)
        ax.text(pd.Timestamp("2022-01-01"), 0.025, "отбор (select)\n2020–2023",
                transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                color="#8a7340", fontsize=9)
        if "test" in SPANS:
            ax.axvspan(SPANS["test"][0], SPANS["test"][1], color="#f7dcd7", alpha=0.8)
            mid = SPANS["test"][0] + (SPANS["test"][1] - SPANS["test"][0]) / 2
            ax.text(mid, 0.025, "тест (холдаут) 2024+\nв отборе не участвовал",
                    transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                    color="#9c4a3c", fontsize=9)

    for e, colors, mix_color in ((exps[0], E15_COLORS, "#16324f"),
                                 (exps[1], E16_COLORS, "#7a1f12")):
        for i, sid in enumerate(e["top3"]):
            eq = eq_of(e["singles"][sid]["F"], panel, span)
            ax.plot(eq.index, eq.values, lw=1.0, color=colors[i], alpha=0.9,
                    label=f"{e['name']} фактор {sid} (x{eq.iloc[-1]:.2f})")
        mix_eq = eq_of(e["mix_F"], panel, span)
        ax.plot(mix_eq.index, mix_eq.values, lw=2.6, color=mix_color,
                label=f"{e['name']} смесь {e['n']} факторов (x{mix_eq.iloc[-1]:.2f})")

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
    if hi / max(lo, 1e-9) > 30:   # широкий диапазон: подписи только на декадах
        ax.yaxis.set_minor_formatter(mticker.NullFormatter())
    else:
        ax.yaxis.set_minor_formatter(fmt)
    ax.set_ylabel("рост капитала, во сколько раз (лог-шкала)")
    ax.set_title("exp_15 (Martin ratio) против exp_16 (net_pnl − 12.4·Ulcer):\n"
                 f"топ-3 одиночных фактора и смесь каждого, {title_suffix}", fontsize=11)
    holdout_note = ("Тест (холдаут) 2024+ вскрыт по решению от 17.07.2026; состав кривых "
                    "зафиксирован по select и по холдауту не пересматривался."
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
    plt.close(fig)


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-holdout", action="store_true",
                    help="вскрыть тест 2024+ (нужен ALPHA_PARTITION=test; только по явной команде)")
    a = ap.parse_args()

    from foundation.panel_loader import load_panel
    from foundation.holdout_lock import sanction_holdout_open
    rank_panel = full_panel(load_panel)   # ранжирование всегда БЕЗ холдаута
    if a.include_holdout:
        sanction_holdout_open("plot_tk_compare")   # fail-closed: needs ALPHA_HOLDOUT_OK=1
        panel = holdout_panel(load_panel)
        panel_end = panel.index.get_level_values("begin").max()
        build_spans(include_holdout=True, panel_end=panel_end)
        full_suffix = f"весь период 2014–{panel_end.year}"
    else:
        build_spans()
        panel = rank_panel
        full_suffix = "весь период 2014–2023"

    exps = [load_exp(15, rank_panel, panel), load_exp(16, rank_panel, panel)]

    out_dir = Path("experiments/exp_tk")
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [("full", out_dir / "fig_growth_compare_full.pdf", full_suffix),
            ("select", out_dir / "fig_growth_compare_select.pdf", "отбор (select) 2020–2023")]
    if a.include_holdout:
        jobs.append(("test", out_dir / "fig_growth_compare_test.pdf",
                     f"тест (холдаут) 2024–{SPANS['test'][1].year}"))
    for span_key, out_pdf, suffix in jobs:
        draw(span_key, exps, panel, out_pdf, suffix)
        for exp in (15, 16):
            shutil.copy2(out_pdf, Path(f"experiments/exp_{exp}/plots") / out_pdf.name)
        print(f"{span_key}: {out_pdf}")


if __name__ == "__main__":
    main()
