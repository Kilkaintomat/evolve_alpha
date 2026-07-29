"""LightGBM ternary classifier wrapper: fit per window, score to magnitude m.

m = p_up - p_down in [-1, 1] is the paper's direction+magnitude readout; the
signal thresholding lives in signals.py. Determinism: fixed seed,
deterministic=True, force_row_wise=True, num_threads=1.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import lightgbm as lgb

CLASSES = (-1.0, 0.0, 1.0)          # label order -> class index 0/1/2
MAX_ROUNDS = 400
EARLY_STOP = 50


def hp_space(trial) -> dict:
    """Optuna search space (model part; band_q/q_sig are sampled by the caller)."""
    return {
        "num_leaves": trial.suggest_int("num_leaves", 3, 15),
        "min_data_in_leaf": trial.suggest_int("min_data_in_leaf", 20, 80),
        "learning_rate": trial.suggest_float("learning_rate", 0.03, 0.2, log=True),
        "feature_fraction": trial.suggest_float("feature_fraction", 0.3, 0.8),
        "lambda_l2": trial.suggest_float("lambda_l2", 1e-3, 30.0, log=True),
    }


def _base_params(params: dict, seed: int) -> dict:
    out = {
        "objective": "multiclass",
        "num_class": 3,
        "metric": "multi_logloss",
        "verbosity": -1,
        "num_threads": 1,
        "seed": seed,
        "deterministic": True,
        "force_row_wise": True,
        "feature_pre_filter": False,
    }
    out.update({k: v for k, v in params.items()
                if k not in ("band_q", "q_sig")})
    return out


def _encode(y: pd.Series) -> np.ndarray:
    return (y.values + 1.0).astype(int)          # -1/0/1 -> 0/1/2


def _balanced_weights(y_enc: np.ndarray) -> np.ndarray:
    counts = np.bincount(y_enc, minlength=3).astype(float)
    w = np.where(counts > 0, len(y_enc) / (3.0 * np.maximum(counts, 1.0)), 0.0)
    return w[y_enc]


def fit_window(X_tr: pd.DataFrame, y_tr: pd.Series,
               X_val: pd.DataFrame, y_val: pd.Series,
               params: dict, *, seed: int) -> lgb.Booster | None:
    """Train with early stopping on the inner-val fold; None if degenerate."""
    if len(X_tr) == 0 or y_tr.nunique() < 3:
        return None
    y_tr_enc = _encode(y_tr)
    dtrain = lgb.Dataset(X_tr.values, label=y_tr_enc,
                         weight=_balanced_weights(y_tr_enc),
                         free_raw_data=True)
    valid_ok = len(X_val) >= 10 and y_val.nunique() >= 2
    callbacks = [lgb.log_evaluation(0)]
    valid_sets = []
    if valid_ok:
        y_val_enc = _encode(y_val)
        valid_sets = [lgb.Dataset(X_val.values, label=y_val_enc,
                                  weight=_balanced_weights(y_val_enc),
                                  reference=dtrain)]
        callbacks.append(lgb.early_stopping(EARLY_STOP, verbose=False))
    return lgb.train(_base_params(params, seed), dtrain,
                     num_boost_round=MAX_ROUNDS,
                     valid_sets=valid_sets or None,
                     callbacks=callbacks)


def score(booster: lgb.Booster | None, X: pd.DataFrame) -> pd.Series:
    """Magnitude m = p_up - p_down; NaN where the row has no features at all."""
    if booster is None or len(X) == 0:
        return pd.Series(np.nan, index=X.index)
    proba = booster.predict(X.values, num_iteration=booster.best_iteration or None)
    m = pd.Series(proba[:, 2] - proba[:, 0], index=X.index)
    m[X.isna().all(axis=1)] = np.nan
    return m
