from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, DECAYLINEAR, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and market data
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    
    # 1. Path quality: distance to rolling 60-day high
    # Provides a measure of trend strength and exhaustion independent of simple momentum
    max60 = TS_MAX(c, 60)
    path_quality = (c - max60) / (max60 + 1e-12)
    
    # 2. Beta-residualization to extract idiosyncratic alpha
    # REGBETA ensures the signal is not just reflecting market-wide beta sensitivity
    beta = REGBETA(ret, mkt, 252)
    residuals = ret - beta.shift(1) * mkt
    resid_trend = EMA(residuals, 20)
    
    # 3. Macro-conditional tilt: condition performance on currency (USDRUB) trend
    # This creates a regime-aware filter to boost signal robustness during macro shifts
    usd_delta = (usd - usd.shift(20)) / (usd.shift(20).abs() + 1e-6)
    
    # Combine idiosyncratic trend with macro context and path quality
    # Interaction term captures the interaction between unique stock skill and macro environment
    raw_factor = (resid_trend * usd_delta) + path_quality
    
    # 4. Smoothing via DECAYLINEAR to manage turnover costs
    # Enforces persistence and raises rank autocorrelation to reduce execution churn
    return DECAYLINEAR(raw_factor, 20)