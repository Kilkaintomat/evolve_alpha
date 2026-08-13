from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price Pressure Imbalance: Measures deviation from VWAP
    # Use RANK(val) to weight by liquidity to reduce noise from illiquid symbols
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Path-Quality: Parkinson range vol component for risk normalization
    # Using a 60-bar window provides a more stable volatility proxy than 20-bar
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 3. Residual Momentum: Use a 180-bar decay window to reduce turnover
    # Increased window length stabilizes the signal at the cost of slight lag
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 4. Macro-Regime Filter: FX volatility constraint
    # Using 60-day window for smoother volatility estimation
    fx_ret = (usdrub / usdrub.shift(1) - 1.0)
    fx_vol = fx_ret.rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Integration: Combine momentum and price-imbalance
    # Reduced the weighting of short-term pressure signals in favor of long-term trend
    raw_signal = (momentum - 0.1 * price_imbalance) * regime_adj
    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)

    # 6. Smooth Liquidity Filter: Rank-based liquidity ensures stable coverage
    # Replaced aggressive logistic gate with RANK to ensure consistent universe size
    liq_filter = RANK(val.rolling(60).median())
    
    final_signal = scaled_signal * liq_filter

    # ZSCORE provides the standard cross-sectional ranking required
    return ZSCORE(final_signal)