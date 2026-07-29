#!/usr/bin/env python
"""Сводка серии: пять функций приспособленности на двух бэктестах в одной таблице.

Каждый прогон эволюции даёт один архив, а стадия 3 считает по нему ОБА бэктеста одним
кодом и по одному сигналу: книгу ТЗ top-k/drop-n (`research_close`) и бета-нейтральную
книгу приложения А.3 (`research_b2`). Поэтому пять прогонов закрывают десять клеток
сравнения, и отдельная эволюция под вторую книгу для вариантов f2/f3/f4 не нужна: они
считаются на семье IC до вызова симулятора и книжной величины не содержат.

    scripts/compare_experiments.py --exps 21 22 23 24 25 --label e3

Пишет experiments/comparison_<label>/:
    summary.md        таблица десяти клеток плюс качество отбора (допуск, PBO, ширина)
    summary.json      то же машиночитаемо
    equity_b1.pdf     кривые капитала книги ТЗ по вариантам приспособленности
    equity_b2.pdf     то же для рыночно-нейтральной книги
    bars.pdf          столбцы: Sharpe и накопленная доходность по вариантам и книгам
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"

# Человекочитаемые имена вариантов: в таблице должно быть видно, чем соседние ступеньки
# лестницы различаются, без обращения к validate.py.
FITNESS_LABELS = {
    "f1_net_pnl": "F1 net_pnl (доходность книги)",
    "f2_ic": "F2 IC x100 (ранжирование)",
    "f3_icir": "F3 ICIR (деление на разброс IC)",
    "f4_ricir": "F4 ricir HL=252 (свежесть)",
    "f5_martin": "F5 martin_recency (риск нейтральной ноги)",
}
FITNESS_ORDER = list(FITNESS_LABELS)


def _load_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def collect(exp_id: str) -> dict | None:
    """Одна строка сводки: чем отбирали, сколько допущено и что дали обе книги."""
    d = EXPERIMENTS / f"exp_{exp_id}"
    champ = _load_json(d / "champion" / "research_metrics.json")
    if champ is None:
        # test_metrics.json пишется вместо research_metrics.json при вскрытом холдауте
        champ = _load_json(d / "champion" / "test_metrics.json")
    sel = _load_json(d / "selection_no_cluster.json") or {}
    s2 = _load_json(d / "stage2_report.json") or {}
    meta = _load_json(d / "run_meta.json") or {}
    if champ is None:
        print(f"exp_{exp_id}: нет карты чемпиона, прогон ещё не досчитан", file=sys.stderr)
        return None
    b1 = champ.get("research_close") or {}
    b2 = champ.get("research_b2") or {}
    row = {
        "exp": exp_id,
        "fitness": sel.get("fitness_metric") or meta.get("fitness") or "?",
        "fitness_book": sel.get("fitness_book") or champ.get("fitness_book"),
        "n_admitted": len(s2.get("admitted") or []),
        "library_width": len(champ.get("library") or []),
        "pool_pbo": s2.get("pool_pbo"),
        "criterion": champ.get("criterion"),
        # книга ТЗ: top-k/drop-n, длинные позиции плюс остаток в деньгах
        "b1_pnl": b1.get("net_pnl"), "b1_sharpe": b1.get("sharpe"),
        "b1_calmar": b1.get("calmar"), "b1_mdd": b1.get("max_drawdown"),
        # бета-нейтральная книга приложения А.3
        "b2_pnl": b2.get("net_pnl"), "b2_sharpe": b2.get("sharpe"),
        "b2_mdd": b2.get("max_drawdown"), "b2_beta": b2.get("realized_beta"),
        "b2_turnover": b2.get("turnover_ann"),
        "b2_error": champ.get("research_b2_error"),
        "commit": meta.get("commit"), "panel": meta.get("panel"),
    }
    return row


def _equity(exp_id: str, name: str) -> pd.Series | None:
    """Кривая капитала из дневного ряда стадии 3, приведённая к 1.0 на первом баре."""
    p = EXPERIMENTS / f"exp_{exp_id}" / "champion" / name
    if not p.is_file():
        return None
    try:
        df = pd.read_csv(p, index_col=0, parse_dates=True)
    except (OSError, ValueError):
        return None
    col = "equity" if "equity" in df.columns else df.columns[-1]
    s = pd.to_numeric(df[col], errors="coerce").dropna()
    return s / s.iloc[0] if len(s) else None


def _fmt(v, pct: bool = False) -> str:
    if v is None or (isinstance(v, float) and v != v):
        return "—"
    if isinstance(v, (int, float)):
        return f"{v:+.1%}" if pct else f"{v:+.2f}"
    return str(v)


def _sort_key(row: dict) -> tuple:
    fit = row.get("fitness", "")
    return (FITNESS_ORDER.index(fit) if fit in FITNESS_ORDER else len(FITNESS_ORDER),
            str(row.get("exp")))


def write_summary(rows: list[dict], out: Path, label: str) -> None:
    L = [f"# Серия {label}: пять функций приспособленности на двух бэктестах", "",
         f"Прогонов: {len(rows)}. Каждый архив прогоняется через обе книги одним кодом по "
         "одному сигналу, поэтому клеток сравнения вдвое больше, чем прогонов.", "",
         "## Книга ТЗ: top-k/drop-n, k=10, n_drop=1", "",
         "| вариант | exp | допущено | ширина смеси | PnL | Sharpe | Calmar | просадка |",
         "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {FITNESS_LABELS.get(r['fitness'], r['fitness'])} | {r['exp']} | "
                 f"{r['n_admitted']} | {r['library_width']} | {_fmt(r['b1_pnl'], True)} | "
                 f"{_fmt(r['b1_sharpe'])} | {_fmt(r['b1_calmar'])} | "
                 f"{_fmt(r['b1_mdd'], True)} |")
    L += ["", "## Рыночно-нейтральная книга (приложение А.3)", "",
          "| вариант | exp | PnL | Sharpe | просадка | реализованная бета | оборот |",
          "|---|---|---|---|---|---|---|"]
    for r in rows:
        if r.get("b2_error"):
            L.append(f"| {FITNESS_LABELS.get(r['fitness'], r['fitness'])} | {r['exp']} | "
                     f"ОШИБКА: {r['b2_error']} | | | | |")
            continue
        L.append(f"| {FITNESS_LABELS.get(r['fitness'], r['fitness'])} | {r['exp']} | "
                 f"{_fmt(r['b2_pnl'], True)} | {_fmt(r['b2_sharpe'])} | "
                 f"{_fmt(r['b2_mdd'], True)} | {_fmt(r['b2_beta'])} | "
                 f"{_fmt(r['b2_turnover'])} |")
    L += ["", "## Качество отбора", "",
          "| вариант | exp | книга приспособленности | критерий библиотеки | допущено | PBO |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {FITNESS_LABELS.get(r['fitness'], r['fitness'])} | {r['exp']} | "
                 f"`{r.get('fitness_book') or 'не записана'}` | `{r.get('criterion')}` | "
                 f"{r['n_admitted']} | {_fmt(r.get('pool_pbo'))} |")
    commits = {r.get("commit") for r in rows if r.get("commit")}
    panels = {r.get("panel") for r in rows if r.get("panel")}
    L += ["", "## Сопоставимость", ""]
    L.append(f"- коммит: {', '.join(sorted(commits)) if commits else 'паспорта прогонов нет'}"
             + ("" if len(commits) <= 1 else "  ВНИМАНИЕ: прогоны считались на РАЗНОМ коде"))
    L.append(f"- панель: {', '.join(sorted(panels)) if panels else 'паспорта прогонов нет'}"
             + ("" if len(panels) <= 1 else "  ВНИМАНИЕ: прогоны считались на РАЗНОЙ панели"))
    (out / "summary.md").write_text("\n".join(L) + "\n")


def plot_equity(rows: list[dict], out: Path, daily_name: str, title: str,
                fname: str) -> bool:
    fig, ax = plt.subplots(figsize=(11, 6))
    drawn = 0
    for r in rows:
        s = _equity(r["exp"], daily_name)
        if s is None or not len(s):
            continue
        ax.plot(s.index, s.values, lw=1.6,
                label=f"{FITNESS_LABELS.get(r['fitness'], r['fitness'])} (exp_{r['exp']})")
        drawn += 1
    if not drawn:
        plt.close(fig)
        return False
    ax.set_yscale("log")
    ax.set_title(title)
    ax.set_ylabel("капитал, начало = 1 (логарифмическая шкала)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / fname)
    plt.close(fig)
    return True


def plot_bars(rows: list[dict], out: Path) -> None:
    labels = [FITNESS_LABELS.get(r["fitness"], r["fitness"]).split(" ")[0] for r in rows]
    x = range(len(rows))
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, (k1, k2, title, pct) in zip(axes, [
            ("b1_sharpe", "b2_sharpe", "Sharpe", False),
            ("b1_pnl", "b2_pnl", "накопленная доходность", True)]):
        v1 = [r.get(k1) if isinstance(r.get(k1), (int, float)) else 0.0 for r in rows]
        v2 = [r.get(k2) if isinstance(r.get(k2), (int, float)) else 0.0 for r in rows]
        ax.bar([i - 0.2 for i in x], v1, width=0.4, label="книга ТЗ top-k/drop-n")
        ax.bar([i + 0.2 for i in x], v2, width=0.4, label="рыночно-нейтральная")
        ax.set_xticks(list(x))
        ax.set_xticklabels(labels)
        ax.set_title(title)
        ax.axhline(0, color="black", lw=0.8)
        ax.grid(alpha=0.3, axis="y")
        if pct:
            ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "bars.pdf")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exps", nargs="+", required=True,
                    help="номера экспериментов серии")
    ap.add_argument("--label", default="series", help="имя папки сводки")
    a = ap.parse_args()

    rows = [r for r in (collect(str(e)) for e in a.exps) if r]
    if not rows:
        raise SystemExit("ни один эксперимент не досчитан до карты чемпиона")
    rows.sort(key=_sort_key)

    out = EXPERIMENTS / f"comparison_{a.label}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(
        {"label": a.label, "n_runs": len(rows), "rows": rows}, indent=2, ensure_ascii=False))
    write_summary(rows, out, a.label)
    ok_b1 = plot_equity(rows, out, "daily_research[close].csv",
                        "Книга ТЗ top-k/drop-n: пять вариантов приспособленности",
                        "equity_b1.pdf")
    ok_b2 = plot_equity(rows, out, "daily_research[B2].csv",
                        "Рыночно-нейтральная книга: пять вариантов приспособленности",
                        "equity_b2.pdf")
    plot_bars(rows, out)
    missing = [n for n, ok in (("equity_b1.pdf", ok_b1), ("equity_b2.pdf", ok_b2)) if not ok]
    print(f"сводка по {len(rows)} прогонам -> {out}")
    if missing:
        # Молча пропущенный график читается как «данных не было», хотя причина в том, что
        # стадия 3 не сохранила дневной ряд.
        print(f"не построено (нет дневных рядов): {', '.join(missing)}", file=sys.stderr)


if __name__ == "__main__":
    main()
