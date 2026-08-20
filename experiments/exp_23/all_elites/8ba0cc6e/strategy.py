from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP divergence and overnight gap
    # Gap captures overnight microstructure leakage, VWAP-div captures intraday conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    gap = (open_p / close.shift(1)) - 1.0
    micro_signal = vwap_divergence + RANK(gap)

    # 2. Path-Quality: Parkinson range volatility scaled to filter noise
    # Extended smoothing to 180 to further dampen signal churn
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 180)
    
    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
    # Using 180-day decay to prioritize structural trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 4. Integrate microstructure, momentum, and regime dampening
    # Regime dampening based on Parkinson range volatility reduces exposure during spikes
    regime_damp = 1.0 / (1.0 + np.sqrt(vol_proxy))
    raw_signal = (momentum - 0.2 * micro_signal) * regime_damp
    
    # 5. Volatility adjustment: Final signal normalization
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 6. Quality Filter: Amihud (abs_ret/value) for execution cost alignment
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_filter = RANK(-amihud)
    final_signal = scaled_signal * liq_filter

    # 7. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)