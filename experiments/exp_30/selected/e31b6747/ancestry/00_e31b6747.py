from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide form (begin x secid)
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Overnight Reversal: Captures mean-reversion of overnight gaps
    overnight_ret = (open_p / SHIFT(close, 1)) - 1
    
    # 2. Parkinson Volatility: High/Low range serves as a robust volatility proxy to weight reversals
    parkinson_vol = (high / low).rolling(20).mean()
    
    # 3. Market Lead-Lag: Incorporate lagged market moves to improve beta-neutral alpha
    # This helps catch idiosyncratic reactions to market-wide events
    market_lead_lag = REGBETA(ret, SHIFT(mkt_ret, 1), 20) * SHIFT(mkt_ret, 1)
    
    # 4. Liquidity Scaling: Using rank-based liquidity to avoid extreme spikes from raw volume
    # Rank-based scaling is inherently more stable than raw turnover ratios
    liquidity_score = ZSCORE(val.rolling(60).median())
    
    # Combined Signal: Reversal logic conditioned by volatility and liquidity
    # We subtract the overnight move, dampen by vol, and augment with market residual info
    raw_alpha = - (overnight_ret / (parkinson_vol + 1e-6)) + market_lead_lag
    
    # 5. Smoothing: Faster decay to improve recency and RankICIR performance
    # Reducing window from 60 to 15 to address high turnover and lagging signals
    smoothed_alpha = DECAYLINEAR(raw_alpha * liquidity_score, 15)
    
    # 6. Final normalization to ensure relative cross-sectional ranking
    return ZSCORE(smoothed_alpha)