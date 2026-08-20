from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data components
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    
    # 2. Path-Quality: Parkinson range volatility log-squared range
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    # Add a short-term vol-of-vol component: rolling std of Parkinson range (10 bars) to capture regime switches
    vol_shock = parkinson.rolling(10).std()
    vol_proxy = DECAYLINEAR(parkinson, 120) + 0.5 * vol_shock
    
    # 3. Residual Momentum: Use longer 360-day decay to drive persistent momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)

    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)

    # 5. Integrate signal components
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Normalize by volatility proxy
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Smooth Liquidity Filter: Use sigmoid on Amihud to avoid binary thresholding
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
    # Sigmoid function maps liquidity to (0, 1) range to smoothly transition weight
    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
    
    final_signal = scaled_signal * liq_filter

    # 8. Final cross-sectional normalization for a stable ranking
    return ZSCORE(final_signal)