from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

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

    # 1. Overnight vs Intraday Alpha Decomposition
    # Captures risk factor differentials between overnight gaps and intraday action
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure: VWAP imbalance smoothed to reduce churn
    price_imbalance = (close / (vwap + 1e-9) - 1.0) * RANK(val)
    
    # 3. Adaptive Parkinson range for dynamic volatility capture
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 4. Residual Momentum with 360-day decay to capture long-term structural trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)
    
    # 5. Amihud Shock: Microstructure liquidity friction
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 6. Combined signal with gap addition and reduced liquidity drag
    # Using gap_alpha as a new alpha component to differentiate from pure momentum
    raw_signal = (momentum - 0.2 * price_imbalance + 0.3 * gap_alpha) / (amihud_shock + 0.5)
    
    # 7. Final scaled signal with EMA smoothing to lower turnover and stabilize rank
    # Smoothing addresses high churn identified in lineage metrics
    smoothed_signal = EMA(raw_signal, 5)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
    scaled_signal = smoothed_signal * regime_gate
    
    # 8. Final cross-sectional normalization
    return ZSCORE(scaled_signal)