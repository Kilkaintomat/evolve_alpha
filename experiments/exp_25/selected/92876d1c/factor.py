from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives: prices and volume
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Corwin-Schultz spread estimation proxy (robust liquidity)
    # Uses the high/low ratio to infer the bid-ask spread; less noisy than Amihud
    high_low_ratio = (np.log(h / l) ** 2)
    spread_proxy = EMA(high_low_ratio, 20)
    
    # 2. Parkinson volatility for risk-normalization
    # Intraday range volatility as a structural risk component
    parkinson = high_low_ratio / (4 * np.log(2))
    vol_smooth = EMA(parkinson, 60)
    
    # 3. Structural trend decomposition (Persistence)
    # Captures price level relative to a long-term decay-weighted mean
    # This enforces persistence in the signal, reducing churn
    long_trend = DECAYLINEAR(c, 120)
    short_trend = EMA(c, 20)
    trend_signal = (short_trend / long_trend) - 1.0
    
    # 4. Integrated Alpha: Liquidity risk and trend interaction
    # Signal = (Trend / Vol) * Liquidity_Factor
    # We normalize components to ensure balance
    micro_quality = ZSCORE(spread_proxy) / (ZSCORE(vol_smooth) + 1e-9)
    raw_alpha = ZSCORE(trend_signal) * micro_quality
    
    # 5. Stability Layer: Apply EMA to further suppress daily churn
    # This acts as a final gate on turnover, pushing autocorr towards 0.9
    alpha_smooth = EMA(raw_alpha, 10)
    
    # 6. Final cross-sectional ranking
    # Standardizes the output into a 0-1 range for the long-only harness
    return RANK(alpha_smooth)