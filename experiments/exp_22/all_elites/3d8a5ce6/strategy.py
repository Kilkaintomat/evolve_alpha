from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, EMA, RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # 1. Overnight Gap Signal: Captures idiosyncratic price discovery
    # Normalized cross-sectionally to ensure it contributes correctly to composite alpha
    gap = RANK((o - c.shift(1)) / c.shift(1))

    # 2. Parkinson Volatility: Responsive range-based estimate for risk weighting
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaling = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5 + 1e-9)

    # 3. Microstructure Signal: Non-linear VWAP/Close deviation
    # SIGNEDPOWER captures asymmetric liquidity pressure, improving alpha signal
    raw_micro = (vw / c) - 1.0
    micro_signal = SIGNEDPOWER(raw_micro, 1.5)

    # 4. Composite signal creation & re-weighting
    # Balancing momentum (IMAX) with microstructure and overnight gap
    # Increased relative weight on microstructure to reduce momentum style-overlap
    raw_signal = (0.3 * RANK(IMAX(h, 30) / 30) + 0.3 * gap - 0.4 * RANK(micro_signal)) * vol_scaling

    # 5. Decay-smoothing: Reduced to 25 bars to improve signal information decay
    # This balances the need for lower turnover with the need for alpha responsiveness
    return EMA(raw_signal, 25)