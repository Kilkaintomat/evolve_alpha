from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context data for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    ret = close.pct_change()
    
    # 1. Overnight Gap component
    # Captures microstructure friction across the market open.
    gap = np.log(open_p / close.shift(1))
    
    # 2. Faster liquidity flow proxy (5-day window)
    # Captures participation intensity relative to price direction; 
    # shorter window reacts faster to liquidity shocks.
    flow = CORR(ret, volume, 5)
    
    # 3. Macro-liquidity conditioning (RUONIA rate)
    # Incorporate interest rate trend as a multiplier to the microstructure signal.
    ruonia_trend = ruonia.pct_change(5)
    macro_signal = (flow + gap) * ruonia_trend
    
    # 4. Drawdown limiting constraint
    # Subtracting realized volatility to dampen signal during unstable market regimes.
    realized_var = ret.rolling(10).var()
    raw_alpha = macro_signal - 0.1 * realized_var
    
    # 5. Dual-stage Smoothing to control turnover
    # EMA with 40-bar and 20-bar buffers to reduce churn and stabilize ranks.
    smoothed = EMA(EMA(raw_alpha, 40), 20)
    
    # 6. Rank normalization for stable beta-neutral projection
    # Rank ensures cross-sectional stability across the 50-name liquid universe.
    return RANK(smoothed)