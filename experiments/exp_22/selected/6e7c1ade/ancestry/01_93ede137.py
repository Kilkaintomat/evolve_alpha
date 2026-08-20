from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction.
    # Using high/low ratios to penalize illiquid names that survive turnover screens.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Trend Quality: R-squared of price trend over 30 days.
    # Captures trend consistency rather than just raw return.
    linearity = RSQUARE_T(c, 30)
    
    # 3. Abnormal Volume: Relative turnover ratio (60d window).
    # Identifies liquidity flow pressure as an alpha signal.
    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
    vol_weight = RANK(turnover_ratio)
    
    # 4. Volatility-Normalization: Rank-based scaling to avoid extreme values.
    # Replaces raw division by TS_STD to be robust against market shocks.
    vol_norm = RANK(TS_STD(r, 20))
    
    # 5. Composite signal construction.
    # Combining trend linearity, volume confirmation, and microstructure liquidity penalty.
    # We subtract cs_spread to avoid illiquid assets.
    raw_signal = (linearity * vol_weight) / (vol_norm + 1e-9) - 0.5 * cs_spread
    
    # 6. Final cross-sectional ranking.
    # Final ranking serves as the input to the long-only book simulation.
    return RANK(raw_signal)