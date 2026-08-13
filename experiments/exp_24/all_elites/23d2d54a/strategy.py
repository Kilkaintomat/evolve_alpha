from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')

    # Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # Trend Consistency: RSQUARE_T adjusted by Parkinson vol and Amihud liquidity
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    # Reactive Parkinson volatility for tail risk (20-bar window)
    parkinson_ema = EMA(log_range, 20)
    # Amihud liquidity: lower is higher liquidity
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson_ema + 1e-9) * (1.0 - RANK(amihud).clip(0, 1)))

    # Liquidity-Conditioned Momentum
    avg_turnover = turnover.rolling(20).mean() + 1e-9
    abnormal_turnover = np.log(1.0 + turnover / avg_turnover)
    mom = (c / c.shift(60) - 1)
    mom_weighted = RANK(mom) * RANK(abnormal_turnover)

    # Adaptive Regime Filter with neutral zone
    mkt_trend = mkt_ret.rolling(60).mean() / (TS_STD(mkt_ret, 60) + 1e-9)
    # Tanh mapping with a slight dead zone to avoid noisy market regime flips
    regime_mask = np.tanh(mkt_trend * 1.5)

    # Combined Alpha Synthesis
    raw_signal = (0.35 * trend_consistency + 0.35 * mom_weighted + 0.3 * overnight_gap)
    
    # Smoothing with 250-bar window to reduce turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 250) * regime_mask
    
    # Final dampening by Parkinson volatility EMA to manage tail risk
    final_signal = smoothed_signal / (1.0 + RANK(parkinson_ema))
    
    return RANK(final_signal)