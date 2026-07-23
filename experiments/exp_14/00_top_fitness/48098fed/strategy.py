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
    volume = panel["volume"].unstack("secid")
    
    # 2. Compute a highly stable 90-day base trend anchor
    # Captured as a ratio of close over its long-term average
    trend_anchor = TS_MEAN(px, 90)
    gap = (px / trend_anchor.where(trend_anchor > 0)) - 1.0
    
    # 3. Calculate a robust 42-day high-low Parkinson-like volatility proxy
    hl_ratio = hi / lo.where(lo > 0)
    log_range = np.log(hl_ratio.where(hl_ratio > 0))
    vol_proxy = TS_MEAN(log_range, 42)
    
    # 4. Integrate overnight returns scaled through the volatility proxy to prevent spikes
    prev_close = SHIFT(px, 1)
    overnight_gap = (open_p - prev_close) / prev_close.where(prev_close > 0)
    safe_vol = vol_proxy.clip(lower=0.01)
    overnight_signal = overnight_gap / safe_vol
    
    # 5. Calculate intraday institutional buying pressure via close-to-VWAP deviation,
    # conditioned by a volume surge ratio (10-day vs 63-day average volume)
    vwap_pressure = (close / vwap.where(vwap > 0)) - 1.0
    volume_surge = TS_MEAN(volume, 10) / TS_MEAN(volume, 63).where(TS_MEAN(volume, 63) > 0)
    volume_conditioned_pressure = vwap_pressure * volume_surge.clip(lower=0.1, upper=5.0)
    
    # 6. Apply rank-based conversion to avoid scale and outlier distortions
    rank_trend = RANK(gap)
    rank_overnight = RANK(overnight_signal)
    rank_vwap = RANK(volume_conditioned_pressure)
    
    # Combined signal balances mid-term trend with short-term liquidity cues
    combined_raw_signal = rank_trend + rank_overnight + rank_vwap
    
    # 7. Apply a slow 45-day EMA filter to dramatically lower turnover and transaction loss
    smoothed_raw = EMA(combined_raw_signal, 45)
    
    # 8. Return final cross-sectional rankings
    return RANK(smoothed_raw)