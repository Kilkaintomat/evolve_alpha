from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence using ZSCORE for cross-sectional robustness
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = ZSCORE(vwap_div) * RANK(val)

    # 2. Volatility term structure: ratio of short-term to long-term Parkinson range
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = DECAYLINEAR(park, 20)
    vol_long = DECAYLINEAR(park, 120)
    vol_ts = vol_short / (vol_long + 1e-6)

    # 3. Overnight Gap: Capture information leakage from close to open
    gap = (open_p / close.shift(1)) - 1.0

    # 4. Residual Momentum: Idiosyncratic component with macro-trend modulation
    # Extends decay window to 180 days to reduce churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 180) * (1.0 + RANK(usd_trend))

    # 5. Integrated Alpha Construction with clipping to handle extreme values
    # Clipping at [-3, 3] standard deviations avoids noise-driven ranking flips
    raw_signal = (momentum + 0.5 * gap - 0.2 * vwap_signal) / (np.sqrt(vol_long) * vol_ts + 1e-6)
    clipped_signal = raw_signal.clip(-3, 3)

    # 6. Amihud filter with longer window to reduce turnover
    amihud = (ret.abs() / (val + 1e-10)).rolling(120).median()
    final_signal = clipped_signal * RANK(-amihud)

    # 7. Final cross-sectional normalization
    return ZSCORE(final_signal)