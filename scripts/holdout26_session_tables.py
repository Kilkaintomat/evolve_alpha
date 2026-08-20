#!/usr/bin/env python
"""Таблицы отчёта сессии 2026-08-07: свипы fit-контура и гонка комбайнеров.

Все числа берутся из metrics.json fit-свипов (знаки FIT 2014-2022) и из
experiments/holdout26_combiners/<set>/<arm>__val.json. Выход: полные tabular
в docs/holdout26_session_src/gen/tab_*.tex (тело внутри tabular через \\input
не собирается tectonic, поэтому каждый файл самодостаточен).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "docs" / "holdout26_session_src" / "gen"
COMB = ROOT / "experiments" / "holdout26_combiners"

SETS = {"exp_22": "exp\\_22 (F2 IC)", "exp_23": "exp\\_23 (F3 ICIR)",
        "exp_24": "exp\\_24 (F4 ricir)", "pool_a158": "alpha158 (пул)",
        "pool_a448": "alpha\\_448 (пул)"}
WINDOWS = ["val", "w202501", "w202601", "w202603"]
WIN_TEX = {"val": "VAL 2023--2024", "w202501": "TEST 01.25--07.26",
           "w202601": "01--07.2026", "w202603": "03--07.2026"}
ARMS = ["equal_rank_fit", "ic_blend", "ridge", "elasticnet", "lightgbm",
        "xgboost", "logreg", "lambdarank", "alstm"]
ARM_TEX = {a: a.replace("_", "\\_") for a in ARMS}


def _pct(x: float) -> str:
    return f"${x * 100:+.1f}$\\,\\%"


def _metrics(book: str, s: str) -> dict:
    p = ROOT / "experiments" / f"holdout26_{book}" / "sweep_fit" / s / "metrics.json"
    return json.loads(p.read_text())["windows"]


def _bench(book: str, win: str) -> dict:
    p = (ROOT / "experiments" / f"holdout26_{book}" / "sweep_fit"
         / f"benchmarks_{win}.json")
    return json.loads(p.read_text())


def tab_sweep(book: str) -> str:
    """Сеты x окна: val-лучшая пара по fit-свипу и её net_pnl вне выборки."""
    lines = [
        "\\begin{tabular}{@{}lcrrrr@{}}", "\\toprule",
        "сет & пара по val & " + " & ".join(WIN_TEX[w] for w in WINDOWS)
        + " \\\\", "\\midrule"]
    for s, label in SETS.items():
        wins = _metrics(book, s)
        combos = wins["val"]["combos"]
        tag = max(combos, key=lambda t: combos[t]["net_pnl"])
        k, nd = tag[1:].split("n")
        cells = [_pct(wins[w]["combos"][tag]["net_pnl"]) for w in WINDOWS]
        lines.append(f"{label} & $k={k}$, drop {nd} & "
                     + " & ".join(cells) + " \\\\")
    lines.append("\\midrule")
    for key, name in (("mcftrr", "MCFTRR"), ("imoex", "IMOEX ценовой"),
                      ("ruonia", "RUONIA")):
        cells = [_pct(_bench(book, w)[key]["net_pnl"]) for w in WINDOWS]
        lines.append(f"{name} & — & " + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines)


def tab_signs() -> str:
    """Цена val-знаков: k10n1, val-контур против fit-контура по окнам."""
    lines = [
        "\\begin{tabular}{@{}llrrrr@{}}", "\\toprule",
        "книга & сет & знаки & VAL 2023--2024 & TEST 01.25--07.26 & "
        "full 2014--07.26 \\\\", "\\midrule"]
    for book in ("b1", "b2"):
        for s, label in SETS.items():
            row = {}
            for signs, root in (("VAL", "sweep"), ("FIT", "sweep_fit")):
                p = (ROOT / "experiments" / f"holdout26_{book}" / root / s
                     / "metrics.json")
                w = json.loads(p.read_text())["windows"]
                row[signs] = [w[x]["combos"]["k10n1"]["net_pnl"]
                              for x in ("val", "w202501", "full")]
            lines.append(
                f"{book.upper()} & {label} & VAL$\\to$FIT & "
                + " & ".join(
                    f"{_pct(a)}$\\to${_pct(b)}"
                    for a, b in zip(row["VAL"], row["FIT"])) + " \\\\")
        if book == "b1":
            lines.append("\\midrule")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines)


def tab_comb(book: str) -> str:
    """Гонка комбайнеров на val: армы по сетам, отсортированы по net_pnl."""
    lines = [
        "\\begin{tabular}{@{}llrrr@{}}", "\\toprule",
        "сет (пара по val) & арм & net\\_pnl & Sharpe & MDD \\\\",
        "\\midrule"]
    first = True
    for s, label in SETS.items():
        rows = []
        for arm in ARMS:
            p = COMB / s / f"{arm}__val.json"
            if not p.is_file():
                continue
            r = json.loads(p.read_text())
            c = r[book]
            rows.append((arm, c["net_pnl"], c.get("sharpe", float("nan")),
                         c.get("max_drawdown", c.get("mdd", float("nan"))),
                         r["best_kn"][book]))
        if not rows:
            continue
        rows.sort(key=lambda t: -t[1])
        if not first:
            lines.append("\\addlinespace")
        first = False
        kn = rows[0][4]
        set_txt = f"{label} ($k={kn['k']}$, drop {kn['n_drop']})"
        for i, (arm, pnl, sh, mdd, _kn) in enumerate(rows[:3]):
            mark = "\\bfseries " if i == 0 else ""
            lines.append(
                f"{set_txt if i == 0 else ''} & {mark}{ARM_TEX[arm]} & "
                f"{mark}{_pct(pnl)} & {mark}${sh:+.2f}$ & "
                f"{mark}{mdd * 100:.1f}\\,\\% \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines)


def winner(book: str) -> dict[str, str]:
    """Лучший арм по val для каждого сета."""
    out = {}
    for s in SETS:
        best, bpnl = None, None
        for arm in ARMS:
            p = COMB / s / f"{arm}__val.json"
            if not p.is_file():
                continue
            pnl = json.loads(p.read_text())[book]["net_pnl"]
            if bpnl is None or pnl > bpnl:
                best, bpnl = arm, pnl
        out[s] = best or "—"
    return out


def tab_map() -> str:
    """Таблица-карта «ответ одним экраном»: числа из тех же metrics.json."""
    def best_test(book: str) -> tuple[str, str, float]:
        rows = []
        for st in SETS:
            wins = _metrics(book, st)
            combos = wins["val"]["combos"]
            tag = max(combos, key=lambda t: combos[t]["net_pnl"])
            rows.append((st, tag, wins["w202501"]["combos"][tag]["net_pnl"]))
        return max(rows, key=lambda r: r[2])

    b1s, b1tag, b1pnl = best_test("b1")
    b2s, b2tag, b2pnl = best_test("b2")
    mc = _bench("b1", "w202501")["mcftrr"]["net_pnl"]
    ru = _bench("b1", "w202501")["ruonia"]["net_pnl"]
    wc = {bk: sum(1 for a in winner(bk).values() if a == "equal_rank_fit")
          for bk in ("b1", "b2")}
    infl = 0.0
    for bk in ("b1", "b2"):
        for st in ("pool_a158", "pool_a448"):
            a = json.loads((ROOT / "experiments" / f"holdout26_{bk}" /
                            "sweep" / st / "metrics.json").read_text())
            b = json.loads((ROOT / "experiments" / f"holdout26_{bk}" /
                            "sweep_fit" / st / "metrics.json").read_text())
            d = (a["windows"]["full"]["combos"]["k10n1"]["net_pnl"]
                 - b["windows"]["full"]["combos"]["k10n1"]["net_pnl"])
            infl = max(infl, d)

    def kn(tag: str) -> str:
        k, nd = tag[1:].split("n")
        return f"$k={k}$, drop {nd}"

    b2_k10 = [
        _metrics("b2", st)["w202501"]["combos"]["k10n1"]["net_pnl"]
        for st in ("exp_22", "exp_23", "exp_24")]
    lines = [
        "\\begin{tabular}{@{}p{30mm}p{56mm}p{25mm}p{30mm}@{}}", "\\toprule",
        "Ось (что меряли) & Лучший результат на чистом TEST 01.25--07.26 "
        "& Вердикт & Где подробно \\\\", "\\midrule",
        f"Свип B1: пары top-k/drop-n, 5 сетов & {SETS[b1s]}, {kn(b1tag)}: "
        f"{_pct(b1pnl)} при MCFTRR {_pct(mc)} и RUONIA {_pct(ru)} & "
        "\\textcolor{cpos}{\\bfseries выше рынка}, ниже RUONIA & "
        "табл.~\\ref{tab:sweepb1}, рис.~\\ref{fig:sweepb1} \\\\",
        f"Свип B2: пары top-k/drop-n, 5 сетов & {SETS[b2s]}, {kn(b2tag)}: "
        f"{_pct(b2pnl)}; на $k=10$, drop 1 эксперименты "
        f"{_pct(min(b2_k10))}..{_pct(max(b2_k10))} & "
        "\\textcolor{cpos}{\\bfseries выше рынка}, ниже RUONIA & "
        "табл.~\\ref{tab:sweepb2}, рис.~\\ref{fig:sweepb2} \\\\",
        "Гонка комбайнеров на val (9 армов) & equal\\_rank\\_fit выигрывает "
        f"{wc['b1']} из 5 связок B1 и {wc['b2']} из 5 B2 & "
        "\\textcolor{cneg}{\\bfseries обучение не окупается} & "
        "табл.~\\ref{tab:combb1}, \\ref{tab:combb2} \\\\",
        "Знаки факторов: VAL против FIT & val-знаки завышали пулы до "
        f"$+{infl * 100:.0f}$ пп на full (k10n1) & "
        "\\textcolor{cneg}{\\bfseries look-ahead, удалено} & "
        "табл.~\\ref{tab:signs} \\\\",
        "\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines)


def main() -> None:
    GEN.mkdir(parents=True, exist_ok=True)
    for book in ("b1", "b2"):
        (GEN / f"tab_sweep_{book}.tex").write_text(tab_sweep(book))
        (GEN / f"tab_comb_{book}.tex").write_text(tab_comb(book))
        print(f"победители {book}:", winner(book))
    (GEN / "tab_signs.tex").write_text(tab_signs())
    (GEN / "tab_map.tex").write_text(tab_map())
    print("wrote", sorted(p.name for p in GEN.glob("tab_*.tex")))


if __name__ == "__main__":
    main()
