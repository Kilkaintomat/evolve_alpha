#!/usr/bin/env python
"""Сводка серии: 5 разных фитнес-функций на двух бэктестах в одной таблице.

Каждый прогон эволюции даёт один архив, а стадия 3 считает по нему ОБА бэктеста одним
кодом и по одному сигналу: книгу ТЗ top-k/drop-n (`research_close`) и бета-нейтральную
книгу приложения А.3 (`research_b2`). Поэтому пять прогонов закрывают десять клеток
сравнения, и отдельная эволюция под вторую книгу для вариантов f2/f3/f4 не нужна: они
считаются на семье IC до вызова симулятора и книжной величины не содержат.

    scripts/compare_experiments.py --exps 21 22 23 24 25 --label e3

Пишет experiments/comparison_<label>/:
    summary.md        таблица десяти клеток плюс качество отбора (допуск, PBO, ширина)
    summary.json      то же машиночитаемо
    equity_b1.pdf     кривые капитала книги ТЗ по фитнес-функциям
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


def _raw_sharpe_daily(exp_id: str) -> float | None:
    """Сырой Sharpe книги B1 из дневного ряда стадии 3 (без вычета RUONIA)."""
    import numpy as np
    p = EXPERIMENTS / f"exp_{exp_id}" / "champion" / "daily_research[close].csv"
    if not p.is_file():
        return None
    try:
        df = pd.read_csv(p, index_col=0, parse_dates=True)
        r = pd.to_numeric(df["ret"], errors="coerce").dropna().values
    except (OSError, ValueError, KeyError):
        return None
    sd = r.std(ddof=1) if len(r) > 2 else 0.0
    return float(r.mean() / sd * np.sqrt(252)) if sd > 1e-14 else None


def _load_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _panel_digest(meta: dict) -> str | None:
    """Отпечаток панели из паспорта: старые паспорта хранят строку, новые — dict."""
    panel = meta.get("panel")
    if isinstance(panel, dict):
        return panel.get("digest")
    return panel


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
        # книга ТЗ: top-k/drop-n, длинные позиции плюс остаток в деньгах.
        # Sharpe в сводке сырой (правило 07-30, без вычета RUONIA), из дневного ряда
        "b1_pnl": b1.get("net_pnl"), "b1_sharpe": _raw_sharpe_daily(exp_id),
        "b1_calmar": b1.get("calmar"), "b1_mdd": b1.get("max_drawdown"),
        # бета-нейтральная книга приложения А.3
        "b2_pnl": b2.get("net_pnl"), "b2_sharpe": b2.get("sharpe"),
        "b2_mdd": b2.get("max_drawdown"), "b2_beta": b2.get("realized_beta"),
        "b2_turnover": b2.get("turnover_ann"),
        "b2_error": champ.get("research_b2_error"),
        "commit": meta.get("commit") or (meta.get("repo") or {}).get("commit"),
        "panel": _panel_digest(meta),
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
    def _evo(r: dict) -> str:
        return str(r.get("fitness_book") or "?").upper()

    L = [f"# Серия {label}: пять фитнес-функций на двух бэктестах", "",
         f"Прогонов: {len(rows)}. Эволюция шла под одной книгой фитнес-функции, а "
         "бэктест стадия 3 считает по обеим книгам одним кодом и по одному сигналу. "
         "Поэтому пять прогонов под B1 закрывают все десять клеток сравнения, а "
         "прогоны под B2 нужны только чтобы проверить, добавляет ли отдельная "
         "эволюция под вторую книгу что-то сверх пересчёта бэктеста. Формулы "
         "f2/f3/f4 книжной величины не содержат, под B2 их запускать нечем.", "",
         "В каждой таблице ровно пять строк, по одной на фитнес. У F1 и F5 книга "
         "входит в формулу, поэтому для каждой книги берётся свой прогон. У F2/F3/F4 "
         "формула книжной величины не содержит, поэтому один прогон обслуживает обе "
         "книги; колонка «эволюция» это книга фитнес-функции прогона, и у ранговых "
         "вариантов она побочная.", "",
         "## Книга B1: top-k/drop-n, k=10, n_drop=1, long-only", "",
         "| вариант | эволюция | exp | допущено | ширина смеси | PnL | Sharpe | Calmar | просадка |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in select_for_book(rows, "b1"):
        L.append(f"| {FITNESS_LABELS.get(r['fitness'], r['fitness'])} | {_evo(r)} | "
                 f"{r['exp']} | "
                 f"{r['n_admitted']} | {r['library_width']} | {_fmt(r['b1_pnl'], True)} | "
                 f"{_fmt(r['b1_sharpe'])} | {_fmt(r['b1_calmar'])} | "
                 f"{_fmt(r['b1_mdd'], True)} |")
    L += ["", "## Книга B2: бета-нейтральная long-short (приложение А.3)", "",
          "| вариант | эволюция | exp | PnL | Sharpe | просадка | реализованная бета | оборот |",
          "|---|---|---|---|---|---|---|---|"]
    for r in select_for_book(rows, "b2"):
        if r.get("b2_error"):
            L.append(f"| {FITNESS_LABELS.get(r['fitness'], r['fitness'])} | {_evo(r)} | "
                     f"{r['exp']} | ОШИБКА: {r['b2_error']} | | | | |")
            continue
        L.append(f"| {FITNESS_LABELS.get(r['fitness'], r['fitness'])} | {_evo(r)} | "
                 f"{r['exp']} | "
                 f"{_fmt(r['b2_pnl'], True)} | {_fmt(r['b2_sharpe'])} | "
                 f"{_fmt(r['b2_mdd'], True)} | {_fmt(r['b2_beta'])} | "
                 f"{_fmt(r['b2_turnover'])} |")
    pairs = [(r, o) for r in rows for o in rows
             if r["fitness"] == o["fitness"]
             and str(r.get("fitness_book")).lower() == "b1"
             and str(o.get("fitness_book")).lower() == "b2"]
    if pairs:
        L += ["", "### Даёт ли эволюция прямо под B2 больше, чем пересчёт бэктеста", "",
              "| вариант | B2 по набору из эволюции под B1 | B2 по эволюции под B2 | разница PnL |",
              "|---|---|---|---|"]
        for r, o in pairs:
            d = (o["b2_pnl"] - r["b2_pnl"]
                 if isinstance(r.get("b2_pnl"), (int, float))
                 and isinstance(o.get("b2_pnl"), (int, float)) else None)
            L.append(f"| {FITNESS_LABELS.get(r['fitness'], r['fitness'])} | "
                     f"{_fmt(r['b2_pnl'], True)} (exp_{r['exp']}) | "
                     f"{_fmt(o['b2_pnl'], True)} (exp_{o['exp']}) | {_fmt(d, True)} |")
    L += ["", "## Качество отбора", "",
          "| вариант | exp | книга фитнес-функции | критерий библиотеки | допущено | PBO |",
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


# f1 и f5 считают величину книги, поэтому для них эволюция под B1 и под B2 это
# разные прогоны. f2/f3/f4 считаются на семье IC до вызова симулятора и книжной
# величины не содержат: их прогон один и тот же для обеих книг, метка
# fitness_book у него побочная.
BOOK_AWARE_FITNESS = ("f1_net_pnl", "f5_martin")


def select_for_book(rows: list[dict], book: str) -> list[dict]:
    """Пять клеток книги ``book``: по одному прогону на фитнес.

    Для книжных фитнесов берётся прогон, который эволюционировал именно под эту
    книгу. Для ранговых берётся единственный существующий прогон: под вторую
    книгу их запускать нечем, и это не подмена, а свойство формулы.
    """
    best: dict[str, dict] = {}
    for r in rows:
        fit = r["fitness"]
        evo = str(r.get("fitness_book") or "").lower()
        cur = best.get(fit)
        if cur is None or (evo == book and str(cur.get("fitness_book") or "").lower() != book):
            best[fit] = r
    order = [f for f in FITNESS_ORDER if f in best] + \
            [f for f in best if f not in FITNESS_ORDER]
    return [best[f] for f in order]


def _curve_label(row: dict, book: str) -> tuple[str, str]:
    """Подпись кривой и её стиль на графике книги ``book``."""
    short = FITNESS_LABELS.get(row["fitness"], row["fitness"]).split(" ")[0]
    if row["fitness"] not in BOOK_AWARE_FITNESS:
        return f"{short} · формула без книжной величины (exp_{row['exp']})", "--"
    return f"{short} · эволюция под {book.upper()} (exp_{row['exp']})", "-"


def plot_equity(rows: list[dict], out: Path, daily_name: str, title: str,
                fname: str, book: str) -> bool:
    fig, ax = plt.subplots(figsize=(11, 6))
    drawn, idx = 0, None
    for r in select_for_book(rows, book):
        s = _equity(r["exp"], daily_name)
        if s is None or not len(s):
            continue
        label, style = _curve_label(r, book)
        ax.plot(s.index, s.values, lw=1.6, ls=style,
                label=f"{label} x{s.iloc[-1]:.1f}")
        idx = s.index if idx is None or len(s.index) > len(idx) else idx
        drawn += 1
    if not drawn:
        plt.close(fig)
        return False
    # бенчмарки RUONIA и IMOEX на том же окне (правило 07-30: сравнение везде)
    bench_p = EXPERIMENTS / "comparison_e3" / "benchmarks_daily.csv"
    if bench_p.is_file() and idx is not None:
        bd = pd.read_csv(bench_p, index_col=0, parse_dates=True)
        win = bd[(bd.index >= idx[0]) & (bd.index <= idx[-1])]
        if len(win):
            for col, style, color, label in (
                    ("ruonia_equity", "--", "#444444", "RUONIA"),
                    ("imoex_equity", "-.", "#7f8790", "IMOEX (mcftrr)")):
                s = win[col] / win[col].iloc[0]
                ax.plot(s.index, s.values, ls=style, color=color, lw=1.6,
                        label=f"{label} (x{s.iloc[-1]:.2f})")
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
    """Столбцы по фитнесу: обе книги, и отдельно эволюция прямо под B2.

    Группировка по фитнесу, а не по прогону: иначе f1 и f5 появляются дважды
    (прогон под B1 и прогон под B2) без видимой разницы. В каждой группе до трёх
    столбцов: книга B1 у набора из эволюции под B1, книга B2 у того же набора
    (пересчёт бэктеста), и книга B2 у набора из эволюции прямо под B2, если такой
    прогон в серии есть. Третий столбец и отвечает на вопрос, даёт ли отдельная
    эволюция под вторую книгу что-то сверх пересчёта.
    """
    sel = {b: {r["fitness"]: r for r in select_for_book(rows, b)} for b in ("b1", "b2")}
    fits = [f for f in FITNESS_ORDER if f in sel["b1"] or f in sel["b2"]]
    x = range(len(fits))

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    series = (("b1", "b1_sharpe", "b1_pnl", "книга B1", "#2F5D8A"),
              ("b2", "b2_sharpe", "b2_pnl", "книга B2", "#1E5631"))
    width = 0.36
    for ax, metric in zip(axes, ("sharpe", "pnl")):
        for off, (book, k_sh, k_pnl, label, color) in zip((-width / 2, width / 2), series):
            key = k_sh if metric == "sharpe" else k_pnl
            vals, pos = [], []
            for i, fit in enumerate(fits):
                r = sel[book].get(fit)
                v = r.get(key) if r else None
                if isinstance(v, (int, float)):
                    vals.append(v)
                    pos.append(i + off)
            if vals:
                ax.bar(pos, vals, width=width, label=label, color=color)
        ax.set_xticks(list(x))
        ax.set_xticklabels([f"{f.split('_')[0].upper()}\n"
                            f"{sel['b1'][f]['exp']}/{sel['b2'][f]['exp']}"
                            for f in fits], fontsize=8)
        ax.set_xlabel("под подписью: номера прогонов B1/B2", fontsize=7)
        ax.set_title("Sharpe (сырой)" if metric == "sharpe"
                     else "накопленная доходность")
        ax.axhline(0, color="black", lw=0.8)
        ax.grid(alpha=0.3, axis="y")
        if metric == "pnl":
            ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
        ax.legend(fontsize=8)
    fig.suptitle("Пять фитнес-функций на двух книгах. У F1 и F5 книга входит в формулу, "
                 "поэтому у них свой прогон под каждую книгу;\nу F2/F3/F4 формула "
                 "книжной величины не содержит, и один прогон обслуживает обе книги",
                 fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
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
    style_note = ("сплошные: книга входит в формулу фитнеса, прогон свой под каждую книгу; "
                  "штриховые: формула книжной величины не содержит, прогон общий")
    ok_b1 = plot_equity(rows, out, "daily_research[close].csv",
                        "Бэктест: книга B1 top-k/drop-n (long-only, top-10/drop-1, 3 бп)\n"
                        + style_note,
                        "equity_b1.pdf", book="b1")
    ok_b2 = plot_equity(rows, out, "daily_research[B2].csv",
                        "Бэктест: книга B2 бета-нейтральная long-short (хвосты 10/10, "
                        "drop-1, 3 бп)\n" + style_note,
                        "equity_b2.pdf", book="b2")
    plot_bars(rows, out)
    missing = [n for n, ok in (("equity_b1.pdf", ok_b1), ("equity_b2.pdf", ok_b2)) if not ok]
    print(f"сводка по {len(rows)} прогонам -> {out}")
    if missing:
        # Молча пропущенный график читается как «данных не было», хотя причина в том, что
        # стадия 3 не сохранила дневной ряд.
        print(f"не построено (нет дневных рядов): {', '.join(missing)}", file=sys.stderr)


if __name__ == "__main__":
    main()
