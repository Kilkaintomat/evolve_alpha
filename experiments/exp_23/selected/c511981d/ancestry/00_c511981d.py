from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Microstructure: Overnight gap component with trend-following conditionalization
    # Gap reversal is only performed if it aligns with the 252-day trend to avoid counter-trend drift
    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
    trend_252 = (close / close.shift(252)) - 1.0
    micro_gap = -gap * np.sign(trend_252)

    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
    # Extended decay to 500 to improve signal persistence and significantly reduce turnover
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 500)

    # 4. Residual Momentum: Isolate idiosyncratic component (500-bar decay for ultra-low turnover)
    # Extended decay improves persistence and reduces signal churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 500)

    # 5. Macro-Regime Filter: Scale relative to USDRUB trend to adapt to macro volatility regimes
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    raw_signal = (momentum - (0.05 * vwap_divergence) + (0.02 * micro_gap)) * (1.0 + usd_trend)

    # 6. Volatility adjustment and liquidity filtering
    # Normalizing by rank-scaled volatility proxy to ensure uniform signal distribution across the cross-section
    vol_dampener = RANK(TS_STD(ret, 20) + 1e-9)
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    final_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * RANK(-amihud) / (vol_dampener + 1e-6)

    # 7. Final cross-sectional normalization consistent with book constraints
    return RANK(final_signal)