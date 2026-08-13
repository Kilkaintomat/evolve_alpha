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

    # 2. Institutional pressure: VWAP imbalance smoothed for persistency
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
    
    # 3. Corwin-Schultz spread proxy: High/Low ratio to capture microstructure frictions
    # This measures the daily spread expansion as a liquidity cost indicator
    spread_proxy = np.log(high / (low + 1e-9))

    # 4. Residual Momentum: Dual-horizon blend for trend stability
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.6 * DECAYLINEAR(resid_ret, 60) + 0.4 * DECAYLINEAR(resid_ret, 250)
    
    # 5. Amihud Shock: Microstructure liquidity friction
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 6. Combined signal construction
    # Interacting momentum with spread and gap alpha to differentiate from pure momentum
    raw_signal = (momentum - 0.2 * price_imb + 0.3 * gap_alpha) / (amihud_shock + 1.0 * RANK(spread_proxy))
    
    # 7. Regime gating using ZSCORE of Parkinson proxy to improve tail-risk sensitivity
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
    
    # 8. Final scaling and cross-sectional normalization
    return ZSCORE(raw_signal * regime_gate)