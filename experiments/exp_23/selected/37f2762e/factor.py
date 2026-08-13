from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data for microstructure analysis
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate Amihud illiquidity: absolute return relative to dollar volume
    # This measures the price impact of trading, acting as a proxy for liquidity-driven trend persistence
    amihud = (ret.abs() / (v + 1e-6))
    
    # Calculate Parkinson volatility to estimate intraday ranges independent of gaps
    # A robust measure of volatility that helps normalize signal amplitude over regime changes
    parkinson_vol = (np.log(h) - np.log(l))**2
    vol_smooth = EMA(parkinson_vol, 20)
    
    # Intraday pressure: (Open - Close) normalized by volatility
    # Captures overnight vs intraday momentum divergence, specifically targeting liquidity shocks
    prev_close = c.shift(1)
    overnight_gap = (o - prev_close) / prev_close
    
    # Combine microstructure signals with volatility modulation
    # We divide by vol_smooth to ensure the signal is not dominated by high-volatility spikes
    raw_signal = (overnight_gap / (vol_smooth + 1e-9)) - (amihud * 100)
    
    # Apply linear decay to ensure signal persistence and reduce turnover cost
    # A 10-day window balances responsiveness with reasonable signal churn
    return DECAYLINEAR(raw_signal, 10)