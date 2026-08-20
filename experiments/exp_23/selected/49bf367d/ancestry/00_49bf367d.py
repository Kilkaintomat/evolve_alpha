from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence with decay-smoothed relative volume
    # This captures liquidity pressure more responsively than raw divergence
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Volatility term structure: ratio of short-term to long-term Parkinson range
    # Damps signal in high-vol regimes
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = DECAYLINEAR(park, 20)
    vol_long = DECAYLINEAR(park, 120)
    vol_ts = vol_short / (vol_long + 1e-6)

    # 3. Residual Momentum with multi-macro modulation (USDRUB + Brent)
    # Captures idiosyncratic skill while adapting to commodity-driven macro cycles
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 120) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))

    # 4. Liquidity management: Corwin-Schultz-like range spread proxy
    # Replaces the lagging Amihud filter with a more responsive decay-weighted spread
    spread = np.log(high / low)
    liq_filter = DECAYLINEAR(spread, 30)

    # 5. Integrated Alpha Construction
    # Combine momentum and microstructure, suppressed by liquidity friction and vol-regime
    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long) * vol_ts + 1e-6)
    final_signal = raw_signal * RANK(-liq_filter)

    # 6. Final cross-sectional normalization and clipping to reduce noise
    # Clipping to [-3, 3] prevents extreme outliers from dictating the daily book
    clean_signal = np.clip(final_signal, -3, 3)
    return ZSCORE(clean_signal)