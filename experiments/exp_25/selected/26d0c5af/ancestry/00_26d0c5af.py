from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight Gap with Range Normalization
    # Scaling the gap by the intraday range (high-low) normalizes the information surprise.
    # Using RANK to ensure portability across different volatility regimes.
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    parkinson_range = (high - low) / (close + 1e-9)
    normalized_gap = RANK(gap) / (RANK(parkinson_range) + 0.1)
    
    # 2. VWAP Pressure (Intraday Micro-friction)
    # Close relative to VWAP acts as a mean-reverting signal.
    # Using rank to avoid sensitivity to absolute price outliers.
    vwap_pressure = RANK(close / (vwap + 1e-9))
    
    # 3. Abnormal volume for liquidity conditioning
    # Conditioning on relative volume helps avoid trades in illiquid or noise-heavy stocks.
    abn_vol = RANK(volume / (TS_MEAN(volume, 60) + 1e-9))
    
    # 4. Multi-scale component fusion
    # Additive combination prevents extreme outlier dominance observed in multiplicative models.
    # We decay the signals over 60 days to stabilize the ranking and reduce turnover.
    raw_signal = DECAYLINEAR(normalized_gap - vwap_pressure, 60) * abn_vol
    
    # 5. Final cross-sectional output
    # RANK ensures the output is a valid cross-sectional alpha factor.
    return RANK(raw_signal)