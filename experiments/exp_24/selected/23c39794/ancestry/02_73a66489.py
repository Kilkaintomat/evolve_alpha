from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized range positioning (c-l)/(h-l)
    # Provides a measure of relative intra-day price strength
    range_pos = (c - l) / (h - l + 1e-9)
    micro_signal = ZSCORE(range_pos)

    # 2. Residual Performance: 30-day dynamic beta neutralization
    # Tighter window tracks systemic correlation shifts
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Volatility Term Structure Filter
    # Ratio of short-term (5d) to long-term (40d) Parkinson range
    # throttles signal when short-term vol spikes relative to long-term volatility regime
    park = np.log(h / (l + 1e-9))**2
    vol_term_structure = park.rolling(5).mean() / (park.rolling(40).mean() + 1e-9)
    stability_scaler = 1.0 / (1.0 + vol_term_structure)

    # 4. Signal Synthesis
    # Combine residuals and microstructure with the volatility-term throttle
    base_alpha = res_ret + 0.4 * micro_signal
    conditioned_alpha = base_alpha * stability_scaler
    
    # 5. Turnover Control: Increased smoothing + autoregressive penalty
    # DECAYLINEAR reduces churn compared to simple EMA; 0.4 weight on autocorr penalty
    smoothed = DECAYLINEAR(conditioned_alpha, 60)
    signal_autocorr = TS_CORR(smoothed, smoothed.shift(1), 10)
    final_signal = smoothed - 0.4 * RANK(signal_autocorr)

    # Final cross-sectional ranking for long-only book participation
    return RANK(final_signal)