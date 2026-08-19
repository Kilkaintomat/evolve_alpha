from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary data components and unstack to wide format (begin x secid)
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # Use 20-bar window for idiosyncratic return calculation to capture responsive alpha (was 60)
    # Compute idiosyncratic returns vs the market using a simplified relative trend
    # No full-history aggregates; trailing 250 bars for beta stability
    beta = ret.rolling(250).corr(mkt) * (ret.rolling(250).std() / mkt.rolling(250).std())
    resi_ret = ret - beta.shift(1) * mkt
    
    # Overnight gap calculation normalized by trailing 252-bar volatility to filter lottery stocks
    # This interaction term penalizes high-volatility assets during gaps
    gap = (o / c.shift(1)) - 1
    vol_adj = TS_STD(ret, 252)
    gap_adj = gap / (vol_adj + 1e-9)
    
    # Liquidity filter using ranked turnover instead of raw volume division to reduce noise
    # Ranking turnover stabilizes the liquidity scaling factor across the cross-section
    liq_rank = RANK(vol.rolling(20).median())
    
    # Combine idiosyncratic alpha and gap signal; smooth with 20-bar EMA to lower turnover
    # EMA decay reduces the signal churn identified in previous generations
    signal = EMA(resi_ret + gap_adj, 20) * liq_rank
    
    # Return ZSCORE to provide stable, continuous cross-sectional ranking
    return ZSCORE(signal)