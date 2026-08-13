from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    prev_c = adj_c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
    # Measures intraday price range friction as a proxy for liquidity
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()
    
    # 2. Intraday Microstructure: Close-to-VWAP momentum capture
    # Captures intraday trend exhaustion relative to volume-weighted pricing
    intraday_momentum = (c - vwap) / (vwap + 1e-9)
    
    # 3. Path Quality: Distance to 252-day high normalized by relative volume-price range
    # Replaces static volatility with (high-low)/vwap for trade-activity scaling
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0
    rel_vol = (high - low) / (vwap + 1e-9)
    path_quality = dist_high / (rel_vol + 1e-6)
    
    # 4. Market Regime Filter using tanh for stable trend-state scaling
    # Smoother transitions prevent aggressive signal switching during consolidation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(10 * (mkt_ema_fast - mkt_ema_slow))
    
    # 5. Composite Alpha Construction
    # Combine microstructure, intraday momentum, and path quality
    raw_signal = -0.2 * RANK(cs_spread) + 0.3 * RANK(intraday_momentum) + 0.5 * RANK(path_quality)
    
    # Apply non-linear power transform for tail-sensitivity adjustment
    transformed_signal = SIGNEDPOWER(raw_signal, 0.5)
    
    # Beta-neutralize the signal to isolate stock-specific skill
    beta = REGBETA(transformed_signal, mkt_ret, 60)
    alpha_signal = transformed_signal - (beta.shift(1) * mkt_ret)
    
    # 6. Apply regime filtering to the residualized alpha and smooth
    final_signal = alpha_signal * regime_filter
    
    # Smoothing: 90-day DECAYLINEAR balances signal turnover and persistence
    final_alpha = DECAYLINEAR(final_signal, 90)
    
    # Return final cross-sectional rank for long-only execution
    return RANK(final_alpha)