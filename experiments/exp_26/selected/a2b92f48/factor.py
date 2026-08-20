from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_SUM, EMA

# Helper to calculate Parkinson Volatility
def get_parkinson_vol(high, low, window=20):
    # Captures range-based risk over a 20d window to improve robustness against transient noise
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Captures mean reversion pressure
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Institutional Conviction: Liquidity-weighted trend
    # Using DECAYLINEAR(120) to increase persistence and lower turnover
    weighted_ret = ret * vol
    trend = DECAYLINEAR(weighted_ret, 120) / (DECAYLINEAR(vol, 120) + 1e-9)

    # 3. Overnight Gap Factor
    # Captures structural price discovery outside of main trading hours
    overnight_gap = np.log(open_px / close.shift(1).replace(0, np.nan))
    gap_signal = EMA(overnight_gap, 10)
    
    # 4. Cross-sectional Risk Scaling using ZSCORE of Parkinson Volatility
    # Standardizing risk prevents over-dampening and ensures consistent cross-sectional impact
    asset_risk = get_parkinson_vol(h, l, 20)
    risk_gate = -ZSCORE(asset_risk)
    
    # 5. Signal Synthesis: Combine components
    # Rebalanced weights based on hierarchy of microstructure/gap/trend
    raw_signal = -RANK(pressure) + 0.5 * RANK(trend) + 0.5 * RANK(gap_signal)
    
    # Apply risk gate
    final_signal = raw_signal + risk_gate
    
    # 6. Final Normalization
    # ZSCORE keeps the factor stable for B2 projection
    return ZSCORE(final_signal)