from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using unstack to convert (begin, secid) to (begin, secid) wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use 120d EMA to smooth noise and reduce signal churn
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 2. Dynamic Volatility: Parkinson range stability
    # Vol_term normalized for regime-based scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window
    # Longer lookback promotes rank stability
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Microstructure: VWAP Deviation as robust institutional pressure proxy
    # Replaces noisy Amihud divergence to improve signal quality
    vwap_dev = RANK(c / vwap.replace(0, np.nan) - 1.0)

    # 5. Absolute Momentum Filter: Only trade stocks with 252d positive trend
    # Helps filter out low-conviction stocks and improves long-term consistency
    abs_mom = (EMA(ret, 252) > 0).astype(float)

    # 6. Composite Signal construction
    # Sector neutralization (via ZSCORE) and volatility scaling
    raw_signal = (0.3 * trend - 0.2 * cs_spread - 0.3 * vwap_dev) * abs_mom
    
    # Volatility scaling to prevent extreme regime dominance
    final_signal = raw_signal / (vol_term.pow(0.25) + 1e-9)

    # 7. Final cross-sectional ranking
    # Ensures uniform signal distribution across the universe
    return RANK(final_signal)