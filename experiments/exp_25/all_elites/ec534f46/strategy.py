from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary fields: price, vwap, and turnover/value for liquidity metrics
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate raw price pressure: deviation from VWAP represents liquidity imbalance
    # Using 1e-9 to prevent division by zero in price normalization
    price_pressure = (c - vwap) / (c + 1e-9)
    
    # Incorporate liquidity conviction using abnormal turnover (current vs 60-day average)
    # This weights the price pressure signal by volume participation (conviction)
    avg_turnover = TS_MEAN(turnover, 60)
    conviction_weight = turnover / (avg_turnover + 1e-9)
    weighted_pressure = price_pressure * conviction_weight
    
    # Capture market-regime responsiveness with 3-day lagged market interaction
    # This adapts the microstructure signal to broader market momentum flows
    lagged_mkt = mkt_ret.shift(3).rolling(5).mean()
    alpha_signal = weighted_pressure * lagged_mkt
    
    # Dual-decay mechanism to balance signal speed and regime persistence
    # Fast signal (5-day) for alpha-capture, slow (60-day) for trend stability
    fast_signal = DECAYLINEAR(alpha_signal, 5)
    slow_signal = DECAYLINEAR(alpha_signal, 60)
    blended_alpha = (fast_signal * 0.3) + (slow_signal * 0.7)
    
    # Return the cross-sectional rank of the blended signal
    # RANK is robust to distribution outliers and facilitates equal-weighted long-only book construction
    return RANK(blended_alpha)