from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Range positioning (c-l)/(h-l) captures intraday strength
    range_pos = (c - l) / (h - l + 1e-9)
    micro_signal = ZSCORE(range_pos)

    # 2. Residual Performance: 30-day dynamic beta neutralization
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Overnight Alpha: Gap mean-reversion component
    gap = -ZSCORE(np.log(o / (c.shift(1) + 1e-9)))

    # 4. Volatility-weighted momentum filter: Parkinson range as a noise filter
    park = np.log(h / (l + 1e-9))**2
    # Filter residual return by relative volatility to reduce signal in noisy regimes
    vol_dampener = park.rolling(10).mean() / (park.rolling(60).mean() + 1e-9)
    vol_adjusted_res = res_ret / (1.0 + vol_dampener)

    # 5. Signal Synthesis: Blend residuals, microstructure, and overnight gaps
    base_alpha = vol_adjusted_res + 0.3 * micro_signal + 0.2 * gap
    
    # 6. Optimized Turnover Control: Slower decay to reduce noise-driven churn
    # Using a 90-day DECAYLINEAR to balance turnover vs alpha persistence
    smoothed = DECAYLINEAR(base_alpha, 90)
    
    # Reduced autoregressive penalty to lower signal_turnover_ann costs
    signal_autocorr = TS_CORR(smoothed, smoothed.shift(1), 10)
    final_signal = smoothed - 0.2 * RANK(signal_autocorr)

    # Return final cross-sectional rank for long-only participation
    return RANK(final_signal)