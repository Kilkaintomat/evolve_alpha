from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime dampener: USDRUB momentum to stabilize signal in FX-sensitive regimes
    macro_regime = RANK(usdrub.pct_change(10))

    # 2. Liquidity-conviction: Use Median turnover (ADV) to avoid volume-trending bias
    adv = val.rolling(60).median()
    rel_vol = val / adv.replace(0.0, np.nan)

    # 3. Overnight gap: Sentiment signal scaled by relative volume conviction
    gap = (o / c.shift(1)) - 1.0
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 4. Trend Quality: 20-day risk-adjusted momentum to reduce noise
    # This replaces the high-churn 5-day squared trend
    trend = (c - c.shift(20)) / (c.rolling(20).std() + 1e-9)
    trend_signal = RANK(trend)

    # 5. Microstructure: Parkinson range as a volatility-of-volatility proxy
    hl_ratio = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    micro_signal = RANK(hl_ratio)

    # 6. Composite construction: Integrating macro-regime and trend-quality
    # Balancing structural anomalies with regime-aware weights
    raw_signal = trend_signal + 0.5 * overnight_gap - 0.5 * micro_signal + 0.3 * macro_regime

    # 7. Final scaling & Smoothing: 20-day decay to balance turnover with responsiveness
    # Capping ZSCORE at +/- 3 mitigates outlier impact
    norm_signal = ZSCORE(raw_signal).clip(-3.0, 3.0)
    return DECAYLINEAR(norm_signal, 20)