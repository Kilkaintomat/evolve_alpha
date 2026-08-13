from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    # Using adjusted close for returns and volume for flow analysis
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight vs Intraday Decomposition
    # Gap captures overnight sentiment; Intraday captures reaction to the open
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)

    # 2. Flow Conviction: Volume-Return Correlation (60d)
    # Tracks institutional flow persistence; prevents noise-driven reversal signals
    ret = (c / c_prev) - 1.0
    conviction = TS_CORR(ret, v, 60)

    # 3. Macro Regime Modulator: USDRUB 60-day trend scaling
    # Modulates signal strength based on currency stability regime
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    regime_mod = 1.0 - RANK(fx_trend.abs())

    # 4. Additive Alpha Synthesis: Combining flow, microstructure, and macro gating
    # Sign choices balance mean-reversion (intraday) with trend-following (conviction)
    # The regime_mod ensures the signal is dampened during macro-unstable periods
    raw_alpha = (RANK(conviction) - RANK(intraday) - RANK(gap)) * regime_mod

    # 5. Smoothing: 40-day EMA to control turnover
    # Reduces excess churning and aligns with targeted low-turnover regime
    # The previous 5d window was too noisy; 40d aligns with medium-term anomaly horizons
    smoothed_alpha = EMA(raw_alpha, 40)

    # 6. Final cross-sectional normalization for stable execution
    # RANK ensures robustness to outliers for beta-neutral book stability
    return RANK(smoothed_alpha)