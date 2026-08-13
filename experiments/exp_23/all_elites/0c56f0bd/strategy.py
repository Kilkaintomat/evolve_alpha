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

    # 1. Overnight vs Intraday Decomposition
    # Overnight gap captures different risk premiums than intraday price formation
    overnight = (open_p / close.shift(1)) - 1.0
    intraday = (close / open_p) - 1.0
    
    # 2. Institutional pressure: VWAP imbalance smoothed to reduce churn
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 3. Adaptive Parkinson range for dynamic volatility capture
    # 60-day decay window maintains sensitivity to regime shifts
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 4. Residual Momentum with 360-day decay to capture long-term structural trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)
    
    # 5. Market Lead-Lag
    # Captures stock reaction to lagged market moves
    mkt_lag = mkt.shift(1)
    lead_lag = REGBETA(ret, mkt_lag, 60)
    
    # 6. Combined signal with micro-decomposition
    # Aggregate alpha using overnight and intraday components to capture diverse risk factors
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) + 0.5 * (overnight - intraday)
    
    # 7. Apply smoothing to reduce churn and improve turnover penalty
    # EMA(20) provides substantial stability over the original raw ranking
    smoothed_signal = EMA(raw_signal * regime_gate, 20)
    
    # 8. Final cross-sectional normalization
    return ZSCORE(smoothed_signal)