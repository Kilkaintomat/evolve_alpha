#!/usr/bin/env python
"""Таблицы отчёта «B1 против B2 по пяти окнам» (docs/holdout26_b1b2_src/gen).

Все числа из metrics.json fit-свипов experiments/holdout26_b{1,2}/sweep_fit
(знаки FIT 2014-2022) и benchmarks_<win>.json. Каждый tab_*.tex содержит
полный tabular (tectonic не собирает \\input тела внутри tabular).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "docs" / "holdout26_b1b2_src" / "gen"

SETS = {"exp_22": "exp\\_22", "exp_23": "exp\\_23", "exp_24": "exp\\_24",
        "pool_a158": "alpha158", "pool_a448": "alpha\\_448"}
WINS = ["full", "val", "w202501", "w202601", "w202603"]
WIN_TEX = {"full": "full 2014--07.26", "val": "VAL 2023--2024",
           "w202501": "TEST 01.25--07.26", "w202601": "01--07.2026",
           "w202603": "03--07.2026"}
TAG = "k10n1"


def _pct(x: float, digits: int = 1) -> str:
    return f"${x * 100:+.{digits}f}$\\,\\%"


def _metrics(book: str, s: str) -> dict:
    p = ROOT / "experiments" / f"holdout26_{book}" / "sweep_fit" / s / "metrics.json"
    return json.loads(p.read_text())["windows"]


def _bench(win: str) -> dict:
    p = ROOT / "experiments" / "holdout26_b1" / "sweep_fit" / f"benchmarks_{win}.json"
    return json.loads(p.read_text())


def _combo(book: str, s: str, win: str) -> dict:
    return _metrics(book, s)[win]["combos"][TAG]


def tab_map() -> str:
    """Карта: окно, диапазон net PnL пяти сетов у каждой книги, бенчмарки."""
    lines = [
        "\\begin{tabular}{@{}lrrrrl@{}}", "\\toprule",
        "окно & B1 (5 сетов) & B2 (5 сетов) & MCFTRR & RUONIA & лучшая книга \\\\",
        "\\midrule"]
    verdicts = {"full": "B1", "val": "B1", "w202501": "B2",
                "w202601": "B2", "w202603": "B2"}
    for w in WINS:
        v1 = [_combo("b1", s, w)["net_pnl"] for s in SETS]
        v2 = [_combo("b2", s, w)["net_pnl"] for s in SETS]
        b = _bench(w)
        d = 0 if w == "full" else 1
        lines.append(
            f"{WIN_TEX[w]} & {_pct(min(v1), d)}..{_pct(max(v1), d)} & "
            f"{_pct(min(v2), d)}..{_pct(max(v2), d)} & "
            f"{_pct(b['mcftrr']['net_pnl'], d)} & "
            f"{_pct(b['ruonia']['net_pnl'], d)} & "
            f"\\textcolor{{cpos}}{{\\bfseries {verdicts[w]}}} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines)


def tab_pnl() -> str:
    """Net PnL по сетам и окнам, обе книги на паре k=10/drop-1."""
    lines = [
        "\\begin{tabular}{@{}llrrrrr@{}}", "\\toprule",
        "сет & книга & " + " & ".join(WIN_TEX[w] for w in WINS) + " \\\\",
        "\\midrule"]
    for s, label in SETS.items():
        for book in ("b1", "b2"):
            cells = [_pct(_combo(book, s, w)["net_pnl"]) for w in WINS]
            name = label if book == "b1" else ""
            lines.append(f"{name} & {book.upper()} & " + " & ".join(cells)
                         + " \\\\")
        lines.append("\\addlinespace[2pt]")
    lines.append("\\midrule")
    for key, name in (("mcftrr", "MCFTRR"), ("imoex", "IMOEX ценовой"),
                      ("ruonia", "RUONIA")):
        cells = [_pct(_bench(w)[key]["net_pnl"]) for w in WINS]
        lines.append(f"{name} & — & " + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines)


def tab_risk() -> str:
    """Риск и издержки на VAL и TEST: Sharpe, MDD, ulcer, оборот, бета."""
    lines = [
        "\\begin{tabular}{@{}llrrrrrrr@{}}", "\\toprule",
        "сет & книга & Sharpe val & Sharpe test & net PnL test & MDD test & "
        "Ulcer test & оборот & бета test \\\\", "\\midrule"]
    for s, label in SETS.items():
        for book in ("b1", "b2"):
            v = _combo(book, s, "val")
            t = _combo(book, s, "w202501")
            to = t["turnover_ann"] if book == "b1" else t["b2_turnover_ann"]
            beta = ("—" if book == "b1"
                    else f"${t['b2_realized_beta']:+.2f}$")
            name = label if book == "b1" else ""
            lines.append(
                f"{name} & {book.upper()} & ${v['sharpe']:+.2f}$ & "
                f"${t['sharpe']:+.2f}$ & {_pct(t['net_pnl'])} & "
                f"{t['max_drawdown'] * 100:.1f}\\,\\% & "
                f"{t['ulcer'] * 100:.1f}\\,\\% & $\\times${to:.0f} & "
                f"{beta} \\\\")
        lines.append("\\addlinespace[2pt]")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines)


def tab_valbest() -> str:
    """Выбор пары по val у каждой книги и его результат вне выборки."""
    out_wins = ["val", "w202501", "w202601", "w202603"]
    lines = [
        "\\begin{tabular}{@{}llcrrrr@{}}", "\\toprule",
        "сет & книга & пара по val & " + " & ".join(WIN_TEX[w] for w in out_wins)
        + " \\\\", "\\midrule"]
    for s, label in SETS.items():
        for book in ("b1", "b2"):
            wins = _metrics(book, s)
            combos = wins["val"]["combos"]
            tag = max(combos, key=lambda t: combos[t]["net_pnl"])
            k, nd = tag[1:].split("n")
            cells = [_pct(wins[w]["combos"][tag]["net_pnl"]) for w in out_wins]
            name = label if book == "b1" else ""
            lines.append(f"{name} & {book.upper()} & $k={k}$, drop {nd} & "
                         + " & ".join(cells) + " \\\\")
        lines.append("\\addlinespace[2pt]")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines)


def tab_legs() -> str:
    """Разложение B2 на ноги: годовые PnL длинной и короткой ноги, TEST."""
    lines = [
        "\\begin{tabular}{@{}lrrrr@{}}", "\\toprule",
        "сет & длинная нога, \\%/год & короткая нога, \\%/год & "
        "net PnL test & бета test \\\\", "\\midrule"]
    for s, label in SETS.items():
        t = _combo("b2", s, "w202501")
        lines.append(
            f"{label} & {_pct(t['b2_long_ann'])} & {_pct(t['b2_short_ann'])} & "
            f"{_pct(t['net_pnl'])} & ${t['b2_realized_beta']:+.2f}$ \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines)


def main() -> None:
    GEN.mkdir(parents=True, exist_ok=True)
    (GEN / "tab_map.tex").write_text(tab_map())
    (GEN / "tab_pnl.tex").write_text(tab_pnl())
    (GEN / "tab_risk.tex").write_text(tab_risk())
    (GEN / "tab_valbest.tex").write_text(tab_valbest())
    (GEN / "tab_legs.tex").write_text(tab_legs())
    print("wrote", sorted(p.name for p in GEN.glob("tab_*.tex")))


if __name__ == "__main__":
    main()
