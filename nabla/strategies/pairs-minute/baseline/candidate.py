"""Predeclared candle parent: baseline; no performance-based selection."""
import numpy as np
from alpha_pairs_candles.callbacks import run_strategy_on_partition


def tune(trial, df, macro):
    lookback = trial.suggest_categorical("lookback", [60])
    c_out = trial.suggest_categorical("c_out", [x / 10 for x in range(2, 14)])
    c_in = trial.suggest_categorical("c_in", [x / 10 for x in range(3, 18)])
    return {"lookback": lookback, "c_out": c_out, "c_in": c_in, "admissible": c_in > c_out}


def apply(df, macro, params):
    ratio = df["ratio"].to_numpy()
    center = df["avg_ratio"].to_numpy().copy()
    estimate = None
    for i in range(len(ratio)):
        if np.isfinite(ratio[i]):
            estimate = ratio[i] if estimate is None else estimate + (2 / 21) * (ratio[i] - estimate)
            center[i] = (1 - 0) * center[i] + 0 * estimate
    std = df["std_ratio"].to_numpy()
    valid = np.isfinite(ratio) & np.isfinite(center) & (std > 0)
    ci, co = params["c_in"], params["c_out"]
    codes = np.zeros(len(ratio), dtype=np.int8)
    codes[valid & (center + ci * std <= ratio)] = 2
    codes[valid & (center + co * std < ratio) & (ratio < center + ci * std)] = 1
    codes[valid & (center - co * std <= ratio) & (ratio <= center + co * std)] = 0
    codes[valid & (center - ci * std < ratio) & (ratio < center - co * std)] = -1
    codes[valid & (ratio <= center - ci * std)] = -2
    return codes * 1


def entrypoint():
    return run_strategy_on_partition(tune_fn=tune, apply_fn=apply,
        defaults={"lookback": 60, "c_out": 0.7, "c_in": 1.0})
