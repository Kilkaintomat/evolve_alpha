#!/usr/bin/env python
"""Render gen/*.tex fragments for docs/timeseries_alpha_src from run artifacts.

Usage: PYTHONPATH=src .venv/bin/python scripts/ts_alpha_report_tables.py \
           --run experiments/ts_alpha_v1 --dst docs/timeseries_alpha_src
Copies figures into dst/figs and writes dst/gen/*.tex. Numbers only from the
run artifacts; no free text beyond captions.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

SLICE_RU = {"full": "весь период", "val": "VAL 2023--2024", "test": "TEST 2025--2026"}
MODE_RU = {"A": "A (ежедневная перестановка)", "B": "B (брекеты PT/SL/MHP)"}


def _fmt(x, pct=False, digits=2) -> str:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "--"
    if pct:
        return f"{100.0 * x:.{digits}f}"
    return f"{x:.{digits}f}"


# у акции без единого сигнала в срезе риск-метрики не определены, там стоит
# сентинель -10.0 из foundation.scoring; медиана иначе показывает сентинель,
# а не результат. Карты прогонов до 2026-07-30 писались без маски
_FLAT_MASKED = ["sharpe_raw", "sharpe", "sortino", "calmar", "cagr"]


def _mask_flat(df: pd.DataFrame) -> pd.DataFrame:
    if len(df) and "active_days" in df:
        df.loc[df["active_days"] == 0, _FLAT_MASKED] = np.nan
    return df


def _esc(s: str) -> str:
    return s.replace("_", r"\_")


def _feat_label(run: Path) -> str:
    """Источник признаков прогона для штампа: паспорт, иначе конвенция v1."""
    import json as _json
    meta_f = run / "run_meta.json"
    if meta_f.is_file():
        src = (_json.loads(meta_f.read_text()) or {}).get("feature_source")
        if src:
            return _esc(str(src))
    return "сиды alpha\\_448, top-100 по $|$RankICIR$|$ (v1)"


def _bt(run: Path, extra: str) -> str:
    return ("\\btstamp{per-stock LightGBM, сигнал $-1/0/{+}1$, 3~б.п.\\ за "
            "ногу, T+1; признаки: " + _feat_label(run) + "; " + extra + "}")


def meta(run: Path, dst: Path) -> None:
    rm = json.loads((run / "run_meta.json").read_text())
    metrics = pd.read_csv(run / "backtest" / "per_stock_metrics.csv")
    n_stocks = metrics[metrics["variant"] == "per_stock"]["secid"].nunique()
    top = json.loads((run / "ranking" / "top100.json").read_text())
    txt = (
        "\\noindent\\colorbox{panel}{\\parbox{\\dimexpr\\linewidth-2\\fboxsep}{"
        f"\\small Прогон \\code{{ts\\_alpha\\_v1}}: {n_stocks} акций с моделями, "
        f"{len(top['seeds'])} признаков, торговые кварталы 2014Q1--2026Q2, "
        "паспорт \\code{run\\_meta.json} (протокол "
        f"\\code{{exec\\_lag\\_bars=2}}, TRAIN\\_END {rm['train_end']}). "
        "TEST-партиция открыта по распоряжению владельца проекта для "
        "полнопериодной оценки; подбор гиперпараметров закончился на FIT."
        "}}\\vspace{6pt}")
    (dst / "gen" / "meta.tex").write_text(txt)


def results_intro(run: Path, dst: Path) -> None:
    m = _mask_flat(pd.read_csv(run / "backtest" / "per_stock_metrics.csv"))
    ps = m[(m["variant"] == "per_stock") & (m["slice"] == "full") & (m["mode"] == "A")]
    fb = 0
    for f in (run / "tuning").glob("params_*.json"):
        fb += bool(json.loads(f.read_text()).get("fallback_pooled"))
    txt = (
        f"Модели построены для {ps['secid'].nunique()} акций; "
        f"у {fb} из них не хватило истории FIT для собственного подбора, "
        "они используют pooled-гиперпараметры. Ниже все таблицы делятся на три "
        "среза: весь период (псевдо-OOS до 2023 года), VAL и TEST.")
    (dst / "gen" / "results_intro.tex").write_text(txt)


def tab_accuracy(run: Path, dst: Path) -> None:
    acc = pd.read_csv(run / "backtest" / "accuracy.csv")
    acc = acc[acc["variant"] == "per_stock"]
    lines = [
        "\\begin{table}[H]\\centering\\small",
        "\\caption{Точность направления по вселенной (режим A, сигналы с "
        "$n\\ge 30$): медианы, доля акций с точностью выше 50\\,\\% и доли "
        "значимых биномиальных тестов против 50\\,\\% до и после BH-FDR."
        + _bt(run, "точность знака сигнала против $\\mathrm{ret}_{\\tau+2}$; per-stock и pooled; срезы в строках") + "}",
        "\\begin{tabular}{llrrrrrr}",
        "\\toprule",
        "Срез & Сторона & $n$ & acc мед., \\% & acc$>$50\\% & "
        "$p{<}5\\%$ & $p{<}1\\%$ & FDR \\\\",
        "\\midrule",
    ]
    for which in ("full", "val", "test"):
        for side in ("long", "short"):
            sub = acc[(acc["slice"] == which) & (acc[f"n_{side}"] >= 30)]
            if not len(sub):
                lines.append(f"{SLICE_RU[which]} & {side} & 0 & -- & -- & -- & -- & -- \\\\")
                continue
            a = sub[f"acc_{side}"]
            p = sub[f"p50_{side}"]
            rej = sub[f"fdr_reject_{side}"].fillna(False).mean() \
                if f"fdr_reject_{side}" in sub else np.nan
            lines.append(
                f"{SLICE_RU[which]} & {side} & {len(sub)} & {_fmt(a.median(), pct=True, digits=1)} & "
                f"{_fmt((a > 0.5).mean(), pct=True, digits=0)}\\,\\% & "
                f"{_fmt((p < 0.05).mean(), pct=True, digits=0)}\\,\\% & "
                f"{_fmt((p < 0.01).mean(), pct=True, digits=0)}\\,\\% & "
                f"{_fmt(rej, pct=True, digits=0)}\\,\\% \\\\")
        lines.append("\\addlinespace")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    (dst / "gen" / "tab_accuracy.tex").write_text("\n".join(lines))


def _stock_table(m: pd.DataFrame, which: str) -> str:
    cols = ["net_pnl", "sharpe_raw", "calmar", "max_drawdown", "sortino", "cagr"]
    head = ("PnL & Sh & Cal & MDD & Sor & CAGR")
    lines = [
        "\\begin{small}",
        f"\\begin{{longtable}}{{l rrrrrr rrrrrr}}",
        f"\\caption{{Метрики по акциям, срез: {SLICE_RU[which]}. Слева режим A, "
        "справа режим B. Акции без активности в срезе опущены. PnL: конечная точка компаунд-пути; MDD и CAGR в долях; "
        "Sharpe и Sortino считаются по сырой доходности потока, ставка не "
        "вычитается. Бэктест: per-stock LightGBM, сигнал $-1/0/{+}1$, 3~б.п.\\ за ногу, T+1; остальное: паспорт, разд.~\\ref{sec:bt-passport}.}\\\\",
        "\\toprule",
        f" & \\multicolumn{{6}}{{c}}{{Режим A}} & \\multicolumn{{6}}{{c}}{{Режим B}} \\\\",
        "\\cmidrule(lr){2-7}\\cmidrule(lr){8-13}",
        f"Акция & {head} & {head} \\\\",
        "\\midrule\\endfirsthead",
        "\\toprule",
        f"Акция & {head} & {head} \\\\",
        "\\midrule\\endhead",
        "\\bottomrule\\endfoot",
    ]
    sub = m[m["slice"] == which]
    a = sub[sub["mode"] == "A"].set_index("secid")
    b = sub[sub["mode"] == "B"].set_index("secid")
    if "active_days" in a:                      # skip names inactive in the slice
        a = a[a["active_days"] >= 5]
    order = a["sharpe_raw"].sort_values(ascending=False).index
    for sid in order:
        ra = a.loc[sid]
        row = [_esc(sid)]
        for c in cols:
            row.append(_fmt(ra[c]))
        if sid in b.index:
            rb = b.loc[sid]
            for c in cols:
                row.append(_fmt(rb[c]))
        else:
            row += ["--"] * 6
        lines.append(" & ".join(row) + " \\\\")
    lines += ["\\end{longtable}", "\\end{small}"]
    return "\n".join(lines)


def tab_stocks(run: Path, dst: Path) -> None:
    m = _mask_flat(pd.read_csv(run / "backtest" / "per_stock_metrics.csv"))
    m = m[m["variant"] == "per_stock"]
    for which in ("full", "val", "test"):
        (dst / "gen" / f"tab_stocks_{which}.tex").write_text(_stock_table(m, which))


def tab_degradation(run: Path, dst: Path) -> None:
    m = _mask_flat(pd.read_csv(run / "backtest" / "per_stock_metrics.csv"))
    lines = [
        "\\begin{table}[H]\\centering\\small",
        "\\caption{Медианы метрик по акциям (режим A, сырой Sharpe): срезы и "
        "per-stock против pooled. Деградация от полного среза к VAL/TEST "
        "показывает величину переобучения."
        + _bt(run, "режим A по бумагам; срезы в строках") + "}",
        "\\begin{tabular}{llrrrrr}",
        "\\toprule",
        "Вариант & Срез & Sharpe & PnL & MDD & CAGR & Акций \\\\",
        "\\midrule",
    ]
    for variant in ("per_stock", "pooled"):
        for which in ("full", "val", "test"):
            sub = m[(m["variant"] == variant) & (m["mode"] == "A")
                    & (m["slice"] == which)]
            sub = sub[sub["days"] > 60]
            if not len(sub):
                continue
            lines.append(
                f"{_esc(variant)} & {SLICE_RU[which]} & "
                f"{_fmt(sub['sharpe_raw'].median())} & {_fmt(sub['net_pnl'].median())} & "
                f"{_fmt(sub['max_drawdown'].median())} & {_fmt(sub['cagr'].median())} & "
                f"{len(sub)} \\\\")
        lines.append("\\addlinespace")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    (dst / "gen" / "tab_degradation.tex").write_text("\n".join(lines))


def tab_portfolio(run: Path, dst: Path) -> None:
    cards = json.loads((run / "portfolio" / "portfolio_metrics.json").read_text())
    lines = [
        "\\begin{table}[H]\\centering\\small",
        "\\caption{Портфельные варианты и бенчмарки по срезам: PnL "
        "(компаунд), Sharpe и Calmar по сырой доходности потока (ставка не "
        "вычитается, решение 2026-07-30), MDD. mddew: "
        "основной вариант статьи (ранжирование по минимальной просадке "
        "рукава, фильтр $\\beta>1$, топ-10 на сторону)."
        + _bt(run, "четыре варианта портфеля и бенчмарки; срезы в строках") + "}",
        "\\begin{tabular}{llrrrrr}",
        "\\toprule",
        "Вариант & Срез & PnL & Sharpe & MDD & Calmar & Актив \\\\",
        "\\midrule",
    ]
    order = ["mddew", "sharpe_ranked", "no_beta_filter", "both_directions"]
    for name in order:
        if name not in cards:
            continue
        for which in ("full", "val", "test"):
            card = cards[name].get(which, {}).get("combined", {})
            if not card or card.get("days", 0) == 0:
                continue
            lines.append(
                f"{_esc(name)} & {SLICE_RU[which]} & {_fmt(card['net_pnl'])} & "
                f"{_fmt(card['sharpe'])} & {_fmt(card['max_drawdown'])} & "
                f"{_fmt(card['calmar'])} & {_fmt(card.get('active_frac'), pct=True, digits=0)}\\,\\% \\\\")
        lines.append("\\addlinespace")
    for bench in ("mcftrr", "universe_ew", "ruonia"):
        for which in ("full", "val", "test"):
            card = cards.get("benchmarks", {}).get(which, {}).get(bench, {})
            if not card:
                continue
            if bench == "ruonia":           # a rate path, not a strategy
                lines.append(
                    f"{_esc(bench)} & {SLICE_RU[which]} & {_fmt(card['net_pnl'])} & "
                    f"-- & {_fmt(card['max_drawdown'])} & -- & -- \\\\")
                continue
            lines.append(
                f"{_esc(bench)} & {SLICE_RU[which]} & {_fmt(card['net_pnl'])} & "
                f"{_fmt(card['sharpe'])} & {_fmt(card['max_drawdown'])} & "
                f"{_fmt(card['calmar'])} & -- \\\\")
        lines.append("\\addlinespace")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]

    # sleeve decomposition for the main variant (paper Table 5 analogue)
    lines += [
        "\\begin{table}[H]\\centering\\small",
        "\\caption{Декомпозиция портфеля mddew на ноги."
        + _bt(run, "портфель MDDEW по ногам; весь период 2015-04..2026-06") + "}",
        "\\begin{tabular}{lrrrr}",
        "\\toprule",
        "Нога & PnL & Sharpe & MDD & Calmar \\\\",
        "\\midrule",
    ]
    for leg, leg_ru in (("combined", "портфель"), ("long", "лонг"),
                        ("short", "шорт")):
        card = cards.get("mddew", {}).get("full", {}).get(leg, {})
        if card:
            lines.append(
                f"{leg_ru} & {_fmt(card['net_pnl'])} & {_fmt(card['sharpe'])} & "
                f"{_fmt(card['max_drawdown'])} & {_fmt(card['calmar'])} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    (dst / "gen" / "tab_portfolio.tex").write_text("\n".join(lines))


def fig_block(run: Path, dst: Path) -> None:
    figs = ["fig_portfolio_equity", "fig_portfolio_drawdown", "fig_rolling",
            "fig_sleeves", "fig_accuracy_ci"]
    caps = {
        "fig_portfolio_equity": "Портфель mddew против бенчмарков: накопленная доходность.",
        "fig_portfolio_drawdown": "Просадки: mddew против MCFTRR.",
        "fig_rolling": "Скользящие 90-дневные Sharpe и корреляция с MCFTRR.",
        "fig_sleeves": "Ноги портфеля mddew.",
        "fig_accuracy_ci": "Точность по акциям с интервалами Вальда (полный срез, режим A).",
    }
    parts = []
    for name in figs:
        src = run / "figs" / f"{name}.png"
        if not src.exists():
            continue
        shutil.copy(src, dst / "figs" / f"{name}.png")
        parts.append(
            "\\begin{figure}[H]\\centering"
            f"\\includegraphics[width=\\linewidth]{{figs/{name}.png}}"
            f"\\caption{{{caps[name]}}}\\end{{figure}}")
    (dst / "gen" / "fig_block.tex").write_text("\n".join(parts))


def tab_top_factors(run: Path, dst: Path) -> None:
    ranks = pd.read_csv(run / "ranking" / "seed_ranks.csv", index_col=0)
    top = json.loads((run / "ranking" / "top100.json").read_text())["seeds"]
    fam = pd.Series([s.split("_")[1][:4] for s in top]).value_counts()
    fam_txt = ", ".join(f"\\code{{{_esc(k)}}}: {v}" for k, v in fam.items())
    lines = [
        f"Состав топ-100 по семействам: {fam_txt}. Первые 20 по "
        "$|\\mathrm{RankICIR}|$ на FIT:",
        "\\begin{table}[H]\\centering\\small",
        "\\begin{tabular}{lrrrr}",
        "\\toprule",
        "Сид & RankIC & RankICIR & ts-IC & Покрытие \\\\",
        "\\midrule",
    ]
    for sid in top[:20]:
        r = ranks.loc[sid]
        lines.append(
            f"\\code{{{_esc(sid)}}} & {_fmt(r['rank_ic'], digits=4)} & "
            f"{_fmt(r['rank_icir'], digits=3)} & {_fmt(r.get('ts_ic'), digits=4)} & "
            f"{_fmt(r['coverage'])} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}",
              "\\caption{RankIC/RankICIR: кросс-секционные, против "
              "бета-резидуальной цели; ts-IC: средний per-stock Spearman "
              "вдоль времени. Замер признаков на FIT 2014--2022, книги нет; "
              "признаки: " + _feat_label(run) + ".}", "\\end{table}"]
    (dst / "gen" / "tab_top_factors.tex").write_text("\n".join(lines))


def tab_hp(run: Path, dst: Path) -> None:
    recs = []
    for f in sorted((run / "tuning").glob("params_*.json")):
        rec = json.loads(f.read_text())
        if not rec.get("fallback_pooled") and "params" in rec:
            recs.append(rec["params"] | {"value": rec.get("value")})
    pooled = json.loads((run / "tuning" / "pooled_params.json").read_text())
    lines = [
        "\\begin{table}[H]\\centering\\small",
        "\\caption{Гиперпараметры: медианы per-stock выбора (в скобках "
        "квартильный размах) и pooled-набор. Подбор Optuna только на FIT "
        "(подокно 2019--2022), для VAL/TEST заморожены.}",
        "\\begin{tabular}{lrr}",
        "\\toprule",
        "Параметр & Per-stock медиана (IQR) & Pooled \\\\",
        "\\midrule",
    ]
    keys = ["num_leaves", "min_data_in_leaf", "learning_rate",
            "feature_fraction", "lambda_l2", "band_q", "q_sig"]
    df = pd.DataFrame(recs)
    for k in keys:
        pv = pooled["params"].get(k)
        if len(df) and k in df:
            med, q1, q3 = df[k].median(), df[k].quantile(0.25), df[k].quantile(0.75)
            cell = f"{_fmt(med, digits=3)} ({_fmt(q1, digits=3)}..{_fmt(q3, digits=3)})"
        else:
            cell = "--"
        lines.append(f"\\code{{{_esc(k)}}} & {cell} & {_fmt(pv, digits=3)} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]

    bps = []
    for f in sorted((run / "backtest").glob("bracket_params_*.csv")):
        bps.append(pd.read_csv(f))
    if bps:
        bp = pd.concat(bps, ignore_index=True)
        grid = bp[bp["source"] == "grid"]
        lines += [
            "\\begin{table}[H]\\centering\\small",
            "\\caption{Выбор параметров брекетов по кварталам (все акции): "
            "медианы в единицах $\\sigma_{63}$ и распределение MHP. "
            "Грид-поиск режима B на трейлинг-истории до квартала (каузально).}",
            "\\begin{tabular}{lr}",
            "\\toprule",
        ]
        if len(grid):
            pt_m = (grid["pt"] / grid["sigma"]).median()
            sl_m = (grid["sl"] / grid["sigma"]).median()
            mhp_counts = grid["mhp"].value_counts(normalize=True).sort_index()
            mhp_txt = ", ".join(f"{int(k)}: {_fmt(v, pct=True, digits=0)}\\,\\%"
                                for k, v in mhp_counts.items())
            lines += [
                f"Медиана PT / $\\sigma_{{63}}$ & {_fmt(pt_m)} \\\\",
                f"Медиана $|$SL$|$ / $\\sigma_{{63}}$ & {_fmt(sl_m)} \\\\",
                f"Доли MHP & {mhp_txt} \\\\",
                f"Окон с гридом / всего & {len(grid)} / {len(bp)} \\\\",
            ]
        lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    (dst / "gen" / "tab_hp.tex").write_text("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "experiments" / "ts_alpha_v1"))
    ap.add_argument("--dst", default=str(ROOT / "docs" / "timeseries_alpha_src"))
    a = ap.parse_args()
    run, dst = Path(a.run), Path(a.dst)
    (dst / "gen").mkdir(parents=True, exist_ok=True)
    (dst / "figs").mkdir(parents=True, exist_ok=True)
    meta(run, dst)
    results_intro(run, dst)
    tab_accuracy(run, dst)
    tab_stocks(run, dst)
    tab_degradation(run, dst)
    tab_portfolio(run, dst)
    fig_block(run, dst)
    tab_top_factors(run, dst)
    tab_hp(run, dst)
    print("gen/ done")


if __name__ == "__main__":
    main()
