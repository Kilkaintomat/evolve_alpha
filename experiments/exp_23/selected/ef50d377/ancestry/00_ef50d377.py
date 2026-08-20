from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for robust cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence with 252-bar smoothing to capture trend-aligned pressure
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Parkinson-based volatility structure using 252-day horizon to filter noise
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_long = DECAYLINEAR(park, 252)

    # 3. Residual Momentum with 252-bar macro-modulation
    # Extended lookbacks align macro and momentum horizons to stabilize regime-dependent signal
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    brent_trend = (brent / brent.shift(252)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))

    # 4. Liquidity management using a 252-bar spread proxy to lower signal churn
    spread = np.log(high / low)
    liq_filter = DECAYLINEAR(spread, 252)

    # 5. Integrated Alpha Construction
    # Suppress noise by normalizing across the 252-bar horizon
    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long) + 1e-6)
    final_signal = raw_signal * RANK(-liq_filter)

    # 6. Final cross-sectional normalization with clipping to maintain stable rankings
    # Clipping to [-3, 3] ensures outliers don't drive volume-weighted book turnover
    clean_signal = np.clip(final_signal, -3, 3)
    return ZSCORE(clean_signal)