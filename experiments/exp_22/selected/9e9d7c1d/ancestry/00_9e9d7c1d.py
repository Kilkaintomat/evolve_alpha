from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 2. Dynamic Volatility: Parkinson range scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 60) / (EMA(park, 126) + 1e-9)

    # 3. Residual Momentum: Capture drift via beta-neutral returns
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Lead-lag mechanism: interaction of stock return with lagged market return
    # Captures price discovery lag effect
    lagged_mkt = mkt_ret.shift(1)
    lead_lag = RANK(ret * lagged_mkt)

    # 5. Amihud Liquidity-Divergence: Z-scored liquidity shock
    # Z-scoring normalizes liquidity anomalies across different volatility regimes
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_z = (amihud - TS_MEAN(amihud, 20)) / (TS_STD(amihud, 20) + 1e-9)
    amihud_divergence = RANK(amihud_z)

    # 6. Relative Volume to capture liquidity shocks
    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 7. Intraday Reversal and Macro conditions
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 8. Lottery-Effect Penalty
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 9. Composite Signal construction
    # Balanced weights to emphasize microstructure, lead-lag, and liquidity anomalies
    raw_signal = (
        0.20 * trend_signal + 
        0.15 * lead_lag - 
        0.15 * cs_spread - 
        0.20 * amihud_divergence + 
        0.10 * rel_vol + 
        0.10 * intraday_rev - 
        0.05 * lottery_penalty + 
        0.05 * usd_trend
    )
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.25) + 1e-9))

    # 10. Smoothing: Using DECAYLINEAR(10) for improved responsiveness
    # Reduced the window to improve turnover and recency-weighted metrics
    return RANK(DECAYLINEAR(scaled_signal, 10))