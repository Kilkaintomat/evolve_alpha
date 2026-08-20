from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for microstructure features
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    prev_c = SHIFT(c, 1)
    
    # Liquidity-conditioned reversal signal: VWAP vs Close (captures intraday price pressure)
    # Normalizing by close provides scale-invariant relative performance
    liq_reversal = (v - c) / c
    
    # Overnight gap component: capturing mean-reversion in overnight gaps
    # Normalized to the scale of recent price movement
    gap_signal = (o - prev_c) / prev_c
    
    # Combined signal: weight liquidity and overnight reversal
    # Smoothing with EMA to stabilize the signal and reduce turnover penalty
    # EMA window chosen to balance sensitivity and persistent alpha
    raw_signal = EMA(liq_reversal - gap_signal, 10)
    
    # Cross-sectional ZSCORE to ensure the factor is beta-neutral by design
    # and emphasizes relative performance within the cross-section
    return ZSCORE(raw_signal)