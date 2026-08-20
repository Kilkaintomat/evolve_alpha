from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR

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

    # 1. Macro-Conditional Lead-Lag Alpha: Correlate local security return with lagged market return
    # Captured over 60 days to identify systematic lead-lag patterns
    lead_lag = CORR(ret, mkt.shift(1), 60)

    # 2. Overnight vs Intraday Alpha Decomposition: Captures mean reversion
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 3. Institutional pressure: Price-VWAP imbalance, ranked for robustness
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
    
    # 4. Microstructure: High/Low ratio to capture spread-related costs
    spread_proxy = np.log(high / (low + 1e-9))

    # 5. Residual Momentum: Reactive 20/40 blend to capture regime-shift momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
    
    # 6. Amihud Shock: Microstructure liquidity friction, ranked to prevent skew
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 7. Combined signal construction using rank-based interactions to mitigate outliers
    # We integrate lead_lag signal here for diversity
    raw_signal = RANK(momentum) - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.4 * (amihud_shock + RANK(spread_proxy)) + 0.5 * RANK(lead_lag)
    
    # 8. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
    
    # 9. Final scaling: EMA(10) smoothing to improve responsiveness while stabilizing turnover
    return RANK(EMA(raw_signal * regime_gate, 10))