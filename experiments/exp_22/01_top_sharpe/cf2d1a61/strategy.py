from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, TS_SKEW

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 5))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Use as a direct penalty rather than an inverse multiplier to dampen high-volatility names
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component with Skewness Filter
    # Adding skewness modulation to distinguish trend persistence from erratic spikes
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_strength = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)
    skew_filter = TS_SKEW(res_ret, 60).clip(-1, 1)
    trend_signal = RANK(trend_strength * (1.0 + skew_filter))

    # 4. Lottery Effect Penalty: Suppress high-volatility junk
    # Increased window to 10 days to capture more consistent lottery seeking
    lottery_penalty = RANK(TS_MAX(ret, 10))

    # 5. Overnight component: Sentiment divergence with liquidity context
    # Replaced 1-day gap with a 20-day EMA to reduce churn
    gap = (o / c.shift(1)) - 1.0
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(EMA(gap, 20)) * RANK(rel_vol)

    # 6. Composite construction: combine signals with vol-penalty weighting
    # Volatility term structure now acts as a direct dampener
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty)
    final_signal = raw_signal / (1.0 + vol_term_struct)

    # 7. Final ranking: normalized signal for the long-only engine
    return RANK(final_signal)