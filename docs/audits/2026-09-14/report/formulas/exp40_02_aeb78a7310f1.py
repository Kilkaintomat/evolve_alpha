from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, RANK, DELTA, SIGNEDPOWER, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Market-Neutral Residual Momentum
    # Shorten REGBETA to 30 to better capture real-time beta shifts and reduce residual lag
    beta = REGBETA(ret, mkt, 30)
    resid_ret = ret - SHIFT(beta, 1) * mkt
    
    # Trend persistence with 0.8 power to retain information density compared to 0.5,
    # and 10-bar EMA to increase sensitivity to recent trends.
    mom = EMA(SIGNEDPOWER(resid_ret, 0.8), 10)
    
    # 2. Dynamic Short-term Reversal
    # Reduced weight from -0.5 to -0.25 to prevent over-trading in high-volatility regimes
    rev = -0.25 * DELTA(ret, 1)
    
    # 3. Component Combination
    # Weighted sum stabilizes style balance; momentum dominates otherwise.
    combined_signal = 0.6 * ZSCORE(mom) + 0.4 * ZSCORE(rev)

    # 4. Liquidity-Adjusted Volatility Scaling
    # Increased window to 10 for both proxies to achieve less noisy cross-sectional scaling
    vol_scale = RANK(TS_MEAN(h - l, 10)) / (RANK(TS_MEAN(v, 10)) + 1e-9)

    # 5. Combined Signal with Agility
    # DECAYLINEAR penalizes older data linearly, reducing persistence (autocorrelation)
    # compared to the infinite horizon of EMA.
    raw = combined_signal * vol_scale
    factor = DECAYLINEAR(raw, 10)

    # 6. Final Cross-sectional Normalization
    # RANK ensures robust distribution for trading entry.
    return RANK(factor)