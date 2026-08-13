from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: VWAP divergence with institutional conviction filter
    # Using a 252-day median to improve stability of volume-conditioning
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    rel_vol = volume / volume.rolling(252).median()
    micro_signal = vwap_divergence * rel_vol

    # 2. Parkinson volatility for risk adjustment
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 252)

    # 3. Residual Momentum with Brent-oil macro modulation
    # Brent trend captures commodity dependency; extending decay to 250 to reduce churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    brent_trend = (brent / brent.shift(60)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 250) * (1.0 + 0.5 * RANK(brent_trend))

    # 4. Integrate signals
    # Weighted combination of trend and microstructure divergence
    raw_signal = momentum - 0.5 * micro_signal

    # 5. Final Volatility Scaling and Cross-Sectional Ordering
    # Volatility proxy dampens signal in erratic regimes
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # Final rank ensures strict relative positioning for long-only book stability
    return RANK(ZSCORE(scaled_signal))