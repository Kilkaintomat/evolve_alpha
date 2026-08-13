from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Residual Momentum: Idiosyncratic component with 360-day decay
    # Extended decay to minimize churn and enhance long-term structural signal
    beta = REGBETA(ret, mkt, 120)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)

    # 2. Overnight Gap-Reversal: Capture overnight information leakage
    # This provides a non-momentum source of alpha to reduce style correlation
    gap = np.log(open_p / prev_close.replace(0, np.nan) + 1e-6)
    gap_signal = -ZSCORE(gap)  # Reversal strategy on overnight gaps

    # 3. Microstructure: VWAP divergence
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 4. Volatility Regime: Parkinson range volatility standard deviation
    # Effectively normalizes signal magnitude across regimes
    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
    vol_regime = parkinson.rolling(20).std() + 1e-6

    # 5. Composite Alpha Construction
    # Combining momentum, gap-reversal, and vwap-pressure normalized by vol_regime
    raw_signal = (0.5 * momentum + 0.5 * gap_signal - 0.1 * vwap_divergence) / (vol_regime + 0.5)

    # 6. Smooth Liquidity Scaling: Using tanh to replace rigid binary filters
    # Improves coverage while penalizing extremely illiquid assets
    med_turnover = turnover.rolling(60).median()
    liq_scale = np.tanh(med_turnover * 100) 
    final_signal = raw_signal * liq_scale

    # 7. Final cross-sectional normalization
    return ZSCORE(final_signal)