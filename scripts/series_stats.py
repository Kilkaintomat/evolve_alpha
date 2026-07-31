#!/usr/bin/env python
"""Стат-слой серии Э-3: свод гейтов stage2 и сравнение клеток на дневных рядах.

Часть A (по stage2_report.json): доля прохождения каждого гейта, допуск, PBO,
распределение deflated Sharpe допущенных. Отвечает на вопрос «как факторы проходят
стат-тесты» по каждому прогону.

Часть B (по дневным рядам карт из series_partition_cards.py): попарный DM-тест
(HAC), множество уверенности MCS (t-max), DSR чемпиона каждой клетки с n_trials
прогона, breakeven-комиссия книги B1 по лестнице комиссий стадии 3. Считается на
одной выборке (по умолчанию val), отдельно для B1 (close) и B2.

    PYTHONPATH=src .venv/bin/python scripts/series_stats.py --exps 21 22 23 24 25 26 27

Выход: experiments/comparison_e3/stats.json + stats.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ts_alpha_bench_stats import dm_stat, mcs_tmax  # noqa: E402
from series_design import BOOK_EXPS  # noqa: E402
from factor_research.pool import deflated_sharpe  # noqa: E402

EXPERIMENTS = ROOT / "experiments"

GATE_FIELDS = ["ic_tstat_pass", "hlz_pass", "icir_band_pass", "stability_pass",
               "adf_pass", "dsr_pass", "autocorr_pass", "block_consistency_pass",
               "sign_agreement_pass", "leak_ok"]


def stage2_summary(exp: int) -> dict:
    rep = json.loads((EXPERIMENTS / f"exp_{exp}" / "stage2_report.json").read_text())
    facs: dict[str, dict] = rep.get("factors") or {}
    df = pd.DataFrame.from_dict(facs, orient="index")
    admitted = list(rep.get("admitted") or [])
    adm_dsr = df.loc[df.index.intersection(admitted), "deflated_sharpe"].astype(float) \
        if "deflated_sharpe" in df else pd.Series(dtype=float)
    row = {"exp": exp, "n_factors": len(df), "n_admitted": len(admitted),
           "n_hard_admitted": len(rep.get("hard_admitted") or []),
           "mode": rep.get("mode"), "gates": rep.get("gates"),
           "pool_pbo_returns": rep.get("pool_pbo_returns"),
           "style_proxy_share": float(df["style_proxy"].mean()) if "style_proxy" in df else None,
           "admitted_dsr_median": float(adm_dsr.median()) if len(adm_dsr) else None,
           "admitted_dsr_q25": float(adm_dsr.quantile(0.25)) if len(adm_dsr) else None,
           "admitted_dsr_q75": float(adm_dsr.quantile(0.75)) if len(adm_dsr) else None}
    for g in GATE_FIELDS:
        row[f"pass_{g}"] = float(df[g].fillna(False).mean()) if g in df else None
    return row


def _daily(cards_dir: Path, exp: int, part: str, book: str) -> pd.Series | None:
    """Дневной чистый ретёрн клетки: B1 из wf.daily['ret'], B2 из ряда net.

    Тестовые ряды пишет стадия 3 при вскрытии в champion/daily_holdout*."""
    if part == "test":
        name = {"b1": "daily_holdout[close].csv", "b2": "daily_holdout[B2].csv"}[book]
        p = EXPERIMENTS / f"exp_{exp}" / "champion" / name
    else:
        name = {"b1": f"exp_{exp}_daily_{part}[close].csv",
                "b2": f"exp_{exp}_daily_{part}[B2].csv"}[book]
        p = cards_dir / name
    if not p.is_file():
        return None
    df = pd.read_csv(p, index_col=0, parse_dates=True)
    col = "ret" if book == "b1" else "net"
    return pd.to_numeric(df[col], errors="coerce").rename(f"exp_{exp}")


def breakeven_fee_b1(exp: int) -> float | None:
    """Комиссия обнуления net_pnl книги B1 на research-окне по лестнице 3/10/30 бп."""
    champ = json.loads(
        (EXPERIMENTS / f"exp_{exp}" / "champion" / "research_metrics.json").read_text())
    pts = []
    for key, bp in (("research_close", 3.0), ("research_close_10bps", 10.0),
                    ("research_close_30bps", 30.0)):
        card = champ.get(key) or {}
        if card.get("net_pnl") is not None:
            pts.append((bp, float(card["net_pnl"])))
    if len(pts) < 2:
        return None
    xs = np.array([p[0] for p in pts]); ys = np.array([p[1] for p in pts])
    if (ys > 0).all():
        # экстраполяция последнего отрезка до нуля
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        return float(x2 + (0.0 - y2) * (x2 - x1) / (y2 - y1)) if y2 != y1 else None
    k = int(np.argmax(ys <= 0))
    if k == 0:
        return float(xs[0])
    x1, y1, x2, y2 = xs[k - 1], ys[k - 1], xs[k], ys[k]
    return float(x1 + (0.0 - y1) * (x2 - x1) / (y2 - y1))


def _bench_returns(base_dir: Path) -> pd.DataFrame | None:
    p = base_dir / "benchmarks_daily.csv"
    if not p.is_file():
        return None
    return pd.read_csv(p, index_col=0, parse_dates=True)


def cell_stats(exps: list[int], cards_dir: Path, part: str) -> dict:
    out: dict = {"partition": part, "books": {}}
    bench = _bench_returns(cards_dir.parent)
    for book in ("b1", "b2"):
        # книги разделены (правка 07-30): B1 - exp_21..25, B2 - все семь клеток
        book_set = [e for e in exps if e in BOOK_EXPS[book]]
        series = {f"exp_{e}": s for e in book_set
                  if (s := _daily(cards_dir, e, part, book)) is not None}
        if len(series) < 2:
            out["books"][book] = {"error": f"дневных рядов {len(series)}, нужно >=2"}
            continue
        R = pd.DataFrame(series).dropna(how="all")
        cols = list(R.columns)
        dm = pd.DataFrame(index=cols, columns=cols, dtype=float)
        for a in cols:
            for b in cols:
                if a != b:
                    d = (R[a] - R[b]).dropna().values
                    dm.loc[a, b] = dm_stat(d, hac_lag=5)
        mcs = mcs_tmax((-R).dropna(), alpha=0.25)
        dsr = {}
        for e in exps:
            c = f"exp_{e}"
            if c not in R:
                continue
            champ = json.loads((EXPERIMENTS / f"exp_{e}" / "champion" /
                                "research_metrics.json").read_text())
            r = R[c].dropna().values
            sr = float(np.mean(r) / np.std(r, ddof=1) * np.sqrt(252)) \
                if len(r) > 5 and np.std(r) > 1e-12 else float("nan")
            dsr[c] = {"n_trials": int(champ.get("n_trials") or 1),
                      "sharpe_ann": sr,
                      "dsr": float(deflated_sharpe(
                          r, n_trials=int(champ.get("n_trials") or 1)))}
        # DM каждой клетки против бенчмарка: IMOEX для длинной книги B1, RUONIA
        # для рыночно-нейтральной B2; плюс Sharpe самих бенчмарков на окне
        dm_bench: dict[str, float] = {}
        bench_sharpe: dict[str, float] = {}
        if bench is not None:
            bcol = "imoex_ret" if book == "b1" else "ruonia_ret"
            bret = bench[bcol].reindex(R.index).fillna(0.0)
            for c in cols:
                dm_bench[c] = dm_stat((R[c] - bret).dropna().values, hac_lag=5)
            # сырой Sharpe бенчмарка (правило 07-30: без вычета RUONIA); для самой
            # RUONIA сырой Sharpe не информативен - не считается
            rv = bench["imoex_ret"].reindex(R.index).fillna(0.0).values
            bench_sharpe["imoex"] = (float(np.mean(rv) / np.std(rv, ddof=1) * np.sqrt(252))
                                     if np.std(rv) > 1e-14 else float("nan"))
            bench_sharpe["ruonia"] = float("nan")
        out["books"][book] = {"n_bars": int(len(R)),
                              "dm_tstat": json.loads(dm.round(3).to_json()),
                              "dm_vs_benchmark": dm_bench,
                              "benchmark_used": "imoex" if book == "b1" else "ruonia",
                              "benchmark_sharpe": bench_sharpe,
                              "mcs": json.loads(mcs.round(4).to_json()),
                              "dsr": dsr}
    out["breakeven_fee_b1_bp"] = {f"exp_{e}": breakeven_fee_b1(e) for e in exps}
    return out


def to_md(a_rows: list[dict], b: dict, exps: list[int]) -> str:
    L = ["# Стат-слой серии Э-3", "", "## Stage2: доля прохождения гейтов", ""]
    hdr = ["exp", "факторов", "допущено"] + [g.replace("_pass", "") for g in GATE_FIELDS] \
        + ["style", "DSR медиана допущ.", "PBO(ret)"]
    L.append("| " + " | ".join(hdr) + " |")
    L.append("|" + "---|" * len(hdr))
    for r in a_rows:
        cells = [str(r["exp"]), str(r["n_factors"]), str(r["n_admitted"])]
        cells += [f"{r.get('pass_' + g):.0%}" if r.get("pass_" + g) is not None else "—"
                  for g in GATE_FIELDS]
        cells.append(f"{r['style_proxy_share']:.0%}" if r.get("style_proxy_share") is not None else "—")
        cells.append(f"{r['admitted_dsr_median']:.3f}" if r.get("admitted_dsr_median") is not None else "—")
        v = r.get("pool_pbo_returns")
        cells.append(f"{v:.3f}" if isinstance(v, (int, float)) and v == v else "—")
        L.append("| " + " | ".join(cells) + " |")
    for book, tag in (("b1", "Книга B1 (close)"), ("b2", "Книга B2")):
        blk = b["books"].get(book) or {}
        L += ["", f"## {tag}, выборка {b['partition']}", ""]
        if "error" in blk:
            L.append(blk["error"]); continue
        dsr = blk["dsr"]
        bname = blk.get("benchmark_used", "")
        L.append(f"| вариант | Sharpe годовой (raw) | DSR (n_trials) | MCS p | в MCS | "
                 f"DM против {bname.upper()} |")
        L.append("|---|---|---|---|---|---|")
        mcs_p = blk["mcs"]["mcs_pval"]; mcs_in = blk["mcs"]["in_mcs"]
        dmb = blk.get("dm_vs_benchmark") or {}
        for e in exps:
            c = f"exp_{e}"
            if c not in dsr:
                continue
            v = dmb.get(c)
            L.append(f"| {c} | {dsr[c]['sharpe_ann']:+.2f} | "
                     f"{dsr[c]['dsr']:.3f} ({dsr[c]['n_trials']}) | "
                     f"{mcs_p.get(c, float('nan')):.3f} | "
                     f"{'да' if mcs_in.get(c) else 'нет'} | "
                     + (f"{v:+.2f} |" if v is not None else "— |"))
        bs = blk.get("benchmark_sharpe") or {}
        for name in ("imoex", "ruonia"):
            if name in bs:
                v = bs[name]
                sv = f"{v:+.2f}" if v == v else "—"
                L.append(f"| {name.upper()} | {sv} | — | — | — | — |")
        L += ["", "DM t-статистики (строка против столбца, HAC lag 5):", ""]
        dm = pd.DataFrame(blk["dm_tstat"])
        L.append(dm.round(2).to_markdown())
    L += ["", "## Breakeven-комиссия книги B1 (research-окно, лестница 3/10/30 бп)", ""]
    L.append("| вариант | комиссия обнуления, бп |")
    L.append("|---|---|")
    for e in exps:
        v = b["breakeven_fee_b1_bp"].get(f"exp_{e}")
        L.append(f"| exp_{e} | {v:.1f} |" if v is not None else f"| exp_{e} | — |")
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exps", nargs="+", type=int, required=True)
    ap.add_argument("--cards-dir", default="experiments/comparison_e3/partition_cards")
    ap.add_argument("--partition", default="val")
    ap.add_argument("--out", default="experiments/comparison_e3")
    args = ap.parse_args()

    a_rows = [stage2_summary(e) for e in args.exps]
    b = cell_stats(args.exps, ROOT / args.cards_dir, args.partition)
    out_dir = ROOT / args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = "" if args.partition == "val" else f"_{args.partition}"
    (out_dir / f"stats{suffix}.json").write_text(json.dumps(
        {"stage2": a_rows, "cells": b}, indent=2, ensure_ascii=False, default=float))
    (out_dir / f"stats{suffix}.md").write_text(to_md(a_rows, b, args.exps))
    print(f"написано {out_dir}/stats{suffix}.json и .md")


if __name__ == "__main__":
    main()
