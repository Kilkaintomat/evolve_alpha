from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Log-gap z-score helps isolate price pressure from overnight events
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Parkinson range gives more info on intraday volatility than simple returns
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    # Using EMA for volatility dampening as per insight to improve martin_recency
    parkinson_ema = EMA(log_range, 60)
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson_ema + 1e-9))

    # 3. Liquidity-Conditioned Momentum
    # Log-rank transformation of turnover stabilizes the abnormal turnover signal
    avg_turnover = turnover.rolling(20).mean() + 1e-9
    abnormal_turnover = np.log(1.0 + turnover / avg_turnover)
    mom = (c / c.shift(60) - 1)
    mom_weighted = RANK(mom) * RANK(abnormal_turnover)

    # 4. Adaptive Regime Filter
    # Tanh helps map market-wide volatility metrics into a smooth participation filter
    mkt_trend = mkt_ret.rolling(60).mean() / (TS_STD(mkt_ret, 60) + 1e-9)
    regime_mask = np.tanh(mkt_trend * 2.0)

    # 5. Combined Alpha Synthesis
    # Balancing momentum and structural quality factors
    raw_signal = (0.4 * trend_consistency + 0.4 * mom_weighted + 0.2 * overnight_gap)
    
    # 6. Smoothing and Vol-Dampening
    # Reduced decay horizon to 150 to improve reactivity to recent alpha
    smoothed_signal = DECAYLINEAR(raw_signal, 150) * regime_mask
    
    # Final dampening by Parkinson volatility EMA to manage tail risk
    final_signal = smoothed_signal / (1.0 + RANK(parkinson_ema))
    
    return RANK(final_signal)