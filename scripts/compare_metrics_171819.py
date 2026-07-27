#!/usr/bin/env python3
"""Comparison of exp_17/18/19 (equal-rank mix of ALL admitted factors) vs RUONIA and IMOEX,
per span: full (2014+), val (2022-2023), test (2024+). Metrics: growth x, CAGR, Sharpe,
Calmar, MDD, Sortino. Book: top-10/drop-1, 3 bp. Sharpe/Sortino are excess over RUONIA.

Needs ALPHA_HOLDOUT_OK=1 (+ ALPHA_PARTITION=test) — reads the 2024+ holdout deliberately.
Writes experiments/exp_tk_abc/compare_171819.{md,json}.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
_HELPER = str(Path(__file__).resolve().parents[1] / "src" / "alpha_factors")
if _HELPER not in sys.path:
    sys.path.insert(0, _HELPER)
import tk_postproc as tk  # noqa: E402
from plot_tk_mix import (SPANS, build_spans, full_panel, holdout_panel,  # noqa: E402
                         index_series, rank_blend, sim_wide)
from foundation.market_series import ruonia_daily_rate  # noqa: E402

FIT = {17: "tk_pnl_ulcer", 18: "ricir", 19: "rank_ic"}


def bench_metrics(eq, ruonia_daily) -> dict:
    eq = eq.dropna()
    growth = float(eq.iloc[-1] / eq.iloc[0])
    years = len(eq) / 252.0
    cagr = growth ** (1 / years) - 1 if years > 0 else 0.0
    ret = eq.pct_change().dropna()
    ex = ret - ruonia_daily.reindex(ret.index).fillna(0.0)
    sharpe = float(ex.mean() / ex.std() * math.sqrt(252)) if ex.std() > 1e-12 else 0.0
    dn = ex[ex < 0]
    sortino = float(ex.mean() / dn.std() * math.sqrt(252)) if len(dn) > 1 and dn.std() > 1e-12 else 0.0
    peak = eq.cummax()
    mdd = float(-(eq / peak - 1.0).min())
    calmar = float(cagr / mdd) if mdd > 1e-9 else float("nan")
    return dict(growth=growth, cagr=cagr, sharpe=sharpe, sortino=sortino, mdd=mdd, calmar=calmar)


def mix_metrics(sim) -> dict:
    return dict(growth=1.0 + float(sim["net_pnl"]), cagr=float(sim.get("cagr", float("nan"))),
                sharpe=float(sim["sharpe"]), sortino=float(sim["sortino"]),
                mdd=float(sim["max_drawdown"]), calmar=float(sim["calmar"]))


def main() -> None:
    from foundation.panel_loader import load_panel
    from foundation.holdout_lock import sanction_holdout_open
    sanction_holdout_open("compare_metrics_171819")
    panel = holdout_panel(load_panel)
    end = panel.index.get_level_values("begin").max()
    build_spans(include_holdout=True, panel_end=end)
    ruonia = ruonia_daily_rate(panel)

    mixes = {}
    for n in (17, 18, 19):
        factors, _ = tk.load_selected_factors(Path(f"experiments/exp_{n}"), top_fallback=5)
        mixes[n] = rank_blend([tk.factor_wide(f["code"], panel) for f in factors])
        print(f"exp_{n}: mix из {len(factors)} факторов", file=sys.stderr)

    spans = [("full", f"весь период 2014–{end.year}"), ("select", "отбор (val) 2022–2023"),
             ("test", "тест (холдаут) 2024+")]
    result = {}
    for sk, slabel in spans:
        sp = SPANS[sk]
        rows = {}
        for n in (17, 18, 19):
            rows[f"exp_{n} · {FIT[n]}"] = mix_metrics(sim_wide(mixes[n], panel, sp))
        rows["RUONIA (кэш)"] = bench_metrics((1.0 + tk.slice_span(ruonia, sp)).cumprod(), ruonia)
        rows["IMOEX (индекс)"] = bench_metrics(index_series(panel, "imoex", sp), ruonia)
        result[slabel] = rows

    cols = [("growth", "рост×"), ("cagr", "CAGR"), ("sharpe", "Sharpe"),
            ("calmar", "Calmar"), ("mdd", "MDD"), ("sortino", "Sortino")]

    def fmt(c, v):
        if v != v:
            return "—"
        if c == "growth":
            return f"×{v:.2f}"
        if c == "cagr":
            return f"{v:+.0%}"
        if c == "mdd":
            return f"{v:.0%}"
        if c == "calmar":
            return f"{v:.2f}"
        return f"{v:+.2f}"

    lines = ["# exp_17/18/19 · смесь всех отобранных против RUONIA и IMOEX", ""]
    for slabel, rows in result.items():
        lines += [f"## {slabel}", "",
                  "| стратегия | " + " | ".join(h for _, h in cols) + " |",
                  "|" + "---|" * (len(cols) + 1)]
        for name, m in rows.items():
            lines.append("| " + name + " | " + " | ".join(fmt(c, m[c]) for c, _ in cols) + " |")
        lines.append("")
    md = "\n".join(lines)
    print(md)
    out = Path("experiments/exp_tk_abc")
    out.mkdir(parents=True, exist_ok=True)
    (out / "compare_171819.md").write_text(md)
    (out / "compare_171819.json").write_text(json.dumps(result, indent=2, default=float))
    print(f"\nwrote {out}/compare_171819.md and .json", file=sys.stderr)


if __name__ == "__main__":
    main()
