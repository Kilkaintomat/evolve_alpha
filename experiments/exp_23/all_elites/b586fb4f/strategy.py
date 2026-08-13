from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Momentum: 20-day price trend
    price_trend = (c - SHIFT(c, 20)) / (SHIFT(c, 20) + 1e-12)

    # 2. Intraday pressure: VWAP deviation captures microstructure inefficiency
    price_vwap_dev = (c / (vwap + 1e-12)) - 1.0

    # 3. Volatility scaling: penalize unstable periods to improve Martin recency
    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-12)

    # 4. Construct base alpha signal with cross-component interaction
    raw_signal = price_trend * price_vwap_dev * vol_scale

    # 5. Apply 60-day smoothing to reduce churn and turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 6. Beta-neutralization: remove market sensitivity (B2 improvement)
    beta = REGBETA(smoothed_signal, mkt, 252)
    neutral_alpha = smoothed_signal - beta.shift(1) * mkt

    # 7. Final cross-sectional ranking
    return RANK(neutral_alpha)