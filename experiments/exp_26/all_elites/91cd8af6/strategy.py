from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data to wide format for vectorized operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price Decomposition: Capture gap and intraday trend movement
    c_prev = c.shift(1)
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)
    
    # 2. Refined Conviction: Combine volume correlation with Amihud liquidity proxy
    # Amihud measures price impact per unit of volume, indicating liquidity stress
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    conviction = CORR(ret, v, 60) - RANK(amihud)

    # 3. Macro Regime Gate: Filter signals using RANK of macro trend to avoid hard thresholding
    macro_trend = (usdrub / usdrub.shift(60) - 1.0)
    regime_gate = RANK(macro_trend)

    # 4. Parkinson Volatility: RANK-based non-linear scaling for robust volatility adjustment
    log_range_sq = (np.log(h / (l + 1e-9)))**2
    parkinson_vol = log_range_sq.rolling(20).mean()
    vol_scaler = RANK(parkinson_vol)

    # 5. Composite Mechanism: Combine trend, gap, and conviction with regime gating
    # Smoothing window increased to 90 with DECAYLINEAR to lower turnover penalty
    trend = 0.4 * gap + 0.6 * intraday
    raw_signal = (trend * conviction) * regime_gate * (1.0 - vol_scaler)
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # 6. Beta-Neutralization: Remove market beta component to isolate alpha
    beta = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta.shift(1) * mkt)

    # Final cross-sectional standardization for stable ranking
    return ZSCORE(neutral_signal)