from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, SIGNEDPOWER, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract cross-sectional data
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Institutional Pressure: Z-scored VWAP divergence to capture relative intensity
    # Using ZSCORE ensures the signal is not dominated by idiosyncratic price spikes
    vwap_divergence = ZSCORE((close / (vwap + 1e-6)) - 1.0)
    
    # 2. Path-Quality: Parkinson range vol to isolate idiosyncratic noise
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = EMA(parkinson, 120)
    
    # 3. Structural Momentum: Residual component with sign-consistency check
    # Filter momentum for regime-persistence to improve conviction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)
    momentum_consistency = (momentum.rolling(10).mean() > 0).astype(float) * 2 - 1
    stable_momentum = momentum * momentum_consistency

    # 4. Macro-tilt: Brent trend for regime modulation
    # Longer-term trend (252) provides a smoother regime prior
    brent = panel['brent'].unstack('secid')
    brent_trend = (brent / brent.shift(252) - 1.0)
    regime_adj = (1.0 + brent_trend)

    # 5. Liquidity Filter: Rank-based threshold mask
    # Abstain from the least liquid 30% to improve book stability and reduce slippage
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_filter = (RANK(amihud) < 0.7).astype(float)
    
    # 6. Integration: Combine components
    # Use non-linear weighting to prioritize stable trends over microstructure noise
    raw_signal = (stable_momentum - 0.1 * vwap_divergence) * regime_adj
    
    # 7. Scaled Output: Apply scaling and ZSCORE
    # Final signal normalization ensures cross-sectional compatibility
    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
    return ZSCORE(scaled_signal)