from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Liquidity pressure proxy: VWAP deviation from close, signaling short-term imbalance
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / adj_c
    
    # Idiosyncratic return calculation (beta-neutral)
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Short-term reversal component (5-bar) to capture microstructure mean-reversion
    short_reversal = -1.0 * (adj_c / SHIFT(adj_c, 5) - 1)
    
    # Volatility normalization (20-bar Parkinson) to scale signal by intraday noise
    parkinson_vol = LOG(hi / (lo + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)
    
    # Hybrid alpha: momentum component (beta-neutral, smoothed) + short-term microstructure reversal
    # Liquidity pressure acts as a dampener on momentum if price deviates too far from VWAP
    momentum_alpha = beta_neutral_ret.rolling(60).mean() * vol_scaler
    raw_alpha = (momentum_alpha / (liquidity_pressure + 1e-6)) + (short_reversal * 0.5)
    
    # Apply DECAYLINEAR(40) to force persistence and lower turnover penalty
    smoothed_alpha = DECAYLINEAR(raw_alpha, 40)
    
    # Rank cross-section for the long-only book
    return ZSCORE(smoothed_alpha)