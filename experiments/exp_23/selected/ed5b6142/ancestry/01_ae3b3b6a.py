from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Mean-reverting overnight gap anomaly
    # Flipping sign to -0.2 to capture mean-reversion of overnight liquidity gaps
    gap = np.log(open_p / (close_prev + 1e-6))

    # 2. Path-Quality: Abnormal Volume as conviction filter
    # Identifies stocks with spikes in liquidity to differentiate from momentum
    avg_vol = vol.rolling(20).mean()
    abnormal_vol = vol / (avg_vol + 1e-6)
    
    # 3. Dynamic Alpha: Residual momentum over a 40-day window
    # Shortened window improves responsiveness to recent market regimes
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 4. Regime Scaling: Parkinson range volatility dampening
    # Dampens signal during high-volatility regimes to preserve capital
    parkinson = np.log(high / (low + 1e-6))**2
    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))

    # 5. Composite signal integration
    # Momentum (0.7), mean-reverting gap (-0.2), and volume filter (0.1) 
    # weighted by volatility to ensure risk-adjusted exposure
    raw_signal = (0.7 * momentum - 0.2 * gap + 0.1 * RANK(abnormal_vol)) * vol_gate
    
    # 6. Final responsive smoothing (EMA 3) and normalization
    # Balancing information decay and signal turnover for the long-only book
    smoothed_signal = EMA(raw_signal, 3)
    
    # Final cross-sectional ranking to ensure consistent long-only book harness interface
    return RANK(ZSCORE(smoothed_signal))