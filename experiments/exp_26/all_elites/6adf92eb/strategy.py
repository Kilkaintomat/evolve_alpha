from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vector operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Volume-Weighted Overnight Gap: captures conviction behind price gaps
    # Dividing by mean volume filters out low-conviction noise
    vol_mean = TS_MEAN(volume, 20)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (volume / (vol_mean + 1e-6))
    # Increased window to 30 to reduce churn and improve persistence
    gap_signal = EMA(gap_conviction, 30)
    
    # 2. Intraday Price Pressure: captures intraday mean reversion
    # Divergence from VWAP is a reliable signal for short-term reversals
    price_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Microstructure friction estimator (Corwin-Schultz variant)
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    clip_val = spread.rolling(60).quantile(0.9)
    illiquidity_proxy = spread.clip(0, clip_val)
    
    # 4. Multiplicative interaction + volatility scaling
    # Combine gap, reversal, and liquidity; scale inversely by volatility to stabilize Sharpe
    raw_signal = (gap_signal + 0.5 * price_pressure) * illiquidity_proxy
    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-9)
    final_signal = raw_signal * vol_scaler
    
    # 5. Final ZSCORE and ranking for cross-sectional stability
    # Ensures the factor is standard and comparable across market regimes
    return ZSCORE(final_signal)