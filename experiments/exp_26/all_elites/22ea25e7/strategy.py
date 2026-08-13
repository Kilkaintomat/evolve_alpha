from __future__ import annotations
import pandas as pd
from helper import SCALE, TS_SUM, SHIFT, TS_CORR, ZSCORE, EMA, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price and volume data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    curr = panel['usdrub'].unstack('secid')  # Macro context: USDRUB
    
    # 1. Slow Component: Trend-following momentum (weekly reversal to mean)
    # Smoothed with a 20-day EMA to reduce responsiveness to noise
    momentum_leg = EMA(TS_SUM(c, 7) / 7 - c, 20)
    
    # 2. Fast Component: Microstructure reversal (3-day drift against VWAP)
    # Captured via correlation of VWAP with recent lagged price changes
    micro_leg = TS_CORR(vw, SHIFT(c, 3), 60)
    
    # 3. Macro-conditioning: Interaction with USDRUB trend
    # Capture regime-specific sensitivity by conditioning on the sign of the recent 20-day trend
    usd_trend = DELTA(curr, 20)
    macro_weight = (usd_trend / (usd_trend.abs() + 1e-9))
    
    # 4. Composite Synthesis
    # ZSCORE balances the inputs to prevent any single volatility regime from dominating
    factor = ZSCORE(momentum_leg) + 0.5 * ZSCORE(micro_leg)
    
    # Apply macro-regime tilt to prioritize performance in specific FX environments
    # This interaction helps reduce drawdown in regimes where price/vol correlations shift
    final_factor = factor * macro_weight
    
    return ZSCORE(final_factor)