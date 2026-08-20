#!/usr/bin/env python
"""Walk-forward experiment with separate CatBoost rankers for long and short sleeves.

The data, factor libraries and 100/30/30 step-30 protocol match
``series_combiners_wf.py``.  The difference is deliberately narrow:

* long head: YetiRank relevance is the within-day rank of forward residual return;
* short head: relevance is the within-day rank of its negative;
* each head has its own Optuna study, scored by the realized top-10 tail on tune-30;
* B2 receives two score matrices; all portfolio mechanics remain unchanged.

Two new arms are written:

``dual_catboost``
    Pure independent heads.
``dual_catboost_eq50``
    A pre-registered 50/50 percentile-rank blend of each head with EqualRank.  The anchor
    tests whether shrinkage toward the stable baseline improves transfer.

Output: ``experiments/dual_rank_factor_combiner/series/exp_<N>/``.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAIN_BARS = 100
VAL_BARS = 30
TEST_BARS = 30
STEP = 30
N_TRIALS = 8
TOP_TUNE = 10


def _bootstrap_env(exp: int) -> dict:
    meta = json.loads((ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ.setdefault(key, str(val))
    if meta.get("fitness_book"):
        os.environ.setdefault("ALPHA_FITNESS_BOOK", str(meta["fitness_book"]))
    contract = meta.get("contract_dir")
    if contract and Path(contract).is_dir():
        os.environ.setdefault("ALPHA_HELPER_DIR", contract)
    os.environ["ALPHA_PARTITION"] = "test"
    return meta


def main() -> None:  # noqa: PLR0915 - one reproducible experiment pipeline
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--out", default="experiments/dual_rank_factor_combiner/series")
    ap.add_argument("--cache", default="experiments/comparison_e3/wides_cache")
    ap.add_argument("--n-trials", type=int, default=N_TRIALS)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    flag = ROOT / "experiments" / f"exp_{args.exp}" / "test" / "UNLOCKED_ONCE.flag"
    if not flag.is_file():
        raise SystemExit(f"холдаут exp_{args.exp} не вскрыт ({flag} нет): сначала фаза 4")

    out_dir = ROOT / args.out / f"exp_{args.exp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    result_paths = [out_dir / "dual_catboost.json", out_dir / "dual_catboost_eq50.json"]
    if all(p.is_file() for p in result_paths) and not args.force:
        print(f"exp_{args.exp}: dual arms already exist, skip")
        return

    meta = _bootstrap_env(args.exp)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(var, str(args.threads))
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))

    import numpy as np
    import optuna
    import pandas as pd
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    import run_stage3 as s3

    from factor_portfolio.beta_neutral import TOP_K
    from factor_portfolio.combiner import _xs_zscore
    from factor_portfolio.dual_rank import simulate_dual_rank_beta_neutral
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.market_series import ic_target
    from foundation.panel_loader import load_panel
    from foundation.splits import GATE_END, GATE_START, SIM_START, TEST_START
    from foundation.tz_walkforward import FULL_GRID, run_walkforward

    exp_dir = s3.EXPERIMENTS / f"exp_{args.exp}"
    champ = json.loads((exp_dir / "champion" / "research_metrics.json").read_text())
    library: list[str] = champ["library"]
    code_by_id = {fid: (exp_dir / "all_elites" / fid / "strategy.py").read_text()
                  for fid in library}

    t0 = time.time()
    panel = load_panel("train_val_test", include_warmup=True)
    cdir = ROOT / args.cache / f"exp_{args.exp}" / "train_val_test"
    cdir.mkdir(parents=True, exist_ok=True)
    wides: dict[str, pd.DataFrame] = {}
    for fid, code in code_by_id.items():
        path = cdir / f"{fid}.parquet"
        if path.is_file():
            wide = pd.read_parquet(path)
            wide.index = pd.DatetimeIndex(wide.index)
        else:
            wide = s3._factor_wide(code, panel)
            wide.to_parquet(path)
        wides[fid] = wide

    ret = panel["ret"].unstack("secid")
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd = target.shift(-skip)
    dates = ret.index
    secids = list(ret.columns)
    fids = list(wides)

    cube = np.empty((len(dates), len(secids), len(fids)), dtype=np.float32)
    feat_any = np.zeros((len(dates), len(secids)), dtype=bool)
    for j, fid in enumerate(fids):
        raw = wides[fid].reindex(index=dates, columns=secids)
        cube[:, :, j] = _xs_zscore(raw).values.astype(np.float32)
        feat_any |= np.isfinite(raw.values)
    cube = np.nan_to_num(cube, nan=0.0)
    y = fwd.reindex(index=dates, columns=secids).values.astype(np.float64)
    valid = np.isfinite(y)
    print(f"exp_{args.exp}: {len(dates)} bars x {len(secids)} names x {len(fids)} factors "
          f"({time.time() - t0:.0f}s)")

    lookback = TRAIN_BARS + VAL_BARS
    i0 = max(int(dates.searchsorted(SIM_START)) - lookback, 0)
    windows = []
    i = i0
    while i + lookback < len(dates):
        windows.append((i, i + TRAIN_BARS, i + lookback,
                        min(i + lookback + TEST_BARS, len(dates))))
        i += STEP
    print(f"exp_{args.exp}: {len(windows)} windows; "
          f"OOS {dates[windows[0][2]]:%Y-%m-%d} .. {dates[-1]:%Y-%m-%d}")

    def flat(lo: int, hi: int, trim: int = 0):
        upper = hi - trim
        mask = valid[lo:upper]
        t_idx, s_idx = np.nonzero(mask)
        X = cube[lo:upper].reshape(upper - lo, len(secids), len(fids))[t_idx, s_idx]
        return X, y[lo:upper][mask], t_idx

    def factor_ic_signs(X: np.ndarray, yy: np.ndarray, t_idx: np.ndarray) -> np.ndarray:
        """Signs of mean daily RankIC for all factors, vectorized by day."""
        from scipy.stats import rankdata

        daily = []
        for day in np.unique(t_idx):
            mask = t_idx == day
            if int(mask.sum()) <= 4:
                continue
            xr = rankdata(X[mask], axis=0)
            yr = rankdata(yy[mask])
            xr = xr - xr.mean(axis=0)
            yr = yr - yr.mean()
            denom = np.sqrt((xr * xr).sum(axis=0) * float(yr @ yr))
            corr = np.divide(xr.T @ yr, denom, out=np.full(X.shape[1], np.nan),
                             where=denom > 1e-12)
            daily.append(corr)
        if daily:
            values = np.asarray(daily)
            counts = np.isfinite(values).sum(axis=0)
            mean_ic = np.divide(np.nansum(values, axis=0), counts,
                                out=np.zeros(X.shape[1]), where=counts > 0)
        else:
            mean_ic = np.zeros(X.shape[1])
        return np.where(np.isfinite(mean_ic) & (mean_ic >= 0), 1.0, -1.0)

    def top_tail_utility(pred: np.ndarray, yy: np.ndarray, t_idx: np.ndarray,
                         top_n: int = TOP_TUNE) -> float:
        """Mean daily target of the names selected by the head (higher is better)."""
        frame = pd.DataFrame({"d": t_idx, "p": pred, "y": yy})
        daily = frame.groupby("d").apply(
            lambda g: float(g.nlargest(min(top_n, len(g)), "p")["y"].mean())
            if len(g) else np.nan,
            include_groups=False)
        return float(np.nanmean(daily.values)) if len(daily) else float("nan")

    def space(trial: "optuna.Trial") -> dict:
        return {
            "depth": trial.suggest_int("depth", 3, 6),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "l2_leaf_reg": trial.suggest_float("l2_leaf_reg", 1e-2, 1e2, log=True),
            "random_strength": trial.suggest_float("random_strength", 1e-3, 10.0,
                                                     log=True),
        }

    def fit_predict_head(params: dict, tr, va, pred_X: np.ndarray, side: float,
                         seed: int) -> tuple[np.ndarray, int]:
        from catboost import CatBoostRanker, Pool

        Xt, yt, t_tr = tr
        Xv, yv, t_va = va
        head_y = side * yt
        head_v = side * yv
        labels = pd.Series(head_y).groupby(t_tr).rank(pct=True).values
        labels_v = pd.Series(head_v).groupby(t_va).rank(pct=True).values
        train_pool = Pool(Xt, label=labels, group_id=t_tr)
        val_pool = Pool(Xv, label=labels_v, group_id=t_va)
        model = CatBoostRanker(
            loss_function="YetiRank",
            eval_metric=f"NDCG:top={TOP_TUNE}",
            iterations=300,
            depth=params["depth"],
            learning_rate=params["learning_rate"],
            l2_leaf_reg=params["l2_leaf_reg"],
            random_strength=params["random_strength"],
            random_seed=seed,
            thread_count=args.threads,
            verbose=False,
            allow_writing_files=False,
        )
        model.fit(train_pool, eval_set=val_pool, early_stopping_rounds=30,
                  use_best_model=True, verbose=False)
        best = model.get_best_iteration()
        return model.predict(pred_X), int(best + 1 if best >= 0 else 300)

    def tune_head(tr, va, side: float, window: int) -> tuple[dict, float]:
        def objective(trial: "optuna.Trial") -> float:
            pred, _ = fit_predict_head(space(trial), tr, va, va[0], side,
                                       seed=10_000 + 2 * window + int(side < 0))
            value = top_tail_utility(pred, side * va[1], va[2])
            return value if np.isfinite(value) else -1.0

        study = optuna.create_study(
            direction="maximize",
            sampler=optuna.samplers.TPESampler(
                seed=20_000 + 2 * window + int(side < 0)))
        study.optimize(objective, n_trials=args.n_trials, show_progress_bar=False)
        return dict(study.best_params), float(study.best_value)

    oos_long = np.full((len(dates), len(secids)), np.nan, dtype=np.float64)
    oos_short = np.full_like(oos_long, np.nan)
    oos_equal = np.full_like(oos_long, np.nan)
    journal: list[dict] = []

    for w, (a, b, c, d) in enumerate(windows):
        started = time.time()
        tr = flat(a, b, trim=skip)
        va = flat(b, c, trim=skip)
        te_mask = np.ones((d - c, len(secids)), dtype=bool)
        t_te, s_te = np.nonzero(te_mask)
        te_X = cube[c:d].reshape(d - c, len(secids), len(fids))[t_te, s_te]
        if len(tr[0]) < 200 or len(va[0]) < 60:
            continue

        long_params, long_val = tune_head(tr, va, +1.0, w)
        short_params, short_val = tune_head(tr, va, -1.0, w)
        long_pred, long_iter = fit_predict_head(long_params, tr, va, te_X, +1.0,
                                                seed=30_000 + 2 * w)
        short_pred, short_iter = fit_predict_head(short_params, tr, va, te_X, -1.0,
                                                  seed=30_001 + 2 * w)

        Xt, yt, t_tr = tr
        signs = factor_ic_signs(Xt, yt, t_tr)
        eq_pred = te_X @ signs / max(len(fids), 1)

        oos_long[c:d][te_mask] = long_pred
        oos_short[c:d][te_mask] = short_pred
        oos_equal[c:d][te_mask] = eq_pred
        journal.append({
            "window": w,
            "test_start": str(dates[c].date()),
            "long_params": long_params,
            "short_params": short_params,
            "long_val_tail": long_val,
            "short_val_tail": short_val,
            "long_n_iter": long_iter,
            "short_n_iter": short_iter,
            "seconds": round(time.time() - started, 1),
        })
        if w % 10 == 0 or w == len(windows) - 1:
            print(f"exp_{args.exp} window {w + 1}/{len(windows)}: "
                  f"long={long_val:+.5f} short={short_val:+.5f} "
                  f"({time.time() - started:.0f}s)", flush=True)

    def score_frame(values: np.ndarray) -> pd.DataFrame:
        return pd.DataFrame(np.where(feat_any, values, np.nan),
                            index=dates, columns=secids)

    long_score = score_frame(oos_long)
    short_score = score_frame(oos_short)
    equal_score = score_frame(oos_equal)

    def rank_blend(primary: pd.DataFrame, anchor: pd.DataFrame,
                   alpha: float = 0.5) -> pd.DataFrame:
        p = primary.rank(axis=1, pct=True)
        a = anchor.rank(axis=1, pct=True)
        return alpha * p + (1.0 - alpha) * a

    arms = {
        "dual_catboost": (long_score, short_score),
        "dual_catboost_eq50": (
            rank_blend(long_score, equal_score, 0.5),
            rank_blend(short_score, -equal_score, 0.5),
        ),
    }

    def raw_b1_metrics(wf) -> dict:
        card = {k: float(v) for k, v in wf.metrics.items()}
        values = wf.daily["ret"].dropna().values
        sd = values.std(ddof=1) if len(values) > 2 else 0.0
        card["sharpe_ruonia_excess"] = card.get("sharpe")
        card["sharpe"] = (float(values.mean() / sd * np.sqrt(252))
                          if sd > 1e-14 else float("nan"))
        downside = values[values < 0]
        downside_sd = downside.std(ddof=1) if len(downside) > 2 else 0.0
        card["sortino"] = (float(values.mean() / downside_sd * np.sqrt(252))
                           if downside_sd > 1e-14 else float("nan"))
        return card

    def cards(tag: str, long_comp: pd.DataFrame, short_comp: pd.DataFrame) -> dict:
        output: dict = {}
        first = long_comp.dropna(how="all").index[0]
        for name, start, stop in (("full", max(first, pd.Timestamp(SIM_START)), None),
                                  ("val", GATE_START, GATE_END),
                                  ("test", TEST_START, None)):
            wf = run_walkforward(panel, long_comp, sim_start=start, sim_stop=stop,
                                 grid=FULL_GRID, price_basis="close")
            output[f"{name}_b1"] = raw_b1_metrics(wf)
            wf.daily.to_csv(out_dir / f"daily_{tag}_{name}[close].csv")

            b2 = simulate_dual_rank_beta_neutral(
                long_comp, short_comp, panel, sim_start=start, sim_stop=stop,
                top_k=TOP_K)
            output[f"{name}_b2"] = {k: float(v) for k, v in b2.metrics.items()}
            pd.DataFrame({"net": b2.net, "equity": (1.0 + b2.net).cumprod()}).to_csv(
                out_dir / f"daily_{tag}_{name}[B2].csv")
        return output

    elapsed = time.time() - t0
    for tag, (long_comp, short_comp) in arms.items():
        row = {
            "exp": args.exp,
            "arm": tag,
            "protocol": (f"dual CatBoost YetiRank wf {TRAIN_BARS}/{VAL_BARS}/{TEST_BARS} "
                         f"step {STEP}, {args.n_trials} Optuna trials/head, "
                         f"top-{TOP_TUNE} tune utility"),
            "fitness": meta.get("fitness"),
            "fitness_book": meta.get("fitness_book"),
            "n_windows": len(windows),
            "hp_journal": journal[:200],
            **cards(tag, long_comp, short_comp),
            "seconds_shared_fit": round(elapsed, 1),
        }
        (out_dir / f"{tag}.json").write_text(
            json.dumps(row, indent=2, ensure_ascii=False, default=float))
        print(f"{tag}: val B2={row['val_b2']['net_pnl']:+.1%}, "
              f"test B2={row['test_b2']['net_pnl']:+.1%}, "
              f"test Sharpe={row['test_b2']['sharpe']:+.2f}")
    print(f"exp_{args.exp}: dual-ranking done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
