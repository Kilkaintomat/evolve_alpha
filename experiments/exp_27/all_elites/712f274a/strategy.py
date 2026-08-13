from __future__ import annotations
import numpy as np
import pandas as pd
from helper import REGBETA, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to create wide matrices indexed by (begin, secid)
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate raw daily return and market-neutral residual
    ret = close.pct_change()
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # Microstructure: VWAP-Close divergence as a signal of institutional pressure
    # VWAP / Close - 1 indicates whether the current session ended with price impact
    vwap_divergence = vwap / close - 1
    
    # Liquidity impact: daily range normalized by volume to proxy market impact per unit of effort
    # This captures microstructure frictions consistent with Amihud-like logic
    daily_range = (high - low) / close
    impact_proxy = daily_range / (volume / TS_MEAN(volume, 60) + 1e-9)
    
    # Combine divergence and impact as a refined signal
    # We rank components to ensure robust cross-sectional distribution
    signal = RANK(vwap_divergence) + RANK(impact_proxy)
    
    # Residualize the signal against market return components if alpha is dominated by beta
    # Here we perform a final ranking of the residualized alpha to ensure beta-neutrality in rank space
    return ZSCORE(signal - REGBETA(signal, mkt_ret, 60).shift(1) * mkt_ret)