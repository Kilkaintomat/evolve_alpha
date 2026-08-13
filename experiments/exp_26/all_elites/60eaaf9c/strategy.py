from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_CORR, EMA, TS_STD, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    close_lag = close.shift(1)

    # 1. Price-Volume Correlation: microstructure conviction signal
    # Measures how price moves in relation to volume over 60 days
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = RANK(TS_CORR(price_ret, volume, 60))

    # 2. Overnight Gap Factor: captures non-trading hours behavior
    # Using a 20-day decay to balance signal persistence and responsiveness
    overnight_gap = np.log((open_px / close_lag.replace(0, np.nan)).clip(0.5, 2.0))
    gap_signal = RANK(DECAYLINEAR(overnight_gap, 20))

    # 3. Microstructure Friction: Amihud illiquidity (faster window)
    # Shortening the window to 25 days to capture faster transitions in microstructure risk
    illiquidity = RANK((ret.abs() / (value + 1e-9)).rolling(25).median())

    # 4. Momentum: Volatility-adjusted return trend
    # Normalize return by 60d volatility to stabilize cross-sectional rank
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = RANK(ret20 / (TS_STD(ret20, 60) + 1e-9))

    # 5. Regime-switching filter: Incorporating RUONIA as a volatility proxy
    # High RUONIA often suggests tight liquidity or macro shifts that require defensive positioning
    vol_filter = (1.0 - RANK(ruonia.rolling(30).mean()))

    # 6. Composite Factor Synthesis
    # Combining components with RANK to ensure uniform contribution to the factor
    raw_factor = (pv_corr + gap_signal + illiquidity + vol_adj_mom) * vol_filter

    # 7. Final Smoothing (DECAYLINEAR 60)
    # Aggressive smoothing to maximize signal stability and minimize trading turnover
    smoothed_signal = DECAYLINEAR(raw_factor, 60)

    # Returns the rank-normalized factor
    return RANK(smoothed_signal)