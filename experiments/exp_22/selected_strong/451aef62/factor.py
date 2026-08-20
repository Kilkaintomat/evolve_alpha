from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Smoothed Macro-Regime Indicator (Tanh instead of Sign reduces turnover volatility)
    # Captures transition intensity rather than binary state
    usd_trend = np.tanh(usdrub.diff(126) / (usdrub.rolling(126).std() + 1e-9))
    oil_trend = np.tanh(brent.diff(126) / (brent.rolling(126).std() + 1e-9))
    macro_regime = (usd_trend + oil_trend) / 2.0

    # 2. Beta-neutral momentum for trend following
    # Using 126d window as a medium-term trend signal
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 3. Microstructure: Corwin-Schultz proxy for liquidity friction
    # High-quality trends in high-friction environments are less reliable
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 4. Liquidity-weighted Volume Trend to capture institutional accumulation
    # Median turnover helps filter outliers from massive daily volume spikes
    vol_trend = RANK(vol / TS_MEAN(vol, 126))

    # 5. Composite signal construction
    # Blend components using ranked inputs to prevent outlier dominance
    refined_signal = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * cs_spread) * (1.0 + macro_regime)

    # Final ranking ensures stable, continuous cross-sectional ordering
    return RANK(refined_signal)