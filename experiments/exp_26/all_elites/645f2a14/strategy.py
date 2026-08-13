from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, DECAYLINEAR, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')

    # 1. Volume-Weight Price Momentum (Persistence Mechanism)
    # Capturing long-term trend strength with volume conviction
    ret = adj_close / adj_close.shift(20) - 1.0
    vw_momentum = EMA(ret * volume, 40) / (EMA(volume, 40) + 1e-9)

    # 2. Market Lead-Lag Interaction (Regime Adaptation)
    # Normalizing signal by lagged market returns to isolate stock-specific alpha
    market_interaction = mkt_ret.shift(1)
    alpha_signal = vw_momentum * market_interaction

    # 3. Volatility Normalization
    # Damping signals in high-volatility regimes to prevent turnover spikes
    vol_adj = TS_STD(ret, 60) + 1e-9
    norm_alpha = alpha_signal / vol_adj

    # 4. Persistence Enforcement via DECAYLINEAR
    # Longer memory (60 days) reduces churn and lowers turnover penalty
    smoothed_alpha = DECAYLINEAR(norm_alpha, 60)

    # 5. Cross-sectional Ranking
    # RANK ensures distributional stability for the beta-neutral book projection
    return RANK(smoothed_alpha)