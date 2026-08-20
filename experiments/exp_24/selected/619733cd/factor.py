from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, DECAYLINEAR, REGBETA, SIGNEDPOWER, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format for cross-sectional operations;
    # adj_close is preferred for return calculations.
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Signal: Volume-weighted return impact
    # Amihud proxy (abs_ret / dollar_value) identifies liquidity-strained price movement;
    # SIGNEDPOWER(..., 0.5) dampens extreme liquidity impacts to reduce signal noise.
    raw_liquidity = SIGNEDPOWER(ret.abs() / (v + 1e-6), 0.5)
    
    # 2. Market Neutralization: Estimate and strip idiosyncratic beta risk;
    # 250-day window provides a stable estimate of stock-specific sensitivity.
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_signal = ret - beta.shift(1) * mkt_ret
    
    # 3. Volatility Normalization: Scale signal by recent price volatility;
    # This prevents high-volatility liquidity shocks from overpowering the alpha.
    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-6)
    
    # Combine neutralized return with liquidity strain and volatility scaling.
    signal = neutral_signal * raw_liquidity * vol_scaler
    
    # 4. Multi-Stage Smoothing:
    # Stage A: Decay-linear prioritizes recent shocks (10 days).
    decayed = DECAYLINEAR(signal, 10)
    
    # Stage B: Rank cross-sectionally, then apply a 250-day EMA for persistence.
    # A long window (250) enforces low turnover and structural stability.
    ranked = RANK(decayed)
    return EMA(ranked, 250)