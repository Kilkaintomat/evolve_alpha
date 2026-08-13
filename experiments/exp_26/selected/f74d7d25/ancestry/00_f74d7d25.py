from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for vectorized cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Price Decomposition
    # Overnight gap captures microstructure; intraday captures trend
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)

    # 2. Corwin-Schultz spread estimator for liquidity friction awareness
    # High-low range squared over a 20-bar rolling window to proxy bid-ask spread
    hl_ratio = (np.log(h / l))**2
    spread = hl_ratio.rolling(2).max().rolling(20).mean()
    illiq = RANK(spread) # Normalize spread to a cross-sectional rank

    # 3. Trend Intensity using shorter EMA for higher responsiveness
    # Reducing EMA from 40 to 10 to improve ic_decay_horizon (reduce persistence)
    trend = EMA(intraday, 10)

    # 4. Microstructure Conviction: Volume-price correlation
    conviction = CORR(intraday, v, 20)

    # 5. Volatility-adjusted composite alpha construction
    # Combining trend and microstructure with liquidity weighting
    raw_alpha = (ZSCORE(trend) + ZSCORE(conviction)) * (1.0 - illiq)
    
    # 6. Risk Management: Dampen signal in high-volatility regimes
    # Dividing by trailing standard deviation to normalize signal weight by local risk
    vol_adj = TS_STD(raw_alpha, 20)
    final_alpha = raw_alpha / (vol_adj + 1e-9)

    # 7. Final cross-sectional normalization ensures robust stable ranking
    return ZSCORE(final_alpha)