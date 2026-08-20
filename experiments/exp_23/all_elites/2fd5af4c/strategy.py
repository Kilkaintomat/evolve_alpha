from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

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

    # 1. Institutional pressure: VWAP imbalance smoothed to reduce churn
    # Captured execution imbalance using price-to-VWAP deviation
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Overnight Return Component: Capture gap-based structural alpha
    # Overnight gaps capture different information than intraday price action
    overnight_gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Adaptive Parkinson range for dynamic volatility capture
    # Shortened window 60 maintains sensitivity to regime shifts
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 4. Residual Momentum with 360-day decay for structural trend capture
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)
    
    # 5. Market Lead-Lag: Stabilize reactiveness with 60-day window
    mkt_lag = mkt.shift(1)
    lead_lag = REGBETA(ret, mkt_lag, 60)
    
    # 6. Combined signal with regime-gating and diversification
    # Regime gate prevents high-churn trades in erratic states; add gap alpha
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
    raw_signal = (momentum - 0.2 * price_imbalance + 0.5 * overnight_gap) * (1.0 + 0.5 * lead_lag)
    
    # 7. Final scaled signal with smoothing to reduce turnover
    # DECAYLINEAR on the aggregate signal reduces daily noise and improves rank stability
    scaled_signal = DECAYLINEAR(raw_signal * regime_gate, 20)
    
    # 8. Final cross-sectional normalization
    return ZSCORE(scaled_signal)