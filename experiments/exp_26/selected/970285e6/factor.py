from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, ZSCORE, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs to wide format: daily price components and macro context
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Beta-neutral idiosyncratic return calculation
    # Neutralize systemic market risk explicitly using 252-day trailing beta
    beta = REGBETA(ret, mkt_ret, 252)
    idio_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Intraday momentum normalized by Parkinson range
    # Captures price pressure filtered by range-based volatility
    parkinson_range = (h - l) / (c + 1e-9)
    intraday = (c / o) - 1
    vol_adj_intraday = intraday / (parkinson_range + 1e-9)

    # 3. Liquidity-weighting using 20-day relative volume
    # Ensures institutional signal relevance and filters noise in illiquid names
    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)

    # 4. Combine idiosyncratic momentum with volume weighting
    # Product interaction prevents additive noise and increases conditional strength
    raw_signal = idio_ret * vol_adj_intraday * rel_vol
    
    # 5. Stabilize with shorter 10-day EMA to improve responsiveness
    # Reduces turnover while maintaining sufficient signal persistence
    smoothed_factor = EMA(raw_signal, 10)
    
    # 6. Rank cross-sectionally for robust beta-neutral book construction
    # Rank ensures standardized exposure and limits the impact of outliers
    return RANK(smoothed_factor)