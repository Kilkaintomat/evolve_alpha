"""Optuna hyperparameter search, FIT partition only.

Objective: net Sharpe of the mode-A strategy over quarterly walk-forward
folds inside FIT (default 2019Q1..2022Q4). The earned-return bars are
clipped at TRAIN_END: a decision near the end of December 2022 earns its
return in January 2023 (VAL), and letting the HP argmax see those bars is a
partition leak. HPs found here are frozen for the full-period walk-forward.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import optuna
import pandas as pd

from foundation.scoring import sharpe_from_returns
from foundation.splits import TRAIN_END

from .config import TSAlphaConfig
from .dataset import Window, quarter_windows
from .exec_modes import mode_a_stream
from .features import stock_frame
from .model import hp_space
from .signals import fit_predict_window, signal_from_m

optuna.logging.set_verbosity(optuna.logging.WARNING)


def tune_windows(dates: pd.DatetimeIndex, cfg: TSAlphaConfig) -> list[Window]:
    fit_dates = dates[dates <= TRAIN_END]
    return quarter_windows(fit_dates, cfg,
                           first_quarter=cfg.tune_first_quarter,
                           last_quarter=cfg.tune_last_quarter)


def _sample_params(trial: optuna.Trial) -> dict:
    params = hp_space(trial)
    params["band_q"] = trial.suggest_float("band_q", 0.20, 0.45)
    params["q_sig"] = trial.suggest_float("q_sig", 0.0, 0.7)
    return params


def _fold_pnl(X: pd.DataFrame, fwd: pd.Series, ret: pd.Series, w: Window,
              params: dict, cfg: TSAlphaConfig) -> pd.Series:
    """Mode-A pnl of one fold, earned bars clipped at TRAIN_END."""
    m, thr, _ = fit_predict_window(X, fwd, w, params, seed=cfg.seed)
    s = signal_from_m(m, thr)
    # embed the quarter's signals into the full ret index so the t+2 earn
    # lag lands on real bars, then keep bars earned inside the quarter/FIT
    pnl = mode_a_stream(s.reindex(ret.index).fillna(0.0), ret, cfg.fee)
    start = w.trade_dates[0]
    pnl = pnl[(pnl.index >= start) & (pnl.index <= TRAIN_END)]
    return pnl


def _objective_pnl(X: pd.DataFrame, fwd: pd.Series, ret: pd.Series,
                   windows: list[Window], params: dict, cfg: TSAlphaConfig,
                   trial: optuna.Trial | None = None) -> float:
    parts: list[pd.Series] = []
    for i, w in enumerate(windows):
        usable = (fwd.reindex(w.train_dates).notna()
                  & X.reindex(w.train_dates).notna().any(axis=1))
        if int(usable.sum()) < cfg.min_train_bars:
            continue
        parts.append(_fold_pnl(X, fwd, ret, w, params, cfg))
        if trial is not None:
            pnl_so_far = pd.concat(parts)
            trial.report(float(sharpe_from_returns(pnl_so_far.values)), step=i)
            if trial.should_prune():
                raise optuna.TrialPruned()
    if not parts:
        return float("nan")
    # quarter-boundary earn bars overlap the next fold by the 2-bar lag: sum
    # per calendar day so the Sharpe sees one observation per bar
    pnl = pd.concat(parts).groupby(level=0).sum().sort_index()
    return float(sharpe_from_returns(pnl.values))


def tune_stock(secid: str, X: pd.DataFrame, ret: pd.Series,
               windows: list[Window], cfg: TSAlphaConfig) -> dict:
    """Per-stock Optuna study. Returns {'params':..., 'value':..., 'n_folds':...}
    or {'fallback_pooled': True} when the stock lacks FIT history."""
    fwd = ret.shift(-2)
    n_folds = sum(
        int((fwd.reindex(w.train_dates).notna()
             & X.reindex(w.train_dates).notna().any(axis=1)).sum())
        >= cfg.min_train_bars for w in windows)
    if n_folds < cfg.min_tune_folds:
        return {"secid": secid, "fallback_pooled": True, "n_folds": int(n_folds)}

    sampler = optuna.samplers.TPESampler(seed=cfg.seed)
    pruner = optuna.pruners.MedianPruner(n_startup_trials=8, n_warmup_steps=4)
    study = optuna.create_study(direction="maximize", sampler=sampler, pruner=pruner)

    def objective(trial: optuna.Trial) -> float:
        params = _sample_params(trial)
        val = _objective_pnl(X, fwd, ret, windows, params, cfg, trial)
        if not np.isfinite(val):
            raise optuna.TrialPruned()
        return val

    study.optimize(objective, n_trials=cfg.n_trials, show_progress_bar=False)
    done = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
    if not done:
        return {"secid": secid, "fallback_pooled": True, "n_folds": int(n_folds),
                "reason": "no complete trials"}
    return {"secid": secid, "fallback_pooled": False, "n_folds": int(n_folds),
            "value": float(study.best_value), "params": dict(study.best_params)}


def tune_pooled(features: dict[str, pd.DataFrame], ret_wide: pd.DataFrame,
                windows: list[Window], cfg: TSAlphaConfig,
                secids: list[str]) -> dict:
    """One study for the pooled model: folds concatenate all stocks' pnl."""
    frames = {sid: stock_frame(features, sid) for sid in secids}
    fwd_wide = ret_wide.shift(-2)
    sampler = optuna.samplers.TPESampler(seed=cfg.seed)
    pruner = optuna.pruners.MedianPruner(n_startup_trials=8, n_warmup_steps=4)
    study = optuna.create_study(direction="maximize", sampler=sampler, pruner=pruner)

    from .signals import walkforward_pooled

    def objective(trial: optuna.Trial) -> float:
        params = _sample_params(trial)
        per_stock = walkforward_pooled(features, ret_wide, windows, params,
                                       cfg, secids)
        parts = []
        for sid, sig_df in per_stock.items():
            if sig_df.empty:
                continue
            s = sig_df["s"].reindex(ret_wide.index).fillna(0.0)
            pnl = mode_a_stream(s, ret_wide[sid], cfg.fee)
            start = min(w.trade_dates[0] for w in windows)
            parts.append(pnl[(pnl.index >= start) & (pnl.index <= TRAIN_END)])
        if not parts:
            raise optuna.TrialPruned()
        pnl = pd.concat(parts, axis=1).mean(axis=1).sort_index()
        val = float(sharpe_from_returns(pnl.values))
        if not np.isfinite(val):
            raise optuna.TrialPruned()
        return val

    study.optimize(objective, n_trials=cfg.n_trials, show_progress_bar=False)
    done = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
    if not done:
        raise RuntimeError("pooled tuning produced no complete trials")
    return {"fallback_pooled": False, "value": float(study.best_value),
            "params": dict(study.best_params)}


def save_params(out_dir: Path, secid: str, result: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"params_{secid}.json").write_text(
        json.dumps(result, indent=1, ensure_ascii=False))


def load_params(out_dir: Path, secid: str, pooled: dict) -> dict:
    p = out_dir / f"params_{secid}.json"
    if p.exists():
        rec = json.loads(p.read_text())
        if not rec.get("fallback_pooled") and "params" in rec:
            return rec["params"]
    return pooled["params"]
