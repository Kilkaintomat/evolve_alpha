from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Continuous USDRUB trend strength to avoid binary regime flips
    # Smoothed over 60 days to provide stable, low-churn macro tilt
    usd_delta = DELTA(np.log(usdrub), 60)
    usd_regime = EMA(usd_delta, 60)

    # 2. Volatility Control: 63-day Parkinson volatility to scale exposure
    # Inverting the rank to prioritize lower-volatility regime stabilization
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1e-9)

    # 3. Microstructure: Normalized Amihud liquidity shock
    # Captures liquidity demand pressure rather than pure momentum
    amihud = (ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    liq_shock = RANK((amihud / TS_MEAN(amihud.fillna(method='ffill'), 63)) - 1.0)

    # 4. Information Diffusion: Overnight vs Intraday Gap
    # Exploits the tendency for information to be discovered overnight, decorrelating from daily trends
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(gap / (TS_STD(ret, 20) + 1e-9))

    # 5. Composite Alpha Construction
    # Combine macro, liquidity, and gap signals with volatility-based scaling
    # Weights are balanced to prioritize non-momentum alpha sources
    raw_signal = (
        0.4 * SIGN(usd_regime) * RANK(ret) + 
        0.3 * gap_signal - 
        0.3 * liq_shock
    ) * vol_dampener

    # 6. Smoothing: Increase decay window to 20 to reduce turnover and align with market information horizon
    # This stabilizes the ranking and targets a lower annual turnover
    return RANK(DECAYLINEAR(raw_signal, 20))