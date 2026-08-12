#!/usr/bin/env python
"""Таблицы отчёта holdout26_b1 из артефактов пересчёта (gen/tab_*.tex).

Источники: exp_NN/metrics.json (блоки mixes.p21 / mixes.nosign),
exp_22/benchmarks_metrics.json, exp_NN/daily_{p21,nosign}.csv,
exp_22/benchmarks_daily.csv. Руками числа в таблицы не вписываются.

Запуск: .venv/bin/python experiments/holdout26_b1/report_src/make_tables.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
GEN = Path(__file__).resolve().parent / "gen"
GEN.mkdir(exist_ok=True)

EXPS = {22: ("F2 IC", 347), 23: ("F3 ICIR", 368), 24: ("F4 ricir", 262)}
MIX_RU = {"p21": "П-21", "nosign": "без знаков"}


def _pct(v: float, signed: bool = True) -> str:
    s = f"{v * 100:+.2f}" if signed else f"{v * 100:.2f}"
    if s.startswith("-"):
        return f"$-{s[1:]}$\\,\\%"
    return f"${s}$\\,\\%"


def _num(v: float) -> str:
    if v != v:
        return "—"
    return f"${v:+.2f}$"


def _row(name: str, m: dict, bold: bool = False) -> str:
    cells = [_pct(m["net_pnl"]), _num(m["sharpe"]), _num(m["calmar"]),
             _pct(m["max_drawdown"], signed=False), _num(m.get("sortino", float("nan"))),
             _pct(m["cagr"])]
    if bold:
        cells = [f"\\bfseries {c}" for c in cells]
        name = f"\\bfseries {name}"
    return name + " & " + " & ".join(cells) + r" \\"


def tab_metrics() -> None:
    lines = [r"\begin{tabular}{lrrrrrr}", r"\toprule",
             r"вариант & PnL & Sharpe & Calmar & MDD & Sortino & CAGR \\",
             r"\midrule"]
    payloads = {e: json.loads((BASE / f"exp_{e}/metrics.json").read_text()) for e in EXPS}
    best = max(EXPS, key=lambda e: payloads[e]["mixes"]["p21"]["metrics"]["net_pnl"])
    for mix in ("p21", "nosign"):
        for e, (fit, nfac) in EXPS.items():
            m = payloads[e]["mixes"][mix]["metrics"]
            name = f"exp\\_{e} ({fit}, {nfac}) {MIX_RU[mix]}"
            lines.append(_row(name, m, bold=(mix == "p21" and e == best)))
        lines.append(r"\midrule")
    bm = json.loads((BASE / "exp_22/benchmarks_metrics.json").read_text())
    lines.append(_row("MCFTRR (индекс полной доходности)", bm["mcftrr"]))
    lines.append(_row("IMOEX (ценовой, без дивидендов)", bm["imoex"]))
    ru = bm["ruonia"]
    lines.append("RUONIA (кэш под ставку) & " + _pct(ru["net_pnl"]) +
                 " & — & — & " + _pct(ru["max_drawdown"], signed=False) +
                 " & — & " + _pct(ru["cagr"]) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (GEN / "tab_metrics.tex").write_text("\n".join(lines) + "\n")
    print("wrote gen/tab_metrics.tex")


def tab_monthly() -> None:
    cols: dict[str, pd.Series] = {}
    for e in EXPS:
        r = pd.read_csv(BASE / f"exp_{e}/daily_p21.csv", index_col=0,
                        parse_dates=True)["net"].fillna(0)
        cols[f"exp\\_{e}"] = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    bench = pd.read_csv(BASE / "exp_22/benchmarks_daily.csv", index_col=0, parse_dates=True)
    for col, name in (("mcftrr_ret", "MCFTRR"), ("imoex_ret", "IMOEX"),
                      ("ruonia_ret", "RUONIA")):
        r = bench[col].fillna(0)
        cols[name] = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    df = pd.DataFrame(cols)
    lines = [r"\begin{tabular}{lrrrrrr}", r"\toprule",
             r"месяц & exp\_22 & exp\_23 & exp\_24 & MCFTRR & IMOEX & RUONIA \\",
             r"\midrule"]
    for period, row in df.iterrows():
        cells = " & ".join(_pct(v) for v in row)
        lines.append(f"{period.strftime('%Y-%m')} & {cells} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (GEN / "tab_monthly.tex").write_text("\n".join(lines) + "\n")
    print("wrote gen/tab_monthly.tex")


def main() -> None:
    tab_metrics()
    tab_monthly()


if __name__ == "__main__":
    main()
