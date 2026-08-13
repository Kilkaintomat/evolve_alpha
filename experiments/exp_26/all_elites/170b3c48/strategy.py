from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract components: Price, Volume, and Return
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: Intraday gap (open/close.shift(1)) vs Overnight (close/open) to capture mean reversion
    intraday_gap = (o / c.shift(1)) - 1
    overnight_gap = (c / o) - 1
    micro_signal = intraday_gap - overnight_gap

    # 2. Volume-Price Interplay: Correlation between volume and price change
    # High correlation often indicates trend conviction; low indicates consolidation
    vol_price_corr = CORR(c.pct_change(), v, 60)

    # 3. Abnormal Liquidity: Volume relative to its 60-day EMA
    # Normalization prevents specific names from dominating due to absolute size
    vol_norm = v / (EMA(v, 60) + 1e-9)

    # 4. Range-based volatility proxy (Parkinson)
    # Normalizing by volatility improves the Martin ratio by dampening signal spikes
    range_vol = (h / (l + 1e-9)).rolling(60).mean()

    # 5. Composite Factor Construction
    # Combining microstructure, trend conviction, and liquidity-pressure filters
    # Additive structure helps keep cross-sectional values stable
    raw_factor = (micro_signal * 0.5) + (vol_price_corr * 0.3) + (vol_norm * 0.2)
    factor = raw_factor / (range_vol + 1e-9)

    # 6. Smoothing: 20-day EMA to reduce signal turnover/churn
    # Target autocorrelation >= 0.9 to align with selection mechanism requirements
    return EMA(factor, 20)