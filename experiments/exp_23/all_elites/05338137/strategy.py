from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz Spread Estimator (proxy for liquidity risk)
    # Uses high/low to estimate spread, more stable than raw range volatility
    log_hl = np.log(high) - np.log(low)
    spread_est = (np.sqrt(2) - 1) * np.sqrt(np.maximum(DECAYLINEAR(log_hl**2, 20), 1e-9))
    
    # 2. VWAP Divergence: Isolate institutional liquidity pressure
    # Use 252-day median volume for stable conviction baseline
    rel_vol = val / val.rolling(252).median()
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * rel_vol
    
    # 3. Residual Momentum: Isolate idiosyncratic component (250-bar persistence)
    # Increased decay window to 250 to reduce signal churn/turnover
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)
    
    # 4. Macro Tilt: Brent oil trend interaction as a structural, slow-moving regime proxy
    # Damps the factor during oil price regime shifts
    brent_trend = (brent / brent.shift(60) - 1.0)
    macro_tilt = np.sign(brent_trend)

    # 5. Core Integration: Blend momentum and microstructure
    # Using ZSCORE for each component to maintain cross-sectional balance before weighting
    raw_signal = ZSCORE(momentum) - 0.3 * ZSCORE(vwap_divergence)
    
    # 6. Risk scaling and final normalization
    # Scale by spread estimate to penalize highly illiquid names that might suffer from slippage
    scaled_signal = (raw_signal / (spread_est + 1e-6)) * macro_tilt
    
    # Return rank for stable cross-sectional ordering
    return RANK(ZSCORE(scaled_signal))