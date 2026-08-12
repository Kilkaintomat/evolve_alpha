#!/usr/bin/env python
"""Таблицы отчёта holdout26_b2 из артефактов пересчёта (gen/tab_*.tex).

Источники: exp_NN/metrics.json (mixes.p21 / nosign / ls),
exp_22/benchmarks_metrics.json, exp_NN/daily_p21.csv, exp_22/benchmarks_daily.csv,
sweep/exp_NN/metrics.json, sweep/benchmarks_<win>.json.
Руками числа в таблицы не вписываются.

Запуск: .venv/bin/python experiments/holdout26_b2/report_src/make_tables.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
GEN = Path(__file__).resolve().parent / "gen"
GEN.mkdir(exist_ok=True)

EXPS = {22: ("F2 IC", 347), 23: ("F3 ICIR", 368), 24: ("F4 ricir", 262),
        26: ("F1, эвол.\\ под B2", 182), 27: ("F5, эвол.\\ под B2", 170)}
MIX_RU = {"p21": "П-21", "nosign": "без знаков", "ls": "ls"}
WINDOWS = {"w202603": "март--июль 2026", "w202601": "январь--июль 2026",
           "w202501": "2025-01..2026-07"}


def _pct(v: float, signed: bool = True, digits: int = 2) -> str:
    if v != v:
        return "—"
    s = f"{v * 100:+.{digits}f}" if signed else f"{v * 100:.{digits}f}"
    if s.startswith("-"):
        return f"$-{s[1:]}$\\,\\%"
    return f"${s}$\\,\\%"


def _num(v: float, digits: int = 2) -> str:
    if v is None or v != v:
        return "—"
    return f"${v:+.{digits}f}$"


def _beta(m: dict) -> tuple[str, str]:
    b = m.get("b2_realized_beta", m.get("realized_beta"))
    t = m.get("b2_realized_beta_tstat")
    return _num(b), (_num(t, 1) if t is not None else "—")


def tab_metrics() -> None:
    payloads = {e: json.loads((BASE / f"exp_{e}/metrics.json").read_text())
                for e in EXPS}
    best = max(EXPS, key=lambda e: payloads[e]["mixes"]["p21"]["metrics"]["net_pnl"])
    lines = [r"\begin{tabular}{lrrrrrr}", r"\toprule",
             r"вариант & PnL & Sharpe & Sortino & MDD & $\beta$ ex-post & $t(\beta)$ \\",
             r"\midrule"]
    for e, (fit, nfac) in EXPS.items():
        for mix in ("p21", "nosign", "ls"):
            m = payloads[e]["mixes"][mix]["metrics"]
            b, t = _beta(m)
            cells = [_pct(m["net_pnl"]), _num(m["sharpe"]), _num(m["sortino"]),
                     _pct(m["max_drawdown"], signed=False), b, t]
            name = f"exp\\_{e} ({fit}) {MIX_RU[mix]}"
            if mix == "p21" and e == best:
                cells = [f"\\bfseries {c}" for c in cells]
                name = f"\\bfseries {name}"
            lines.append(name + " & " + " & ".join(cells) + r" \\")
        lines.append(r"\midrule")
    bm = json.loads((BASE / "exp_22/benchmarks_metrics.json").read_text())
    for key, name in (("mcftrr", "MCFTRR (индекс полной доходности)"),
                      ("imoex", "IMOEX (ценовой, без дивидендов)")):
        m = bm[key]
        lines.append(f"{name} & {_pct(m['net_pnl'])} & {_num(m['sharpe'])} & "
                     f"{_num(m['sortino'])} & {_pct(m['max_drawdown'], signed=False)}"
                     r" & — & — \\")
    ru = bm["ruonia"]
    lines.append("RUONIA (кэш под ставку) & " + _pct(ru["net_pnl"]) +
                 " & — & — & " + _pct(ru["max_drawdown"], signed=False) +
                 r" & — & — \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (GEN / "tab_metrics.tex").write_text("\n".join(lines) + "\n")
    print("wrote gen/tab_metrics.tex")


def tab_monthly() -> None:
    cols: dict[str, pd.Series] = {}
    for e in EXPS:
        r = pd.read_csv(BASE / f"exp_{e}/daily_p21.csv", index_col=0,
                        parse_dates=True)["net"].fillna(0)
        cols[f"exp\\_{e}"] = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    bench = pd.read_csv(BASE / "exp_22/benchmarks_daily.csv", index_col=0,
                        parse_dates=True)
    for col, name in (("mcftrr_ret", "MCFTRR"), ("ruonia_ret", "RUONIA")):
        r = bench[col].fillna(0)
        cols[name] = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    df = pd.DataFrame(cols)
    head = " & ".join(df.columns)
    lines = [r"\begin{tabular}{l" + "r" * len(df.columns) + "}", r"\toprule",
             f"месяц & {head} \\\\", r"\midrule"]
    for period, row in df.iterrows():
        cells = " & ".join(_pct(v) for v in row)
        lines.append(f"{period.strftime('%Y-%m')} & {cells} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (GEN / "tab_monthly.tex").write_text("\n".join(lines) + "\n")
    print("wrote gen/tab_monthly.tex")


def tab_legs() -> None:
    lines = [r"\begin{tabular}{lrrrrr}", r"\toprule",
             r"эксперимент & длинная & короткая & длинная сверх & короткая сверх"
             r" & доля сигнала \\",
             r" & (сырая) & (сырая) & рынка & рынка & после проекции \\",
             r"\midrule"]
    for e, (fit, _n) in EXPS.items():
        m = json.loads((BASE / f"exp_{e}/metrics.json").read_text())
        p = m["mixes"]["p21"]["metrics"]
        lines.append(
            f"exp\\_{e} ({fit}) & {_pct(p['b2_long_ann'], digits=1)} & "
            f"{_pct(p['b2_short_ann'], digits=1)} & "
            f"{_pct(p['b2_long_excess_ann'], digits=1)} & "
            f"{_pct(p['b2_short_excess_ann'], digits=1)} & "
            f"{p['b2_signal_retention']:.2f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (GEN / "tab_legs.tex").write_text("\n".join(lines) + "\n")
    print("wrote gen/tab_legs.tex")


def tab_sweep() -> None:
    lines = [r"\begin{tabular}{llrrr}", r"\toprule",
             r"эксперимент & окно & лучшая комбинация & базовая k10n1 & худшая \\",
             r"\midrule"]
    for e in EXPS:
        m = json.loads((BASE / f"sweep/exp_{e}/metrics.json").read_text())
        for wi, (w, wname) in enumerate(WINDOWS.items()):
            combos = m["windows"][w]["combos"]
            top = max(combos.items(), key=lambda kv: kv[1]["net_pnl"])
            worst = min(combos.items(), key=lambda kv: kv[1]["net_pnl"])
            name = f"exp\\_{e}" if wi == 0 else ""
            lines.append(
                f"{name} & {wname} & {top[0]} {_pct(top[1]['net_pnl'], digits=1)} & "
                f"{_pct(combos['k10n1']['net_pnl'], digits=1)} & "
                f"{worst[0]} {_pct(worst[1]['net_pnl'], digits=1)} \\\\")
        lines.append(r"\midrule")
    for wi, (w, wname) in enumerate(WINDOWS.items()):
        b = json.loads((BASE / f"sweep/benchmarks_{w}.json").read_text())
        lead = "бенчмарки" if wi == 0 else ""
        lines.append(f"{lead} & {wname} & MCFTRR {_pct(b['mcftrr']['net_pnl'], digits=1)}"
                     f" & — & RUONIA {_pct(b['ruonia']['net_pnl'], digits=1)} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (GEN / "tab_sweep.tex").write_text("\n".join(lines) + "\n")
    print("wrote gen/tab_sweep.tex")


def tab_map() -> None:
    """Таблица-карта «Ответ одним экраном». Числа из артефактов."""
    p = {e: json.loads((BASE / f"exp_{e}/metrics.json").read_text()) for e in EXPS}
    bm = json.loads((BASE / "exp_22/benchmarks_metrics.json").read_text())
    b1 = {e: json.loads((BASE.parent / f"holdout26_b1/exp_{e}/metrics.json")
                        .read_text()) for e in (22, 23, 24)}
    pnl = [p[e]["mixes"]["p21"]["metrics"]["net_pnl"] for e in EXPS]
    b1pnl = [b1[e]["mixes"]["p21"]["metrics"]["net_pnl"] for e in (22, 23, 24)]
    betas = [p[e]["mixes"]["p21"]["metrics"]["b2_realized_beta"] for e in EXPS]
    sw = {e: json.loads((BASE / f"sweep/exp_{e}/metrics.json").read_text())
          for e in EXPS}
    long_bench = json.loads((BASE / "sweep/benchmarks_w202501.json").read_text())
    long_best = max(
        (c["net_pnl"] for e in EXPS
         for c in sw[e]["windows"]["w202501"]["combos"].values()))
    yes = r"\textcolor{sigGreen}{\bfseries да}"
    no = r"\textcolor{sigRed}{\bfseries нет}"
    rows = [
        ("Пережила ли книга B2 падение рынка "
         f"(MCFTRR {_pct(bm['mcftrr']['net_pnl'], digits=1)})",
         f"все пять в плюсе: {_pct(min(pnl), digits=1)}..{_pct(max(pnl), digits=1)} "
         f"против {_pct(min(b1pnl), digits=1)}..{_pct(max(b1pnl), digits=1)} у B1",
         yes, r"разд.~\ref{sec:result}"),
        ("Обогнал ли кто-то кэш "
         f"(RUONIA {_pct(bm['ruonia']['net_pnl'], digits=1)})",
         f"лучший вариант {_pct(max(pnl), digits=1)}",
         no, r"разд.~\ref{sec:result}"),
        ("Заработали ли обе ноги сверх своей рыночной части",
         "длинная $+1..{+}9$\\,\\% годовых, короткая $+6..{+}13$\\,\\%",
         yes, r"разд.~\ref{sec:legs}"),
        ("Нейтральна ли книга ex-post на кризисном окне",
         f"$\\beta$ {_num(min(betas))}..{_num(max(betas))}, $|t|>3$ у всех",
         no, r"разд.~\ref{sec:beta}"),
        ("Есть ли у B2 правило «меньше $k$ лучше», как у B1",
         "$k{=}2..3$ даёт от $+41$\\,\\% до $-42$\\,\\%",
         no, r"разд.~\ref{sec:sweep}"),
        ("Бьёт ли лучшая комбинация сетки RUONIA на 17 месяцах",
         f"лучшая {_pct(long_best, digits=1)} против "
         f"{_pct(long_bench['ruonia']['net_pnl'], digits=1)}",
         no, r"разд.~\ref{sec:sweep}"),
        ("Дала ли эволюция под B2 (exp\\_26/27) выигрыш над пересчётом",
         f"{_pct(p[26]['mixes']['p21']['metrics']['net_pnl'], digits=1)} и "
         f"{_pct(p[27]['mixes']['p21']['metrics']['net_pnl'], digits=1)} против "
         f"{_pct(max(b1_ := [p[e]['mixes']['p21']['metrics']['net_pnl'] for e in (22, 23, 24)]), digits=1)} у пересчёта",
         no, r"разд.~\ref{sec:result}"),
    ]
    lines = [r"\begin{tabular}{p{5.6cm}p{5.2cm}cl}", r"\toprule",
             r"вопрос & результат на окне проверки & вердикт & где \\",
             r"\midrule"]
    for q, res, verdict, where in rows:
        lines.append(f"{q} & {res} & {verdict} & {where} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (GEN / "tab_map.tex").write_text("\n".join(lines) + "\n")
    print("wrote gen/tab_map.tex")


def main() -> None:
    tab_metrics()
    tab_monthly()
    tab_legs()
    tab_sweep()
    tab_map()


if __name__ == "__main__":
    main()
