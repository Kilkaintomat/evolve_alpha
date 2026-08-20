from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Institutional Flow Proxy: Return-Volume correlation
    # Use RANK to ensure cross-sectional consistency and mitigate magnitude outliers
    flow = RANK(CORR(ret, vol, 30))

    # 2. Overnight Gap: Information from open-to-close jumps
    # Captures overnight sentiment which is often distinct from intraday dynamics
    overnight_gap = RANK(open_p / close.shift(1) - 1)

    # 3. Parkinson Volatility: Robust microstructure noise measurement
    # Used to adjust for volatility exhaustion
    def get_parkinson(h, l, window):
        # Parkinson range provides a more stable estimate of vol than close-close returns
        return (np.log(h / (l + 1e-9))**2 / (4 * np.log(2))).rolling(window).mean().pow(0.5)
        
    vol_short = get_parkinson(high, low, 5)
    vol_long = get_parkinson(high, low, 60)
    
    # Vol regime filter: high short-term vs long-term vol suggests exhaustion
    vol_regime = RANK(vol_short / (vol_long + 1e-6))

    # 4. Abnormal Volume: Identify liquidity-driven anomalies
    vol_ma = TS_MEAN(vol, 40)
    abnormal_vol = RANK(vol / (vol_ma + 1e-9))

    # 5. Composite signal construction
    # Combine all components as ranked features to equalize their influence on the signal
    raw_signal = (flow + overnight_gap) * abnormal_vol / (vol_regime + 0.1)

    # 6. Temporal Decay: Reduced to 15 bars to improve responsiveness
    # Lowering the decay from 25 to 15 improves signal ICIR by reducing persistence lag
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Final cross-sectional ranking provides a stable input for the B2 book
    # ZSCORE/RANK ensures Gaussian-like output distribution for projection
    return ZSCORE(RANK(smoothed))