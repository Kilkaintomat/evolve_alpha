from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # Measures potential mean-reversion from daily volume-weighted price
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal Volume Measure
    # Filters price pressure by identifying high-conviction institutional flow
    # Using 60-bar EMA for normalization to ensure past-only availability
    rel_vol = vol / (EMA(vol, 60) + 1e-9)
    
    # 3. Structural Regime Filter
    # Replacing noisy short-term market interaction with a 126-bar trend signal
    # This provides a more stable, macro-conditioned directional bias
    mkt_trend = EMA(mkt_ret, 126)
    macro_bias = np.sign(mkt_trend)
    
    # Combined signal targeting microstructure edges within the prevailing regime
    alpha_signal = price_pressure * rel_vol * macro_bias

    # 4. Dual-Decay Smoothing Mechanism
    # Shifting weights to 0.1/0.9 to prioritize the 80-bar stability component
    # This forces higher rank autocorrelation to reduce signal churn/turnover costs
    fast_signal = DECAYLINEAR(alpha_signal, 5)
    slow_signal = DECAYLINEAR(alpha_signal, 80)
    combined_signal = 0.1 * fast_signal + 0.9 * slow_signal

    # 5. Final Cross-Sectional Ranking
    # Rank-based output provides robust cross-sectional ordering for the long-only book
    return RANK(combined_signal)