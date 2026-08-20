from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional alignment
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
    cs_spread = RANK(EMA(hl_ratio, 60)) # Increased window to 60d for stability

    # 2. Dynamic Volatility: Parkinson range scaling
    # Exponent reduced to 0.25 to prevent harsh rank jitter during high volatility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 60) / (EMA(park, 126) + 1e-9)

    # 3. Residual Momentum: Capture drift via beta-neutral returns
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying microstructure anomalies
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. New Mechanism: Relative Volume to capture liquidity shocks
    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 6. Intraday Reversal and Macro conditions
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 8. Composite Signal construction
    # Weights balanced to emphasize microstructure and relative volume
    raw_signal = (0.25 * trend_signal - 0.15 * cs_spread - 0.20 * amihud_divergence + 0.15 * rel_vol + 0.10 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.25) + 1e-9))

    # 9. Smoothing: Using DECAYLINEAR for recency-focused responsiveness
    # This improves alignment with performance metrics that privilege recent signals
    return RANK(DECAYLINEAR(scaled_signal, 20))