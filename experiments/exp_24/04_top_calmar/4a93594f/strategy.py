from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    # Using adj_close, ret, and turnover for liquidity-adjusted momentum
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # Using 63-day window to capture recent regime-specific beta sensitivity
    beta = REGBETA(ret, mkt_ret, 63)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Abnormal Volume as a secondary alpha component
    # Measures relative trading activity to identify attention-driven price moves
    # turnover is volume/shares_outstanding, better than raw value for cross-section
    avg_turnover = EMA(turnover, 60)
    abnormal_vol = (turnover / (avg_turnover + 1e-9)).clip(0, 5)

    # 3. Amihud liquidity-adjusted momentum combined with volume anomaly
    # Normalizing residual returns by liquidity to measure price impact
    amihud_score = idiosyncratic_ret / (turnover + 1e-9)
    alpha = amihud_score + 0.3 * abnormal_vol

    # 4. Structural Trend Signal
    # Smoothing over 120 bars to ensure long-term information retention
    # DecayLinear gives more weight to recent information while preserving stability
    smoothed_trend = DECAYLINEAR(alpha, 120)

    # 5. Final Ranking
    # Rank ensures coverage and consistency across the 50-stock universe
    # Provides a continuous signal for the long-only book
    return RANK(smoothed_trend)