from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, EMA, TS_STD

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
    
    # 1. Microstructure: Normalized overnight gap signal
    # Captured as log-return to maintain linearity in signal space
    overnight_gap = np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1))
    gap_signal = ZSCORE(overnight_gap)

    # 2. Path Quality: Reactive trend consistency
    # Window expanded to 20 to reduce noise; parkinson volatility informs structural stability
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=10).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Rank-normalized to suppress extreme volume outliers
    vol_ma = vol.rolling(60).mean()
    mom_weighted = (c / c.shift(60) - 1) * RANK(vol_ma)
    
    # 4. Adaptive Regime Filter: Market volatility-normalized signal conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Signal Synthesis: Weighted combination of core anomalies
    raw_signal = (0.3 * ZSCORE(trend_consistency) + 0.4 * ZSCORE(mom_weighted) + 0.3 * gap_signal)
    
    # 6. Recursive Smoothing: Replaced DECAYLINEAR with EMA for high signal persistence
    # EMA provides recursive memory that significantly lowers turnover compared to window-based decay
    smoothed_signal = EMA(raw_signal, 120) * regime_mask
    
    # 7. Volatility adjustment: Penalize high-volatility names to improve tail-risk management
    # std_adj utilizes 252-day return volatility to scale signals by historical risk
    std_adj = ret.rolling(252, min_periods=60).std() + 1e-9
    final_signal = smoothed_signal / std_adj
    
    # Return cross-sectional rank for long-only book participation
    return RANK(final_signal)