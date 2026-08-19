from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data structures for cross-sectional analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # Estimate rolling beta (250 bars) to isolate idiosyncratic return components
    beta = REGBETA(ret, mkt, 250)
    # Beta-neutralize returns to reduce market-wide PnL dependency
    resi_ret = ret - beta.shift(1) * mkt
    
    # Calculate overnight gap as a signal of overnight sentiment
    gap = (o / c.shift(1)) - 1
    
    # Parkinson Volatility proxy: (high/low)^2, smoothed to filter lottery-type stocks
    parkinson = (h / l).pow(2)
    # Use 252-bar window for long-term vol context to avoid short-term noise
    vol_filter = parkinson.rolling(252).mean()
    
    # Combined signal: Interaction of residual return and gap, scaled by volatility filter
    # The inverse of vol_filter filters out high-vol lottery names
    raw_signal = (resi_ret + gap) / (vol_filter + 1e-9)
    
    # Smoothing using DECAYLINEAR to reduce signal turnover (60-bar lookback)
    # This is more robust than simple mean smoothing and lowers the turnover regularizer
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Normalize by liquidity to emphasize liquid names for book-cap stability
    # Using volume-weighted turnover context
    liquid_signal = smoothed_signal / (vol.rolling(60).median() + 1e-9)
    
    # Rank cross-sectionally to output a stable, continuous, beta-neutral factor
    return ZSCORE(liquid_signal)