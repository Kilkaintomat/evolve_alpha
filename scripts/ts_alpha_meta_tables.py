#!/usr/bin/env python
"""Таблицы осей 4 (TS-native признаки) и 5 (мета-лейблинг) серии 07-29.

Пишет docs/timeseries_alpha_src/gen/{tab_tsnative_ic,tab_tsnative_bench,
tab_meta_label}.tex из артефактов experiments/ts_alpha_tsnative*,
experiments/ts_alpha_bench_tsnative и experiments/ts_alpha_meta.
Недосчитанное: заглушка, PDF собирается на любой стадии.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "docs" / "timeseries_alpha_src" / "gen"
TSN = ROOT / "experiments" / "ts_alpha_tsnative"
TSN_BENCH = ROOT / "experiments" / "ts_alpha_bench_tsnative"
META = ROOT / "experiments" / "ts_alpha_meta"

SLICE_RU = {"full": "весь период", "val": "VAL 2023--2024",
            "test": "TEST 2025--2026"}
WINDOW_ORDER = ["w252", "w504", "w756", "w1008", "expanding"]
WINDOW_RU = {"w252": "252", "w504": "504", "w756": "756",
             "w1008": "1008", "expanding": "эксп."}


def _fmt(x, d=2):
    return "--" if x is None or not np.isfinite(x) else f"{x:.{d}f}"


def _stub(path: Path, what: str) -> None:
    path.write_text(f"% {what}: нет данных на момент генерации\n")


def tsnative_ic() -> None:
    out = GEN / "tab_tsnative_ic.tex"
    f = TSN / "tsn_fit_tsic.csv"
    if not f.exists():
        _stub(out, "tsnative ic")
        return
    df = pd.read_csv(f).sort_values("ts_ic_mean", key=abs,
                                    ascending=False).head(12)
    lines = [r"\begin{table}[H]\centering\small",
             r"\caption{TS-native признаки: топ-12 по $|$среднему "
             r"time-series IC$|$ на FIT (Spearman значения признака к "
             r"$\mathrm{ret}_{\tau+2}$ вдоль времени одной акции, среднее "
             r"по 60 именам с историей $\ge 250$ баров). Для сравнения: "
             r"средний $|$\code{ts\_ic}$|$ всех 36 TS-native признаков равен "
             r"0.0046, сид-пула alpha\_448 целиком 0.0081, топ-100 по "
             r"$|$RankICIR$|$ 0.0146.}",
             r"\label{tab:tsnative-ic}",
             r"\begin{tabular}{lrrr}", r"\toprule",
             r"Признак & ts\_ic сред. & ts\_ic мед. & доля $>0$ \\",
             r"\midrule"]
    for _, r in df.iterrows():
        name = str(r["feature"]).replace("_", r"\_")
        lines.append(f"\\code{{{name}}} & {_fmt(r['ts_ic_mean'], 4)} & "
                     f"{_fmt(r['ts_ic_med'], 4)} & "
                     f"{_fmt(r['share_pos'], 2)} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    out.write_text("\n".join(lines))


def tsnative_bench() -> None:
    out = GEN / "tab_tsnative_bench.tex"
    f = TSN_BENCH / "bench_metrics.csv"
    if not f.exists():
        _stub(out, "tsnative bench")
        return
    df = pd.read_csv(f)
    g = (df.groupby(["window", "slice"])
         .agg(acc_long=("acc_long", "median"),
              sharpe_raw=("sharpe_raw", "median"),
              share_pos=("sharpe_raw", lambda x: (x > 0).mean()),
              fdr=("fdr_reject_long", "sum"))
         .reset_index())
    lines = [r"\begin{table}[H]\centering\small",
             r"\caption{Скрининг TS-native признаков: LightGBM на 36 "
             r"признаках собственной истории имени, те же метки, пороги и "
             r"walk-forward, что в бенче моделей. Медианы по акциям."
             r"\btstamp{per-stock LightGBM, режим A; признаки: 36 TS-native; окна в колонках; срезы в строках; 3~б.п.\ за ногу, T+1}}",
             r"\label{tab:tsnative-bench}",
             r"\begin{tabular}{llrrrr}", r"\toprule",
             r"Окно & Срез & acc$_{\mathrm{long}}$ & Sharpe & "
             r"доля Sharpe$>0$ & FDR \\",
             r"\midrule"]
    for w in WINDOW_ORDER:
        sub = g[g["window"] == w]
        for which in ("val", "test"):
            r = sub[sub["slice"] == which]
            if r.empty:
                continue
            r = r.iloc[0]
            lines.append(f"{WINDOW_RU[w]} & {SLICE_RU[which]} & "
                         f"{_fmt(r['acc_long'], 3)} & "
                         f"{_fmt(r['sharpe_raw'])} & "
                         f"{_fmt(r['share_pos'])} & {int(r['fdr'])} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    out.write_text("\n".join(lines))


def meta_label() -> None:
    out = GEN / "tab_meta_label.tex"
    f = META / "meta_report.csv"
    fc = META / "meta_calibration.csv"
    if not f.exists():
        _stub(out, "meta label")
        return
    rep = pd.read_csv(f)
    cal = pd.read_csv(fc) if fc.exists() else pd.DataFrame()
    lines = [r"\begin{table}[H]\centering\small",
             r"\caption{Мета-лейблинг поверх книги B1$'$ (16 допущенных "
             r"факторов exp\_15, top-10 с гистерезисом, T+1, 3~бп): книга "
             r"без фильтра и с LGBM-фильтром сделок; DM: $t$-статистика "
             r"Diebold--Mariano разности дневных pnl (фильтр минус база)."
             r"\btstamp{книга B1$'$ из 16 факторов exp\_15 с мета-фильтром сделок (НЕ per-stock контур); срезы в строках; 3~б.п.\ за ногу, T+1}}",
             r"\label{tab:meta-label}",
             r"\begin{tabular}{llrrrr}", r"\toprule",
             r"Срез & Вариант & PnL & CAGR & Sharpe & MDD \\",
             r"\midrule"]
    for which in ("full", "val", "test"):
        sub = rep[rep["slice"] == which]
        for var, ru in (("base", "без фильтра"), ("meta", "с фильтром")):
            r = sub[sub["variant"] == var]
            if r.empty:
                continue
            r = r.iloc[0]
            lines.append(f"{SLICE_RU[which]} & {ru} & "
                         f"{_fmt(r['net_pnl'])} & {_fmt(r['cagr'])} & "
                         f"{_fmt(r['sharpe_raw'])} & "
                         f"{_fmt(r['max_drawdown'])} \\\\")
        dm = sub[sub["variant"] == "dm_meta_vs_base"]
        if not dm.empty:
            lines.append(r"\multicolumn{2}{l}{\itshape DM $t$ (фильтр $-$ "
                         r"база)} & \multicolumn{4}{l}{"
                         + _fmt(dm['sharpe_raw'].iloc[0])
                         + r"} \\[2pt]")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    if len(cal):
        c = cal[cal["slice"] == "full"]
        if len(c):
            r = c.iloc[0]
            lines += ["",
                      r"\noindent Калибровка мета-модели (полный срез): "
                      f"hit-rate эпизодов с $p$ выше медианы "
                      f"{_fmt(r['auc_proxy_hit_top'], 3)} против "
                      f"{_fmt(r['hit_bot'], 3)} ниже медианы; средний "
                      f"чистый pnl эпизода {_fmt(r['mean_net_top'], 4)} "
                      f"против {_fmt(r['mean_net_bot'], 4)}. "
                      r"Дискриминации нет, знак инвертирован."]
    out.write_text("\n".join(lines))


if __name__ == "__main__":
    GEN.mkdir(exist_ok=True)
    tsnative_ic()
    tsnative_bench()
    meta_label()
    print("meta/tsnative tables written")
