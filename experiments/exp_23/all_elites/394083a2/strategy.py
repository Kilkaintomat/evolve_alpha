from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional pressure component - relative price-VWAP divergence
    # Using RANK on value turns this into a stable liquidity-weighted flow signal
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)

    # 2. Adaptive Parkinson range for dynamic volatility capture
    # Use EMA to smooth volatility and reduce signal flickering in low-liquidity bars
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = EMA(parkinson, 60)

    # 3. Residual Momentum with 120-day decay
    # 120d is better aligned with observed information decay compared to 360d
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Market Lead-Lag Effect - expanded window to stabilize signal
    # Captures stock reaction to lagged market moves, diversifying against residual momentum
    mkt_lag = mkt.shift(1)
    lead_lag = REGBETA(ret, mkt_lag, 60) 

    # 5. Amihud Liquidity Shock
    # Use RANK to prevent extreme microstructure outliers from distorting the cross-section
    amihud = (ret.abs() / (val + 1e-6))
    amihud_shock = RANK(amihud.rolling(60).median())

    # 6. Combined signal with liquidity and lead-lag adjustments
    # Using cross-sectional ranks for components reduces reliance on arbitrary fixed scalars
    raw_signal = (momentum - 0.2 * RANK(price_imbalance)) * (1.0 + 0.5 * lead_lag)
    
    # 7. Volatility normalization using rank-based scaling to handle regime shifts
    # Scaling by rank of volatility penalizes high-volatility names without regime-dependent bias
    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)

    # 8. Final cross-sectional normalization for stable live execution
    return RANK(scaled_signal) - amihud_shock