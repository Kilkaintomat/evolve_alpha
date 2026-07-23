from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series from the wide panel
    close = panel["adj_close"].unstack("secid")          # Split-adjusted close prices
    vwap = panel["vwap"].unstack("secid")                # Volume-weighted average price
    ret = panel["ret"].unstack("secid")                  # Daily returns
    turnover = panel["turnover"].unstack("secid")        # Daily turnover ratio
    val = panel["value"].unstack("secid")                # Ruble value traded
    
    # 2. Volume-Weighted Price Pressure (Close vs VWAP)
    # Positive value indicates buying pressure pushing the price above its daily volume-weighted average
    vwap_pressure = (close - vwap) / vwap.replace(0.0, np.nan)
    # Smooth this pressure over a slow horizon to filter out intra-day noise
    smooth_pressure = TS_MEAN(vwap_pressure, 40)
    
    # 3. Robust Amihud Illiquidity calculation
    # Smooth absolute returns relative to ruble volume over 63 bars
    abs_ret = ret.abs()
    amihud = TS_MEAN(abs_ret / val.replace(0.0, np.nan), 63)
    
    # 4. Volume-Price Interaction (Medium-to-slow horizon trend correlation)
    # Captures where price movements are validated by significant turnover shifts
    vol_price_corr = TS_CORR(ret, turnover, 63)
    
    # 5. Cross-Sectional Normalization & Interaction
    # We interact the volume-price correlation (trend agreement) and buying pressure with Amihud illiquidity.
    # High demand + high illiquidity leads to strong, slow upward price moves.
    # Using RANK on all components eliminates outlier distortion.
    norm_pressure = RANK(smooth_pressure)
    norm_corr = RANK(vol_price_corr)
    norm_amihud = RANK(amihud)
    
    # Combine components: Trend-volume agreement interacted with illiquidity and buying pressure
    combined_signal = (norm_pressure + norm_corr) * norm_amihud
    
    # 6. Double Smoothing to minimize turnover costs and capture the slow regime
    # Slow rankings (rank autocorr >= 0.9) keep signal_turnover_ann under ~10x
    factor_rank = RANK(combined_signal)
    smooth_factor = EMA(factor_rank, 40)
    
    # Final cross-sectional ranking
    return RANK(smooth_factor)