#!/usr/bin/env python
"""Таблицы серии проверок 2026-07-29 для docs/timeseries_alpha_src/gen/.

Читает то, что уже досчитано, по недосчитанному пишет заглушку, поэтому
PDF собирается на любой стадии серии:
  tab_series_selection.tex  v1 (|RankICIR|) / v3 (|ts_ic|) / v2 (все 436)
  tab_series_models.tex     bench: 5 моделей x 5 окон (режим A)
  tab_series_horizon.tex    hbench: {cls,reg} x H {1,5,10}
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "docs" / "timeseries_alpha_src" / "gen"
EXP = ROOT / "experiments"

RUNS = (("v1 (|RankICIR|)", "ts_alpha_v1"),
        ("v3 (|ts\\_ic|)", "ts_alpha_v3_tsic"),
        ("v2 (все 436)", "ts_alpha_v2_all448"))
SLICE_LABEL = {"val": "VAL 2023--2024", "test": "TEST 2025--2026"}
WINDOW_ORDER = ["w252", "w504", "w756", "w1008", "expanding"]
MODEL_ORDER = ["lgbm", "xgb", "catboost", "rf", "logreg"]


def _placeholder(path: Path, what: str) -> None:
    path.write_text("\\noindent\\emph{%s: прогон ещё считается, таблица "
                    "появится в следующей ревизии отчёта.}\n" % what)


def _fmt(x, digits=2) -> str:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "--"
    return f"{x:.{digits}f}"


# у акции без единого сигнала в срезе риск-метрики не определены, там стоит
# сентинель -10.0 из foundation.scoring. Карты прогонов до 2026-07-30 писались
# без маски, поэтому маскируем на чтении: медиана иначе показывает сентинель,
# а не результат (на VAL и TEST это 14-16 плоских акций из 69)
_FLAT_MASKED = ["sharpe_raw", "sharpe", "sortino", "calmar", "cagr"]


def _mask_flat(df: pd.DataFrame) -> pd.DataFrame:
    if len(df) and "active_days" in df:
        df.loc[df["active_days"] == 0, _FLAT_MASKED] = np.nan
    return df


def selection_table() -> None:
    out = GEN / "tab_series_selection.tex"
    rows = []
    for label, run in RUNS:
        base = EXP / run / "backtest"
        acc_f = base / "accuracy.csv"
        met_f = base / "per_stock_metrics.csv"
        pf_f = EXP / run / "portfolio" / "portfolio_metrics.json"
        if not (acc_f.exists() and met_f.exists()):
            rows.append((label, None))
            continue
        acc = _mask_flat(pd.read_csv(acc_f))
        met = _mask_flat(pd.read_csv(met_f))
        pf = json.loads(pf_f.read_text()) if pf_f.exists() else {}
        for sl in ("val", "test"):
            a = acc[(acc["variant"] == "per_stock") & (acc["slice"] == sl)]
            m = met[(met["variant"] == "per_stock") & (met["mode"] == "A")
                    & (met["slice"] == sl)]
            mddew = (pf.get("mddew", {}).get(sl, {}).get("combined", {})
                     .get("sharpe_raw"))
            rows.append((label, {
                "slice": SLICE_LABEL[sl],
                "acc_l": a["acc_long"].median(),
                "acc_s": a["acc_short"].median(),
                "fdr": int(a["fdr_reject_long"].sum() + a["fdr_reject_short"].sum()),
                "sh": m["sharpe_raw"].median(),
                "pos": (m["sharpe_raw"] > 0).mean(),
                "pf": mddew,
            }))
    lines = [
        "\\begin{table}[H]\\centering\\small",
        "\\caption{Ось селекции признаков: базовый отбор по $|$RankICIR$|$ "
        "(v1), отбор по $|$ts\\_ic$|$ (v3), все 436 валидных сидов без "
        "отсечки (v2). Per-stock, режим A, чистые срезы. acc: медианная "
        "точность; FDR: число значимых акций (BH, лонг + шорт); Sharpe: "
        "медианный сырой после 3 бп; $>0$: доля акций с положительным "
        "Sharpe; портфель: сырой Sharpe MDDEW."
        "\\btstamp{per-stock LightGBM режим A + портфель MDDEW; признаки: три отбора сид-пула alpha\\_448; срезы VAL 2023--2024 и TEST 2025--2026-06 в строках; 3~б.п.\\ за ногу}}",
        "\\label{tab:series-selection}",
        "\\begin{tabular}{llrrrrrr}", "\\toprule",
        "Селекция & Срез & acc$_{\\mathrm{long}}$ & acc$_{\\mathrm{short}}$ "
        "& FDR & Sharpe & $>0$ & портфель \\\\", "\\midrule"]
    got = False
    for label, rec in rows:
        if rec is None:
            lines.append(f"{label} & \\multicolumn{{7}}{{l}}{{ещё считается}} \\\\")
            continue
        got = True
        lines.append(
            f"{label} & {rec['slice']} & {_fmt(rec['acc_l'], 3)} & "
            f"{_fmt(rec['acc_s'], 3)} & {rec['fdr']} & {_fmt(rec['sh'])} & "
            f"{_fmt(rec['pos'])} & {_fmt(rec['pf'])} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    if not got:
        _placeholder(out, "Сравнение селекций признаков")
        return
    out.write_text("\n".join(lines) + "\n")


def models_table() -> None:
    out = GEN / "tab_series_models.tex"
    f = EXP / "ts_alpha_bench" / "bench_metrics.csv"
    if not f.exists():
        _placeholder(out, "Сетка моделей и окон")
        return
    df = pd.read_csv(f)
    blocks = []
    for sl in ("val", "test"):
        sub = df[df["slice"] == sl]
        if sub.empty:
            continue
        g = sub.groupby(["model", "window"])
        acc = g["acc_long"].median().unstack().reindex(
            index=MODEL_ORDER, columns=WINDOW_ORDER)
        sh = g["sharpe_raw"].median().unstack().reindex(
            index=MODEL_ORDER, columns=WINDOW_ORDER)
        blocks.append((SLICE_LABEL[sl], acc, sh))
    lines = [
        "\\begin{table}[H]\\centering\\small",
        "\\caption{Ось модели и окна обучения (признаки v1, режим A, "
        "per-stock): медианная точность лонгов и медианный сырой Sharpe "
        "после 3 бп по 69 акциям. Окна: длина обучающей истории в барах, "
        "exp: вся доступная история."
        "\\btstamp{per-stock, режим A; признаки: сиды v1 (top-100 $|$RankICIR$|$); сетка модель$\\times$окно; срезы в блоках строк; 3~б.п.\\ за ногу}}",
        "\\label{tab:series-models}",
        "\\begin{tabular}{llrrrrr}", "\\toprule",
        "Срез & Модель & 252 & 504 & 756 & 1008 & exp \\\\"]
    for sl_label, acc, sh in blocks:
        lines.append("\\midrule")
        lines.append("\\multicolumn{7}{l}{\\textbf{%s}: медианная "
                     "acc$_{\\mathrm{long}}$ / медианный Sharpe}\\\\"
                     "\\addlinespace" % sl_label)
        for mdl in MODEL_ORDER:
            cells = []
            for w in WINDOW_ORDER:
                a, s = acc.loc[mdl, w], sh.loc[mdl, w]
                cells.append("--" if not np.isfinite(a)
                             else f"{a:.3f} / {s:+.2f}")
            lines.append(f" & {mdl} & " + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    out.write_text("\n".join(lines) + "\n")


def horizon_table() -> None:
    out = GEN / "tab_series_horizon.tex"
    f = EXP / "ts_alpha_hbench" / "hbench_metrics.csv"
    if not f.exists():
        _placeholder(out, "Сетка горизонта и разметки")
        return
    df = pd.read_csv(f)
    lines = [
        "\\begin{table}[H]\\centering\\small",
        "\\caption{Ось горизонта и разметки (признаки v3, per-stock, "
        "перекрывающиеся позиции): cls: тернарная классификация, reg: "
        "регрессия величины; H: заработанных баров в метке. Точности "
        "против знака H-барной доходности."
        "\\btstamp{per-stock LightGBM, окно 504; признаки: сиды v3 (top-100 $|$ts\\_ic$|$); горизонты в строках; срезы VAL и TEST; 3~б.п.\\ за ногу}}",
        "\\label{tab:series-horizon}",
        "\\begin{tabular}{llrrrrrr}", "\\toprule",
        "Срез & Схема & H & acc$_{\\mathrm{long}}$ & acc$_{\\mathrm{short}}$ "
        "& FDR & Sharpe & $>0$ \\\\", "\\midrule"]
    for sl in ("val", "test"):
        sub = df[df["slice"] == sl]
        if sub.empty:
            continue
        g = sub.groupby(["scheme", "h"])
        first = True
        for (sch, h), grp in g:
            fdr = int(grp["fdr_reject_long"].sum() + grp["fdr_reject_short"].sum())
            lines.append(
                f"{SLICE_LABEL[sl] if first else ''} & {sch} & {h} & "
                f"{_fmt(grp['acc_long'].median(), 3)} & "
                f"{_fmt(grp['acc_short'].median(), 3)} & {fdr} & "
                f"{_fmt(grp['sharpe_raw'].median())} & "
                f"{_fmt((grp['sharpe_raw'] > 0).mean())} \\\\")
            first = False
        lines.append("\\addlinespace")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    out.write_text("\n".join(lines) + "\n")


def v4_table() -> None:
    out = GEN / "tab_series_v4.tex"
    f = EXP / "ts_alpha_v4_resid" / "v4_metrics.csv"
    if not f.exists():
        _placeholder(out, "Сетка цели и представления признаков")
        return
    df = pd.read_csv(f)
    lines = [
        "\\begin{table}[H]\\centering\\small",
        "\\caption{Ось цели и представления признаков (v4, признаки v3, "
        "LightGBM, окно 504, горизонт 1): цель abs: абсолютная доходность, "
        "resid: бета-резидуал с хеджем (акция 3 бп + хедж-нога 1 бп); "
        "признаки raw: сырые уровни, csrank: кросс-секционный ранг внутри "
        "даты, tsnorm: скользящий z-score 252 бара, market: raw + рыночные "
        "колонки и бета. Точность против знака соответствующей цели."
        "\\btstamp{per-stock LightGBM, окно 504, горизонт 1; признаки: база v3; срезы VAL и TEST в строках}}",
        "\\label{tab:series-v4}",
        "\\begin{tabular}{lllrrrrr}", "\\toprule",
        "Срез & Цель & Признаки & acc$_{\\mathrm{long}}$ & "
        "acc$_{\\mathrm{short}}$ & FDR & Sharpe & $>0$ \\\\", "\\midrule"]
    for sl in ("val", "test"):
        sub = df[df["slice"] == sl]
        if sub.empty:
            continue
        first = True
        for (t, feat), grp in sub.groupby(["target", "feat"]):
            fdr = int(grp["fdr_reject_long"].sum()
                      + grp["fdr_reject_short"].sum())
            lines.append(
                f"{SLICE_LABEL[sl] if first else ''} & {t} & {feat} & "
                f"{_fmt(grp['acc_long'].median(), 3)} & "
                f"{_fmt(grp['acc_short'].median(), 3)} & {fdr} & "
                f"{_fmt(grp['sharpe_raw'].median())} & "
                f"{_fmt((grp['sharpe_raw'] > 0).mean())} \\\\")
            first = False
        lines.append("\\addlinespace")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    out.write_text("\n".join(lines) + "\n")


def v5_table() -> None:
    out = GEN / "tab_series_v5.tex"
    f = EXP / "ts_alpha_v5_meta" / "v5_metrics.csv"
    if not f.exists():
        _placeholder(out, "Мета-модель поверх книги")
        return
    df = pd.read_csv(f)
    lines = [
        "\\begin{table}[H]\\centering\\small",
        "\\caption{Ось мета-модели (v5): per-stock потоки композитной "
        "книги (топ-10 на сторону по ориентированному кросс-секционному "
        "рангу 20 сидов, удержание 5 баров) без фильтра (book\\_raw) и с "
        "per-stock мета-фильтром LightGBM (book\\_meta). Точность против "
        "знака 5-барного резидуала; p-value по прореженной подвыборке."
        "\\btstamp{композитная книга из 20 сидов + мета-фильтр LightGBM; удержание 5 баров; срезы VAL и TEST в строках; 3~б.п.\\ за ногу}}",
        "\\label{tab:series-v5}",
        "\\begin{tabular}{llrrrrrr}", "\\toprule",
        "Срез & Вариант & acc$_{\\mathrm{long}}$ & acc$_{\\mathrm{short}}$ "
        "& FDR & Sharpe & $>0$ & актив \\\\", "\\midrule"]
    for sl in ("val", "test"):
        sub = df[df["slice"] == sl]
        if sub.empty:
            continue
        first = True
        for variant, grp in sub.groupby("variant"):
            fdr = int(grp["fdr_reject_long"].sum()
                      + grp["fdr_reject_short"].sum())
            lines.append(
                f"{SLICE_LABEL[sl] if first else ''} & "
                f"{variant.replace('_', '\\_')} & "
                f"{_fmt(grp['acc_long'].median(), 3)} & "
                f"{_fmt(grp['acc_short'].median(), 3)} & {fdr} & "
                f"{_fmt(grp['sharpe_raw'].median())} & "
                f"{_fmt((grp['sharpe_raw'] > 0).mean())} & "
                f"{_fmt(grp['active_frac'].median())} \\\\")
            first = False
        lines.append("\\addlinespace")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    out.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    GEN.mkdir(parents=True, exist_ok=True)
    selection_table()
    models_table()
    horizon_table()
    v4_table()
    v5_table()
    print("series tables written to", GEN)
