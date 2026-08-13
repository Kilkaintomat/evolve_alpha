from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Increased window to 120d to reduce turnover and capture structural liquidity
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 2. Dynamic Volatility Dampener
    # Using Parkinson range to detect regime shocks for adaptive scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Beta-neutral momentum
    # 120d window for stability, scaled by volatility
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 4. Trend-following: Distance to high
    # Favor stocks near highs (trend following) instead of mean reversion
    dist_to_high = RANK(c / TS_MAX(c, 252))

    # 5. Asymmetric Gap Signal
    # Asymmetric: Negative gap (sell-off) is more indicative of panic-reversal
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 60)) * (1.0 + (gap < 0).astype(float)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))

    # 6. Cross-sectional lead-lag correlation
    # Replaces macro_signal to capture idiosyncratic stock-market friction
    mkt_corr = RANK(ret.rolling(20).corr(mkt_ret))

    # 7. Dividend yield component for style diversity
    yield_signal = RANK(div_yield)

    # 8. Ensemble construction
    # Weights balanced to emphasize trend and microstructure quality
    raw_signal = (
        0.30 * trend_signal + 
        0.20 * gap_signal - 
        0.15 * cs_spread + 
        0.15 * dist_to_high + 
        0.10 * yield_signal + 
        0.10 * mkt_corr
    ) * vol_dampener

    # Final ranking ensures stable cross-sectional ordering
    return RANK(raw_signal)