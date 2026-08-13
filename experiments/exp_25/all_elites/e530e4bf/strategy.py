from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: Prices for technicals, Value for Liquidity, USDRUB for macro regime
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Overnight gap component to capture structural overnight sentiment
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    gap_score = RANK(gap)

    # 2. Standardized Amihud-inspired illiquidity penalty
    # Standardizing across cross-section prevents outliers from dominating
    illiquidity = (h - l) / (val + 1e-9)
    liquidity_score = ZSCORE(illiquidity)
    
    # 3. Price momentum conditioned on abnormal volume
    # Capture persistence while scaling by liquidity to avoid trapping the book
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)
    price_mom = RANK(c / c.shift(20) - 1.0)
    signal = price_mom * RANK(abn_vol)
    
    # 4. Macro regime conditioning
    # Use directional USDRUB trend for dynamic regime identification
    macro_regime = RANK(DELTA(usdrub, 20))
    
    # 5. Final alpha integration and turnover control
    # Shortened decay window (10) improves responsiveness to microstructure shifts
    raw_alpha = (signal + gap_score) * (1.0 - 0.3 * RANK(liquidity_score)) * macro_regime
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # 6. Cross-sectional ranking ensures stable long-only selection
    return RANK(smoothed_alpha)