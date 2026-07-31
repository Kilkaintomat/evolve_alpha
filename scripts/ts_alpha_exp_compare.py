#!/usr/bin/env python
"""Сводка ts_alpha по наборам признаков: эволюция серии Э-3 против сидов пула.

Читает уже посчитанные прогоны контура и сводит их в одну карту. По недосчитанному
пишет заглушку, поэтому запускать можно на любой стадии серии.

    PYTHONPATH=src .venv/bin/python scripts/ts_alpha_exp_compare.py

Выход:
    experiments/comparison_ts_exp/summary.json            все цифры
    experiments/comparison_ts_exp/summary.md              читаемая сводка
    docs/timeseries_alpha_src/gen/tab_series_evolved.tex  форма tab:series-selection
    docs/timeseries_alpha_src/gen/tab_evolved_cards.tex   шесть метрик портфеля

Конвенции метрик:
  * Sharpe и Sortino считаются по сырому потоку, ставка не вычитается
    (решение 2026-07-30). Ключи sharpe и sharpe_raw поэтому совпадают;
  * сентинель -10.0 из foundation.scoring на акциях без сигналов в срезе
    маскируется до любой медианы (как ts_alpha_model_bench.py:331-337);
  * бенчмарки IMOEX полной доходности, RUONIA и равновзвешенная вселенная идут
    в каждую таблицу. У RUONIA волатильность почти нулевая, поэтому её Sharpe и
    Calmar несопоставимы с портфельными и служат только ориентиром доходности.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"
GEN = ROOT / "docs" / "timeseries_alpha_src" / "gen"

# бейзлайны на сидах пула alpha_448 и семь наборов серии Э-3
BASELINES = (("v1 (|RankICIR|)", "ts_alpha_v1"),
             ("v3 (|ts_ic|)", "ts_alpha_v3_tsic"),
             ("v2 (все 436)", "ts_alpha_v2_all448"))
EVOLVED = tuple((f"exp_{n}", f"ts_alpha_exp{n}") for n in range(21, 28))

SLICES = ("full", "val", "test")
SLICE_LABEL = {"full": "весь период 2014--2026", "val": "VAL 2023--2024",
               "test": "TEST 2025--2026"}
SLICE_TEX = {"full": "весь период", "val": "VAL 2023--2024", "test": "TEST 2025--2026"}
# бенчмарки идут в каждую таблицу и на каждый график (правило проекта)
BENCH_RU = {"mcftrr": "IMOEX полной доходности (MCFTRR)", "ruonia": "RUONIA",
            "universe_ew": "вселенная равновзвешенно"}
CARD_METRICS = ("net_pnl", "cagr", "sharpe", "sortino", "calmar", "max_drawdown")
# у акции без единого сигнала в срезе риск-метрики не определены
SENTINEL_COLS = ["sharpe_raw", "sharpe", "sortino", "calmar", "cagr"]


def _num(x):
    """Число для JSON: не-конечное становится None, а не NaN."""
    if x is None:
        return None
    if isinstance(x, (np.floating, np.integer)):
        x = x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.loc[out["active_days"] == 0, SENTINEL_COLS] = np.nan
    return out


def _feature_stats(run_dir: Path) -> dict:
    """|ts_ic| и |rank_icir| набора. Паспорт прогона эволюции, иначе seed_ranks."""
    passport = run_dir / "exp_features_meta.json"
    if passport.is_file():
        info = json.loads(passport.read_text())
        return {k: info.get(k) for k in
                ("n_features", "fitness", "fitness_book", "source",
                 "ts_ic_abs_mean", "ts_ic_abs_median", "ts_ic_abs_max",
                 "rank_icir_abs_mean", "rank_ic_abs_mean", "coverage_mean")}
    top_f = run_dir / "ranking" / "top100.json"
    # v2/v3 отбирались ad-hoc из таблицы v1 и своей seed_ranks.csv не имеют
    # (в v3 лежит усечённая seed_ranks_ts.csv); метрики сида от прогона не зависят
    ranks_f = next((p for p in (run_dir / "ranking" / "seed_ranks.csv",
                                EXP / "ts_alpha_v1" / "ranking" / "seed_ranks.csv")
                    if p.is_file()), None)
    if ranks_f is None or not top_f.is_file():
        return {}
    seeds = json.loads(top_f.read_text())["seeds"]
    sub = pd.read_csv(ranks_f, index_col=0).reindex(seeds)
    return {
        "n_features": len(seeds), "fitness": None, "fitness_book": None,
        "source": "alpha_448",
        "ts_ic_abs_mean": _num(sub["ts_ic"].abs().mean()),
        "ts_ic_abs_median": _num(sub["ts_ic"].abs().median()),
        "ts_ic_abs_max": _num(sub["ts_ic"].abs().max()),
        "rank_icir_abs_mean": _num(sub["rank_icir"].abs().mean()),
        "rank_ic_abs_mean": _num(sub["rank_ic"].abs().mean()),
        "coverage_mean": _num(sub["coverage"].mean()),
    }


def collect(label: str, run: str) -> dict:
    """Карта одного прогона; done=False, если артефакты ещё не досчитаны."""
    base = EXP / run
    rec: dict = {"label": label, "run": run, "features": _feature_stats(base)}

    pm_f = base / "portfolio" / "portfolio_metrics.json"
    met_f = base / "backtest" / "per_stock_metrics.csv"
    acc_f = base / "backtest" / "accuracy.csv"
    rec["done"] = pm_f.is_file() and met_f.is_file()
    if not rec["done"]:
        return rec

    pm = json.loads(pm_f.read_text())
    rec["portfolio"] = {
        variant: {sl: {leg: {m: _num(card.get(m)) for m in CARD_METRICS}
                       | {"active_frac": _num(card.get("active_frac"))}
                       for leg, card in legs.items()}
                  for sl, legs in slices.items()}
        for variant, slices in pm.items()}

    met = _clean(pd.read_csv(met_f))
    per_stock: dict = {}
    for (variant, mode, sl), grp in met.groupby(["variant", "mode", "slice"]):
        key = f"{variant}|{mode}|{sl}"
        per_stock[key] = {"n_stocks": int(len(grp)),
                          "n_traded": int((grp["active_days"] > 0).sum())}
        for m in CARD_METRICS:
            per_stock[key][m] = {"median": _num(grp[m].median()),
                                 "share_pos": _num((grp[m] > 0).mean())}
    rec["per_stock"] = per_stock

    if acc_f.is_file():
        acc = pd.read_csv(acc_f)
        rec["accuracy"] = {
            f"{variant}|{sl}": {
                "acc_long_median": _num(grp["acc_long"].median()),
                "acc_short_median": _num(grp["acc_short"].median()),
                "fdr_reject": int(grp["fdr_reject_long"].sum()
                                  + grp["fdr_reject_short"].sum()),
                "n_stocks": int(len(grp)),
            }
            for (variant, sl), grp in acc.groupby(["variant", "slice"])}
    return rec


# ------------------------------------------------------------------ markdown
def _fmt(x, digits=2, pct=False) -> str:
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "--"
    return f"{x:+.1%}" if pct else f"{x:+.{digits}f}"


def _md(label: str) -> str:
    """Метка в ячейку markdown: вертикальная черта в |RankICIR| ломает таблицу."""
    return label.replace("|", "\\|")


def summary_md(rows: list[dict]) -> str:
    done = [r for r in rows if r.get("done")]
    out = ["# ts_alpha: наборы признаков эволюции против сидов пула", "",
           "Контур один и тот же (тернарный LightGBM по каждой бумаге, "
           "walk-forward по кварталам, 3 бп за ногу). Различается только набор "
           "признаков на входе.", "",
           "## Качество признаков на FIT 2014-2022", "",
           "|ts_ic| это средняя по бумагам временная корреляция Спирмена фактора "
           "с его собственной форвардной доходностью. Порог монетизации "
           "per-stock тайминга оценён в отчёте как 0.05 при 3 бп.", "",
           "| набор | фитнес | книга | признаков | ср \\|ts_ic\\| | мед \\|ts_ic\\| "
           "| макс \\|ts_ic\\| | ср \\|rank_icir\\| |",
           "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        f = r.get("features") or {}
        out.append(f"| {_md(r['label'])} | {f.get('fitness') or '-'} | "
                   f"{f.get('fitness_book') or '-'} | {f.get('n_features') or '-'} | "
                   f"{_fmt(f.get('ts_ic_abs_mean'), 4)} | "
                   f"{_fmt(f.get('ts_ic_abs_median'), 4)} | "
                   f"{_fmt(f.get('ts_ic_abs_max'), 4)} | "
                   f"{_fmt(f.get('rank_icir_abs_mean'), 3)} |")

    for sl in SLICES:
        out += ["", f"## Портфель MDDEW, срез {SLICE_LABEL[sl]}", "",
                "| набор | признаков | net_pnl | cagr | sharpe | sortino | calmar | mdd |",
                "|---|---|---|---|---|---|---|---|"]
        for r in done:
            card = ((r.get("portfolio") or {}).get("mddew") or {}).get(sl, {}).get("combined")
            if not card:
                continue
            out.append(f"| {_md(r['label'])} | {(r['features'] or {}).get('n_features') or '-'} | "
                       f"{_fmt(card['net_pnl'], pct=True)} | {_fmt(card['cagr'], pct=True)} | "
                       f"{_fmt(card['sharpe'])} | {_fmt(card['sortino'])} | {_fmt(card['calmar'])} | "
                       f"{_fmt(card['max_drawdown'], pct=True)} |")
        bench = ((done[0].get("portfolio") or {}).get("benchmarks") or {}).get(sl, {}) if done else {}
        for name, card in bench.items():
            out.append(f"| бенчмарк {name} | -- | {_fmt(card['net_pnl'], pct=True)} | "
                       f"{_fmt(card['cagr'], pct=True)} | {_fmt(card['sharpe'])} | "
                       f"{_fmt(card['sortino'])} | "
                       f"{_fmt(card['calmar'])} | {_fmt(card['max_drawdown'], pct=True)} |")

    for variant in ("per_stock", "pooled"):
        out += ["", f"## По бумагам, модель {variant}, режим A", "",
                "Медиана по бумагам; акции без сигналов в срезе исключены из "
                "риск-метрик (сентинель -10.0).", "",
                "| набор | срез | торговали | net_pnl мед | Sharpe мед | "
                "доля Sharpe>0 | acc_long | acc_short | FDR |",
                "|---|---|---|---|---|---|---|---|---|"]
        for r in done:
            for sl in SLICES:
                ps = (r.get("per_stock") or {}).get(f"{variant}|A|{sl}")
                if not ps:
                    continue
                ac = (r.get("accuracy") or {}).get(f"{variant}|{sl}", {})
                out.append(f"| {_md(r['label'])} | {sl} | {ps['n_traded']}/{ps['n_stocks']} | "
                           f"{_fmt(ps['net_pnl']['median'], pct=True)} | "
                           f"{_fmt(ps['sharpe']['median'])} | "
                           f"{_fmt(ps['sharpe']['share_pos'])} | "
                           f"{_fmt(ac.get('acc_long_median'), 3)} | "
                           f"{_fmt(ac.get('acc_short_median'), 3)} | "
                           f"{ac.get('fdr_reject', '--')} |")

    out += ["", "## Ранжирование по net_pnl портфеля MDDEW", "",
            "Отбор признаков exp_21..27 шёл по гейтам стадии 2 на окне "
            "2023-2024, то есть на срезе VAL этого контура. У бейзлайнов v1/v3 "
            "отбор шёл только на FIT до 2022-12-31. Сравнимый вывод даёт TEST.", ""]
    for sl in ("test", "val"):
        pairs = [(r["label"], ((r.get("portfolio") or {}).get("mddew") or {})
                  .get(sl, {}).get("combined", {}).get("net_pnl"))
                 for r in done]
        pairs = [(lab, v) for lab, v in pairs if v is not None]
        pairs.sort(key=lambda kv: kv[1], reverse=True)
        out.append(f"- {sl}: " + ", ".join(f"{lab} {v:+.1%}" for lab, v in pairs))
    if len(done) < len(rows):
        missing = [r["label"] for r in rows if not r.get("done")]
        out += ["", f"Ещё считаются: {', '.join(missing)}."]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------- LaTeX
def _tex(s: str) -> str:
    return str(s).replace("_", "\\_")


def _ftex(x, digits=2, pct=False) -> str:
    """Число в ячейку LaTeX: голый % закомментировал бы остаток строки и склеил
    её со следующей ("Extra alignment tab"), поэтому процент экранируется."""
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "--"
    return f"{x * 100:+.1f}\\,\\%" if pct else f"{x:+.{digits}f}"


# переменная часть штампа методологии; инварианты (модель, издержки, лаг,
# вселенная) описаны один раз в паспорте бэктеста, макрос \btstamp даёт ссылку
_STAMP_CORE = ("per-stock LightGBM, сигнал $-1/0/{+}1$, 3~б.п.\\ за ногу, T+1")


def _stamp(extra: str) -> str:
    return "\\btstamp{" + _STAMP_CORE + "; " + extra + "}"


def _placeholder(path: Path, what: str) -> None:
    path.write_text("\\noindent\\emph{%s: прогоны ещё считаются, таблица "
                    "появится в следующей ревизии отчёта.}\n" % what)


def tab_series_evolved(rows: list[dict]) -> None:
    """Форма существующей tab:series-selection, но по наборам признаков серии."""
    out = GEN / "tab_series_evolved.tex"
    done = [r for r in rows if r.get("done")]
    if not done:
        _placeholder(out, "Наборы признаков эволюции")
        return
    lines = [
        "\\begin{table}[H]\\centering\\footnotesize",
        "\\caption{Ось происхождения признаков: сиды пула alpha\\_448 (v1, v3, "
        "v2) против факторов, допущенных стадией~2 в семи прогонах серии "
        "\\mbox{Э-3}. Контур, модель и издержки одни и те же, меняется только "
        "вход. Per-stock, режим~A, чистые срезы. $n$: число признаков; "
        "acc: медианная точность; FDR: число значимых акций (BH, лонг + шорт); "
        "Sharpe: медианный сырой после 3~бп; $>0$: доля акций с положительным "
        "Sharpe; портфель: сырой Sharpe MDDEW. Отбор факторов серии шёл на окне "
        "2023--2024, поэтому срез VAL для них внутривыборочный по отбору."
        + _stamp("per-stock режим A и портфель MDDEW; срезы VAL 2023--2024 и "
                 "TEST 2025--2026-06 в строках") + "}",
        "\\label{tab:series-evolved}",
        "\\begin{tabular}{llrrrrrrr}", "\\toprule",
        "Набор & Срез & $n$ & acc$_{\\mathrm{long}}$ & acc$_{\\mathrm{short}}$ "
        "& FDR & Sharpe & $>0$ & портфель \\\\", "\\midrule"]
    for r in done:
        n = (r.get("features") or {}).get("n_features")
        for sl in ("val", "test"):
            ps = (r.get("per_stock") or {}).get(f"per_stock|A|{sl}")
            if not ps:
                continue
            ac = (r.get("accuracy") or {}).get(f"per_stock|{sl}", {})
            pf = ((r.get("portfolio") or {}).get("mddew") or {}).get(sl, {}) \
                .get("combined", {}).get("sharpe")
            lines.append(
                f"{_tex(r['label'])} & {SLICE_TEX[sl]} & {n or '--'} & "
                f"{_ftex(ac.get('acc_long_median'), 3)} & "
                f"{_ftex(ac.get('acc_short_median'), 3)} & "
                f"{ac.get('fdr_reject', '--')} & "
                f"{_ftex(ps['sharpe']['median'])} & "
                f"{_ftex(ps['sharpe']['share_pos'])} & {_ftex(pf)} \\\\")

    bench = (done[0].get("portfolio") or {}).get("benchmarks") or {}
    if bench:
        lines.append("\\midrule")
        for name in ("mcftrr", "ruonia"):
            for sl in ("val", "test"):
                card = bench.get(sl, {}).get(name)
                if card:
                    lines.append(f"{BENCH_RU[name]} & {SLICE_TEX[sl]} & -- & -- & -- "
                                 f"& -- & -- & -- & {_ftex(card['sharpe'])} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    out.write_text("\n".join(lines) + "\n")


def tab_evolved_cards(rows: list[dict]) -> None:
    """Шесть метрик портфеля MDDEW по наборам и срезам."""
    out = GEN / "tab_evolved_cards.tex"
    done = [r for r in rows if r.get("done")]
    if not done:
        _placeholder(out, "Карты метрик по наборам признаков")
        return
    lines = [
        "\\begin{table}[H]\\centering\\footnotesize",
        "\\setlength{\\tabcolsep}{4.5pt}",
        "\\caption{Портфель MDDEW (обе ноги) по наборам признаков: полная карта "
        "метрик. PnL и CAGR компаундированы, MDD от пика равновесной кривой, "
        "Sharpe и Sortino годовые и считаются по сырой доходности потока: ставка "
        "не вычитается (решение 2026-07-30). $n$ это число признаков на входе "
        "контура. У RUONIA волатильность почти нулевая, поэтому её Sharpe и "
        "Calmar с портфельными не сопоставимы и служат ориентиром доходности; "
        "Sortino там не определён."
        + _stamp("портфель MDDEW, обе ноги; срезы в строках: полный "
                 "2015-04..2026-06, VAL 2023--2024, TEST 2025--2026-06") + "}",
        "\\label{tab:evolved-cards}",
        "\\begin{tabular}{llrrrrrrr}", "\\toprule",
        "Набор & Срез & $n$ & PnL & CAGR & Sharpe & Sortino & Calmar & MDD \\\\",
        "\\midrule"]
    for r in done:
        n = (r.get("features") or {}).get("n_features")
        for sl in SLICES:
            card = ((r.get("portfolio") or {}).get("mddew") or {}).get(sl, {}) \
                .get("combined")
            if not card:
                continue
            lines.append(
                f"{_tex(r['label'])} & {SLICE_TEX[sl]} & {n or '--'} & "
                f"{_ftex(card['net_pnl'], pct=True)} & {_ftex(card['cagr'], pct=True)} & "
                f"{_ftex(card['sharpe'])} & {_ftex(card['sortino'])} & {_ftex(card['calmar'])} & "
                f"{_ftex(card['max_drawdown'], pct=True)} \\\\")
        lines.append("\\addlinespace")

    bench = (done[0].get("portfolio") or {}).get("benchmarks") or {}
    if bench:
        lines.append("\\midrule")
        for name, ru in BENCH_RU.items():
            for sl in SLICES:
                card = bench.get(sl, {}).get(name)
                if not card:
                    continue
                lines.append(
                    f"{ru} & {SLICE_TEX[sl]} & -- & "
                    f"{_ftex(card['net_pnl'], pct=True)} & {_ftex(card['cagr'], pct=True)} & "
                    f"{_ftex(card['sharpe'])} & {_ftex(card['sortino'])} & {_ftex(card['calmar'])} & "
                    f"{_ftex(card['max_drawdown'], pct=True)} \\\\")
            lines.append("\\addlinespace")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    out.write_text("\n".join(lines) + "\n")


def tab_verdict(rows: list[dict]) -> None:
    """Таблица-вердикт для раздела 2: десять наборов и бенчмарки одним экраном."""
    out = GEN / "tab_verdict.tex"
    done = [r for r in rows if r.get("done")]
    if not done:
        _placeholder(out, "Вердикт по наборам признаков")
        return
    lines = [
        "\\begin{table}[H]\\centering\\footnotesize",
        "\\setlength{\\tabcolsep}{4pt}",
        "\\caption{Все десять наборов признаков на одном экране: три из сид-пула "
        "(до эволюции) и семь отобранных эволюцией (после). $n$: число признаков; "
        "$|$\\code{ts\\_ic}$|$: средняя временная информативность набора на FIT "
        "(порог монетизации $\\approx 0.05$). Судим по PnL; сравнимый с "
        "бейзлайнами вывод даёт только TEST: окно допуска эволюции совпадает со "
        "срезом VAL." + _stamp("портфель MDDEW; VAL 2023-01-03..2024-12-30 и "
                               "TEST 2025-01-03..2026-06-01 в колонках") + "}",
        "\\label{tab:verdict}",
        "\\begin{tabular}{llrrrrrr}", "\\toprule",
        "Набор & Признаки & $n$ & $|$ts\\_ic$|$ & PnL VAL & PnL TEST "
        "& Sharpe & MDD \\\\",
        " & & & & & & TEST & TEST \\\\", "\\midrule"]
    for r in done:
        f = r.get("features") or {}
        origin = ("до эволюции" if f.get("source") == "alpha_448"
                  else "после эволюции")
        g = lambda sl, k: (((r.get("portfolio") or {}).get("mddew") or {})
                           .get(sl, {}).get("combined", {}).get(k))
        lines.append(
            f"{_tex(r['label'])} & {origin} & {f.get('n_features') or '--'} & "
            f"{_ftex(f.get('ts_ic_abs_mean'), 4)} & "
            f"{_ftex(g('val', 'net_pnl'), pct=True)} & "
            f"{_ftex(g('test', 'net_pnl'), pct=True)} & "
            f"{_ftex(g('test', 'sharpe'))} & "
            f"{_ftex(g('test', 'max_drawdown'), pct=True)} \\\\")
    lines.append("\\midrule")
    bench = (done[0].get("portfolio") or {}).get("benchmarks") or {}
    for name, ru in BENCH_RU.items():
        gv = lambda sl, k: bench.get(sl, {}).get(name, {}).get(k)
        sh = "--" if name == "ruonia" else _ftex(gv("test", "sharpe"))
        lines.append(
            f"{ru} & бенчмарк & -- & -- & "
            f"{_ftex(gv('val', 'net_pnl'), pct=True)} & "
            f"{_ftex(gv('test', 'net_pnl'), pct=True)} & {sh} & "
            f"{_ftex(gv('test', 'max_drawdown'), pct=True)} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    out.write_text("\n".join(lines) + "\n")


def tab_evolved_variants(rows: list[dict]) -> None:
    """Устойчивость к конструкции портфеля: PnL TEST четырёх вариантов отбора."""
    out = GEN / "tab_evolved_variants.tex"
    done = [r for r in rows if r.get("done")]
    if not done:
        _placeholder(out, "Варианты портфеля по наборам")
        return
    variants = (("mddew", "MDDEW"), ("sharpe_ranked", "по Sharpe"),
                ("both_directions", "обе стороны"),
                ("no_beta_filter", "без $\\beta$-фильтра"))
    lines = [
        "\\begin{table}[H]\\centering\\footnotesize",
        "\\caption{Отрицательный результат устойчив к конструкции портфеля: PnL "
        "на TEST для четырёх вариантов отбора имён. MDDEW: ранжирование рукавов "
        "по минимальной просадке (основной вариант); по Sharpe: то же с "
        "ранжированием по Sharpe рукава; обе стороны: имя может войти и в лонг, "
        "и в шорт; без $\\beta$-фильтра: снят фильтр $\\beta > 1$."
        + _stamp("четыре варианта портфеля, обе ноги; "
                 "TEST 2025-01-03..2026-06-01") + "}",
        "\\label{tab:evolved-variants}",
        "\\begin{tabular}{lrrrrr}", "\\toprule",
        "Набор & $n$ & " + " & ".join(v[1] for v in variants) + " \\\\",
        "\\midrule"]
    for r in done:
        f = r.get("features") or {}
        cells = []
        for key, _ in variants:
            card = ((r.get("portfolio") or {}).get(key) or {}) \
                .get("test", {}).get("combined", {})
            cells.append(_ftex(card.get("net_pnl"), pct=True))
        lines.append(f"{_tex(r['label'])} & {f.get('n_features') or '--'} & "
                     + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    out.write_text("\n".join(lines) + "\n")


def tab_evolved_composition() -> None:
    """Состав наборов эволюции: сиды против выведенных, из selected.json."""
    out = GEN / "tab_evolved_composition.tex"
    rows = []
    for n in range(21, 28):
        p = EXP / f"exp_{n}" / "selected" / "selected.json"
        if not p.is_file():
            continue
        d = json.loads(p.read_text())
        fac = d.get("factors") or []
        ev = [x for x in fac if x.get("source") != "seed"]
        gens = sorted(int(x.get("generation") or 0) for x in ev)
        depth = [int(x.get("ancestry_depth") or 0) for x in ev]
        lib_ev = sum(1 for x in ev if x.get("in_library"))
        run = d.get("run") or {}
        rows.append({
            "exp": n,
            "fitness": run.get("fitness_metric") or "?",
            "book": run.get("fitness_book") or "?",
            "total": len(fac), "evolved": len(ev), "seeds": len(fac) - len(ev),
            "gen_med": gens[len(gens) // 2] if gens else 0,
            "depth_max": max(depth) if depth else 0,
            "lib_evolved": lib_ev,
        })
    if not rows:
        _placeholder(out, "Состав наборов эволюции")
        return
    lines = [
        "\\begin{table}[H]\\centering\\footnotesize",
        "\\caption{Состав наборов после эволюции: сколько факторов написала "
        "LLM, а сколько пришло из сид-пула. Поколение: номер эпохи, на которой "
        "родился фактор (всего 100); глубина: длина цепочки мутаций до сида. "
        "Источник: \\code{experiments/exp\\_N/selected/selected.json}; мутации "
        "писала gemini-3.1-flash-lite, отбор: гейты стадии~2 на окне "
        "2023--2024.}",
        "\\label{tab:evolved-composition}",
        "\\begin{tabular}{llrrrrrr}", "\\toprule",
        "Прогон & Фитнес/книга & Отобрано & Выведено & Сиды & Медианное & Макс. "
        "& Выведенных \\\\",
        " & & & LLM & & поколение & глубина & в библиотеке \\\\", "\\midrule"]
    for r in rows:
        lines.append(
            f"exp\\_{r['exp']} & {_tex(r['fitness'])}/{_tex(r['book'])} & "
            f"{r['total']} & {r['evolved']} & {r['seeds']} & {r['gen_med']} & "
            f"{r['depth_max']} & {r['lib_evolved']}/100 \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    out.write_text("\n".join(lines) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(EXP / "comparison_ts_exp"))
    ap.add_argument("--no-tex", action="store_true", help="не писать gen/*.tex")
    args = ap.parse_args()

    rows = [collect(lab, run) for lab, run in BASELINES + EVOLVED]
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(
        json.dumps({"runs": rows}, indent=1, ensure_ascii=False))
    (out_dir / "summary.md").write_text(summary_md(rows))
    if not args.no_tex:
        GEN.mkdir(parents=True, exist_ok=True)
        tab_series_evolved(rows)
        tab_evolved_cards(rows)
        tab_verdict(rows)
        tab_evolved_variants(rows)
        tab_evolved_composition()
    n_done = sum(1 for r in rows if r.get("done"))
    print(f"сведено {n_done}/{len(rows)} прогонов -> {out_dir}")
    for r in rows:
        f = r.get("features") or {}
        print(f"  {r['label']:<16} done={int(bool(r.get('done')))} "
              f"n={f.get('n_features')} |ts_ic| ср={f.get('ts_ic_abs_mean')}")


if __name__ == "__main__":
    main()
