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
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Overnight Gap: Mean reversion signal
    # Captures the tendency for stocks to close gaps created by overnight news
    gap = (open_p / close.shift(1)) - 1.0
    gap_signal = -ZSCORE(gap)

    # 3. Volatility term structure: ratio of short-term to long-term Parkinson range
    # Damps signal in high-vol regimes
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = DECAYLINEAR(park, 20)
    vol_long = DECAYLINEAR(park, 252)
    vol_ts = vol_short / (vol_long + 1e-6)

    # 4. Residual Momentum with multi-macro modulation (USDRUB + Brent)
    # Extended lookbacks to 252 days to stabilize the momentum capture
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    usd_trend = (usdrub / usdrub.shift(120)) - 1.0
    brent_trend = (brent / brent.shift(120)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))

    # 5. Liquidity management: Corwin-Schultz-like range spread proxy
    spread = np.log(high / low)
    liq_filter = DECAYLINEAR(spread, 60)

    # 6. Integrated Alpha Construction with non-linear squashing
    # Combine momentum, microstructure, and gap signal, suppressed by liquidity friction and vol-regime
    raw_signal = (momentum - 0.3 * vwap_div + 0.2 * gap_signal) / (np.sqrt(vol_long) * vol_ts + 1e-6)
    scaled_signal = raw_signal * RANK(-liq_filter)

    # Replace rigid clipping with tanh (non-linear squashing) to preserve rank info while curbing outliers
    clean_signal = np.tanh(scaled_signal)
    return ZSCORE(clean_signal)