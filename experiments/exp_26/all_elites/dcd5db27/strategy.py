from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, ZSCORE, TS_MEAN, TS_RANK, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Multi-horizon momentum to capture diverse information decay stages
    # Combining multiple horizons improves signal robustness and IC
    m20 = (c / SHIFT(c, 20)) - 1
    m60 = (c / SHIFT(c, 60)) - 1
    m120 = (c / SHIFT(c, 120)) - 1
    momentum = (m20 * 0.2) + (m60 * 0.3) + (m120 * 0.5)
    
    # 2. Path Quality: identify stocks with consistent upward trends
    # TS_RANK over 252 days prioritizes names with stable price histories
    path_quality = TS_RANK(c, 252)
    
    # 3. Macro Regime: Sign of USDRUB move filters systemic currency noise
    # SIGN captures regime direction without overreacting to extreme macro spikes
    macro_regime = SIGN(DELTA(usdrub, 60))
    
    # 4. Liquidity: use ZSCORE of relative volume to handle turnover spikes
    avg_v = TS_MEAN(v, 60)
    rel_v = v / (avg_v + 1e-9)
    
    # 5. Composite signal: Blend momentum, quality, and regime
    # Smoothed with a 60-day EMA to reduce transaction costs and turnover
    raw_alpha = momentum * path_quality * macro_regime * rel_v
    smoothed = EMA(raw_alpha, span=60)
    
    # Final cross-sectional normalization for stable ranking
    return ZSCORE(smoothed)