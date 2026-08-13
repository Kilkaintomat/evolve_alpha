from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Improved spread proxy, liquidity-weighted to reduce noise
    # Using rank-based liquidity weighting to dampen noisy microstructure regimes
    spread_raw = (h / l) - 1.0
    liquidity_weight = RANK(turnover.rolling(20).mean())
    spread_proxy = spread_raw * liquidity_weight

    # 2. Macro-conditioned tilt: Sensitivity to USDRUB and Brent
    # Captures regime-consistent alpha by measuring sensitivity to key macro drivers
    macro_sensitivity = CORR(ret, usdrub, 30) + CORR(ret, brent, 30)

    # 3. Institutional Trend: 60-day return-volume correlation identifies conviction
    flow_conviction = CORR(ret, v, 60)

    # 4. Composite Alpha Generation: Combine microstructure, macro sensitivity, and flow
    # Interaction term balances macro-exposure with liquidity-gated institutional trend
    raw_signal = (macro_sensitivity * flow_conviction) / (spread_proxy.rolling(20).mean() + 1e-6)

    # 5. Temporal Smoothing: Increased window to 120-bar EMA to address excess turnover
    # Higher persistence improves signal conviction and reduces churn costs
    smoothed_alpha = EMA(raw_signal, 120)

    # 6. Final cross-sectional normalization: Ensure robust distribution for beta-neutral projection
    # ZSCORE keeps the alpha distribution centered and normalized for the orthogonal projection
    return ZSCORE(RANK(smoothed_alpha))