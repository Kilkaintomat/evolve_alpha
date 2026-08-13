from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and context for cross-sectional processing
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence as a proxy for liquidity-driven inefficiency
    # Divergence from VWAP captures mean-reverting pressure from institutional trading
    div = (c - vw) / (c + 1e-9)

    # 2. Overnight Gap: Incorporate overnight info reaction
    # Measures the price change from last close to current open, capturing overnight sentiment
    gap = (o - prev_c) / (prev_c + 1e-9)

    # 3. Macro Regime Conditioning: Sensitivity to USDRUB trend
    # Using a 60-day trend to ensure the signal aligns with broader macro cycles
    fx_trend = (usdrub / usdrub.shift(60) - 1)
    
    # 4. Composite signal combining microstructure, overnight information, and macro bias
    # We use (1 - div) to capture the reversal signal from VWAP divergence
    raw_signal = (1 - div) + gap + (0.5 * fx_trend)
    
    # 5. Smoothing and Normalization
    # Use DECAYLINEAR(60) to provide a smooth, persistent information horizon 
    # that drastically lowers the turnover regularizer penalty.
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 6. Final cross-sectional ranking
    # Using RANK instead of ZSCORE is robust across time and avoids outlier-driven distribution shifts
    return RANK(smoothed)