#!/usr/bin/env python
"""Таблицы отчёта «Книга B2 exp_22 k3/drop2 за 2026 год» (docs/holdout26_b2_k3n2_src/gen).

Каждый tab_*.tex содержит ПОЛНЫЙ tabular/longtable: tectonic не собирает
\\input тела внутри tabular. Числа только из файлов данных, руками ничего
не вписывается.

Входы: experiments/holdout26_b2/trades_2026/, experiments/holdout26_b2/sweep_fit/,
docs/holdout26_b2_k3n2_src/catalog_exp22.json (для tab_factors; если каталога
ещё нет, таблица пропускается с warnings.warn).
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "experiments" / "holdout26_b2" / "trades_2026"
SWEEP = ROOT / "experiments" / "holdout26_b2" / "sweep_fit"
DOC = ROOT / "docs" / "holdout26_b2_k3n2_src"
GEN = DOC / "gen"
CATALOG = DOC / "catalog_exp22.json"


def _w(name: str, text: str) -> None:
    GEN.mkdir(parents=True, exist_ok=True)
    (GEN / name).write_text(text)
    print("wrote", name)


def _esc(s: str) -> str:
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"),
                 ("#", r"\#"), ("_", r"\_"), ("{", r"\{"), ("}", r"\}"),
                 ("^", r"\^{}"), ("~", r"\~{}"), ("$", r"\$")):
        s = s.replace(a, b)
    return s


def _sortino(net: pd.Series) -> float:
    neg = net[net < 0.0]
    if len(neg) < 3 or float(neg.std(ddof=1)) <= 0:
        return float("nan")
    return float(net.mean() / neg.std(ddof=1) * np.sqrt(252.0))


def _fmt(v, spec=".2f", plus=False) -> str:
    if v is None or (isinstance(v, float) and v != v):
        return "—"
    return format(v, ("+" if plus else "") + spec)


def _price(v) -> str:
    if v is None or (isinstance(v, float) and v != v):
        return "—"
    v = float(v)
    if v >= 10000:
        return f"{v:,.0f}".replace(",", "\\,")
    if v >= 1000:
        return f"{v:,.0f}".replace(",", "\\,")
    if v >= 100:
        return f"{v:.1f}"
    if v >= 1:
        return f"{v:.2f}"
    return f"{v:.4f}"


def tab_map() -> None:
    combos = json.loads((SWEEP / "exp_22" / "metrics.json").read_text())
    m = combos["windows"]["w202601"]["combos"]["k3n2"]
    bench = json.loads((SWEEP / "benchmarks_w202601.json").read_text())
    eq = pd.read_csv(DATA / "equity_daily.csv", index_col=0, parse_dates=True)
    trades = pd.read_csv(DATA / "trades.csv")
    summary = json.loads((DATA / "summary.json").read_text())
    srt = _sortino(eq["net"])
    beta = summary["metrics"]["realized_beta"]
    rows = [
        ("B2 exp\\_22 k3/drop2", m["net_pnl"], m["sharpe"], srt,
         m["max_drawdown"], m["calmar"]),
        ("RUONIA", bench["ruonia"]["net_pnl"], bench["ruonia"]["sharpe"],
         bench["ruonia"]["sortino"], bench["ruonia"]["max_drawdown"],
         bench["ruonia"]["calmar"]),
        ("MCFTRR (полная доходность)", bench["mcftrr"]["net_pnl"],
         bench["mcftrr"]["sharpe"], bench["mcftrr"]["sortino"],
         bench["mcftrr"]["max_drawdown"], bench["mcftrr"]["calmar"]),
        ("IMOEX (ценовой)", bench["imoex"]["net_pnl"], bench["imoex"]["sharpe"],
         bench["imoex"]["sortino"], bench["imoex"]["max_drawdown"],
         bench["imoex"]["calmar"]),
    ]
    lines = [
        "\\begin{tabular}{lrrrrr}", "\\toprule",
        "ряд & PnL, \\% & Sharpe & Sortino & MDD, \\% & Calmar \\\\",
        "\\midrule",
    ]
    for name, pnl, sh, so, mdd, cal in rows:
        lines.append(f"{name} & {_fmt(pnl * 100, '.1f', True)} & "
                     f"{_fmt(sh, '.2f', True)} & {_fmt(so, '.2f', True)} & "
                     f"{_fmt(mdd * 100, '.1f')} & {_fmt(cal, '.2f', True)} \\\\")
    del trades, beta
    lines += ["\\bottomrule", "\\end{tabular}"]
    _w("tab_map.tex", "\n".join(lines) + "\n")


def tab_windows() -> None:
    """Сравнение B1 и B2 на пяти выборках: net PnL против RUONIA."""
    wins = ["full", "val", "w202501", "w202601", "w202603"]
    win_ru = {"full": "full 2014--07.2026", "val": "val 2023--2024",
              "w202501": "01.2025--07.2026", "w202601": "01--07.2026",
              "w202603": "03--07.2026"}
    ruonia = {}
    for w in wins:
        b = json.loads((SWEEP / f"benchmarks_{w}.json").read_text())
        ruonia[w] = b["ruonia"]["net_pnl"]

    def pnl(book: str, set_: str, tag: str) -> dict[str, float]:
        p = (ROOT / "experiments" / f"holdout26_{book}" / "sweep_fit" / set_
             / "metrics.json")
        m = json.loads(p.read_text())["windows"]
        return {w: m[w]["combos"][tag]["net_pnl"] for w in wins}

    b1 = [("exp\\_23 k=3/drop-1", pnl("b1", "exp_23", "k3n1")),
          ("exp\\_22 k=4/drop-1", pnl("b1", "exp_22", "k4n1"))]
    b2 = [("exp\\_22 k=3/drop-1", pnl("b2", "exp_22", "k3n1")),
          ("exp\\_22 k=3/drop-2", pnl("b2", "exp_22", "k3n2")),
          ("exp\\_23 k=5/drop-2", pnl("b2", "exp_23", "k5n2")),
          ("alpha158 k=10/drop-1", pnl("b2", "pool_a158", "k10n1"))]

    def block(title: str, cols: list, bold_tag: str | None) -> list[str]:
        ncol = len(cols) + 2
        out = [f"\\multicolumn{{{ncol}}}{{l}}{{\\textbf{{{title}}}}} \\\\",
               "\\midrule",
               "выборка & RUONIA & " + " & ".join(
                   ("\\textbf{" + n + "}" if n == bold_tag else n)
                   for n, _ in cols) + " \\\\",
               "\\midrule"]
        for w in wins:
            cells = [win_ru[w], _fmt(ruonia[w] * 100, ".1f", True)]
            for name, d in cols:
                v = _fmt(d[w] * 100, ".1f", True)
                cells.append("\\textbf{" + v + "}" if name == bold_tag else v)
            out.append(" & ".join(cells) + " \\\\")
        out.append("\\midrule")
        wins_beat = ["окон лучше RUONIA", "---"]
        for name, d in cols:
            n_beat = sum(1 for w in wins if d[w] > ruonia[w])
            cell = f"{n_beat}/5"
            wins_beat.append("\\textbf{" + cell + "}" if name == bold_tag
                             else cell)
        out.append(" & ".join(wins_beat) + " \\\\")
        return out

    lines = ["\\begin{tabular}{lrrrrr}", "\\toprule"]
    lines += block("B1 long-only, net PnL", b1, None)
    lines += ["\\addlinespace[6pt]"]
    lines += block("B2 бета-нейтральный, net PnL", b2, "exp\\_22 k=3/drop-2")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _w("tab_windows.tex", "\n".join(lines) + "\n")


def tab_metrics() -> None:
    combos = json.loads((SWEEP / "exp_22" / "metrics.json").read_text())["windows"]
    tags = ["k3n2", "k3n1", "k2n1", "k5n2", "k10n1"]
    win = combos["w202601"]["combos"]
    lines = [
        "\\begin{tabular}{lrrrrrrr}", "\\toprule",
        "пара & PnL, \\% & Sharpe & MDD, \\% & Calmar & Martin & "
        "бета & оборот \\\\",
        "\\midrule",
    ]
    for t in tags:
        m = win.get(t)
        if m is None:
            continue
        mark = "\\textbf" if t == "k3n2" else ""
        cell = (lambda s, mk=mark: f"{mk}{{{s}}}" if mk else s)
        lines.append(" & ".join([
            cell(t.replace("k", "k=").replace("n", "/drop-")),
            cell(_fmt(m["net_pnl"] * 100, ".1f", True)),
            cell(_fmt(m["sharpe"], ".2f", True)),
            cell(_fmt(m["max_drawdown"] * 100, ".1f")),
            cell(_fmt(m["calmar"], ".2f", True)),
            cell(_fmt(m["martin"], ".2f", True)),
            cell(_fmt(m["b2_realized_beta"], ".2f", True)),
            cell(_fmt(m["b2_turnover_ann"], ".0f")),
        ]) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _w("tab_metrics.tex", "\n".join(lines) + "\n")


def _dd(s: str | float) -> str:
    if not isinstance(s, str) or not s:
        return "—"
    d = pd.Timestamp(s)
    return d.strftime("%d.%m.%y")


def tab_trades() -> None:
    tr = pd.read_csv(DATA / "trades.csv")
    lines = [
        "{\\scriptsize",
        "\\setlength{\\tabcolsep}{3.5pt}",
        "\\begin{longtable}{llrrrrrrrr}",
        "\\toprule",
        "тикер & сторона & вход & цена & выход & цена & дней & сигнал & "
        "ранг & PnL, п.п. \\\\",
        "\\midrule", "\\endhead",
        "\\bottomrule", "\\endfoot",
    ]
    for t in tr.itertuples():
        rank = ("—" if pd.isna(t.comp_rank_entry)
                else f"{int(t.comp_rank_entry)}/{int(t.n_live_entry)}")
        exit_d = _dd(t.exit_date if isinstance(t.exit_date, str) else "")
        exit_p = _price(t.exit_price)
        star = "$^{*}$" if t.entered_before_window else ""
        opn = ""
        if t.exit_reason == "open_at_window_end":
            exit_d = "откр."
        side = "L" if t.side == "long" else "S"
        lines.append(
            f"{t.ticker}{star} & {side} & {_dd(t.entry_date)} & "
            f"{_price(t.entry_price)} & {exit_d}{opn} & {exit_p} & "
            f"{int(t.bars_held)} & {_fmt(t.comp_entry, '.3f', True)} & {rank} & "
            f"{_fmt(t.net_pnl_pct, '.2f', True)} \\\\")
    lines += ["\\end{longtable}", "}"]
    _w("tab_trades.tex", "\n".join(lines) + "\n")


def tab_trade_factors() -> None:
    tr = pd.read_csv(DATA / "trades.csv")
    lines = [
        "{\\scriptsize",
        "\\setlength{\\tabcolsep}{4pt}",
        "\\begin{longtable}{lllp{10.1cm}}",
        "\\toprule",
        "тикер & сторона & дата сигнала & топ-5 факторов по вкладу в сигнал, "
        "бп ранга \\\\",
        "\\midrule", "\\endhead",
        "\\bottomrule", "\\endfoot",
    ]
    for t in tr.itertuples():
        top = _esc(str(t.top5_factors_entry))
        side = "L" if t.side == "long" else "S"
        lines.append(f"{t.ticker} & {side} & {_dd(t.signal_date_entry)} & "
                     f"\\texttt{{{top}}} \\\\")
    lines += ["\\end{longtable}", "}"]
    _w("tab_trade_factors.tex", "\n".join(lines) + "\n")


def _brk(s: str) -> str:
    """Точки переноса внутри длинных формул, чтобы текст не выходил за поля."""
    for ch in "(),+*/=":
        s = s.replace(ch, ch + "\\allowbreak{}")
    return s


def tab_factors() -> None:
    if not CATALOG.is_file():
        warnings.warn("нет catalog_exp22.json, tab_factors пропущена")
        return
    cat = json.loads(CATALOG.read_text())
    seeds = [c for c in cat if c["source"] == "seed"]
    evolved = [c for c in cat if c["source"] != "seed"]
    # обе таблицы отсортированы по эффективному RankIC (знак x RankIC),
    # наибольший сверху: после знака корреляция каждого фактора с будущей
    # доходностью положительна, порядок совпадает с силой сигнала
    key = lambda c: (-(c.get("sign_fit", 1.0) * (c.get("rank_ic") or 0.0)),
                     c["fid"])  # noqa: E731
    seeds.sort(key=key)
    evolved.sort(key=key)

    def table(recs: list[dict], name: str) -> None:
        lines = [
            "{\\scriptsize",
            "\\setlength{\\tabcolsep}{3.5pt}",
            "\\begin{longtable}{l@{\\hspace{4pt}}c r p{11.9cm}}",
            "\\toprule",
            "фактор & знак & корреляция, \\% & описание, изменения эволюции, "
            "формула \\\\",
            "\\midrule", "\\endhead",
            "\\bottomrule", "\\endfoot",
        ]
        for c in recs:
            fid = f"\\texttt{{{c['fid'][:8]}}}"
            lib = "б" if c.get("in_library") else ""
            sign = "$-$" if c.get("sign_fit", 1.0) < 0 else "$+$"
            eff = c.get("sign_fit", 1.0) * (c.get("rank_ic") or float("nan"))
            ric = _fmt(eff * 100, ".1f", True)
            formula = _brk(_esc(c.get("formula") or ""))
            meaning = _esc(c.get("meaning") or "")
            evolution = _esc(c.get("evolution") or "")
            lines.append(
                f"{fid}{lib} & {sign} & {ric} & "
                f"{meaning} {evolution} \\newline "
                f"\\texttt{{\\fontsize{{6.4}}{{7.6}}\\selectfont {formula}}} \\\\"
                "[1.5pt]")
        lines += ["\\end{longtable}", "}"]
        _w(name, "\n".join(lines) + "\n")

    table(seeds, "tab_factors_seed.tex")
    table(evolved, "tab_factors_evolved.tex")


if __name__ == "__main__":
    tab_windows()
    tab_map()
    tab_metrics()
    tab_trades()
    tab_trade_factors()
    tab_factors()
