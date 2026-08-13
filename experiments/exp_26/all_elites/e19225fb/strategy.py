from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN, DECAYLINEAR, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Volatility Dampener: Parkinson range smoothed over 40 days to reduce noise in high-vol regimes
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_dampener = 1.0 / (1.0 + parkinson.rolling(40).mean())

    # 2. Overnight Gap with Liquidity-sensitive Decay to capture short-term behavioral alpha
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (np.log(volume / (vol_mean + 1e-6) + 1))
    gap_signal = DECAYLINEAR(gap_conviction * vol_dampener, 120)

    # 3. Lead-lag alpha: Idiosyncratic response to lagged market moves
    # Captures how a stock deviates from the market's recent directionality
    lead_lag = CORR(ret, SHIFT(mkt_ret, 1), 20)

    # 4. Intraday Price Pressure (Mean Reversion) normalized against VWAP
    pressure = ((close / (vwap + 1e-9)) - 1.0) * vol_dampener

    # 5. Composite Alpha Generation using ZSCORE normalized components
    # Internal ZSCORE ensures that each component contributes proportionally to the blend
    z_gap = ZSCORE(gap_signal)
    z_press = ZSCORE(pressure)
    z_ll = ZSCORE(lead_lag)

    # Weighted blend targeting lower turnover and idiosyncratic diffusion
    # Negative weighting on pressure targets short-term mean reversion
    raw_signal = (0.4 * z_gap) - (0.3 * z_press) + (0.3 * z_ll)
    
    # Final cross-sectional ZSCORE ensures stability for B2 projection
    return ZSCORE(raw_signal)