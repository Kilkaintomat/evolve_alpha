from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, DECAYLINEAR, REGBETA, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for cross-sectional processing
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Signal: Amihud-inspired liquidity strain (abs_ret / value)
    # Normalizing liquidity impact with SIGNEDPOWER to dampen extreme outlier impacts
    raw_liquidity = SIGNEDPOWER(ret.abs() / (v + 1e-6), 0.5)
    
    # 2. Market Neutralization: Extract idiosyncratic residual return
    # Use 250-day rolling beta to ensure robust market-neutrality
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_signal = ret - (beta.shift(1) * mkt_ret)
    
    # 3. Volatility Scaling: Normalize by 60-day return volatility to dampen regime noise
    # Protects the signal from noise-dominated periods and improves Martin ratio
    vol_norm = TS_STD(ret, 60) + 1e-6
    signal = (neutral_signal * raw_liquidity) / vol_norm
    
    # 4. Two-Stage Smoothing for low-churn persistence
    # Stage A: Decay-linear (30 days) to prioritize recent structural shocks
    decayed = DECAYLINEAR(signal, 30)
    
    # Stage B: Cross-sectional rank followed by long-term EMA (200 days)
    # 200-day EMA significantly reduces annual turnover to favor stability
    ranked = RANK(decayed)
    return EMA(ranked, 200)