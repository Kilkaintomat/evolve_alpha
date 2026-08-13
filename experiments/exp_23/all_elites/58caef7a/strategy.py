from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Structural liquidity: Corwin-Schultz spread proxy (from high/low)
    # Uses rolling high/low ratios to estimate bid-ask spread
    hl_ratio = np.log(high / low)**2
    cs_spread = EMA(hl_ratio, 20)
    
    # 2. Institutional pressure: VWAP imbalance smoothed
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 3. Trend Consistency: SLOPE_T captures smoother, more reliable trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    slope_trend = SLOPE_T(resid_ret, 120)
    
    # 4. Regime-aware gating: Volatility proxy from Parkinson measure
    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_proxy = EMA(parkinson, 60)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
    
    # 5. Combine signals: slope_trend (persistence) - microstructure frictions
    # CS_spread is used as a penalty for illiquidity
    raw_signal = (slope_trend - 0.2 * price_imbalance) / (RANK(cs_spread) + 0.5)
    
    # 6. Apply regime gate and additional EMA smoothing for turnover reduction
    # EMA smoothing (halflife 10) ensures the factor doesn't flip too rapidly
    smoothed_signal = EMA(raw_signal * regime_gate, 10)
    
    # 7. Final cross-sectional normalization
    return ZSCORE(smoothed_signal)