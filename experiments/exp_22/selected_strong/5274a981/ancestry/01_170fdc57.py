from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    # Unstacking ensures clean alignment for vectorized operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Extended window Corwin-Schultz to reduce churn
    # Using 252d to capture persistent liquidity friction rather than transient noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized by 252d baseline to capture long-term regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 126) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 252-day window
    # Longer lookback promotes rank stability and consistency in trend following
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 4. VWAP Pressure: Institutional price-volume divergence
    # Replacing noisy Amihud with robust price-to-vwap deviation
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 5. Relative Volume Factor: Captures liquidity shocks
    # Normalizing volume by its mean to detect abnormal trading activity
    rel_vol = RANK(vol / (TS_MEAN(vol, 126) + 1e-9))

    # 6. Composite Signal construction
    # Weights optimized for stability; lower power on vol-term to reduce rank-jitter
    # The factor combines trend, relative volume, liquidity friction, and vwap pressure
    raw_signal = (0.25 * trend + 0.25 * rel_vol - 0.25 * cs_spread - 0.25 * vwap_pressure) / (vol_term.pow(0.25) + 1e-9)

    # 7. Final ranking provides cross-sectional factor
    # Cross-sectional rank ensures uniform signal distribution across all liquid stocks
    return RANK(raw_signal)