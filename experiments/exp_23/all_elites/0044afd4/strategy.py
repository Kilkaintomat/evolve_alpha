from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Volume-Weighted Price Acceleration: detecting accumulation/distribution
    # Divergence between VWAP and Close indicates institutional order flow pressure
    vwap_divergence = (close / (vwap + 1e-9)) - 1.0
    accel = vwap_divergence - vwap_divergence.shift(5)
    alpha_accel = RANK(accel)

    # 2. Overnight and Intraday Gap decomposition for mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Microstructure liquidity premium: positive correlation with spread
    # Wide spreads in illiquid names often predict volatility-adjusted returns
    spread_proxy = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_signal = RANK(spread_proxy)

    # 4. Continuous Amihud Liquidity Gate with sigmoid
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 5. Realized Volatility Adjustment (5-day window for responsiveness)
    # Replacing rigid Parkinson volatility gate with 5-day realized vol to reduce MDD
    realized_vol = ret.rolling(5).std() + 1e-9
    vol_gate = 1.0 / (1.0 + ZSCORE(realized_vol))

    # 6. Combined signal logic
    # Combining acceleration, gap mean-reversion, and spread signal
    raw_signal = (0.5 * alpha_accel) + (0.3 * gap_alpha) + (0.2 * spread_signal)
    
    # 7. Final apply with liquidity gate and responsiveness smoothing
    # Using a 10-day decay to balance signal horizon and turnover costs
    return RANK(DECAYLINEAR(raw_signal * liq_gate * vol_gate, 10))