from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, RANK, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)
    
    # 1. Abnormal Volume: Captures liquidity flow without secular volume growth bias
    # Using 60d mean for stability in volume normalization
    v_smooth = TS_MEAN(v, 60)
    abnormal_vol = v / (v_smooth + 1e-9)
    
    # 2. Price Dynamics: Momentum and Overnight Gap
    # Returns capture intensity; Gap reflects institutional overnight positioning
    day_ret = (c / c_prev) - 1.0
    gap = (o / c_prev) - 1.0
    
    # 3. Lead-Lag mechanism: Correlation with lagged market returns
    # Captures informational diffusion delay
    lag_corr = TS_CORR(ret, mkt_ret.shift(1), 30)
    
    # 4. Multidimensional Signal Assembly
    # Interaction term: Momentum/Gap weighted by volume to prioritize high-conviction moves
    # Added lead-lag component to diversify signal sources
    base_signal = (day_ret * abnormal_vol) + (gap * 0.5) + (lag_corr * 0.2)
    
    # 5. Smoothing and Stability: Increase EMA to 30 to lower turnover
    # Balances responsiveness with objective to keep turnover below threshold
    smoothed_signal = EMA(base_signal, 30)
    
    # 6. Final Ranking: Generate cross-sectional stable factor
    # ZSCORE improves robustness against outliers
    return ZSCORE(smoothed_signal)