from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    # Exogenous context: Brent oil price
    brent = panel['brent'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Overnight Gap: Captures early session reaction to overnight news
    gap = (o / prev_c) - 1.0

    # 2. Macro Tilt: Brent return trend normalization
    # Captures exposure to oil-price regimes common in the MOEX index
    brent_ret = (brent / brent.shift(1)) - 1.0
    brent_trend = EMA(brent_ret, span=120)

    # 3. Liquidity-weighted Institutional Flow
    # Using 60-day correlation to identify conviction while filtering noise
    flow_conviction = CORR(ret, v, 60)

    # 4. Composite Alpha Generation
    # Multiplicative structure gated by macro trend; normalized by volatility
    vol_norm = TS_STD(ret, 20) + 1e-6
    raw_signal = (gap * flow_conviction * brent_trend) / vol_norm

    # 5. Long-Horizon Smoothing
    # 120-bar EMA to force low turnover and high signal persistence
    # This addresses the high turnover regularizer impact noted in the insights
    smoothed_alpha = EMA(raw_signal, span=120)

    # 6. Final cross-sectional ranking
    # RANK ensures robustness in beta-neutral cross-sectional projections
    # and aligns with the expected input for the harness mechanism
    return RANK(smoothed_alpha)