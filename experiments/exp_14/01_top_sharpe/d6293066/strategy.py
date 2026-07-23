from __future__ import annotations

import numpy as np
import pandas as pd

from helper import EMA, RANK, ZSCORE, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract necessary price and volume metrics from the panel
    px = panel["adj_close"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # 2. Compute a highly stable 90-day base trend anchor and its gap
    # Long windows capture institutional consensus rather than retail noise
    trend_anchor = TS_MEAN(px, 90)
    gap = (px / trend_anchor.where(trend_anchor > 0)) - 1.0
    
    # 3. Calculate a robust 42-day high-low Parkinson-like volatility proxy
    # This is used as a denominator to scale overnight gaps safely
    hl_ratio = hi / lo.where(lo > 0)
    log_range = np.log(hl_ratio.where(hl_ratio > 0))
    vol_proxy = TS_MEAN(log_range, 42)
    
    # 4. Integrate overnight return scaled through a safe volatility floor to prevent division-by-zero spikes
    prev_close = SHIFT(px, 1)
    overnight_gap = (open_p - prev_close) / prev_close.where(prev_close > 0)
    # Clip volatility to avoid dividing by tiny fractions
    safe_vol = vol_proxy.clip(lower=0.01)
    overnight_signal = overnight_gap / safe_vol
    
    # 5. Calculate intraday institutional buying pressure via close-to-VWAP deviation
    vwap_pressure = close / vwap.where(vwap > 0) - 1.0
    
    # 6. Apply rank-based intersection to prevent scaling bias and outlier distortion
    # We map each signal into a robust scale-free ranking format first
    rank_trend = RANK(gap)
    rank_overnight = RANK(overnight_signal)
    rank_vwap = RANK(vwap_pressure)
    
    # Combined raw signal balances mid-term trend with short-term liquidity cues
    combined_raw_signal = rank_trend + rank_overnight + rank_vwap
    
    # 7. Apply a slow 45-day EMA filter on the raw signal to dramatically lower turnover
    # Smoothing BEFORE the final ranking preserves crucial time-series properties and limits churn
    smoothed_raw = EMA(combined_raw, 45) if 'combined_raw' in locals() else EMA(combined_raw_signal, 45)
    
    # 8. Return final cross-sectional rankings
    # Top 5% names represent low-risk, high-pressure, solid-trend opportunities
    return RANK(smoothed_raw)