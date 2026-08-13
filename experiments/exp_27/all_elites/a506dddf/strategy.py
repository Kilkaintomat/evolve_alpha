from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and range indicators for microstructure analysis
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: Combined Parkinson Range Volatility (Multi-scale)
    # Normalizing with both long-term (20) and short-term (5) range to detect sudden spikes in turbulence
    log_range_sq = (np.log(hi / lo).clip(lower=1e-6) ** 2) / (4 * np.log(2))
    parkinson_vol = (TS_MEAN(log_range_sq, 20).pow(0.5) + TS_MEAN(log_range_sq, 5).pow(0.5)) / 2
    
    # 2. Institutional liquidity: Amihud-style ratio (price impact)
    # Uses absolute return divided by dollar volume to capture price sensitivity to liquidity
    amihud = np.abs(c.pct_change()) / (val + 1e-6)
    
    # 3. VWAP pressure: Capture institutional demand imbalance, scaled by liquidity intensity
    # Dividing by Amihud to punish names where liquidity is cheap but volume is low
    pressure = (c / vw - 1) / (amihud + 1e-9)
    
    # 4. Trend signal: Normalized by multi-scale Parkinson volatility
    # Keeps trend measurement consistent across high/low volatility regimes
    trend_signal = (c / c.shift(20) - 1) / (parkinson_vol + 1e-6)
    
    # 5. Multiplicative interaction: Non-linear kernel to isolate regime sensitivity
    raw_interact = np.sign(pressure) * (np.abs(pressure) ** 0.5) * trend_signal
    
    # 6. Smoothing: Reduced window to 30 bars to increase responsiveness
    # Aligns with institutional holding periods while reducing the turnover regularizer
    smoothed = DECAYLINEAR(raw_interact, 30)
    
    # 7. Final Rank ensures cross-sectional stability for beta-neutral projection
    # Consistent ZSCORE(RANK) output guarantees the 50-name universe remains well-ordered
    return ZSCORE(RANK(smoothed))