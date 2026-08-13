from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum component: 60-day price change normalized by ruble value
    # Using normalized returns to focus on price trend consistency
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Overnight sentiment: Capture gap component independent of 60-day trend
    gap = (o / SHIFT(c, 1)) - 1.0

    # 3. Liquidity interaction: Abnormal relative volume
    # Captured as ratio of current volume to 60-day moving trend
    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 60)

    # 4. Composite signal with multiplicative interaction
    # Multiplicative interaction (RANK(mom) * RANK(norm_vol)) prioritizes momentum supported by high liquidity
    # SIGNEDPOWER(..., 1.5) provides non-linear emphasis on the extreme cross-sectional tails
    raw_mom = SIGNEDPOWER(RANK(mom), 1.5)
    raw_vol = SIGNEDPOWER(RANK(norm_vol), 1.5)
    raw_gap = RANK(gap)

    # 5. Risk-adjustment: Subtracting Parkinson volatility to filter lottery-risk
    parkinson_vol = np.log(h / l)**2
    
    # Final signal construction: additive components with interaction term
    alpha_raw = (raw_mom * raw_vol) + (0.5 * raw_gap) - (0.5 * RANK(parkinson_vol))

    # 6. Smoothing: 40-day EMA to reduce turnover while remaining more responsive than 60-day EMA
    # A shorter window improves signal decay and response to new market information
    final_factor = EMA(alpha_raw, 40)

    return final_factor