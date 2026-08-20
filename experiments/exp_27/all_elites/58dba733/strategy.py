from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Institutional Flow Proxy: Return-Volume correlation
    # Normalized via RANK to maintain consistent distribution
    flow = RANK(CORR(ret, vol, 30))

    # 2. Overnight Gap: Information from open-to-close jumps
    # Captured as a return jump and normalized
    overnight_gap = RANK(open_p / close.shift(1) - 1)

    # 3. Parkinson Volatility: Microstructure noise measurement
    # Used to inverse-scale signal sensitivity
    parkinson_vol = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(30).mean().pow(0.5) + 1e-6

    # 4. Abnormal Volume: Liquidity intensity proxy
    vol_ma = TS_MEAN(vol, 40)
    abnormal_vol = RANK(vol / (vol_ma + 1e-9))

    # 5. Macro Regime Tilt: USDRUB trend interaction
    # Captures currency sensitivity in the cross-section
    usd_trend = np.sign(usdrub.rolling(20).mean() - usdrub.shift(20).rolling(20).mean())

    # 6. Composite Alpha: Interaction of flow, gap, and liquidity intensity
    # Each component is ranked before combination to ensure balanced influence
    raw_signal = (flow + overnight_gap) * abnormal_vol / vol_adj
    raw_signal = raw_signal * usd_trend

    # 7. Temporal Decay: Medium decay to balance persistence vs responsiveness
    # 45 bars provides a stable signal duration without excessive churn
    smoothed = DECAYLINEAR(raw_signal, 45)

    # Final cross-sectional ranking provides a stable input
    # Applying final RANK ensures the output is well-behaved for B2 projection
    return RANK(smoothed)