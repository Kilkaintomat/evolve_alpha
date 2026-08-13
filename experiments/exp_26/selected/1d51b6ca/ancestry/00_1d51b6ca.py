from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for vectorization
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: Intraday gap reversal (Mean Reversion Component)
    # Captures short-term overreaction that tends to revert
    intraday_gap = (o / c.shift(1)) - 1
    overnight_gap = (c / o) - 1
    micro_signal = intraday_gap - overnight_gap

    # 2. Volume-Price Interplay: Correlation between volume and price change
    # High correlation indicates trend conviction; low indicates consolidation
    vol_price_corr = CORR(c.pct_change(), v, 60)

    # 3. Liquidity/Conviction: Volume relative to its 60-day EMA
    # Normalization prevents specific names from dominating due to size
    vol_norm = v / (EMA(v, 60) + 1e-9)

    # 4. Range-based volatility (Parkinson proxy)
    # Normalizing by volatility improves consistency by dampening spikes in volatile assets
    range_vol = (h / (l + 1e-9)).rolling(60).mean()

    # 5. Composite Factor Construction: Multiplicative interaction
    # Liquidity and Conviction are multiplicative to ensure alpha is scaled by volume presence
    # Sign is flipped (-1.0) to rectify the negative RankIC observed in parent metrics
    raw_factor = -1.0 * (micro_signal * vol_price_corr * ZSCORE(vol_norm)) / (range_vol + 1e-9)

    # 6. Smoothing: Increase EMA window to 60-day to reduce turnover and churn
    # Target autocorrelation >= 0.9 to align with selection mechanism requirements
    return EMA(raw_factor, 60)