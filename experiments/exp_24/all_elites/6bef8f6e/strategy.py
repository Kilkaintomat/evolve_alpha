from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs, prioritizing returns for stationarity
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal based on returns
    # Use log-returns to capture news diffusion; ZSCORE standardizes contribution
    overnight_gap = ZSCORE(np.log((panel['open'].unstack('secid') / (c.shift(1) + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Parkinson range provides robust vol proxy; Rank ensures cross-sectional stability
    log_range = (np.log((high / (low + 1e-9)).clip(1, 10))**2)
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity Friction: Abnormal volume growth and return momentum
    # Captured via abnormal volume to detect institutional flow consistency
    abnormal_vol = vol / (vol.rolling(20).mean() + 1e-9)
    vol_momentum = RANK(abnormal_vol) * RANK(ret.rolling(20).mean())
    
    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    # Tanh provides a smooth transition to dampen signal in high-vol regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(3.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination with longer decay
    # 240/480 decay reduces turnover, targeting the lower bound of autocorrelation
    raw_signal = (0.3 * trend_consistency + 0.4 * vol_momentum + 0.3 * overnight_gap)
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 240) + 0.4 * DECAYLINEAR(raw_signal, 480)) * regime_mask
    
    # 6. Rank-based Volatility adjustment: Final tail-risk management
    # Replaced SIGNEDPOWER with RANK to avoid over-penalizing outliers
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / (RANK(std_adj) + 1e-9)
    
    # Return final cross-sectional rank for long-only book participation
    return RANK(final_signal)