from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence with decay-smoothed relative volume
    # Extended decay to 90 bars for increased stability
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Volatility term structure: Parkinson range ratio
    # Captures regime volatility; 252-bar long window dampens signal in slow periods
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = DECAYLINEAR(park, 60)
    vol_long = DECAYLINEAR(park, 252)
    vol_ts = vol_short / (vol_long + 1e-6)

    # 3. Residual Momentum with multi-macro modulation (USDRUB + Brent)
    # Extended to 252-bar lookback for structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    brent_trend = (brent / brent.shift(252)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))

    # 4. Liquidity management: Corwin-Schultz-like spread proxy
    # Extended window to 90 bars to prioritize low-churn signals
    spread = np.log(high / low)
    liq_filter = DECAYLINEAR(spread, 90)

    # 5. Integrated Alpha Construction
    # Combine momentum and microstructure, suppressed by liquidity friction and vol-regime
    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long + 1e-6) * vol_ts + 1e-6)
    final_signal = raw_signal * RANK(-liq_filter)

    # 6. Non-linear squashing (tanh) to normalize signal distribution
    # Preserves rank information better than hard clipping
    squashed_signal = np.tanh(final_signal)
    
    # Return cross-sectional rank for stable long-only book entry
    return RANK(squashed_signal)