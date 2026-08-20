from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, TS_ARGMAX, REGBETA, SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market and price data
    c = panel['close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = c.pct_change(fill_method=None)
    
    # Construct Amihud-style liquidity proxy: abs_return / volume
    # This captures price impact per unit of volume, a structural friction signal
    amihud = (ret.abs() / (vol + 1e-6))
    
    # Apply non-linear smoothing to liquidity signal to ensure persistence
    liq_smooth = SMA_CN(amihud, 20, 1)
    
    # Time-series rank over 20 days to capture relative liquidity exhaustion
    # We use a longer window than the original 5 days to reduce turnover
    signal = liq_smooth - TS_ARGMAX(liq_smooth, 20) / 20
    
    # Volatility normalization: divide signal by trailing vol to penalize high-drawdown regimes
    # This stabilizes the cross-sectional ranking
    signal = signal / (TS_STD(ret, 20) + 1e-6)
    
    # Beta-residualization: strip out the market component using REGBETA
    # This ensures the factor is market-neutral and captures idiosyncratic skill
    beta = REGBETA(ret, mkt, 250)
    factor = ret - beta.shift(1) * mkt
    factor = factor * signal
    
    # Final ranking for cross-sectional alpha
    return RANK(factor)