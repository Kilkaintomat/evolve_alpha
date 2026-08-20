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

    # 1. Overnight and Intraday Gap decomposition to capture non-momentum drift
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Turnover-relative microstructure cost proxy
    # Captured as spread friction relative to liquidity depth; higher weight reduces style crowding
    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)

    # 3. Residual Momentum with 60-day window for trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Dynamic Liquidity Gate using 60-day trailing percentile
    # Switched from 252-day to 60-day to adapt to rapid liquidity regime shifts
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_threshold = amihud_rel.rolling(60).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))

    # 5. Combined Signal with increased weight on microstructure spread and liquidity gate
    # Reduced momentum weight relative to spread_proxy to diversify style
    raw_signal = (RANK(momentum) * 0.5 * liq_gate) - 0.4 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)

    # 6. Parkinson Regime adjustment scaled by a non-linear sigmoid gate
    # Replaces linear ZSCORE clip with smooth sigmoid scaling to prevent discrete signal breaks
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    z_v = ZSCORE(vol_proxy)
    regime_gate = 1.0 / (1.0 + np.exp(z_v)) 

    # 7. Final cross-sectional normalization for stable ranking
    # Use 5-day EMA to capture short-term microstructure alpha faster than the 8-day baseline
    return RANK(EMA(raw_signal * regime_gate, 5))