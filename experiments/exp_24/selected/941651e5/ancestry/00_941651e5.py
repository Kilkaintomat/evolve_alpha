from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for vectorized operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: VWAP relative price drift to capture mean reversion
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Overnight Gap: capture microstructure inefficiency using log returns
    overnight_gap = np.log(o / (c.shift(1) + 1e-9))

    # 3. Amihud Illiquidity: capture cost-of-execution anomaly
    # Using rolling mean to smooth daily return sensitivity to volume
    amihud = (ret.abs() / (v + 1e-9)).rolling(20).mean()
    
    # 4. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
    # Squaring the log ratio of high/low captures volatility-based spread costs
    spread_proxy = (np.log(h / (l + 1e-9)))**2
    liquidity_quality = 1.0 / (1.0 + RANK(spread_proxy.rolling(20).mean()))

    # 5. Hybrid Signal: combine alpha sources with rank-based liquidity constraints
    # Amihud factor acts as a denominator to reduce weight on high-impact names
    raw_signal = (0.4 * momentum + 0.3 * overnight_gap) * liquidity_quality / (1.0 + RANK(amihud))

    # 6. Smoothing: Use DecayLinear to handle information decay more gracefully than EMA
    # The longer horizon balances signal stability with the fitness regularizer
    smoothed = DECAYLINEAR(raw_signal, 252)
    
    # 7. Beta-neutralization: Remove market beta exposure using 126-day rolling window
    # This isolates idiosyncratic alpha components for the cross-section
    beta = REGBETA(ret, mkt, 126)
    residual_alpha = smoothed - beta.shift(1) * mkt

    # Final cross-sectional ranking to produce the alpha signal
    return RANK(residual_alpha)