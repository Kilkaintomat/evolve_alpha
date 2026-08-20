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

    # 1. Volume-Weighted Price Pressure Imbalance (Institutional flow proxy)
    # Captures short-term price deviations against institutional execution baseline
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Path-Quality: Parkinson range with regime-switching volatility component
    # Measures intraday price noise to identify high-quality trend periods
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_shock = parkinson.rolling(10).std()
    vol_proxy = DECAYLINEAR(parkinson, 60) + 0.5 * vol_shock
    
    # 3. Residual Momentum: Stable structural momentum with reduced lag
    # 120-day window balances persistence with responsiveness to recent shifts
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Macro-Regime Filter: FX volatility constraint with 20-day fast window
    # Captures intraday/daily volatility regimes to avoid signal inversion
    fx_ret = (usdrub / usdrub.shift(1) - 1.0)
    fx_vol = fx_ret.rolling(20).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Integration: Combine momentum with volume-imbalance
    # RANK(vol_proxy) eliminates regime-dependent amplitude noise across the cross-section
    raw_signal = (momentum - 0.2 * price_imbalance) * regime_adj
    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)

    # 6. Smooth Liquidity Filter: Amihud impact measure
    # Prevents binary threshold churn through a sigmoidal liquidity-risk decay
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
    
    final_signal = scaled_signal * liq_filter

    # 7. Final cross-sectional normalization provides stable, rank-ordered output
    return ZSCORE(final_signal)