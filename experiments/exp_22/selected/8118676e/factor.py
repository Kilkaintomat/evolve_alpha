from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
    # Standardizing residuals improves cross-sectional comparability.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)

    # 2. Volatility Dampener: 10d Parkinson range for quicker regime-adaptive scaling
    # Faster window to allow signal to scale down during volatility spikes.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (park.rolling(10).mean() + 1e-9)

    # 3. Overnight Gap: Capture information from price jumps overnight
    # Captures panic-selling or overnight news flow missing in the residual momentum.
    gap = (o / c.shift(1)) - 1.0

    # 4. Microstructure: Amihud liquidity shock
    # Measures idiosyncratic liquidity risk to isolate structural anomalies.
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 5. Composite signal construction: blend momentum, overnight gap, and liquidity-shock
    # Weights balanced to emphasize trend, overnight information, and liquidity cost.
    raw_signal = (0.5 * trend + 0.2 * gap - 0.3 * amihud_shock) * vol_dampener

    # 6. Final cross-sectional ranking
    return RANK(raw_signal)