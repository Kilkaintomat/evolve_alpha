#!/usr/bin/env python
"""exp_905: четыре селектора разнообразия на библиотеке вырезанных окон.

Отличие от exp34: там библиотека exp_22 и всё живёт на сплошном FIT. Здесь библиотека
из 131 фактора, допущенная на девяти вырезанных окнах, и ось honest-оценки другая.

  отбор   — только на ВИДИМЫХ барах, то есть на том, что эволюция и правда видела;
            там же считаются знаки, качество (|ICIR|) и матрица корреляций;
  оценка  — только на ДЫРАХ, то есть на барах, которых эволюция не видела.

Селекторы берутся из exp34_selectors без изменений, чтобы определения совпадали.
Окно 2023-2024 не открывается: из манифеста берутся только окна до 2023 года.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/exp905_selectors.py
    PYTHONPATH=src .venv/bin/python scripts/exp905_selectors.py --k 8 16 32 --n-random 50
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

EXP = ROOT / "experiments" / "exp_905"
WIDES = EXP / "cutout_wf" / "wides"
OUT = EXP / "selectors"
RIGHT_EDGE = "2022-12-31"          # правый край обучения кампании
CAMPAIGN_LOCK = "2023-01-01"       # всё правее в оценку не берётся никогда
K_LEVELS = (4, 8, 16, 32, 64, 131)
MIN_NAMES = 6


def bootstrap() -> dict:
    """Паспорт прогона в переменные окружения. Тяжёлые импорты идут ПОСЛЕ."""
    meta = json.loads((EXP / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ[key] = str(val)
    if meta.get("fitness_book"):
        os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
    os.environ.pop("ALPHA_PARTITION", None)
    return meta


def holes_before_lock(meta: dict) -> list[tuple[str, str]]:
    """Окна манифеста строго левее замка кампании."""
    spec = (meta.get("fit_exclude") or {}).get("spec", "")
    out = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        lo, hi = chunk.split(":")
        if hi < CAMPAIGN_LOCK:
            out.append((lo, hi))
    return out


def build(args) -> dict:
    import pandas as pd
    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.market_series import ic_target
    from foundation.panel_loader import load_panel
    from factor_research.ic_metrics import ic_series, icir
    from factor_portfolio.combiner import _xs_zscore

    meta = json.loads((EXP / "run_meta.json").read_text())
    holes = holes_before_lock(meta)

    panel = load_panel("train_val")
    ret = panel["ret"].unstack("secid")
    dates = ret.index
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)

    hole_mask = np.zeros(len(dates), dtype=bool)
    for lo, hi in holes:
        hole_mask |= (dates >= pd.Timestamp(lo)) & (dates <= pd.Timestamp(hi))
    left = dates <= pd.Timestamp(RIGHT_EDGE)
    visible_dates = trim_window_tail(dates[left & ~hole_mask])
    hole_dates = trim_window_tail(dates[hole_mask])

    fids = sorted(p.stem for p in WIDES.glob("*.parquet"))
    wides = {}
    for fid in fids:
        w = pd.read_parquet(WIDES / f"{fid}.parquet")
        w.index = pd.DatetimeIndex(w.index)
        w.index.name, w.columns.name = "begin", "secid"
        wides[fid] = w

    # знаки фиксируются на видимых барах: сначала срез, потом сдвиг
    fwd_vis = target.loc[visible_dates].shift(-EVAL_PROTOCOL.boundary_skip_bars)
    fwd_hole = target.loc[hole_dates].shift(-EVAL_PROTOCOL.boundary_skip_bars)

    signs, quality = {}, {}
    for fid in fids:
        f = wides[fid].reindex(index=visible_dates, columns=fwd_vis.columns)
        v = float(icir(f, fwd_vis, method="spearman"))
        if v != v:
            v = float(ic_series(f, fwd_vis, method="spearman").mean() or 0.0)
        signs[fid] = 1.0 if (v != v or v >= 0) else -1.0
        quality[fid] = 0.0 if v != v else abs(v)

    def corr_on(idx) -> np.ndarray:
        z = np.vstack([_xs_zscore(wides[f].loc[idx]).to_numpy(dtype=float).ravel()
                       for f in fids])
        c = np.corrcoef(z)
        del z
        return np.nan_to_num(c, nan=0.0)

    print(f"панель {dates.min().date()}..{dates.max().date()}, {len(dates)} баров", flush=True)
    print(f"окон-дыр {len(holes)}; видимых баров {len(visible_dates)}, "
          f"баров в дырах {len(hole_dates)}", flush=True)

    return {"fids": fids, "wides": wides, "signs": signs, "quality": quality,
            "corr_vis": corr_on(visible_dates), "corr_hole": corr_on(hole_dates),
            "fwd_vis": fwd_vis, "fwd_hole": fwd_hole,
            "visible_dates": visible_dates, "hole_dates": hole_dates,
            "holes": holes, "cols": fwd_vis.columns}


def rankic_inputs(ctx, which: str) -> dict:
    """Входы быстрого RankIC на выбранной оси: 'vis' или 'hole'."""
    from scipy.stats import rankdata

    idx = ctx["visible_dates"] if which == "vis" else ctx["hole_dates"]
    fwd = ctx["fwd_vis"] if which == "vis" else ctx["fwd_hole"]
    cols = ctx["cols"]
    y = fwd.reindex(index=idx, columns=cols).to_numpy(dtype=float)
    keep = np.isfinite(y).sum(axis=1) >= MIN_NAMES
    y = y[keep]
    mask = np.isfinite(y)
    yr = rankdata(np.where(mask, y, np.nan), axis=1, nan_policy="omit")
    terms = np.empty((len(ctx["fids"]), *y.shape))
    for i, fid in enumerate(ctx["fids"]):
        w = ctx["wides"][fid].reindex(index=idx, columns=cols)
        r = w.rank(axis=1, pct=True)
        term = r.sub(r.mean(axis=1), axis=0).to_numpy(dtype=float) * ctx["signs"][fid]
        terms[i] = np.nan_to_num(term[keep], nan=0.0)
    return {"mask": mask, "yr": yr, "terms": terms}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="селекторы на библиотеке exp_905")
    ap.add_argument("--k", type=int, nargs="+", default=list(K_LEVELS))
    ap.add_argument("--n-random", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20260916)
    args = ap.parse_args(argv)

    bootstrap()
    import pandas as pd
    import exp34_selectors as sel

    ctx = build(args)
    fids, quality = ctx["fids"], ctx["quality"]
    pos = {f: i for i, f in enumerate(fids)}
    k_levels = [k for k in sorted(set(args.k)) if k <= len(fids)]
    k_max = max(k_levels)

    inp_vis = rankic_inputs(ctx, "vis")
    inp_hole = rankic_inputs(ctx, "hole")

    print("строю наборы...", flush=True)
    paths = {
        "greedy_decorr": sel.greedy_decorr(fids, ctx["corr_vis"], quality, k_max)[0],
        "greedy_concentrate": sel.greedy_concentrate(fids, ctx["corr_vis"], quality, k_max),
        "forward_ic": sel.forward_ic(fids, inp_vis, k_max),
    }
    clusters = {k: sel.cluster_rep(fids, ctx["corr_vis"], quality, k)[0] for k in k_levels}

    def evaluate(chosen: list[str]) -> dict:
        idx = [pos[f] for f in chosen]
        comp = inp_hole["terms"][idx].sum(axis=0)
        row = sel.set_structure(ctx["corr_hole"], pos, chosen)
        row["rankic_hole"] = sel.fast_mean_rankic(comp, inp_hole)
        comp_v = inp_vis["terms"][idx].sum(axis=0)
        row["rankic_visible"] = sel.fast_mean_rankic(comp_v, inp_vis)
        return row

    rng = np.random.default_rng(args.seed)
    rows, sets = [], []
    for k in k_levels:
        for rule in ("forward_ic", "cluster_rep", "greedy_decorr", "greedy_concentrate"):
            chosen = clusters[k] if rule == "cluster_rep" else paths[rule][:k]
            sets.append({"set_id": f"{rule}-{k}", "rule": rule, "K": k, "fids": list(chosen)})
            rows.append({"rule": rule, "K": k, **evaluate(chosen)})
        draws = [evaluate([fids[i] for i in rng.choice(len(fids), k, replace=False)])
                 for _ in range(args.n_random)]
        agg = {key: float(np.mean([d[key] for d in draws])) for key in draws[0]}
        agg.update({
            "effective_rank_p95": float(np.quantile([d["effective_rank"] for d in draws], 0.95)),
            "rankic_hole_p95": float(np.quantile([d["rankic_hole"] for d in draws], 0.95)),
        })
        rows.append({"rule": "random", "K": k, "n_random": len(draws), **agg})
        print(f"  K={k} готово", flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "set_structure_holes.csv", index=False)
    (OUT / "feature_sets.json").write_text(
        json.dumps({"experiment": "exp_905", "library": len(fids), "sets": sets},
                   ensure_ascii=False, indent=1))

    payload = {
        "experiment": "exp_905",
        "library": len(fids),
        "holes": ctx["holes"],
        "visible_bars": len(ctx["visible_dates"]),
        "hole_bars": len(ctx["hole_dates"]),
        "selection_axis": "видимые бары (вне дыр, до " + RIGHT_EDGE + ")",
        "evaluation_axis": "бары девяти вырезанных окон",
        "campaign_lock": CAMPAIGN_LOCK,
        "k_levels": k_levels, "n_random": args.n_random, "seed": args.seed,
        "caveat": ("библиотека 131 допущена гейтами на ЭТИХ ЖЕ дырах: сравнение селекторов "
                   "между собой корректно, абсолютный уровень завышен"),
    }
    (OUT / "meta.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1))

    show = df.pivot_table(index="K", columns="rule", values="rankic_hole")
    print("\n=== RankIC на дырах ===")
    print(show.round(5).sort_index(ascending=False).to_string())
    show2 = df.pivot_table(index="K", columns="rule", values="effective_rank")
    print("\n=== effective rank на дырах ===")
    print(show2.round(2).sort_index(ascending=False).to_string())
    print(f"\nwrote {OUT/'set_structure_holes.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
