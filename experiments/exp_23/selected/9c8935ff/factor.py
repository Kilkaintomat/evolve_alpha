from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Residual Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Adaptive Liquidity Filter: Use Amihud-style impact measure (ret/value) for normalization
    amihud = ret.abs() / (val + 1e-6)
    liq_risk = resid_ret / (amihud.rolling(60).median() + 1e-6)
    
    # 3. Microstructure Signal: VWAP divergence to capture price-volume interplay
    # We use VWAP deviation to measure institutional price pressure
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    vwap_pressure = vwap_divergence * RANK(val)

    # 4. Regime Modulation: Use RUONIA rate changes to pick macro-sensitive alpha
    ruonia_trend = ruonia.diff(20)
    macro_factor = 1.0 + RANK(ruonia_trend)

    # 5. Parkinson range normalization for cross-sectional stability
    # Parkinson uses High/Low to reflect intraday vol better than return std
    parkinson = np.log(high / (low + 1e-6))**2
    vol_adj = DECAYLINEAR(parkinson, 20) + 1e-9
    
    # 6. Composite signal: Combine momentum, impact, microstructure, and regime sensitivity
    # Reduce weight of VWAP component to ensure it acts as a complement not a replacement
    raw_signal = ((liq_risk - 0.1 * vwap_pressure) * macro_factor) / (vol_adj + 1e-9)

    # 7. Smoothing: Reduced decay window to 80-bar to increase responsiveness
    # This balances RankIC persistence against the high autocorrelation observed in 120-bar variants
    smoothed_signal = DECAYLINEAR(raw_signal, 80)
    
    # Normalize cross-sectionally for stable ranking input
    return RANK(smoothed_signal)