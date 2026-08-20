from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack raw data for microstructure modeling
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Parkinson Range Volatility (High/Low log-ratio)
    # Captures noise/volatility regimes to dampen signal in erratic periods
    parkinson = (h / (l + 1e-9)).apply(np.log).pow(2).rolling(60).mean().pow(0.5)
    
    # 2. Corwin-Schultz inspired spread proxy (High/Low ratio)
    # Provides information about liquidity risk premium independent of momentum
    spread_proxy = (h / (l + 1e-9)).rolling(20).mean()

    # 3. Volume-Weighted Price Trend (Conviction measure)
    # Uses volume to validate the directionality of moves
    vw_trend = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)

    # 4. Composite signal with non-linear interaction
    # Normalize by inverse Parkinson volatility to focus on stable trends
    raw_signal = vw_trend / (parkinson + 1e-9) / (spread_proxy + 1e-9)

    # 5. Smoothing and Ranking
    # Use a 30-day DECAYLINEAR to improve responsiveness compared to 120-day EMA
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Normalize to cross-sectional ranks for B2 projection stability
    return RANK(smoothed)