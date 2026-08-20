from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz-like spread proxy
    # High/Low ratio captures widened spreads indicative of liquidity stress
    spread = l / (h + 1e-8)
    
    # 2. Macro-Regime: Smooth FX-trend modulator
    # Tanh provides a continuous non-linear dampener for macro shocks
    fx_trend = fx.rolling(20).mean().diff(20)
    regime_mod = np.tanh(10 * fx_trend)
    
    # 3. Alpha construction: Spread modulated by FX regime
    # High spread during adverse macro regimes suggests liquidity-driven reversal alpha
    raw_signal = spread * regime_mod
    
    # 4. Residualization: Isolate idiosyncratic component from market beta
    # 120-day window provides a balanced estimate of stock-specific beta
    beta = REGBETA(ret, mkt, 120)
    resid = raw_signal - (beta.shift(1) * mkt)
    
    # 5. Smoothing: DECAYLINEAR reduces turnover better than EMA
    # A 40-day horizon balances signal persistence with turnover costs
    smoothed = DECAYLINEAR(resid, 40)
    
    # 6. Rank: Enforce cross-sectional order for long-only book stability
    # RANK is robust to scaling outliers which improves IC stability
    return RANK(smoothed)