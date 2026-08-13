from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data components for wide-format computation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Parkinson Range Volatility: captures intraday range efficiency
    # Using rolling 20-bar window for stability
    parkinson = (h / l).apply(lambda x: x.rolling(20).apply(lambda y: (y**2).mean())**0.5)
    
    # Price momentum: 20-day return
    price_momentum = DELTA(c, 20) / c
    
    # Abnormal volume: rank-based measure of current volume relative to 60-day average
    # Using RANK improves stability over raw ratios which can spike on low volume
    rel_turnover = v / TS_MEAN(v, 60)
    abnormal_vol = RANK(rel_turnover)
    
    # Combine components: momentum scaled by liquidity and range volatility
    # The denominator penalizes high vol/low liquidity stocks
    raw_signal = price_momentum * abnormal_vol / (parkinson + 1e-9)
    
    # Apply DECAYLINEAR smoothing to reduce churn and high turnover costs
    # This forces the signal to capture persistence rather than daily noise
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Return cross-sectional rank for stable long-only ranking
    return RANK(smoothed_signal)