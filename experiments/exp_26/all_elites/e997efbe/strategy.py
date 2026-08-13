from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, ZSCORE, TS_CORR, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure dynamics
    c = panel['close'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Amihud-lite (Return to Value Turnover)
    # Captures price impact per unit of dollar volume, identifying liquidity-sensitive alpha
    daily_ret = adj / adj.shift(1) - 1.0
    amihud = (daily_ret.abs() / (val + 1e-6)).rolling(20).mean()
    
    # 2. Price-Volume Correlation: Measures conviction
    # High correlation between volume and price moves often precedes mean reversion
    pv_conviction = TS_CORR(daily_ret, v, 40)
    
    # 3. Residual Beta-Component: Isolate idiosyncratic price action
    # Residualize returns to market to focus on firm-specific alpha rather than beta-exposure
    beta = (TS_CORR(daily_ret, mkt, 250) * (TS_STD(daily_ret, 250) / (TS_STD(mkt, 250) + 1e-9))).shift(1)
    residual_alpha = daily_ret - beta * mkt
    
    # 4. Composite signal combining liquidity cost and residual momentum
    # Z-scoring forces components to equal weights before aggregation
    raw_signal = ZSCORE(-amihud) + ZSCORE(pv_conviction) + ZSCORE(residual_alpha.rolling(10).mean())
    
    # 5. Low-churn smoothing
    # DECAYLINEAR (60) forces a slower, more stable ranking to minimize turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Final ranking based on smoothed liquidity and residual conviction
    return RANK(smoothed_signal)