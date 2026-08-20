from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # Trailing 252-day beta estimation provides long-term stability
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity-adjusted momentum
    # Dividing residual returns by value captures the price impact of volume
    # Adding 1e-9 to prevent division by zero in thinly traded names
    amihud_score = idiosyncratic_ret / (v + 1e-9)

    # 3. Structural Trend Signal
    # Smoothing over 120 bars to ensure long-term information retention
    # DecayLinear gives more weight to recent information while preserving stability
    smoothed_trend = DECAYLINEAR(amihud_score, 120)

    # 4. Final Ranking
    # Cross-sectional rank transforms the signal for long-only book construction
    # Rank ensures coverage and consistency across the 50-stock universe
    return RANK(smoothed_trend)