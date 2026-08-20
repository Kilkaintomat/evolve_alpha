from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and microstructure data
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    close_lag = close.shift(1)

    # 1. Price-Volume Correlation: microstructure conviction proxy
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, volume, 60)

    # 2. Overnight Gap Factor: captures intraday versus overnight behavior, smoothed
    overnight_gap = np.log(open_px / close_lag.replace(0, np.nan))
    gap_signal = EMA(overnight_gap, 20)

    # 3. Volatility-Adjusted Momentum: normalize return by 60d volatility
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)

    # 4. Microstructure friction: 20-day median Amihud illiquidity to capture faster transitions
    illiquidity = (ret.abs() / (value + 1e-9)).rolling(20).median()

    # 5. Volatility regime differentiation: (High-Low)/Close range avoids pure momentum/reversal clones
    range_vol = (high - low) / (close + 1e-9)

    # 6. Composite Factor Synthesis: additive ZSCORE components for balanced contribution
    # Includes range_vol component to reduce style correlation with established momentum/reversal factors
    raw_factor = ZSCORE(pv_corr) + ZSCORE(gap_signal) + ZSCORE(vol_adj_mom) + ZSCORE(illiquidity) - ZSCORE(range_vol)

    # 7. Apply DECAYLINEAR (20) smoothing to maximize persistence and lower turnover cost
    return DECAYLINEAR(raw_factor, 20)