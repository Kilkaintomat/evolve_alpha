#!/usr/bin/env python
"""ts_alpha driver: per-stock walk-forward classifiers on alpha_448 features.

Stages (idempotent, artifacts under --out):
  features    448 seed matrices -> features/seed_*.parquet + manifest
  rank        FIT |rank_icir| ranking -> ranking/{seed_ranks.csv,top100.json}
  tune        Optuna on FIT: pooled study + per-stock studies -> tuning/*.json
  walkforward frozen-HP signal generation 2014Q1..2026Q2 -> walkforward/*.parquet
  backtest    mode A + mode B (trailing-history bracket grid) -> backtest/*
  portfolio   MDDEW quarterly book + sensitivity variants -> portfolio/*
  report      figures + summary tables -> figs/, report.md
  all         everything above in order

Run inside tmux (project rule) with ALPHA_PARTITION=test: the user ordered a
full-period evaluation, VAL/TEST stay tuning-free (HPs frozen on FIT).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.eval_protocol import EVAL_PROTOCOL                  # noqa: E402
from foundation.panel_loader import load_panel                      # noqa: E402
from foundation.splits import TRAIN_END                             # noqa: E402
from foundation.universe import liquid_mask                         # noqa: E402

from ts_alpha.config import DEFAULT_CONFIG, RunPaths, TSAlphaConfig  # noqa: E402
from ts_alpha.dataset import quarter_windows                        # noqa: E402
from ts_alpha.exec_modes import (BracketParams, bracket_sim,        # noqa: E402
                                 grid_search_bracket, mode_a_stream)
from ts_alpha.features import (build_feature_cache, load_features,  # noqa: E402
                               stock_frame)
from ts_alpha.metrics import SLICES, bh_fdr, slice_cards, slice_mask  # noqa: E402
from ts_alpha.portfolio import benchmarks, run_portfolio            # noqa: E402
from ts_alpha.ranking import run_ranking                            # noqa: E402
from ts_alpha.signals import walkforward_pooled, walkforward_stock  # noqa: E402
from ts_alpha.tune import (load_params, save_params, tune_pooled,   # noqa: E402
                           tune_stock, tune_windows)

CFG = DEFAULT_CONFIG

# fork-inherited globals for worker processes
_G: dict = {}


def _log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def get_panel() -> pd.DataFrame:
    if "panel" not in _G:
        _G["panel"] = load_panel("train_val_test", include_warmup=False)
    return _G["panel"]


def modelable_stocks(panel: pd.DataFrame, cfg: TSAlphaConfig) -> list[str]:
    mask = liquid_mask(panel)
    enough = mask.sum(axis=0) >= (cfg.min_train_bars + cfg.inner_val_bars)
    return sorted(mask.columns[enough])


# ----------------------------------------------------------------- features
def stage_features(paths: RunPaths, procs: int) -> None:
    panel = get_panel()
    _log("features: computing seed matrices")
    manifest = build_feature_cache(panel, paths.features, pool=CFG.pool, procs=procs)
    _log(f"features: ok {manifest['n_ok']}/{manifest['n_files']}")


# --------------------------------------------------------------------- rank
def stage_rank(paths: RunPaths) -> None:
    panel = get_panel()
    top = run_ranking(paths.features, panel, paths.ranking,
                      k=CFG.n_features, coverage_min=CFG.coverage_min)
    _log(f"rank: top {len(top)} seeds selected")


def _top_seeds(paths: RunPaths) -> list[str]:
    return json.loads((paths.ranking / "top100.json").read_text())["seeds"]


# --------------------------------------------------------------------- tune
def _tune_one(sid: str) -> dict:
    X = stock_frame(_G["features"], sid)
    ret = _G["ret_wide"][sid]
    return tune_stock(sid, X, ret, _G["tune_windows"], CFG)


def stage_tune(paths: RunPaths, procs: int, stocks: list[str] | None) -> None:
    panel = get_panel()
    ret_wide = panel["ret"].unstack("secid")
    secids = stocks or modelable_stocks(panel, CFG)
    tw = tune_windows(ret_wide.index, CFG)
    _log(f"tune: {len(secids)} stocks, {len(tw)} FIT folds "
         f"({CFG.tune_first_quarter}..{CFG.tune_last_quarter})")

    _G.update(features=load_features(paths.features, _top_seeds(paths)),
              ret_wide=ret_wide, tune_windows=tw)

    # per-stock studies fork worker processes: run them BEFORE the pooled
    # study so the fork happens before LightGBM initializes OpenMP in the
    # parent (fork-after-omp can deadlock on some setups)
    todo = [s for s in secids if not (paths.tuning / f"params_{s}.json").exists()]
    _log(f"tune: per-stock todo {len(todo)}")
    if todo:
        if procs <= 1:
            results = [_tune_one(s) for s in todo]
        else:
            with ProcessPoolExecutor(max_workers=procs) as ex:
                results = list(ex.map(_tune_one, todo))
        for rec in results:
            save_params(paths.tuning, rec["secid"], rec)
        n_fb = sum(r.get("fallback_pooled", False) for r in results)
        _log(f"tune: done, fallback_pooled {n_fb}/{len(results)}")

    pooled_path = paths.tuning / "pooled_params.json"
    if not pooled_path.exists():
        _log("tune: pooled study")
        pooled = tune_pooled(_G["features"], ret_wide, tw, CFG, secids)
        pooled_path.parent.mkdir(parents=True, exist_ok=True)
        pooled_path.write_text(json.dumps(pooled, indent=1))
        _log(f"tune: pooled sharpe {pooled['value']:.2f}")


# -------------------------------------------------------------- walkforward
def _wf_one(sid: str) -> str:
    X = stock_frame(_G["features"], sid)
    ret = _G["ret_wide"][sid]
    params = load_params(_G["tuning_dir"], sid, _G["pooled"])
    df = walkforward_stock(X, ret.shift(-2), _G["all_windows"], params, CFG)
    df.to_parquet(_G["wf_dir"] / f"signals_{sid}.parquet")
    return sid


def stage_walkforward(paths: RunPaths, procs: int, stocks: list[str] | None) -> None:
    panel = get_panel()
    ret_wide = panel["ret"].unstack("secid")
    secids = stocks or modelable_stocks(panel, CFG)
    windows = quarter_windows(ret_wide.index, CFG)
    pooled = json.loads((paths.tuning / "pooled_params.json").read_text())
    _log(f"walkforward: {len(secids)} stocks x {len(windows)} quarters")

    _G.update(features=load_features(paths.features, _top_seeds(paths)),
              ret_wide=ret_wide, all_windows=windows, pooled=pooled,
              tuning_dir=paths.tuning, wf_dir=paths.walkforward)

    todo = [s for s in secids
            if not (paths.walkforward / f"signals_{s}.parquet").exists()]
    if todo:
        if procs <= 1:
            for s in todo:
                _wf_one(s)
        else:
            with ProcessPoolExecutor(max_workers=procs) as ex:
                for sid in ex.map(_wf_one, todo):
                    pass
    _log("walkforward: per-stock done")

    pooled_dir = paths.walkforward / "pooled"
    pooled_dir.mkdir(exist_ok=True)
    missing = [s for s in secids
               if not (pooled_dir / f"signals_{s}.parquet").exists()]
    if missing:
        _log("walkforward: pooled model")
        per_stock = walkforward_pooled(_G["features"], ret_wide, windows,
                                       pooled["params"], CFG, secids)
        for sid, df in per_stock.items():
            df.to_parquet(pooled_dir / f"signals_{sid}.parquet")
    _log("walkforward: pooled done")


# ----------------------------------------------------------------- backtest
def _quarter_chunks(dates: pd.DatetimeIndex) -> list[pd.DatetimeIndex]:
    periods = dates.to_period("Q")
    return [dates[periods == q] for q in periods.unique()]


def _mode_b_streams(sid: str, s: pd.Series, panel_stock: pd.DataFrame,
                    ret: pd.Series, cfg: TSAlphaConfig
                    ) -> tuple[pd.DataFrame, pd.DataFrame, list[dict]]:
    """Quarter-chunked bracket sim; params re-picked per quarter on trailing
    realized signals (causal). Positions force-close at quarter end."""
    index = ret.index
    s = s.reindex(index).fillna(0.0)
    out = {k: pd.Series(0.0, index=index)
           for k in ("pnl_b", "pnl_b_long", "pnl_b_short")}
    trades_all: list[pd.DataFrame] = []
    params_log: list[dict] = []
    for q_dates in _quarter_chunks(index):
        q = str(q_dates.to_period("Q")[0])
        if (s.reindex(q_dates).fillna(0.0) == 0).all():
            continue
        hist_dates = index[index < q_dates[0]]
        hist_s = s.reindex(hist_dates).tail(cfg.train_bars)
        sigma = float(ret.reindex(hist_dates).tail(cfg.sigma_window).std())
        if not np.isfinite(sigma) or sigma <= 0:
            continue
        if int((hist_s != 0).sum()) >= 10 and len(hist_s) >= cfg.min_train_bars:
            bp = grid_search_bracket(hist_s, panel_stock, sigma, cfg)
            src = "grid"
        else:
            bp = BracketParams(pt=2.0 * sigma, sl=3.0 * sigma, mhp=10)
            src = "default"
        params_log.append({"secid": sid, "quarter": q, "pt": bp.pt, "sl": bp.sl,
                           "mhp": bp.mhp, "sigma": sigma, "source": src})
        stock_q = panel_stock.reindex(q_dates)
        for col, sig_q in (("pnl_b", s.reindex(q_dates)),
                           ("pnl_b_long", s.reindex(q_dates).clip(lower=0.0)),
                           ("pnl_b_short", s.reindex(q_dates).clip(upper=0.0))):
            pnl_q, dir_q, tr = bracket_sim(sig_q, stock_q, bp, cfg)
            out[col].loc[q_dates] = pnl_q.values
            if col == "pnl_b" and len(tr):
                tr["secid"] = sid
                tr["quarter"] = q
                trades_all.append(tr)
    streams = pd.DataFrame(out)
    trades = (pd.concat(trades_all, ignore_index=True)
              if trades_all else pd.DataFrame())
    return streams, trades, params_log


def _backtest_one(sid: str) -> str:
    ret = _G["ret_wide"][sid]
    panel_stock = _G["panel_by_stock"][sid]
    for variant, sig_dir in (("main", _G["wf_dir"]), ("pooled", _G["wf_dir"] / "pooled")):
        f = sig_dir / f"signals_{sid}.parquet"
        if not f.exists():
            continue
        sig = pd.read_parquet(f)
        s = sig["s"].reindex(ret.index).fillna(0.0) if len(sig) else \
            pd.Series(0.0, index=ret.index)
        if _G.get("flip"):
            # Переворот знака на уровне прогноза: thr это квантиль |m|, нейтральная
            # зона и число ненулевых сигналов инвариантны, меняются только метки +-1.
            # Флипнутый s пишется в stream_*.parquet, поэтому режим B (брекеты
            # пересчитываются на нём), рукава портфеля и accuracy читают одну версию.
            s = -s
        streams = pd.DataFrame({"pnl_a": mode_a_stream(s, ret, CFG.fee), "s": s})
        if variant == "main":
            b_streams, trades, params_log = _mode_b_streams(
                sid, s, panel_stock, ret, CFG)
            streams = streams.join(b_streams)
            out = _G["bt_dir"]
            if len(trades):
                trades.to_parquet(out / f"trades_{sid}.parquet")
            pd.DataFrame(params_log).to_csv(out / f"bracket_params_{sid}.csv",
                                            index=False)
            streams.to_parquet(out / f"stream_{sid}.parquet")
        else:
            (_G["bt_dir"] / "pooled").mkdir(exist_ok=True)
            streams.to_parquet(_G["bt_dir"] / "pooled" / f"stream_{sid}.parquet")
    return sid


def stage_backtest(paths: RunPaths, procs: int, stocks: list[str] | None,
                   flip: bool = False) -> None:
    panel = get_panel()
    ret_wide = panel["ret"].unstack("secid")
    secids = stocks or modelable_stocks(panel, CFG)
    cols = ["open", "high", "low", "close", "dividend"]
    panel_by_stock = {sid: panel[cols].xs(sid, level="secid").reindex(ret_wide.index)
                      for sid in secids}
    _G.update(ret_wide=ret_wide, panel_by_stock=panel_by_stock,
              wf_dir=paths.walkforward, bt_dir=paths.backtest, flip=flip)
    _log(f"backtest: {len(secids)} stocks")
    todo = [s for s in secids
            if not (paths.backtest / f"stream_{s}.parquet").exists()]
    if todo:
        if procs <= 1:
            for sid in todo:
                _backtest_one(sid)
        else:
            with ProcessPoolExecutor(max_workers=procs) as ex:
                for _ in ex.map(_backtest_one, todo):
                    pass
    _build_metric_tables(paths, panel, ret_wide, secids)
    _log("backtest: metric tables written")


# a stock with no signal at all in a slice has no risk metrics: sharpe_from_returns
# and calmar_from_path return the sentinel -10.0 there, and a median over stocks
# then reports that sentinel rather than performance. The bench report stages have
# always masked it (ts_alpha_model_bench.py:331-337); the per-run tables did not,
# so the medians of tab:series-selection were pulled down by 14-16 flat stocks
# out of 69 on the clean slices. Masked here, at the single place both tables are
# written, so every consumer reads the same convention.
_FLAT_MASKED = ["sharpe_raw", "sharpe", "sortino", "calmar", "cagr"]


def _mask_flat(df: pd.DataFrame) -> pd.DataFrame:
    if len(df):
        df.loc[df["active_days"] == 0, _FLAT_MASKED] = np.nan
    return df


def _build_metric_tables(paths: RunPaths, panel: pd.DataFrame,
                         ret_wide: pd.DataFrame, secids: list[str]) -> None:
    rows, acc_rows = [], []
    for variant, base in (("per_stock", paths.backtest),
                          ("pooled", paths.backtest / "pooled")):
        for sid in secids:
            f = base / f"stream_{sid}.parquet"
            if not f.exists():
                continue
            df = pd.read_parquet(f)
            ret = ret_wide[sid]
            mode_cols = [("A", "pnl_a")] + ([("B", "pnl_b")] if "pnl_b" in df else [])
            for mode, col in mode_cols:
                cards = slice_cards(df[col], df["s"], ret)
                for which, card in cards.items():
                    row = {"secid": sid, "variant": variant, "mode": mode,
                           "slice": which}
                    rows.append(row | card)
                    if mode == "A":
                        acc_rows.append({"secid": sid, "variant": variant,
                                         "slice": which} | card)
    metrics = _mask_flat(pd.DataFrame(rows))
    metrics.to_csv(paths.backtest / "per_stock_metrics.csv", index=False)
    acc = _mask_flat(pd.DataFrame(acc_rows))
    for side in ("long", "short"):
        acc[f"qval_{side}"] = np.nan
        acc[f"fdr_reject_{side}"] = False
    for which in SLICES:
        for variant in ("per_stock", "pooled"):
            sel = (acc["slice"] == which) & (acc["variant"] == variant)
            if not sel.any():
                continue
            for side in ("long", "short"):
                fdr = bh_fdr(acc.loc[sel].set_index("secid")[f"p50_{side}"])
                if fdr.empty:
                    continue
                acc.loc[sel, f"qval_{side}"] = fdr["qval"].values
                acc.loc[sel, f"fdr_reject_{side}"] = fdr["reject"].fillna(False).values
    acc.to_csv(paths.backtest / "accuracy.csv", index=False)


# ---------------------------------------------------------------- portfolio
def stage_portfolio(paths: RunPaths, stocks: list[str] | None) -> None:
    panel = get_panel()
    ret_wide = panel["ret"].unstack("secid")
    dates = ret_wide.index
    secids = stocks or modelable_stocks(panel, CFG)
    sleeves = {}
    for sid in secids:
        f = paths.backtest / f"stream_{sid}.parquet"
        if not f.exists():
            continue
        df = pd.read_parquet(f)
        if "pnl_b_long" not in df:
            continue
        sleeves[sid] = {"long": df["pnl_b_long"], "short": df["pnl_b_short"]}
    _log(f"portfolio: {len(sleeves)} stocks with sleeves")

    variants = {
        "mddew": dict(beta_filter=True, rank_by="mdd", both_directions=False),
        "no_beta_filter": dict(beta_filter=False, rank_by="mdd",
                               both_directions=False),
        "both_directions": dict(beta_filter=True, rank_by="mdd",
                                both_directions=True),
        "sharpe_ranked": dict(beta_filter=True, rank_by="sharpe",
                              both_directions=False),
    }
    cards: dict[str, dict] = {}
    for name, kw in variants.items():
        streams, sel = run_portfolio(sleeves, panel, dates, CFG, **kw)
        streams.to_parquet(paths.portfolio / f"{name}_daily.parquet")
        if len(sel):
            sel.to_csv(paths.portfolio / f"{name}_selections.csv", index=False)
        from ts_alpha.metrics import stream_metrics
        cards[name] = {}
        active = streams["combined"][streams["combined"].ne(0).cummax()]
        for which in SLICES:
            mask = slice_mask(active.index, which)
            cards[name][which] = {
                leg: stream_metrics(streams[leg].reindex(active.index)[mask.values])
                for leg in ("combined", "long", "short")}
        _log(f"portfolio: {name} done")

    bench = benchmarks(panel, dates)
    bench.to_parquet(paths.portfolio / "benchmarks.parquet")
    from ts_alpha.metrics import stream_metrics
    cards["benchmarks"] = {}
    for which in SLICES:
        mask = slice_mask(bench.index, which)
        cards["benchmarks"][which] = {
            c: stream_metrics(bench[c][mask.values]) for c in bench.columns}
    (paths.portfolio / "portfolio_metrics.json").write_text(
        json.dumps(cards, indent=1, ensure_ascii=False, default=float))
    _log("portfolio: metrics written")


# ------------------------------------------------------------------- report
def stage_report(paths: RunPaths) -> None:
    from ts_alpha import report as rep
    rep.make_figures(paths, get_panel())
    rep.make_summary(paths)
    _log("report: figures + summary done")


# --------------------------------------------------------------------- main
def _feature_source(paths: RunPaths, label: str) -> str:
    """Explicit --label wins; otherwise read the passport a feature builder left."""
    if label:
        return label
    passport = paths.root / "exp_features_meta.json"
    if passport.exists():
        info = json.loads(passport.read_text())
        return (f"exp_{info['exp']}/{info['source']}, {info['n_features']} факторов, "
                f"фитнес {info['fitness']}, книга {info['fitness_book']}")
    return ""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["features", "rank", "tune", "walkforward",
                                      "backtest", "portfolio", "report", "all"])
    ap.add_argument("--out", default=str(ROOT / "experiments" / "ts_alpha_v1"))
    ap.add_argument("--procs", type=int, default=12)
    ap.add_argument("--stocks", default="",
                    help="comma-separated secids for debug runs")
    ap.add_argument("--label", default="",
                    help="feature-source label recorded in run_meta.json; set it "
                         "when features/ came from outside stage `features`, "
                         "otherwise the recorded config.pool lies")
    ap.add_argument("--flip", action="store_true",
                    help="перевернуть знак сигнала (s=-s) при чтении walkforward/ в "
                         "стадии backtest; сигналы на диске не меняются, стадии "
                         "tune/walkforward флаг не трогает")
    args = ap.parse_args()

    paths = RunPaths(Path(args.out))
    paths.mkdirs()
    stocks = [s for s in args.stocks.split(",") if s] or None

    meta_path = paths.root / "run_meta.json"
    prev = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    meta = {
        "config": asdict(CFG),
        # config.pool names the seed pool this driver would build itself; when the
        # features/ dir was written by another script (evolved factors, ts-native)
        # feature_source is the truthful provenance and pool must be ignored
        "feature_source": _feature_source(paths, args.label) or prev.get("feature_source"),
        "eval_protocol": EVAL_PROTOCOL.fingerprint(),
        "train_end": str(TRAIN_END.date()),
        "note": "TEST partition opened for full-period evaluation by user order "
                "(2026-07-29); tuning is FIT-only, HPs frozen for VAL/TEST.",
        "flip": bool(args.flip) or bool(prev.get("flip")),
        "argv": sys.argv[1:],
    }
    meta_path.write_text(json.dumps(meta, indent=1, ensure_ascii=False))

    t0 = time.time()
    stages = ([args.stage] if args.stage != "all" else
              ["features", "rank", "tune", "walkforward", "backtest",
               "portfolio", "report"])
    for st in stages:
        _log(f"=== stage {st} ===")
        if st == "features":
            stage_features(paths, args.procs)
        elif st == "rank":
            stage_rank(paths)
        elif st == "tune":
            stage_tune(paths, args.procs, stocks)
        elif st == "walkforward":
            stage_walkforward(paths, args.procs, stocks)
        elif st == "backtest":
            stage_backtest(paths, args.procs, stocks, flip=args.flip)
        elif st == "portfolio":
            stage_portfolio(paths, stocks)
        elif st == "report":
            stage_report(paths)
    _log(f"all done in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
