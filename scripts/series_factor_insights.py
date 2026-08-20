#!/usr/bin/env python
"""Insights лучших факторов серии Э-3: код, метрики, цепочка эволюции, рассуждения LLM.

Отбирает факторы для разбора (топ библиотек лучших клеток теста и по одному из
остальных), из experiments/exp_N/selected/<fid>/ собирает:
  - gen/insight_<fid>.tex: листинг кода, таблица метрик, таблица цепочки от сида
    (поколение, фитнес, тип шага), цитаты рассуждений LLM (Why this mutation /
    Insights used / Concrete changes) в оригинале;
  - gen/tab_insight_factors.tex: сводный список разобранных факторов;
  - experiments/comparison_e3/insight_factors.json: код и выдержки для написания
    русских пояснений механизма в main.tex.

    PYTHONPATH=src .venv/bin/python scripts/series_factor_insights.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "experiments" / "comparison_e3"
EXPERIMENTS = ROOT / "experiments"
GEN = ROOT / "docs" / "series_report_src" / "gen"

# (exp, сколько верхних по критерию библиотеки)
PICKS = [(23, 3), (22, 2), (21, 1), (25, 1), (27, 1)]

TEX_ESC = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
           "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
           "^": r"\textasciicircum{}"}


def esc(s: str) -> str:
    return "".join(TEX_ESC.get(c, c) for c in s)


def dossier_section(text: str, header: str) -> str:
    m = re.search(rf"^## {re.escape(header)}\n(.*?)(?=^## |\Z)", text,
                  re.M | re.S)
    return (m.group(1).strip() if m else "")


def build_one(exp: int, fid: str) -> dict | None:
    sel = EXPERIMENTS / f"exp_{exp}" / "selected" / fid
    if not sel.is_dir():
        return None
    dossier = (sel / "dossier.md").read_text()
    lineage = json.loads((sel / "lineage.json").read_text())
    metrics = json.loads((sel / "metrics.json").read_text())
    code = (sel / "factor.py").read_text()
    chain = lineage.get("chain_to_seed") or []

    why = dossier_section(dossier, "Why this mutation")
    insights = dossier_section(dossier, "Insights used")
    changes = dossier_section(dossier, "Concrete changes from the parent")

    # --- insight_<fid>.tex -------------------------------------------------
    L = []
    L.append(f"\\subsubsection*{{Фактор \\texttt{{{fid[:8]}}} (exp\\_{exp}, "
             f"поколение {chain[0].get('generation') if chain else '—'}, "
             f"правок от стартового фактора: {len(chain) - 1})}}")
    # метрики val
    keymap = [("rank_ic", "rank IC (val)", 4), ("rank_icir", "rank ICIR (val)", 3),
              ("sharpe", "Sharpe B1 (val)", 2), ("max_drawdown", "MDD B1 (val)", 2),
              ("net_pnl", "PnL B1 (val)", 2), ("b2_sharpe", "Sharpe B2 (val)", 2),
              ("fitness", "фитнес", 2)]
    cells = []
    for k, label, d in keymap:
        v = metrics.get(k)
        if isinstance(v, (int, float)) and v == v:
            cells.append(f"{label}: {v:.{d}f}")
    L.append("\\noindent\\textit{" + esc("; ".join(cells)) + ".}\n")
    # код; длинные строки переносим, чтобы verbatim не вылезал за поле
    def wrap(ln: str, width: int = 92) -> list[str]:
        out = []
        while len(ln) > width:
            cut = ln.rfind(" ", 40, width)
            if cut < 0:
                cut = width
            out.append(ln[:cut])
            ln = "    " + ln[cut:].lstrip()
        out.append(ln)
        return out
    L.append("\\begin{scriptsize}\\begin{verbatim}")
    code_lines = [w for ln in code.splitlines()
                  if not ln.startswith("from __future__") for w in wrap(ln)]
    L.extend(code_lines[:52])
    if len(code_lines) > 52:
        L.append(f"# ... ещё {len(code_lines) - 52} строк")
    L.append("\\end{verbatim}\\end{scriptsize}")
    # цепочка
    L.append("\\noindent Цепочка эволюции, от фактора к стартовому:\n")
    L.append("\\begin{center}\\scriptsize\\begin{tabular}{@{}rllr@{}}")
    L.append("\\toprule поколение & id & шаг & фитнес \\\\ \\midrule")
    for step in chain:
        name = step.get("name") or ""
        src = "стартовый фактор " + esc(name) if step.get("source") == "seed" else "правка LLM"
        fit = step.get("fitness")
        L.append(f"{step.get('generation', '—')} & "
                 f"\\texttt{{{str(step.get('id'))[:8]}}} & {src} & "
                 + (f"{fit:+.2f}" if isinstance(fit, (int, float)) else "—") + " \\\\")
    L.append("\\bottomrule\\end{tabular}\\end{center}")
    # рассуждения LLM
    if why:
        L.append("\\noindent\\textbf{Рассуждение LLM на решающей мутации "
                 "(оригинал):}\\begin{quote}\\small\\itshape " + esc(why)
                 + "\\end{quote}")
    if insights:
        L.append("\\noindent\\textbf{Диагнозы, которыми LLM руководствовалась:}"
                 "\\begin{quote}\\scriptsize " + esc(insights) + "\\end{quote}")
    if changes:
        L.append("\\noindent\\textbf{Что изменено против родителя:}"
                 "\\begin{quote}\\scriptsize " + esc(changes) + "\\end{quote}")
    (GEN / f"insight_{fid[:8]}.tex").write_text("\n".join(L) + "\n")

    return {"exp": exp, "fid": fid, "generation": chain[0].get("generation") if chain else None,
            "chain_len": len(chain),
            "seed": next((s.get("name") for s in chain if s.get("source") == "seed"), None),
            "metrics": {k: metrics.get(k) for k, _, _ in keymap},
            "why": why, "insights": insights, "changes": changes, "code": code}


def main() -> None:
    GEN.mkdir(parents=True, exist_ok=True)
    picked: list[dict] = []
    seen: set[str] = set()
    for exp, k in PICKS:
        champ = json.loads((EXPERIMENTS / f"exp_{exp}" / "champion" /
                            "research_metrics.json").read_text())
        crit = list((champ.get("library_val_criterion") or {}).items())
        taken = 0
        for fid, _cv in crit:
            if taken >= k:
                break
            if fid in seen:
                continue
            row = build_one(exp, fid)
            if row:
                picked.append(row)
                seen.add(fid)
                taken += 1
    # сводная таблица
    L = ["\\begin{tabular}{@{}llrrrr@{}}", "\\toprule",
         "фактор & стартовый фактор-предок & поколение & правок & rank IC (val) & "
         "Sharpe B1 (val) \\\\", "\\midrule"]
    for r in picked:
        m = r["metrics"]
        ric = m.get("rank_ic")
        sh = m.get("sharpe")
        L.append(" & ".join([
            f"\\texttt{{{r['fid'][:8]}}} (exp\\_{r['exp']})",
            esc(r["seed"] or "—"), str(r["generation"] or "—"),
            str(r["chain_len"] - 1),
            f"{ric:+.4f}" if isinstance(ric, (int, float)) else "—",
            f"{sh:+.2f}" if isinstance(sh, (int, float)) else "—"]) + " \\\\")
    L += ["\\bottomrule", "\\end{tabular}"]
    (GEN / "tab_insight_factors.tex").write_text("\n".join(L) + "\n")
    (BASE / "insight_factors.json").write_text(
        json.dumps(picked, ensure_ascii=False, indent=1))
    print(f"разобрано факторов: {len(picked)}: "
          + ", ".join(f"{r['fid'][:8]}(exp_{r['exp']})" for r in picked))


if __name__ == "__main__":
    main()
