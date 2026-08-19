from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data fields
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Estimate rolling beta to isolate idiosyncratic return components
    beta = REGBETA(ret, mkt, 250)
    # Beta-neutralize returns to reduce market-wide PnL dependency
    resi_ret = ret - beta.shift(1) * mkt
    # Calculate overnight gap as a signal of overnight sentiment
    gap = (o / c.shift(1)) - 1
    
    # Parkinson range volatility: proxy for intraday risk (higher = more lottery behavior)
    # Using log of ranges to stabilize the metric
    parkinson_vol = ( (h / l).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else (1.0 / (4 * 1.414)) * (pd.Series(y).apply(lambda z: (z**2) if z > 0 else 0).sum()))) ) 
    # Simplified range proxy for stability:
    range_vol = TS_MEAN((h / l) - 1, 20)
    
    # Liquidity weighting using rank-based turnover to avoid volume spikes
    liq_rank = RANK(TS_MEAN(vol, 60))
    
    # Combine idiosyncratic return and gap; adjust by volatility filter and liquidity rank
    # We subtract range_vol to penalize high-volatility lottery stocks
    signal = (resi_ret + gap) * liq_rank / (1.0 + range_vol)
    
    # Apply EMA smoothing to reduce daily churn and improve signal persistence
    # Window of 30 bars balances responsiveness with turnover reduction
    smoothed_signal = EMA(signal, 30)
    
    # Final cross-sectional normalization for stable rankings
    return ZSCORE(smoothed_signal)