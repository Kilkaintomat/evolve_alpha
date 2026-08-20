from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: capture regime-drift using usdrub
    # Using 20-day change in FX to tilt exposure based on recent macro trends
    macro_tilt = (usdrub / usdrub.shift(20)) - 1

    # 2. Microstructure: VWAP-Price spread
    # Measures institutional accumulation/distribution pressure
    vwap_spread = (vw - c) / (c + 1e-12)

    # 3. Liquidity weighting: dampen signal in low-liquidity environments
    # Using daily turnover to prioritize signals in deep, liquid market regimes
    liquidity_adj = vwap_spread * RANK(turnover)

    # 4. Integrate macro tilt into the primary microstructure inefficiency
    # Adding macro-conditional bias to the idiosyncratic spread
    signal = liquidity_adj + macro_tilt

    # 5. Volatility Scaling: stabilize signal against high-vol regimes
    # Dividing by 20-day realized volatility to improve Martin_recency metric
    vol = TS_STD(ret, 20)
    scaled_signal = signal / (vol + 1e-6)

    # 6. Smoothing: apply DECAYLINEAR to control turnover costs
    # Setting a 40-day window to balance responsiveness with the regularizer constraint
    smoothed_signal = DECAYLINEAR(scaled_signal, 40)

    # 7. Final cross-sectional ranking
    # Providing a robust distribution for the long-only book
    return RANK(smoothed_signal)