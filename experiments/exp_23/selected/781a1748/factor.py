from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-close divergence
    # Captures liquidity exhaustion relative to the volume-weighted average conviction
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0

    # 2. Volatility Proxy: Parkinson range volatility (ln(H/L)^2)
    # Provides a more robust intraday volatility estimate than return standard deviation
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 30) # Increased window to 30 to reduce noise

    # 3. Residual Momentum: Isolate idiosyncratic component from market beta
    # Using a 60-day rolling window to capture responsive regime-specific beta
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 4. Lead-lag interaction: Incorporate market-indexed lead effect
    # Captures systematic underreaction to previous day's market performance
    lead_lag = resid_ret * mkt.shift(1)

    # 5. Integrate signals with decay-weighted momentum
    # Combine microstructure and lagged residual momentum for persistence
    momentum = DECAYLINEAR(resid_ret + 0.5 * lead_lag, 50) # Longer decay to dampen churn
    raw_signal = momentum - 0.5 * vwap_divergence

    # 6. Regime Filter: Inverse volatility scaling from USDRUB
    # Dampens the signal when currency risk increases, improving performance consistency
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(20).std()
    regime_adjustment = 1.0 / (fx_vol + 1e-6)

    # 7. Final Normalization
    # Scale by volatility proxy and apply regime filter, then ZSCORE for rank-stability
    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adjustment
    
    return ZSCORE(scaled_signal)