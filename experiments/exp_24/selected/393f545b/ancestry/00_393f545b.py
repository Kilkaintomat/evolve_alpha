from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: Momentum drift relative to VWAP
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Microstructure: Overnight gap (log return from previous close)
    overnight_gap = np.log(o / (c_prev + 1e-9))

    # 3. Microstructure: Corwin-Schultz Spread proxy for liquidity stress
    # Using rolling 60-day mean to capture persistent liquidity quality
    spread_proxy = (np.log(h / (l + 1e-9)))**2
    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1))

    # 4. Microstructure: Amihud illiquidity interaction (absolute return / volume)
    # Directly targets execution cost anomalies as suggested by the literature
    amihud = np.abs(ret) / (v + 1e-9)
    liq_friction = RANK(amihud.rolling(20).mean())

    # 5. Hybrid Signal: Momentum, gap, and microstructure friction
    # Combining factors to isolate idiosyncratic alpha
    raw_signal = (0.4 * momentum + 0.4 * overnight_gap - 0.2 * liq_friction) * liquidity_quality

    # 6. Smoothing: Increase decay window to 252 days to stabilize signal and lower churn
    # This addresses the 193.2 annual turnover found in the parent metrics
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # 7. Beta-neutralization: Use 126-day (half-year) window for more stable idiosyncratic isolation
    # Reduces sensitivity to high-frequency beta noise
    beta = REGBETA(ret, mkt, 126)
    residual_alpha = smoothed_signal - beta.shift(1) * mkt

    # Final cross-sectional ranking for orderly long-only book participation
    return RANK(residual_alpha)