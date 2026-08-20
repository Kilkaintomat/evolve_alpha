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

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    # Using rank(val) ensures we focus on high-conviction volume sessions
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Microstructure: Overnight gap component
    # Capture mean-reversion of overnight gaps vs intraday moves; rank normalization reduces noise sensitivity
    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
    intraday = (close / (open_p + 1e-6)) - 1.0
    micro_gap = -gap * RANK(intraday.abs() + 1e-6)

    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
    # Increased decay to 252 to improve signal persistence and reduce autocorrelation
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 252)
    
    # 4. Residual Momentum: Isolate idiosyncratic component (252-bar decay for stability)
    # Extended decay improves persistence and reduces signal churn compared to the 200-bar baseline
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 5. Integrate microstructure, gap, and momentum
    raw_signal = momentum - (0.1 * vwap_divergence) + (0.05 * micro_gap)
    
    # 6. Volatility adjustment and liquidity filtering
    # Normalizing by 252-day Parkinson proxy and adding a 20-day volatility dampener to improve Calmar
    vol_short = TS_STD(ret, 20) + 1e-9
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) * vol_short + 1e-6)
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    final_signal = scaled_signal * RANK(-amihud)

    # 7. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)