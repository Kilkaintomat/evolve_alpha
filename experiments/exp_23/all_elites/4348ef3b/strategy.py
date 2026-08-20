from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    # Calculate median daily ADV for volume conditioning
    adv = val.rolling(60).median()

    # 1. Volume-Weighted Microstructure Reversal
    # Targeted microstructure friction; less volatile than plain VWAP divergence
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vol_weighted_flow = vwap_div * (val / (adv + 1e-6))

    # 2. Parkinson Volatility Term Structure
    # Defines vol-regime stability; using ratio of short/long lookbacks
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = EMA(parkinson, 20)
    vol_long = EMA(parkinson, 120)
    vol_struct = vol_short / (vol_long + 1e-6)

    # 3. Residual Momentum: Idiosyncratic drift component
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Macro-Regime Filter: FX volatility scaling
    # Clipped to prevent signal saturation during macro-volatility spikes
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol.clip(upper=0.05) + 1e-3)

    # 5. Composite Signal
    # Balancing momentum persistence with volume-conditioned reversal
    raw_signal = (momentum - 0.15 * vol_weighted_flow) * regime_adj

    # 6. Apply Vol-Structure Filter and Smoothing
    # Longer smoothing period to lower churn and satisfy turnover cost constraints
    smoothed_signal = DECAYLINEAR(raw_signal / (vol_struct + 1e-6), 120)

    # 7. Final ranking focused on persistent idiosyncratic regime-adjusted signals
    return RANK(smoothed_signal)