from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 20-day window for responsiveness
    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(20, min_periods=10).mean()

    # 2. Liquidity penalty: Amihud ratio with 20-day window
    amihud = (ret.abs() / (val + 1e-6)).rolling(20, min_periods=10).mean()

    # 3. New Mechanism: VWAP-close deviation pressure
    vwap_pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 4. Overnight Alpha: Log gap return
    gap = np.log(o / (prev_c + 1e-9))

    # 5. Path Quality: Distance to 60-day high for local trend capture
    dist_high = (c / (TS_MAX(c, 60) + 1e-9)) - 1.0

    # 6. Regime Filter: Tanh scaling (5.0) for soft participation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(5.0 * (mkt_ema_fast - mkt_ema_slow))

    # 7. Raw Alpha Signal assembly: Rebalanced weights for microstructure focus
    raw_signal = -0.25 * RANK(cs_spread) + 0.15 * RANK(gap) + 0.15 * dist_high - 0.20 * RANK(amihud) + 0.25 * vwap_pressure
    
    # 8. Beta-neutralize with 60-day window
    beta = REGBETA(raw_signal, mkt_ret, 60)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 9. Apply regime filtering to the residualized alpha
    final_signal = alpha_signal * regime_filter

    # 10. Smoothing: EMA(45) to reduce churn and improve stability
    final_alpha = EMA(final_signal, 45)

    # Return final cross-sectional rank
    return RANK(final_alpha)