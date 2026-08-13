from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')  # Structural dividend yield

    # 1. Microstructure: VWAP-close divergence, conditioned by abnormal volume
    # Volume-conditioned divergence isolates liquidity pressure with institutional conviction
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    rel_vol = volume / volume.rolling(60).median()
    micro_signal = vwap_divergence * rel_vol

    # 2. Volatility Proxy: Parkinson range volatility smoothed to 120 days
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 120)

    # 3. Residual Momentum: Isolate idiosyncratic component from market beta
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 4. Seasonal interaction: Use dividend yield as a slow, structural anchor
    # Replacing volatile lead-lag with dividend yield to improve turnover and stability
    seasonal_signal = div_yield

    # 5. Integrate signals with decay-weighted momentum
    # 120-day decay window balances trend capture with turnover constraint
    momentum = DECAYLINEAR(resid_ret + 0.5 * seasonal_signal, 120)
    raw_signal = momentum - 0.5 * micro_signal

    # 6. Median-based Regime Filter: Damps signal strength during high macro volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adjustment = 1.0 / (fx_vol.rolling(60).median() + 1e-6)

    # 7. Final Normalization: Scale by volatility proxy and ZSCORE
    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adjustment
    
    # Return rank for stable cross-sectional ordering
    return RANK(ZSCORE(scaled_signal))