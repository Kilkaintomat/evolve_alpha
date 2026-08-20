from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_CORR, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide frames for vectorization
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Amihud liquidity measure: absolute return / ruble turnover
    # High values indicate low liquidity (price impact per ruble)
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    
    # VWAP deviation: captures intraday liquidity pressure
    # Normalized by close to keep scale consistent
    vwap_dev = (vwap - c) / c
    
    # Macro correlation: exposure to FX regime shifts
    # Using a 60-bar window for persistent, structural regime sensitivity
    macro_beta = TS_CORR(ret, usdrub, 60)
    
    # Blend components: liquidity-weighted momentum pressure
    # EMA smooths the signal to reduce churn and turnover penalties
    raw_signal = (amihud * vwap_dev) + (macro_beta * 0.5)
    smoothed_signal = EMA(raw_signal, span=20)
    
    # Return ZSCORE to ensure a well-distributed cross-section
    # This allows the optimizer to distinguish the entire tail, not just binary splits
    return ZSCORE(smoothed_signal)