from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Market-neutral microstructure alpha using volume-weighted liquidity dynamics.
    Combines Amihud-style impact with relative volume intensity to capture
    transient price pressure while suppressing market-driven momentum.
    """
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Signal: Volume-weighted return impact
    # Amihud proxy: Absolute return scaled by dollar volume
    # Captured as (abs_ret / value) to identify liquidity-strained price movement
    raw_liquidity = (ret.abs() / (v + 1e-6))
    
    # 2. Market Neutralization: Remove market beta exposure
    # Use 250-day rolling beta to ensure the signal is idiosyncratic
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_signal = ret - beta.shift(1) * mkt_ret
    
    # Interaction of liquidity strain and residual returns
    # High liquidity strain + divergence from beta-neutral expectations
    signal = neutral_signal * raw_liquidity
    
    # 3. Two-Stage Smoothing
    # Stage A: Decay-linear to prioritize recent microstructure shocks (10 days)
    decayed = DECAYLINEAR(signal, 10)
    
    # Stage B: Cross-sectional rank then long-term EMA for persistence (60 days)
    # Reduces turnover by anchoring the rank in a slower moving average
    ranked = RANK(decayed)
    return EMA(ranked, 60)