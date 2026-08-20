from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, SHIFT, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure calculations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Parkinson range volatility: log(h/l)^2 normalized over 60 days to reduce noise
    # Extended window (60) compared to current (20) to smooth volatility estimates
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # Amihud liquidity proxy: daily return magnitude / trading turnover
    # Using 60-bar EMA to smooth the liquidity indicator
    amihud_proxy = abs(ret) / (turnover + 1e-9)
    liq_smooth = EMA(amihud_proxy, 60)

    # Combine microstructure signal: liquidity-risk premium
    # This captures the reward for holding assets that are difficult to trade
    micro_signal = liq_smooth / (vol_smooth + 1e-9)

    # Macro-regime conditioning: multiply by the sign of the market trend
    # 252-bar window ensures we adapt to structural changes rather than transient moves
    mkt_trend = np.sign(mkt_ret.rolling(252).mean())
    macro_adjusted_signal = micro_signal * mkt_trend

    # Final ZSCORE to stabilize the ranking across the cross-section
    # Standardizing ensures consistent signals across different liquidity profiles
    return ZSCORE(macro_adjusted_signal)