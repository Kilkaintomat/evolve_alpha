from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, TS_MEAN, TS_STD, DELTA, TS_CORR, EMA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract adjusted metrics to avoid split/dividend inconsistency
    adj_close = panel["adj_close"].unstack("secid")          # Split-adjusted close prices
    high = panel["high"].unstack("secid")                    # Raw daily high
    low = panel["low"].unstack("secid")                      # Raw daily low
    ret = panel["ret"].unstack("secid")                      # Daily asset total returns
    turn = panel["turnover"].unstack("secid").fillna(0.0)      # Daily turnover ratio

    # Log transformed price path to avoid scale drift
    log_close = LOG(adj_close.replace(0.0, np.nan))

    # 2. Volume-Price agreement component (Medium term: 40-day correlation)
    # Measures if price moves are supported by turnover expansions
    vol_price_corr = TS_CORR(ret, turn, 40).fillna(0.0)

    # 3. Scale-Invariant Path Quality Component on log prices
    # Compares current log price against its rolling 80-bar mean normalized by log volatility
    slow_ma = TS_MEAN(log_close, 80)
    slow_vol = TS_STD(log_close, 80)
    path_quality = (log_close - slow_ma) / (slow_vol + 1e-8)

    # 4. Parkinson-based Microstructure Reversal Anchor
    # Captures short-term overextension relative to intraday high-low range volatility
    # high/low ratio is scale-invariant and captures intraday noise better than daily close std
    range_vol = TS_MEAN(LOG(high.replace(0.0, np.nan) / low.replace(0.0, np.nan)), 5).fillna(1e-4)
    reversal_anchor = DELTA(adj_close, 5) / (adj_close * range_vol + 1e-8)

    # 5. Combine Trend with Entry Timing via additive Z-scores
    # We add the scale-robust path quality trend to the inverse of the range-vol reversal
    raw_trend_timing = ZSCORE(path_quality) - ZSCORE(reversal_anchor)

    # 6. Additive Interaction of Trend & Volume-Price Correlation
    conditioned_signal = ZSCORE(raw_trend_timing) + ZSCORE(vol_price_corr)

    # 7. Double Smoothing (RANK -> EMA) to minimize turnover costs
    # Generates slow rankings (rank autocorr >= 0.9) to keep turnover extremely low
    factor_rank = RANK(conditioned_signal)
    smooth_factor = EMA(factor_rank, 45)

    return RANK(smooth_factor)