from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Path-Quality: Parkinson range volatility scaled by turnover
    # Using 120 bars to dampen volatility noise and favor persistent signals
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 120)

    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
    # Extended decay to 180 to minimize churn and improve signal persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 4. Drawdown Penalty: Penalize names far from their 120-day high
    # Using an exponential penalty on rank-scaled distance to peak for better sensitivity
    roll_max = TS_MAX(adj_c, 120)
    dd_ratio = (adj_c / (roll_max + 1e-9))
    dd_penalty = np.exp(4 * (dd_ratio - 1.0))

    # 5. Integrate momentum and microstructure with turnover and drawdown filters
    # Prioritizing long-term momentum and stability over transient microstructure reversals
    raw_signal = (momentum * dd_penalty) - (0.2 * vwap_divergence)

    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 7. Quality Filter: Downweight illiquid names to reduce slippage
    liq_filter = RANK(turnover)
    final_signal = scaled_signal * liq_filter

    # 8. Final ZSCORE ensures cross-sectional centering for the long-only book
    return ZSCORE(final_signal)