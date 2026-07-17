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
from plot_tk_mix import (SPANS, build_spans, full_panel, index_series,  # noqa: E402
                         rank_blend, sim_wide)

from foundation.market_series import ruonia_daily_rate  # noqa: E402

E15_COLORS = ["#2F6DA3", "#5B93C4", "#8FB8DC"]   # cool family
E16_COLORS = ["#C0392B", "#D96C48", "#E89B77"]   # warm family


def load_exp(exp: int, panel: pd.DataFrame) -> dict:
    exp_dir = Path("experiments") / f"exp_{exp}"
    factors, _ = tk.load_selected_factors(exp_dir, top_fallback=5)
    singles = {}
    wides = []
    for f in factors:
        F = tk.factor_wide(f["code"], panel)
        wides.append(F)
        martin = sim_wide(F, panel, SPANS["select"])["martin"]
        singles[f["short_id"]] = {"F": F, "select_martin": float(martin)}
    top3 = sorted(singles, key=lambda sid: -singles[sid]["select_martin"])[:3]
    return {"name": f"exp_{exp}", "singles": singles, "top3": top3,
            "mix_F": rank_blend(wides), "n": len(wides)}


def eq_of(F: pd.DataFrame, panel: pd.DataFrame, span) -> pd.Series:
    eq = sim_wide(F, panel, span)["equity"]
    return eq / eq.iloc[0]


def draw(span_key: str, exps: list[dict], panel: pd.DataFrame, out_pdf: Path,
         title_suffix: str) -> None:
    span = SPANS[span_key]
    tk.setup_house_style()
    fig, ax = plt.subplots(figsize=(13.2, 6.6))
    if span_key == "full":
        ax.axvspan(SPANS["fit"][0], SPANS["fit"][1], color="#e8eaf0", alpha=0.8)
        ax.axvspan(SPANS["select"][0], SPANS["select"][1], color="#f7ecd4", alpha=0.8)
        ax.text(pd.Timestamp("2016-10-01"), 0.965, "подбор (fit) 2014–2019",
                transform=ax.get_xaxis_transform(), ha="center", color="#5a6472", fontsize=9)
        ax.text(pd.Timestamp("2021-12-01"), 0.965, "тест (select) 2020–2023",
                transform=ax.get_xaxis_transform(), ha="center", color="#8a7340", fontsize=9)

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
    ax.yaxis.set_minor_formatter(fmt)
    ax.set_ylabel("рост капитала, во сколько раз (лог-шкала)")
    ax.set_title("exp_15 (Martin ratio) против exp_16 (net_pnl − 12.4·Ulcer): "
                 f"топ-3 одиночных фактора и смесь каждого, {title_suffix}", fontsize=12)
    ax.annotate("Книга топ-10/дроп-1. Смесь: равные веса кросс-секционных рангов всех допущенных "
                "факторов. Комиссия 3 б.п. с каждой сделки. Холдаут 2024+ не используется.",
                (0.01, -0.12), xycoords="axes fraction", fontsize=8, color="#5a6472")
    ax.legend(loc="upper left", fontsize=8, ncol=2)
    fig.tight_layout()
    fig.savefig(out_pdf)
    plt.close(fig)


def main() -> None:
    build_spans()
    from foundation.panel_loader import load_panel
    panel = full_panel(load_panel)
    exps = [load_exp(15, panel), load_exp(16, panel)]

    out_dir = Path("experiments/exp_tk")
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [("full", out_dir / "fig_growth_compare_full.pdf", "весь период 2014–2023"),
            ("select", out_dir / "fig_growth_compare_select.pdf", "тест (select) 2020–2023")]
    for span_key, out_pdf, suffix in jobs:
        draw(span_key, exps, panel, out_pdf, suffix)
        for exp in (15, 16):
            shutil.copy2(out_pdf, Path(f"experiments/exp_{exp}/plots") / out_pdf.name)
        print(f"{span_key}: {out_pdf}")


if __name__ == "__main__":
    main()
