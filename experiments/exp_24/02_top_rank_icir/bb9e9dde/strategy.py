from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MAX, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format (begin x secid) for vectorization
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Intraday vs Overnight gap anomaly
    # Captured as a return differential to identify price exhaustion/momentum
    intraday = (close / (open_p + 1e-9)) - 1
    overnight = (open_p / (close.shift(1) + 1e-9)) - 1
    micro_signal = intraday - overnight

    # 2. Path Quality: Relative strength via distance to 252-day high
    dist_to_high = close / (TS_MAX(close, 252) + 1e-9)

    # 3. Market Regime: Use a slower moving average difference to define trend state
    # Scaled linearly to modulate signal contribution during trending vs range-bound markets
    mkt_trend = (EMA(mkt_ret, 60) - EMA(mkt_ret, 252))
    regime_filter = 1.0 + (mkt_trend * 50)

    # 4. Constructing raw alpha signal
    # Combine microstructure gaps and trend persistence, modulated by market regime
    raw_signal = (RANK(micro_signal) * RANK(dist_to_high)) * regime_filter

    # 5. Market Neutralization: Residualize via cross-sectional ZSCORE
    # This prevents raw return subtraction and preserves the structural signal rank information
    beta = REGBETA(ret, mkt_ret, 60)
    resid_alpha = ZSCORE(raw_signal - (beta.shift(1) * mkt_ret))

    # 6. Smoothing: Reduced window (45 days) to improve responsiveness
    # Balanced to maintain turnover constraint while increasing RankIC information decay
    final_alpha = EMA(resid_alpha, 45)

    # Return final cross-sectional rank
    return RANK(final_alpha)