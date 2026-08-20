from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, TS_RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data to wide format for vectorized operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price Decomposition: Capture gap and intraday trend movement
    c_prev = c.shift(1)
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)
    
    # 2. Microstructure: Volume-price correlation within 60-day window
    # Measures conviction in the price action
    conviction = CORR(ret, v, 60)

    # 3. Macro Regime Gate: Filter signals by relative USDRUB trend to adapt to FX influence
    macro_trend = (usdrub / usdrub.shift(60) - 1.0)
    # Replace rigid sigmoid with TS_RANK for adaptive, regime-neutral scaling
    regime_gate = TS_RANK(macro_trend, 120)

    # 4. Parkinson Volatility: Non-linear scaling for stable volatility normalization
    # Using a rank-based transform on Parkinson vol to dampen extreme spikes
    log_range_sq = (np.log(h / (l + 1e-9)))**2
    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
    vol_scaler = 1.0 / (TS_RANK(parkinson_vol, 60) + 0.1)

    # 5. Composite Mechanism: Combine trend, gap, and conviction with regime gating
    # Applying extended EMA smoothing (120) to significantly reduce rank churn
    trend = 0.4 * gap + 0.6 * intraday
    raw_signal = (trend * conviction) * regime_gate * vol_scaler
    smoothed_signal = EMA(raw_signal, 120)

    # 6. Beta-Neutralization: Remove market beta component to isolate alpha
    beta = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta.shift(1) * mkt)

    # Final cross-sectional standardization for stable ranking
    return ZSCORE(neutral_signal)