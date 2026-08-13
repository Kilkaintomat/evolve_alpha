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
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure and transient mean reversion to VWAP
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
    mean_rev = (close / (vwap + 1e-9) - 1.0) # Captures intraday overreaction
    
    # 3. Microstructure friction: spread proxy
    spread_proxy = np.log(high / (low + 1e-9))

    # 4. Residual Momentum: Shorter-horizon blend for better tail-risk reactivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.7 * DECAYLINEAR(resid_ret, 20) + 0.3 * DECAYLINEAR(resid_ret, 60)
    
    # 5. Amihud Shock: Microstructure liquidity friction
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).median())
    
    # 6. Combined signal construction
    # Interacting momentum with spread and gap alpha
    raw_signal = (momentum - 0.2 * price_imb + 0.3 * gap_alpha - 0.2 * mean_rev) / (amihud_shock + 0.5 * RANK(spread_proxy))
    
    # 7. Regime gating using Parkinson proxy
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    regime_gate = 1.0 / (1.0 + ZSCORE(parkinson.rolling(60).mean()).clip(0, None))
    
    # 8. Smoothing and final normalization
    # EMA smoothing reduces churn; RANK provides robust cross-sectional ordering
    smoothed = EMA(raw_signal * regime_gate, 20)
    return RANK(smoothed)