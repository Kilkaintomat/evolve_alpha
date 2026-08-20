#!/usr/bin/env python
"""Render gen/tab_bench_*.tex for docs/timeseries_alpha_src from bench data.

Usage: .venv/bin/python scripts/ts_alpha_bench_tables.py \
           [--bench experiments/ts_alpha_bench] [--dst docs/timeseries_alpha_src]
Numbers only from bench_metrics.csv and stats/*.csv; no free text beyond
captions.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

MODEL_ORDER = ["lgbm", "xgb", "catboost", "rf", "logreg",
               "lstm", "gru", "alstm"]
MODEL_RU = {"lgbm": "LightGBM", "xgb": "XGBoost", "catboost": "CatBoost",
            "rf": "Random Forest", "logreg": "LogReg",
            "lstm": "LSTM", "gru": "GRU", "alstm": "ALSTM"}
WINDOW_ORDER = ["w252", "w504", "w756", "w1008", "expanding"]
WINDOW_RU = {"w252": "252", "w504": "504", "w756": "756",
             "w1008": "1008", "expanding": "эксп."}
SLICE_RU = {"full": "весь период", "val": "VAL 2023--2024",
            "test": "TEST 2025--2026"}


def _fmt(x, digits=2) -> str:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "--"
    return f"{x:.{digits}f}"


def _pivot_table(df: pd.DataFrame, value: str, digits: int) -> list[str]:
    """rows = model, cols = window, one block per call."""
    piv = df.pivot_table(index="model", columns="window", values=value,
                         aggfunc="first")
    lines = []
    for m in MODEL_ORDER:
        if m not in piv.index:
            continue
        cells = [_fmt(piv.loc[m].get(w, np.nan), digits)
                 for w in WINDOW_ORDER if w in piv.columns]
        lines.append(f"{MODEL_RU[m]} & " + " & ".join(cells) + r" \\")
    return lines


def _panel_table(agg: pd.DataFrame, value: str, caption: str, label: str,
                 digits: int = 2, slices=("val", "test")) -> str:
    wcols = [w for w in WINDOW_ORDER if w in agg["window"].unique()]
    head = " & ".join(WINDOW_RU[w] for w in wcols)
    out = [r"\begin{table}[H]\centering\small",
           f"\\caption{{{caption}}}",
           f"\\label{{{label}}}",
           r"\begin{tabular}{l" + "r" * len(wcols) + "}",
           r"\toprule",
           f"Модель & {head} \\\\"]
    for which in slices:
        sub = agg[agg["slice"] == which]
        if sub.empty:
            continue
        out += [r"\midrule",
                r"\multicolumn{" + str(len(wcols) + 1) + r"}{l}{\itshape "
                + SLICE_RU[which] + r"}\\[1pt]"]
        out += _pivot_table(sub, value, digits)
    out += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(out)


def bench_main_tables(bench: Path, dst: Path) -> None:
    df = pd.read_csv(bench / "bench_metrics.csv")
    g = (df.groupby(["model", "window", "slice"])
         .agg(acc_long_med=("acc_long", "median"),
              sharpe_raw_med=("sharpe_raw", "median"),
              share_pos=("sharpe_raw", lambda x: (x > 0).mean()),
              fdr_long=("fdr_reject_long", "sum"),
              fdr_short=("fdr_reject_short", "sum"))
         .reset_index())
    (dst / "gen" / "tab_bench_sharpe.tex").write_text(_panel_table(
        g, "sharpe_raw_med",
        "Медианный по акциям сырой годовой Sharpe режима A: модель на окно "
        "обучения (баров). Все модели видят одинаковые признаки, метки и "
        "пороги сигнала."
        r"\btstamp{сетка модель$\times$окно, per-stock режим A; признаки: сиды v1 (top-100 $|$RankICIR$|$); 3~б.п.\ за ногу, T+1; срезы VAL и TEST в блоках строк}", "tab:bench-sharpe"))
    (dst / "gen" / "tab_bench_acc.tex").write_text(_panel_table(
        g, "acc_long_med",
        "Медианная точность лонг-сигналов: модель на окно обучения. "
        "Точность 0.5 соответствует случайному угадыванию; количество "
        "акций, прошедших BH-FDR, указано в тексте."
        r"\btstamp{сетка модель$\times$окно, per-stock режим A; признаки: сиды v1 (top-100 $|$RankICIR$|$); 3~б.п.\ за ногу, T+1; срезы VAL и TEST в блоках строк}", "tab:bench-acc"))

    fdr = g[g["slice"].isin(["val", "test"])]
    total_fdr = int(fdr["fdr_long"].sum() + fdr["fdr_short"].sum())
    (dst / "gen" / "bench_fdr_note.tex").write_text(
        f"\\newcommand{{\\benchFdrTotal}}{{{total_fdr}}}\n")


def dm_table(bench: Path, dst: Path) -> None:
    f = bench / "stats" / "dm_vs_lgbm.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    df = df[df["slice"] == "test"]
    out = [r"\begin{table}[H]\centering\small",
           r"\caption{Diebold--Mariano против LightGBM того же окна "
           r"(TEST, дневной pnl, HAC-лаг 1): медианная $t$-статистика по "
           r"акциям и доли акций со значимым знаком ($|t|>1.96$)."
           r"\btstamp{сетка модель$\times$окно, per-stock режим A; признаки: сиды v1 (top-100 $|$RankICIR$|$); 3~б.п.\ за ногу, T+1; срез TEST 2025--2026-06}" + "}",
           r"\label{tab:bench-dm}",
           r"\begin{tabular}{llrrr}", r"\toprule",
           r"Модель & Окно & $t$ мед. & лучше, \% & хуже, \% \\",
           r"\midrule"]
    for m in MODEL_ORDER:
        sub = df[df["model"] == m]
        if sub.empty:
            continue
        for w in WINDOW_ORDER:
            r = sub[sub["window"] == w]
            if r.empty:
                continue
            r = r.iloc[0]
            out.append(f"{MODEL_RU[m]} & {WINDOW_RU[w]} & "
                       f"{_fmt(r['dm_t_med'])} & "
                       f"{_fmt(100 * r['share_better'], 1)} & "
                       f"{_fmt(100 * r['share_worse'], 1)} \\\\")
    out += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (dst / "gen" / "tab_bench_dm.tex").write_text("\n".join(out))


def mcs_table(bench: Path, dst: Path, top: int = 10) -> None:
    parts = []
    for which in ("val", "test"):
        f = bench / "stats" / f"mcs_{which}.csv"
        if not f.exists():
            continue
        df = pd.read_csv(f, index_col=0).head(top)
        parts.append((which, df))
    if not parts:
        return
    out = [r"\begin{table}[H]\centering\small",
           r"\caption{Model Confidence Set (Hansen--Lunde--Nason, t-max, "
           r"блочный бутстрап 21 бар, 1000 репликаций) по равновзвешенным "
           r"дневным pnl-потокам конфигураций: верх рейтинга по MCS "
           r"p-value. В множество уровня 75\,\% входят конфигурации с "
           r"$p \ge 0.25$."
           r"\btstamp{сетка модель$\times$окно, per-stock режим A; признаки: сиды v1 (top-100 $|$RankICIR$|$); 3~б.п.\ за ногу, T+1; срезы в файлах по срезу}" + "}",
           r"\label{tab:bench-mcs}",
           r"\begin{tabular}{" + "lr" * len(parts) + "}", r"\toprule"]
    header = []
    for which, _ in parts:
        header.append(f"конфигурация ({SLICE_RU[which]}) & $p$")
    out.append(" & ".join(header) + r" \\")
    out.append(r"\midrule")
    for i in range(top):
        row = []
        for _, df in parts:
            if i < len(df):
                name = str(df.index[i]).replace("_", r"\_")
                row.append(f"\\code{{{name}}} & {_fmt(df['mcs_pval'].iloc[i])}")
            else:
                row.append("& ")
        out.append(" & ".join(row) + r" \\")
    out += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (dst / "gen" / "tab_bench_mcs.tex").write_text("\n".join(out))


def dsr_table(bench: Path, dst: Path) -> None:
    f = bench / "stats" / "dsr_best.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    out = [r"\begin{table}[H]\centering\small",
           r"\caption{Deflated Sharpe Ratio лучшей конфигурации на срезе "
           r"при $N$ испытаний = все конфигурации бенча "
           r"(Bailey--Lopez de Prado). DSR $< 0.95$: Sharpe не отличим от "
           r"нуля после поправки на отбор."
           r"\btstamp{сетка модель$\times$окно, per-stock режим A; признаки: сиды v1 (top-100 $|$RankICIR$|$); 3~б.п.\ за ногу, T+1; срезы в строках}" + "}",
           r"\label{tab:bench-dsr}",
           r"\begin{tabular}{llrrr}", r"\toprule",
           r"Срез & Лучшая конфигурация & Sharpe & $N$ & DSR \\",
           r"\midrule"]
    for _, r in df.iterrows():
        name = str(r["best_config"]).replace("_", r"\_")
        out.append(f"{SLICE_RU.get(r['slice'], r['slice'])} & "
                   f"\\code{{{name}}} & {_fmt(r['sharpe_raw_ann'])} & "
                   f"{int(r['n_trials'])} & {_fmt(r['dsr'], 3)} \\\\")
    out += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (dst / "gen" / "tab_bench_dsr.tex").write_text("\n".join(out))


def cls_table(bench: Path, dst: Path) -> None:
    f = bench / "stats" / "cls_metrics_agg.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    df = df[df["window"] == "w504"]
    out = [r"\begin{table}[H]\centering\small",
           r"\caption{Тернарная классификация как таковая (окно 504): "
           r"медианные по акциям balanced accuracy и мультиклассовый MCC "
           r"(Gorodkin) прогноза $s$ против истинного класса по "
           r"$\theta$ окна. MCC около нуля: прогноз не несёт информации "
           r"о классе."
           r"\btstamp{сетка модель$\times$окно, per-stock режим A; признаки: сиды v1 (top-100 $|$RankICIR$|$); 3~б.п.\ за ногу, T+1; окно 504; срезы в строках}" + "}",
           r"\label{tab:bench-cls}",
           r"\begin{tabular}{lrrrr}", r"\toprule",
           r"Модель & \multicolumn{2}{c}{VAL} & \multicolumn{2}{c}{TEST} \\",
           r" & bal.acc & MCC & bal.acc & MCC \\",
           r"\midrule"]
    for m in MODEL_ORDER:
        row = [MODEL_RU[m]]
        found = False
        for which in ("val", "test"):
            r = df[(df["model"] == m) & (df["slice"] == which)]
            if r.empty:
                row += ["--", "--"]
            else:
                found = True
                row += [_fmt(r["balanced_acc"].iloc[0], 3),
                        _fmt(r["mcc"].iloc[0], 3)]
        if found:
            out.append(" & ".join(row) + r" \\")
    out += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (dst / "gen" / "tab_bench_cls.tex").write_text("\n".join(out))


def seeds_table(bench: Path, dst: Path) -> None:
    f = bench / "stats" / "seed_variance_agg.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    out = [r"\begin{table}[H]\centering\small",
           r"\caption{Разброс по сидам инициализации (окно 504, три сида): "
           r"медианы по акциям среднего и стандартного отклонения "
           r"пер-сток сырого Sharpe и точности. Если межсидовой разброс "
           r"сопоставим с межмодельными различиями, точечное ранжирование "
           r"nn-моделей не интерпретируемо."
           r"\btstamp{сетка модель$\times$окно, per-stock режим A; признаки: сиды v1 (top-100 $|$RankICIR$|$); 3~б.п.\ за ногу, T+1; окно 504; полный срез}" + "}",
           r"\label{tab:bench-seeds}",
           r"\begin{tabular}{lrrrr}", r"\toprule",
           r"Модель & Sharpe: сред. & Sharpe: ст.откл. & "
           r"acc: сред. & acc: ст.откл. \\",
           r"\midrule"]
    for _, r in df.iterrows():
        out.append(f"{MODEL_RU.get(r['model'], r['model'])} & "
                   f"{_fmt(r['sharpe_mean'])} & {_fmt(r['sharpe_std'])} & "
                   f"{_fmt(r['acc_mean'], 3)} & {_fmt(r['acc_std'], 3)} \\\\")
    out += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (dst / "gen" / "tab_bench_seeds.tex").write_text("\n".join(out))


def breakeven_note(bench: Path, dst: Path) -> None:
    f = bench / "stats" / "breakeven_accuracy.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    med = df["p_star"].median()
    hi = df["p_star"].quantile(0.9)
    (dst / "gen" / "bench_breakeven_note.tex").write_text(
        f"\\newcommand{{\\benchBreakevenMed}}{{{100 * med:.1f}}}\n"
        f"\\newcommand{{\\benchBreakevenHi}}{{{100 * hi:.1f}}}\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bench", default=str(ROOT / "experiments" / "ts_alpha_bench"))
    ap.add_argument("--dst", default=str(ROOT / "docs" / "timeseries_alpha_src"))
    args = ap.parse_args()
    bench, dst = Path(args.bench), Path(args.dst)
    (dst / "gen").mkdir(exist_ok=True)
    bench_main_tables(bench, dst)
    dm_table(bench, dst)
    mcs_table(bench, dst)
    dsr_table(bench, dst)
    cls_table(bench, dst)
    seeds_table(bench, dst)
    breakeven_note(bench, dst)
    expected = ["tab_bench_sharpe", "tab_bench_acc", "tab_bench_dm",
                "tab_bench_mcs", "tab_bench_dsr", "tab_bench_cls",
                "tab_bench_seeds", "bench_findings"]
    for name in expected:
        f = dst / "gen" / f"{name}.tex"
        if not f.exists():
            f.write_text(f"% {name}: нет данных на момент генерации\n")
    for name, val in (("bench_fdr_note", r"\newcommand{\benchFdrTotal}{--}"),
                      ("bench_breakeven_note",
                       "\\newcommand{\\benchBreakevenMed}{--}\n"
                       "\\newcommand{\\benchBreakevenHi}{--}")):
        f = dst / "gen" / f"{name}.tex"
        if not f.exists():
            f.write_text(val + "\n")
    print("bench tables written to", dst / "gen")


if __name__ == "__main__":
    main()
