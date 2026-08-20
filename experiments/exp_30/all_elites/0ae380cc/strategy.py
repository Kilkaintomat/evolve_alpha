from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_STD, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for liquidity and volatility calculations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Macro context: USDRUB trend to account for currency sensitivity
    usdrub = panel['usdrub'].groupby(level='begin').first()
    fx_trend = usdrub.pct_change(60)
    
    # Overnight gap signal: captures sentiment persistence
    gap = (o - c.shift(1)) / c.shift(1)
    
    # Liquidity filter: Use Amihud illiquidity proxy (inverse of value) to scale signal importance
    # High liquidity names receive higher signal weight
    amihud = (ret.abs() / (v + 1e-6)).rolling(60).mean()
    liquidity_weight = 1.0 / (amihud + 1e-6)
    
    # Interaction: Gap signal * liquidity importance * macro-regime tilt
    # Use correlation to FX to identify names structurally linked to macro shocks
    fx_corr = TS_CORR(ret, fx_trend.reindex(ret.index), 60)
    
    # Combine components: Gap sentiment + Liquidity weight + FX-macro correlation
    raw_signal = gap * liquidity_weight * fx_corr
    
    # Apply EMA smoothing to stabilize the signal and reduce churn (turnover reduction)
    # Alpha 0.05 corresponds to roughly 60-bar window persistence
    smoothed_signal = EMA(raw_signal, 60)
    
    # Normalize across the cross-section to maintain a consistent ranking
    return ZSCORE(smoothed_signal)