#!/usr/bin/env python
"""По-экспериментные страницы отчёта серии Э-3: паспорт, ход эволюции, карты, топ.

Для каждого exp 21..27:
  - копирует plots/evo_children.png, metrics_children.png,
    fig_growth_compare_{full,val}.png в docs/series_report_src/figs/expN_*;
  - gen/tab_exp_N_passport.tex — паспорт прогона;
  - gen/tab_exp_N_cards.tex — карты клетки по выборкам, обе книги;
  - gen/tab_exp_N_top.tex — топ-5 факторов библиотеки по критерию отбора.

    PYTHONPATH=src .venv/bin/python scripts/series_report_exp_pages.py
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "experiments" / "comparison_e3"
EXPERIMENTS = ROOT / "experiments"
GEN = ROOT / "docs" / "series_report_src" / "gen"
FIGS = ROOT / "docs" / "series_report_src" / "figs"
EXPS = [21, 22, 23, 24, 25, 26, 27]

sys.path.insert(0, str(Path(__file__).resolve().parent))
from series_raw_metrics import sharpe_from_csv  # noqa: E402

FIT_LABEL = {"f1_net_pnl": "F1 net\\_pnl (доходность книги)",
             "f2_ic": "F2 IC (среднее качество ранжирования)",
             "f3_icir": "F3 ICIR (IC к его разбросу)",
             "f4_ricir": "F4 ricir (ICIR со свежестью, HL 252)",
             "f5_martin": "F5 martin\\_recency (доход к ulcer-риску)"}


def _pct(v, d=1):
    return "—" if v is None or v != v else f"{v * 100:+.{d}f}\\,\\%"


def _num(v, d=2):
    return "—" if v is None or v != v else f"{v:+.{d}f}"


def _mdd(v):
    return "—" if v is None or v != v else f"{v * 100:.1f}\\,\\%"


def summary_facts(exp: int) -> dict:
    text = (EXPERIMENTS / f"exp_{exp}" / "SUMMARY.md").read_text()
    out = {}
    m = re.search(r"programs stored: (\d+)", text)
    out["stored"] = m.group(1) if m else "—"
    m = re.search(r"valid factors: (\d+)\s+\(seeds (\d+), evolved (\d+)\)", text)
    if m:
        out["valid"], out["v_seeds"], out["v_evolved"] = m.groups()
    m = re.search(r"best fitness: ([\d.+-]+)", text)
    out["best_fit"] = m.group(1) if m else "—"
    return out


def passport(exp: int) -> None:
    meta = json.loads((EXPERIMENTS / f"exp_{exp}" / "run_meta.json").read_text())
    s2 = json.loads((EXPERIMENTS / f"exp_{exp}" / "stage2_report.json").read_text())
    champ = json.loads((EXPERIMENTS / f"exp_{exp}" / "champion" /
                        "research_metrics.json").read_text())
    sf = summary_facts(exp)
    rows = [
        ("фитнес-функция", FIT_LABEL.get(meta["fitness"], meta["fitness"])),
        ("книга фитнес-функции", meta["fitness_book"].upper()),
        ("LLM-мутатор", meta["model"].replace("_", "\\_")),
        ("эпох / кандидатов на эпоху", f"{meta['epochs']} / {meta['candidates_per_generation']}"),
        ("программ в архиве", sf["stored"]),
        ("валидных факторов (стартовые/выведенные)",
         f"{sf.get('valid', '—')} ({sf.get('v_seeds', '—')}/{sf.get('v_evolved', '—')})"),
        ("допущено stage-2 / ширина библиотеки",
         f"{len(s2.get('admitted') or [])} / {len(champ.get('library') or [])}"),
        ("критерий порядка библиотеки", str(champ.get("criterion")).replace("_", "\\_")),
        ("лучший фитнес архива", sf["best_fit"]),
    ]
    L = ["\\begin{tabular}{@{}p{52mm}p{88mm}@{}}", "\\toprule"]
    L += [f"{k} & {v} \\\\" for k, v in rows]
    L += ["\\bottomrule", "\\end{tabular}"]
    (GEN / f"tab_exp_{exp}_passport.tex").write_text("\n".join(L) + "\n")


def cards(exp: int) -> None:
    d = json.loads((BASE / "partition_cards" / f"exp_{exp}.json").read_text())
    champ = json.loads((EXPERIMENTS / f"exp_{exp}" / "champion" /
                        "research_metrics.json").read_text())
    test = {}
    tp = EXPERIMENTS / f"exp_{exp}" / "champion" / "test_metrics.json"
    if tp.is_file():
        test = json.loads(tp.read_text())
    rows = []
    for label, b1, b2, csv in (
            ("TRAIN 2014--2022", d["train"]["b1_close"], d["train"]["b2"],
             BASE / "partition_cards" / f"exp_{exp}_daily_train[close].csv"),
            ("VAL 2023--2024", d["val"]["b1_close"], d["val"]["b2"],
             BASE / "partition_cards" / f"exp_{exp}_daily_val[close].csv"),
            ("TEST 2025+", test.get("holdout_close") or {}, test.get("holdout_b2") or {},
             EXPERIMENTS / f"exp_{exp}" / "champion" / "daily_holdout[close].csv"),
            ("FULL 2014--2024", champ.get("research_close") or {},
             champ.get("research_b2") or {},
             EXPERIMENTS / f"exp_{exp}" / "champion" / "daily_research[close].csv")):
        rows.append(" & ".join([
            label, _pct(b1.get("net_pnl")), _num(sharpe_from_csv(csv)),
            _mdd(b1.get("max_drawdown")),
            _pct(b2.get("net_pnl")), _num(b2.get("sharpe")),
            _mdd(b2.get("max_drawdown"))]) + " \\\\")
    L = ["\\begin{tabular}{@{}lrrrrrr@{}}", "\\toprule",
         "выборка & \\multicolumn{3}{c}{книга B1 (close, 3 бп)} & "
         "\\multicolumn{3}{c}{книга B2} \\\\",
         "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}",
         " & PnL & Sharpe & MDD & PnL & Sharpe & MDD \\\\", "\\midrule",
         *rows, "\\bottomrule", "\\end{tabular}"]
    (GEN / f"tab_exp_{exp}_cards.tex").write_text("\n".join(L) + "\n")


def top_factors(exp: int, k: int = 5) -> None:
    champ = json.loads((EXPERIMENTS / f"exp_{exp}" / "champion" /
                        "research_metrics.json").read_text())
    s2 = json.loads((EXPERIMENTS / f"exp_{exp}" / "stage2_report.json").read_text())
    facs = s2.get("factors") or {}
    crit = champ.get("library_val_criterion") or {}
    top = list(crit.items())[:k]
    L = ["\\begin{tabular}{@{}lrrrrrr@{}}", "\\toprule",
         "фактор & критерий & rank IC (val) & t-стат IC & Sharpe B1 (val) & "
         "MDD B1 (val) & Sharpe B2 (val) \\\\", "\\midrule"]
    for fid, cv in top:
        r = facs.get(fid) or {}
        L.append(" & ".join([
            f"\\texttt{{{fid[:8]}}}", _num(cv),
            _num(r.get("rank_ic_val"), 4), _num(r.get("ic_tstat_nw"), 1),
            _num(r.get("sharpe_val")), _mdd(r.get("mdd_val")),
            _num(r.get("b2_sharpe"))]) + " \\\\")
    L += ["\\bottomrule", "\\end{tabular}"]
    (GEN / f"tab_exp_{exp}_top.tex").write_text("\n".join(L) + "\n")


def copy_plots(exp: int) -> list[str]:
    src = EXPERIMENTS / f"exp_{exp}" / "plots"
    copied = []
    for name, dst in (("evo_children.png", f"exp{exp}_evo.png"),
                      ("metrics_children.png", f"exp{exp}_metrics.png"),
                      ("fig_growth_compare_full.png", f"exp{exp}_growth_full.png"),
                      ("fig_growth_compare_val.png", f"exp{exp}_growth_val.png")):
        p = src / name
        if p.is_file():
            shutil.copy(p, FIGS / dst)
            copied.append(dst)
    return copied


def main() -> None:
    GEN.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    for e in EXPS:
        passport(e)
        cards(e)
        top_factors(e)
        copied = copy_plots(e)
        print(f"exp_{e}: паспорт, карты, топ-5, {len(copied)} png")


if __name__ == "__main__":
    main()
