from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Use RANK() instead of ZSCORE for cross-sectional robustness
    overnight_gap = np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1))
    gap_signal = RANK(overnight_gap)

    # 2. Path Quality: Reactive trend consistency
    # Using log-transformed range volatility to improve stability against outliers
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(20, min_periods=10).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60)) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Using RANK to suppress extreme volume outliers
    vol_ma = vol.rolling(60).mean()
    mom_weighted = (c / c.shift(60) - 1) * RANK(vol_ma)

    # 4. Liquidity-Beta Anomaly: Sensitivity to Amihud-like shocks
    # Capture cross-sectional liquidity risk relative to market turnover
    amihud = (ret.abs() / (vol + 1e-9))
    liquidity_beta = RANK(amihud) * RANK(turnover)

    # 5. Adaptive Regime Filter: Market volatility-normalized signal conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 6. Signal Synthesis: Weighted combination using RANK components for stability
    raw_signal = (0.25 * RANK(trend_consistency) + 
                  0.30 * RANK(mom_weighted) + 
                  0.25 * gap_signal - 
                  0.20 * liquidity_beta)

    # 7. Recursive Smoothing: Long-half-life EMA to increase signal persistence and lower turnover
    # 252-bar half-life reduces churn significantly compared to previous 120-bar EMA
    smoothed_signal = EMA(raw_signal, 252) * regime_mask

    # 8. Volatility adjustment: Final signal scaling by historical risk
    std_adj = ret.rolling(252, min_periods=60).std() + 1e-9
    final_signal = smoothed_signal / std_adj

    # Return final rank for long-only book participation
    return RANK(final_signal)