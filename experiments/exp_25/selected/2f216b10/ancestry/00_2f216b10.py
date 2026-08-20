from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Theoretical Parkinson Volatility (Log-Range)
    # Uses log(h/l)^2 / (4 * ln(2)) to estimate vol without return noise
    log_range = np.log(h / (l + 1e-9))
    parkinson = (log_range ** 2) / (4.0 * np.log(2.0))
    # Smooth vol to avoid capturing daily microstructure spikes
    vol_smooth = EMA(parkinson, 60)
    
    # 2. Abnormal Volume for Liquidity Conditioning
    # Weight signals by liquidity to ensure we avoid low-volume traps
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)
    
    # 3. Microstructure Friction: Price vs. Recent Mean
    # Use close vs 5-day EMA to capture deviation from recent trend
    price_mean = EMA(c, 5)
    friction = (c - price_mean) / (c + 1e-9)
    
    # 4. Integrated Signal
    # Interaction: Friction * Liquidity / Volatility
    # Favors liquid stocks with stable trends, penalizes high-vol erratic behavior
    raw_alpha = friction * abn_vol / (vol_smooth + 1e-9)
    
    # 5. Long-Horizon Smoothing (126 days)
    # Dramatic reduction in signal churn to optimize for turnover regularizer
    smoothed_alpha = EMA(raw_alpha, 126)
    
    # 6. Return RANK to align with long-only constraints
    return RANK(smoothed_alpha)