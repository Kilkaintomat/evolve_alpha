from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, CORR, RANK, REGBETA, TS_STD, DECAYLINEAR, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data for cross-sectional processing
    # Use adj_close for returns to account for corporate actions
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Volume-Price divergence (Close vs VWAP)
    # Captures intraday price pressure and liquidity-driven momentum drift
    price_pressure = (c / vwap) - 1.0
    conviction = CORR(price_pressure, v, 20) # Shortened to 20 for faster signal adaptation
    raw_signal = price_pressure * conviction
    
    # 2. Trend Quality Filter: Use RSQUARE_T against time to isolate persistent trends
    # This suppresses noisy path behavior which hurts Martin ratio performance
    trend_quality = RSQUARE_T(c, 60)
    
    # 3. Liquidity Scaling: Use 21-day rolling median Amihud to capture transient illiquidity spikes
    amihud = (ret.abs() / (val + 1e-9)).rolling(21).median()
    liq_factor = 1.0 / (1.0 + 5.0 * amihud.clip(0, 1e-2))
    
    # 4. Alpha Composition: Combine microstructure pressure with trend quality and liquidity
    conditioned_signal = raw_signal * trend_quality * liq_factor
    
    # 5. Decay-Linear Smoothing: Reduce signal churn with a 60-day window
    # Shorter window (60 vs 252) improves responsiveness to recent alpha decay (1.5-36 bars)
    smoothed_signal = DECAYLINEAR(conditioned_signal, 60)
    
    # 6. Beta-neutralization: Remove systemic market exposure
    # Using 60-day REGBETA for stable regime-aware neutralization
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 7. Final Normalization: Use ZSCORE and tanh to suppress outliers
    # Tanh bounds the Z-scores to [-1, 1], limiting the influence of extreme signals
    final_signal = np.tanh(ZSCORE(neutral_signal))

    # Return final cross-sectional rank for B2 projection
    return RANK(final_signal)