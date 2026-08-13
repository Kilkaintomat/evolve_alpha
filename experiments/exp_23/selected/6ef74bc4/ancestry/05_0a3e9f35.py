from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional pressure: VWAP imbalance smoothed to reduce churn
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Adaptive Parkinson range for dynamic volatility capture
    # Shortened window 60 to maintain sensitivity to regime shifts but avoid flickering
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 3. Residual Momentum with 360-day decay to capture long-term structural trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)
    
    # 4. Market Lead-Lag: Increased window to 60 days to stabilize signal
    # Captures stock reaction to lagged market moves with less noise than the 20-day variant
    mkt_lag = mkt.shift(1)
    lead_lag = REGBETA(ret, mkt_lag, 60)
    
    # 5. Amihud Shock: Microstructure liquidity friction
    # Changed to RANK transformation to prevent outliers from dominating the cross-section
    amihud = (ret.abs() / (val + 1e-6))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 6. Combined signal with regime-gating
    # Regime gate: inverse of volatility prevents taking high-churn trades in erratic states
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) / (amihud_shock + 0.5)
    
    # 7. Final scaled signal with regime-aware gating to dampen signal turnover
    scaled_signal = raw_signal * regime_gate
    
    # 8. Final cross-sectional normalization
    return ZSCORE(scaled_signal)