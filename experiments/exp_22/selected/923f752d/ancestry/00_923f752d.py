from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed FX trend for regime stability
    # Using EMA of log-differences provides fluid regime bias
    fx_trend = EMA(np.log(usdrub).diff(1), 60)

    # 2. Residual Momentum: 20-day decay-weighted momentum (faster response)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Using DECAYLINEAR to emphasize recent performance without excessive lag
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 20) + 1e-9), 20)

    # 3. Volatility Dampener: Parkinson range for stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 60) + 1e-9)

    # 4. Microstructure: Amihud liquidity shock
    # Captures idiosyncratic liquidity conditions beyond price
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    liq_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 252)) - 1.0

    # 5. Composite signal construction
    # Blend momentum and liquidity shocks, scaled by FX regime and volatility
    raw_signal = (0.5 * trend - 0.3 * liq_shock) * vol_dampener * np.tanh(fx_trend * 100)

    # 6. Final cross-sectional ranking
    # RANK ensures stability across the cross-section
    return RANK(raw_signal)