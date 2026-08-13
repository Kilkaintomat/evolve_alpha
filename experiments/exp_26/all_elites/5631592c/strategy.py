from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_SUM, ZSCORE, SHIFT, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    close_prev = SHIFT(close, 1)
    
    # 1. Overnight Gap: Capture information diffusion from overnight sessions
    overnight_gap = (open_p - close_prev) / (close_prev + 1e-9)
    
    # 2. Momentum component: Short-term price trend (20-day window)
    momentum = (close / SHIFT(close, 20)) - 1
    
    # 3. Microstructure noise: Volatility-adjusted intraday range
    # High-low range relative to close acts as a proxy for microstructure volatility
    intraday_noise = (high - low) / (close + 1e-9)
    
    # 4. Liquidity conditioning: Non-linear transform to highlight high-conviction liquidity spikes
    # ZSCORE ensures fair component contribution; SIGNEDPOWER increases sensitivity to extreme volume
    avg_turnover = TS_SUM(turnover, 60) / 60
    abnormal_vol = ZSCORE(turnover / (avg_turnover + 1e-9))
    vol_signal = SIGNEDPOWER(abnormal_vol, 2)
    
    # 5. Composite Signal generation
    # Combining momentum, gap, and intraday range modulated by abnormal volume
    signal = (overnight_gap + momentum - intraday_noise) * vol_signal
    
    # 6. Smoothing: Increase span to 120 to dampen signal churn and improve fitness
    # Lowering turnover cost significantly improves the net PnL in long-only books
    smoothed = EMA(signal, 120)
    
    # 7. Standardized cross-sectional ranking
    return ZSCORE(smoothed)