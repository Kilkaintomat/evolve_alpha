from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Multi-scale Corwin-Schultz spread to capture transient liquidity friction
    # Using both 5d and 20d windows to balance noise and persistence
    def get_spread(window):
        ratio = (np.log(h / l))**2
        beta = ratio.rolling(2).max().rolling(window).mean()
        gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
        return (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    spread = 0.6 * get_spread(5) + 0.4 * get_spread(20)

    # 2. Information/Liquidity gap
    gap = (o - prev_c) / (c + 1e-9)
    
    # 3. Conviction indicator via price-volume correlation
    mid = (h + l) / 2
    conviction = TS_CORR(mid, v, 20)

    # 4. Macro trend filter (20d USDRUB trend factor)
    # Sign of FX trend acts as a multiplicative regime filter
    macro_trend = np.sign(TS_MEAN(usdrub.pct_change(20), 5))

    # 5. Composite alpha: gap * conviction * spread, conditioned by macro trend
    # Applying macro_trend filters directional bias, smoothing reduces turnover
    raw_signal = macro_trend * (gap * conviction * spread)
    
    # 6. Apply smoothing to reduce signal noise and turnover
    smoothed_signal = EMA(raw_signal, 20)

    # 7. Final RANK to ensure cross-sectional stability for beta-neutral projection
    return RANK(smoothed_signal)