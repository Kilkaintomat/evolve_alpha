from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields for processing
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Market Neutralization: Isolate idiosyncratic return component using rolling beta
    # This ensures the alpha is not a proxy for index beta exposure
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Amihud-inspired liquidity adjustment: Normalize return by dollar volume
    # Smaller volume names with high residual moves indicate potential microstructure mispricing
    # Using a small epsilon to avoid division by zero
    amihud_signal = neutral_ret / (v + 1e-6)
    
    # 3. Smoothing: EMA(120) to enforce rank stability and reduce turnover penalty
    # A 120-day EMA significantly increases the decay horizon compared to the previous 20-day window
    smoothed = EMA(amihud_signal, 120)
    
    # 4. Cross-sectional ranking: Output factor for long-only book construction
    # RANK ensures a valid cross-sectional ordering for the simulator
    return RANK(smoothed)