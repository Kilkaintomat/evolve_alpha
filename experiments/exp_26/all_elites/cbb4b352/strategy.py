from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_SUM, ZSCORE, SHIFT, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    close_prev = SHIFT(close, 1)
    
    # 1. Microstructure Alpha: Volatility-adjusted liquidity signal
    # Captured as the ratio of absolute returns to volume, identifying liquidity friction
    # We use SIGNEDPOWER to amplify high-conviction liquidity shocks
    illiquidity = (ret.abs() / (turnover + 1e-9)).rolling(60).median()
    micro_signal = ZSCORE(SIGNEDPOWER(illiquidity, 0.5))
    
    # 2. Macro-conditioned Overnight Gap
    # Conditioned on USDRUB trends to filter regime-specific information leakage
    usdrub_trend = (usdrub / SHIFT(usdrub, 20)) - 1
    overnight_gap = (open_p - close_prev) / (close_prev + 1e-9)
    gap_signal = overnight_gap * np.sign(usdrub_trend)

    # 3. Momentum component: Short-term price trend
    momentum = (close / SHIFT(close, 22)) - 1
    
    # 4. Integrate components into a volume-conditioned alpha mechanism
    # Combining microstructure friction, macro-gaps, and momentum
    avg_turnover = TS_SUM(turnover, 60) / 60
    abnormal_vol = SIGNEDPOWER(ZSCORE(turnover / (avg_turnover + 1e-9)), 2)
    
    # Alpha factor construction
    signal = (0.3 * micro_signal + 0.3 * ZSCORE(gap_signal) + 0.4 * ZSCORE(momentum)) * abnormal_vol
    
    # 5. Smoothing: Increased span to 120 to dampen signal churn and improve persistence
    # This aligns with the strategy mutation requirement to reduce turnover_reg
    smoothed = EMA(signal, 120)
    
    # 6. Return standardized cross-sectional ranking
    return ZSCORE(smoothed)