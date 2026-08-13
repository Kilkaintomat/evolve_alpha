from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for factor calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Corwin-Schultz Spread Proxy: Estimate liquidity based on high-low ratios
    # Uses the ratio of daily ranges to proxy the bid-ask spread
    high_low_sum = (np.log(high / low)**2)
    c_s_spread = EMA(high_low_sum, span=20)
    
    # 2. Parkinson Volatility: EMA smoothed for dynamic regime tracking
    # Replacing static median with EMA allows faster adaptation to changing vol
    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_regime = EMA(parkinson, span=60)
    
    # 3. Liquidity-Adjusted Momentum
    # Combining trend strength (smoothed) with liquidity cost (spread)
    # Normalizing by volatility to focus on risk-adjusted signal
    trend_strength = EMA(ret, span=20)
    raw_signal = (trend_strength / (c_s_spread + 1e-9)) / (vol_regime + 1e-9)
    
    # 4. Long-Horizon Smoothing: 90-day EMA to reduce churn
    # Lower churn reduces turnover_reg and improves rank consistency
    smoothed = EMA(raw_signal, span=90)
    
    # 5. Final Ranking for Beta-Neutral projection
    # Simple rank avoids noise amplification from non-linear power transforms
    return RANK(smoothed)