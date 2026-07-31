#!/usr/bin/env python
"""Генерация LaTeX-таблиц отчёта серии Э-3 из артефактов comparison_e3.

Идемпотентно, пропускает разделы, для которых данных ещё нет (например, до
вскрытия теста). Все числа в отчёте берутся отсюда, руками ничего не вписывается.

    PYTHONPATH=src .venv/bin/python scripts/series_report_tables.py --exps 21 ... 27

Выход: docs/series_report_src/gen/tab_*.tex
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from series_raw_metrics import sharpe_from_csv  # noqa: E402
from series_design import B1_EXPS, B2_EXPS, BOOK_EXPS, cell_mark  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "experiments" / "comparison_e3"
EXPERIMENTS = ROOT / "experiments"
GEN = ROOT / "docs" / "series_report_src" / "gen"

FIT_SHORT = {"f1_net_pnl": "F1 net\\_pnl", "f2_ic": "F2 IC", "f3_icir": "F3 ICIR",
             "f4_ricir": "F4 ricir", "f5_martin": "F5 martin"}
ARM_ORDER = ["equal_rank", "ic_blend", "ridge", "elasticnet", "lightgbm",
             "xgboost", "logreg", "lambdarank", "lstm", "gru", "alstm"]
ARM_TEX = {"equal_rank": "equal\\_rank", "ic_blend": "ic\\_blend",
           "lambdarank": "lambdarank"}


def _tex_arm(a: str) -> str:
    return ARM_TEX.get(a, a.replace("_", "\\_"))


def _load(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def _pct(v, digits: int = 0) -> str:
    return "—" if v is None or v != v else f"{v * 100:+.{digits}f}\\,\\%"


def _num(v, digits: int = 2) -> str:
    return "—" if v is None or v != v else f"{v:+.{digits}f}"


def _mddc(v) -> str:
    return "—" if v is None or v != v else f"{v * 100:.1f}\\,\\%"


def cell_label(exp: int, meta: dict) -> str:
    fit = FIT_SHORT.get(meta.get("fitness"), str(meta.get("fitness")))
    return f"{fit}/{(meta.get('fitness_book') or '?').upper()} (exp\\_{exp})"


def bench_window(part: str) -> dict:
    """Карты IMOEX/RUONIA окна из benchmarks.json ('' если ещё не посчитаны)."""
    b = _load(BASE / "benchmarks.json") or {}
    key = {"train": "train", "val": "val", "full": "full", "test": "test",
           "full_test": "full_test"}.get(part, part)
    return (b.get("windows") or {}).get(key) or {}


def bench_rows_tex(part: str, n_metric_cols: int, pnl_col: int = 0,
                   sharpe_col: int = 1, mdd_col: int | None = None) -> list[str]:
    """Строки IMOEX и RUONIA под таблицу: pnl/sharpe/mdd в указанных колонках."""
    bw = bench_window(part)
    rows = []
    for name, label in (("imoex", "IMOEX (mcftrr)"), ("ruonia", "RUONIA")):
        c = bw.get(name) or {}
        if not c:
            continue
        cells = ["—"] * n_metric_cols
        cells[pnl_col] = _pct(c.get("net_pnl"))
        if sharpe_col is not None and sharpe_col < n_metric_cols:
            cells[sharpe_col] = _num(c.get("sharpe"))
        if mdd_col is not None and mdd_col < n_metric_cols:
            cells[mdd_col] = _mddc(c.get("max_drawdown"))
        rows.append(label + " & " + " & ".join(cells) + " \\\\")
    if rows:
        rows.insert(0, "\\midrule")
    return rows


def _b1_daily_csv(e: int, part: str) -> Path:
    if part in ("train", "val"):
        return BASE / "partition_cards" / f"exp_{e}_daily_{part}[close].csv"
    if part == "full":
        return EXPERIMENTS / f"exp_{e}" / "champion" / "daily_research[close].csv"
    return EXPERIMENTS / f"exp_{e}" / "champion" / "daily_holdout[close].csv"


def tab_cells(exps: list[int]) -> None:
    """Раздельные таблицы по книгам (правка 07-30): книга B1 - клетки exp_21..25;
    книга B2 - пересчёт B2-бэктеста по архивам 21..25 плюс exp_26/27 (эволюция под B2)."""
    cards: dict[tuple[int, str], tuple] = {}
    for e in exps:
        d = _load(BASE / "partition_cards" / f"exp_{e}.json")
        champ = _load(EXPERIMENTS / f"exp_{e}" / "champion" / "research_metrics.json") or {}
        test = _load(EXPERIMENTS / f"exp_{e}" / "champion" / "test_metrics.json")
        if d:
            for part in ("train", "val"):
                v = d[part]
                cards[(e, part)] = (d, v["b1_close"], v["b1_vwap"], v["b2"])
            cards[(e, "full")] = (d, champ.get("research_close") or {},
                                  champ.get("research_vwap") or {},
                                  champ.get("research_b2") or {})
        if test:
            cards[(e, "test")] = (d or {"fitness": None, "fitness_book": None},
                                  test.get("holdout_close") or {},
                                  test.get("holdout_vwap") or {},
                                  test.get("holdout_b2") or {})
    for part in ("train", "val", "test", "full"):
        # книга B1: только клетки эволюции под B1
        rows_b1 = [(e, *cards[(e, part)]) for e in B1_EXPS if (e, part) in cards]
        if rows_b1:
            L = ["\\begin{tabular}{@{}lrrrrr@{}}", "\\toprule",
                 "вариант & PnL & Sharpe & Calmar & MDD & PnL vwap \\\\", "\\midrule"]
            for e, d, b1, b1v, _b2 in rows_b1:
                sh_raw = sharpe_from_csv(_b1_daily_csv(e, part))
                L.append(" & ".join([
                    cell_label(e, d), _pct(b1.get("net_pnl")), _num(sh_raw),
                    _num(b1.get("calmar")), _mddc(b1.get("max_drawdown")),
                    _pct(b1v.get("net_pnl"))]) + " \\\\")
            bw = bench_window(part)
            lines = []
            for name, label in (("imoex", "IMOEX (mcftrr)"), ("ruonia", "RUONIA")):
                c = bw.get(name) or {}
                if c:
                    lines.append(" & ".join([
                        label, _pct(c.get("net_pnl")), _num(c.get("sharpe")),
                        _num(c.get("calmar")), _mddc(c.get("max_drawdown")), "—"]) + " \\\\")
            if lines:
                L += ["\\midrule"] + lines
            L += ["\\bottomrule", "\\end{tabular}"]
            (GEN / f"tab_cells_{part}_b1.tex").write_text("\n".join(L) + "\n")
        # книга B2: пересчёт по архивам B1 + эволюция под B2
        rows_b2 = [(e, *cards[(e, part)]) for e in B2_EXPS if (e, part) in cards]
        if rows_b2:
            L = ["\\begin{tabular}{@{}lrrrrr@{}}", "\\toprule",
                 "вариант & PnL & Sharpe & MDD & бета & оборот \\\\", "\\midrule"]
            for e, d, _b1, _b1v, b2 in rows_b2:
                L.append(" & ".join([
                    cell_label(e, d) + cell_mark(e, "b2"),
                    _pct(b2.get("net_pnl")), _num(b2.get("sharpe")),
                    _mddc(b2.get("max_drawdown")), _num(b2.get("realized_beta")),
                    _num(b2.get("turnover_ann"), 0)]) + " \\\\")
            bw = bench_window(part)
            lines = []
            for name, label in (("imoex", "IMOEX (mcftrr)"), ("ruonia", "RUONIA")):
                c = bw.get(name) or {}
                if c:
                    lines.append(" & ".join([
                        label, _pct(c.get("net_pnl")), _num(c.get("sharpe")),
                        _mddc(c.get("max_drawdown")),
                        "+1.00" if name == "imoex" else "0.00", "—"]) + " \\\\")
            if lines:
                L += ["\\midrule"] + lines
            L += ["\\bottomrule", "\\end{tabular}"]
            (GEN / f"tab_cells_{part}_b2.tex").write_text("\n".join(L) + "\n")
        if rows_b1 or rows_b2:
            print(f"tab_cells_{part}_b1/b2.tex: {len(rows_b1)}/{len(rows_b2)} строк")


def tab_stage2() -> None:
    s = _load(BASE / "stats.json")
    if not s:
        return
    gates = ["ic_tstat_pass", "hlz_pass", "stability_pass", "adf_pass", "dsr_pass",
             "autocorr_pass", "block_consistency_pass", "sign_agreement_pass"]
    heads = ["t-стат IC", "HLZ", "устойч.", "ADF", "DSR", "автокорр.", "блоки", "знак"]
    L = ["\\begin{tabular}{@{}lrr" + "r" * len(gates) + "rr@{}}", "\\toprule",
         "exp & факторов & допущено & " + " & ".join(heads) + " & style & PBO \\\\",
         "\\midrule"]
    for r in s["stage2"]:
        row = [f"exp\\_{r['exp']}", str(r["n_factors"]), str(r["n_admitted"])]
        for g in gates:
            v = r.get("pass_" + g)
            row.append("—" if v is None else f"{v * 100:.0f}")
        v = r.get("style_proxy_share")
        row.append("—" if v is None else f"{v * 100:.0f}")
        v = r.get("pool_pbo_returns")
        row.append("—" if not isinstance(v, (int, float)) or v != v else f"{v:.2f}")
        L.append(" & ".join(row) + " \\\\")
    L += ["\\bottomrule", "\\end{tabular}"]
    (GEN / "tab_stage2.tex").write_text("\n".join(L) + "\n")
    print("tab_stage2.tex")


def tab_stats_cells(part: str = "val") -> None:
    suffix = "" if part == "val" else f"_{part}"
    s = _load(BASE / f"stats{suffix}.json")
    if not s or "cells" not in s:
        return
    for book in ("b1", "b2"):
        blk = s["cells"]["books"].get(book) or {}
        if "dsr" not in blk:
            continue
        mcs_p, mcs_in = blk["mcs"]["mcs_pval"], blk["mcs"]["in_mcs"]
        bname = (blk.get("benchmark_used") or "").upper()
        dmb = blk.get("dm_vs_benchmark") or {}
        L = ["\\begin{tabular}{@{}lrrrrr@{}}", "\\toprule",
             f"вариант & Sharpe & DSR & MCS $p$ & в MCS & DM против {bname} \\\\",
             "\\midrule"]
        for c, r in blk["dsr"].items():
            v = dmb.get(c)
            L.append(f"{c.replace('_', '\\_')} & {_num(r['sharpe_ann'])} & "
                     f"{r['dsr']:.3f} & {mcs_p.get(c, float('nan')):.3f} & "
                     f"{'да' if mcs_in.get(c) else 'нет'} & "
                     + (f"{v:+.2f}" if v is not None else "—") + " \\\\")
        bs = blk.get("benchmark_sharpe") or {}
        if bs:
            L.append("\\midrule")
            for name, label in (("imoex", "IMOEX (mcftrr)"), ("ruonia", "RUONIA")):
                if name in bs:
                    sv = _num(bs[name]) if bs[name] == bs[name] else "—"
                    L.append(f"{label} & {sv} & — & — & — & — \\\\")
        L += ["\\bottomrule", "\\end{tabular}"]
        (GEN / f"tab_stats_{book}_{part}.tex").write_text("\n".join(L) + "\n")
        # DM-матрица
        dm = pd.DataFrame(blk["dm_tstat"])
        cols = list(dm.columns)
        L = ["\\begin{tabular}{@{}l" + "r" * len(cols) + "@{}}", "\\toprule",
             " & " + " & ".join(c.replace("_", "\\_") for c in cols) + " \\\\",
             "\\midrule"]
        for r in cols:
            vals = [("—" if r == c or pd.isna(dm.loc[r, c]) else f"{dm.loc[r, c]:+.1f}")
                    for c in cols]
            L.append(r.replace("_", "\\_") + " & " + " & ".join(vals) + " \\\\")
        L += ["\\bottomrule", "\\end{tabular}"]
        (GEN / f"tab_dm_{book}_{part}.tex").write_text("\n".join(L) + "\n")
    be = s["cells"].get("breakeven_fee_b1_bp") or {}
    if be:
        L = ["\\begin{tabular}{@{}lr@{}}", "\\toprule",
             "вариант & комиссия обнуления, бп \\\\", "\\midrule"]
        for c, v in be.items():
            L.append(f"{c.replace('_', '\\_')} & "
                     + ("—" if v is None else f"{v:.1f}") + " \\\\")
        L += ["\\bottomrule", "\\end{tabular}"]
        (GEN / "tab_breakeven.tex").write_text("\n".join(L) + "\n")
    print(f"tab_stats_*_{part}.tex / tab_dm_*_{part}.tex")


def tab_combiners(exps: list[int], part: str) -> None:
    rows = []
    for e in exps:
        for p in sorted((BASE / "combiners" / f"exp_{e}").glob(f"*__{part}.json")):
            r = _load(p)
            if r:
                rows.append(r)
    if not rows:
        return
    df = pd.DataFrame([{"exp": r["exp"], "arm": r["arm"],
                        "b1_pnl": r["b1"]["net_pnl"],
                        # Sharpe B1 сырой из дневного ряда (правило 07-30)
                        "b1_sharpe": sharpe_from_csv(
                            BASE / "combiners" / f"exp_{r['exp']}" /
                            f"daily_{r['arm']}__{part}[close].csv"),
                        "b1_mdd": r["b1"]["max_drawdown"],
                        "b2_pnl": r["b2"]["net_pnl"], "b2_sharpe": r["b2"]["sharpe"],
                        "b2_mdd": r["b2"]["max_drawdown"]} for r in rows])
    arms = [a for a in ARM_ORDER if a in set(df["arm"])]
    for book in ("b1", "b2"):
        # книги разделены (правка 07-30): B1 - exp_21..25, B2 - все семь клеток
        keep = [e for e in BOOK_EXPS[book] if e in set(df["exp"])]
        for crit, fmt in (("pnl", _pct), ("mdd", _mddc), ("sharpe", _num)):
            piv = df.pivot(index="arm", columns="exp", values=f"{book}_{crit}") \
                .reindex(index=arms, columns=keep)
            rank = piv.rank(axis=0, ascending=(crit == "mdd")).mean(axis=1)
            heads = [f"exp\\_{c}" + ("*" if book == "b2" and c in (26, 27) else "")
                     for c in piv.columns]
            L = ["\\begin{tabular}{@{}l" + "r" * len(piv.columns) + "r@{}}",
                 "\\toprule",
                 "комбайнер & " + " & ".join(heads) + " & ср.\\ ранг \\\\", "\\midrule"]
            for a in arms:
                vals = [fmt(piv.loc[a, c]) for c in piv.columns]
                L.append(_tex_arm(a) + " & " + " & ".join(vals)
                         + f" & {rank[a]:.1f} \\\\")
            L += _bench_line_repeat(part, crit, fmt, len(piv.columns))
            L += ["\\bottomrule", "\\end{tabular}"]
            (GEN / f"tab_comb_{book}_{crit}_{part}.tex").write_text("\n".join(L) + "\n")
    print(f"tab_comb_*_{part}.tex: {len(arms)} рук; b1={len([e for e in BOOK_EXPS['b1'] if e in set(df['exp'])])} exp, "
          f"b2={len([e for e in BOOK_EXPS['b2'] if e in set(df['exp'])])} exp")


def _bench_line_repeat(part: str, crit: str, fmt, n_cols: int) -> list[str]:
    """Строки IMOEX/RUONIA для таблиц рука x exp: одно значение на все колонки."""
    key = {"pnl": "net_pnl", "mdd": "max_drawdown", "sharpe": "sharpe"}[crit]
    bw = bench_window(part)
    lines = []
    for name, label in (("imoex", "IMOEX (mcftrr)"), ("ruonia", "RUONIA")):
        v = (bw.get(name) or {}).get(key)
        if v is None:
            continue
        lines.append(label + " & " + " & ".join([fmt(v)] * n_cols) + " & — \\\\")
    if lines:
        lines.insert(0, "\\midrule")
    return lines


def tab_combiners_wf(exps: list[int]) -> None:
    """Комбайнеры v2 (walkforward 100/30/30 + Optuna): по срезам full/val/test."""
    rows = []
    for e in exps:
        cdir = BASE / "combiners_wf" / f"exp_{e}"
        if not cdir.is_dir():
            continue
        for p in sorted(cdir.glob("*.json")):
            r = _load(p)
            if not r or "arm" not in r:
                continue
            for part in ("full", "val", "test"):
                b1, b2 = r.get(f"{part}_b1") or {}, r.get(f"{part}_b2") or {}
                rows.append({"exp": e, "arm": r["arm"], "part": part,
                             "b1_pnl": b1.get("net_pnl"),
                             "b1_sharpe": sharpe_from_csv(
                                 cdir / f"daily_{r['arm']}_{part}[close].csv"),
                             "b1_mdd": b1.get("max_drawdown"),
                             "b2_pnl": b2.get("net_pnl"), "b2_sharpe": b2.get("sharpe"),
                             "b2_mdd": b2.get("max_drawdown")})
    if not rows:
        return
    df = pd.DataFrame(rows)
    arms = [a for a in ARM_ORDER if a in set(df["arm"])]
    for part in ("full", "val", "test"):
        sub = df[df["part"] == part]
        if sub.empty:
            continue
        for book in ("b1", "b2"):
            keep = [e for e in BOOK_EXPS[book] if e in set(sub["exp"])]
            for crit, fmt in (("pnl", _pct), ("mdd", _mddc), ("sharpe", _num)):
                piv = sub.pivot(index="arm", columns="exp",
                                values=f"{book}_{crit}").reindex(index=arms,
                                                                 columns=keep)
                rank = piv.rank(axis=0, ascending=(crit == "mdd")).mean(axis=1)
                heads = [f"exp\\_{c}" + ("*" if book == "b2" and c in (26, 27) else "")
                         for c in piv.columns]
                L = ["\\begin{tabular}{@{}l" + "r" * len(piv.columns) + "r@{}}",
                     "\\toprule",
                     "комбайнер & " + " & ".join(heads) + " & ср.\\ ранг \\\\", "\\midrule"]
                for a in arms:
                    vals = [fmt(piv.loc[a, c]) for c in piv.columns]
                    L.append(_tex_arm(a) + " & " + " & ".join(vals)
                             + f" & {rank[a]:.1f} \\\\")
                # окно full у v2 включает отложенную выборку -> бенчмарк full_test
                bpart = {"full": "full_test", "val": "val", "test": "test"}[part]
                L += _bench_line_repeat(bpart, crit, fmt, len(piv.columns))
                L += ["\\bottomrule", "\\end{tabular}"]
                (GEN / f"tab_combwf_{book}_{crit}_{part}.tex").write_text(
                    "\n".join(L) + "\n")
    print(f"tab_combwf_*: {len(arms)} рук")


def tab_v1_vs_v2(exps: list[int]) -> None:
    """Прямое сравнение типов комбайнеров: v1 (статичный фит) против v2 (walkforward),
    общая метрика — PnL и MDD на val и test, медиана по экспериментам."""
    rows = []
    for e in exps:
        for ver, pat in (("v1", BASE / "combiners" / f"exp_{e}"),
                         ("v2", BASE / "combiners_wf" / f"exp_{e}")):
            if not pat.is_dir():
                continue
            for p in sorted(pat.glob("*.json")):
                r = _load(p)
                if not r or "arm" not in r:
                    continue
                if ver == "v1":
                    part = r.get("partition")
                    if part not in ("val", "test"):
                        continue
                    rows.append({"ver": ver, "exp": e, "arm": r["arm"], "part": part,
                                 "b1_pnl": r["b1"]["net_pnl"], "b1_mdd": r["b1"]["max_drawdown"],
                                 "b2_pnl": r["b2"]["net_pnl"], "b2_mdd": r["b2"]["max_drawdown"]})
                else:
                    for part in ("val", "test"):
                        b1, b2 = r.get(f"{part}_b1") or {}, r.get(f"{part}_b2") or {}
                        rows.append({"ver": ver, "exp": e, "arm": r["arm"], "part": part,
                                     "b1_pnl": b1.get("net_pnl"), "b1_mdd": b1.get("max_drawdown"),
                                     "b2_pnl": b2.get("net_pnl"), "b2_mdd": b2.get("max_drawdown")})
    if not rows:
        return
    df = pd.DataFrame(rows)
    if df["ver"].nunique() < 2:
        return
    arms = [a for a in ARM_ORDER if a in set(df["arm"])]
    for part in ("val", "test"):
        sub = df[df["part"] == part]
        if sub.empty or sub["ver"].nunique() < 2:
            continue
        L = ["\\begin{tabular}{@{}lrrrr|rrrr@{}}", "\\toprule",
             " & \\multicolumn{4}{c|}{книга B1} & \\multicolumn{4}{c}{книга B2} \\\\",
             "комбайнер & PnL v1 & PnL v2 & MDD v1 & MDD v2 & PnL v1 & PnL v2 & MDD v1 & MDD v2 \\\\",
             "\\midrule"]
        # медианы по экспериментам своей книги: B1 - exp_21..25, B2 - все семь
        med_by_book = {book: sub[sub["exp"].isin(BOOK_EXPS[book])]
                       .groupby(["arm", "ver"]).median(numeric_only=True)
                       for book in ("b1", "b2")}
        for a in arms:
            cells = [_tex_arm(a)]
            for book in ("b1", "b2"):
                for crit, fmt in (("pnl", _pct), ("mdd", _mddc)):
                    for ver in ("v1", "v2"):
                        try:
                            v = med_by_book[book].loc[(a, ver), f"{book}_{crit}"]
                        except KeyError:
                            v = float("nan")
                        cells.append(fmt(v))
            # порядок колонок: pnl v1, pnl v2, mdd v1, mdd v2 на книгу
            L.append(" & ".join(cells) + " \\\\")
        bw = bench_window(part)
        bench_lines = []
        for name, label in (("imoex", "IMOEX (mcftrr)"), ("ruonia", "RUONIA")):
            c = bw.get(name) or {}
            if not c:
                continue
            p, m = _pct(c.get("net_pnl")), _mddc(c.get("max_drawdown"))
            bench_lines.append(" & ".join([label, p, p, m, m, p, p, m, m]) + " \\\\")
        if bench_lines:
            L += ["\\midrule"] + bench_lines
        L += ["\\bottomrule", "\\end{tabular}"]
        (GEN / f"tab_v1_vs_v2_{part}.tex").write_text("\n".join(L) + "\n")
    print("tab_v1_vs_v2_*.tex")


def tab_confirmation() -> None:
    c = _load(BASE / "test_confirmation.json")
    if not c:
        return
    L = ["\\begin{tabular}{@{}lrr@{}}", "\\toprule",
         "ранжирование & Spearman клеток & Spearman рук \\\\", "\\midrule"]
    for key in ("b1_pnl", "b1_mdd", "b2_pnl", "b2_mdd"):
        cell = c["cell_rank_spearman"].get(key)
        arm = (c.get("arm_rank_spearman") or {}).get(key)
        L.append(f"{key.replace('_', '\\_')} & {_num(cell)} & {_num(arm)} \\\\")
    L += ["\\bottomrule", "\\end{tabular}"]
    (GEN / "tab_confirmation.tex").write_text("\n".join(L) + "\n")
    print("tab_confirmation.tex")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exps", nargs="+", type=int,
                    default=[21, 22, 23, 24, 25, 26, 27])
    args = ap.parse_args()
    GEN.mkdir(parents=True, exist_ok=True)
    tab_cells(args.exps)
    tab_stage2()
    tab_stats_cells("val")
    tab_stats_cells("test")
    tab_combiners(args.exps, "val")
    tab_combiners(args.exps, "test")
    tab_combiners_wf(args.exps)
    tab_v1_vs_v2(args.exps)
    tab_confirmation()


if __name__ == "__main__":
    main()
