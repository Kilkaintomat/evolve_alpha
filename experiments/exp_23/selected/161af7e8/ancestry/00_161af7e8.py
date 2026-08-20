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

    # 1. Overnight vs Intraday Alpha Decomposition: Captures mean reversion
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure: Price-VWAP imbalance, ranked for robustness
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
    
    # 3. Microstructure: High/Low ratio to capture spread-related costs
    spread_proxy = np.log(high / (low + 1e-9))

    # 4. Residual Momentum: Reactive 20/40 blend to capture regime-shift momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
    
    # 5. Amihud Shock: Microstructure liquidity friction, ranked to prevent skew
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 6. Combined signal construction using rank-based interactions to mitigate outliers
    # We rank each component so that no single extreme value dominates the signal
    raw_signal = RANK(momentum) - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.4 * (amihud_shock + RANK(spread_proxy))
    
    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
    
    # 8. Final scaling: Stronger EMA smoothing and cross-sectional RANK to stabilize turnover
    # Smoothing with 20-period EMA to reduce signal churn as suggested by turnover_reg analysis
    return RANK(EMA(raw_signal * regime_gate, 20))