from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD, REGBETA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close_lag = close.shift(1)

    # 1. Beta-neutral residual return to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud-style Liquidity (Microstructure Friction)
    # Captures price impact per unit of volume; helps isolate less efficient names
    illiquidity = (residual_ret.abs() / (value + 1e-9)).rolling(120).median()

    # 3. Price-Volume Correlation: microstructure conviction
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, volume, 60)

    # 4. Overnight Gap Factor
    # Separated from momentum to isolate microstructure overnight effects
    overnight_gap = np.log(open_px / close_lag.replace(0, np.nan))

    # 5. Volatility-Adjusted Momentum
    # Normalize return by 60d volatility to stabilize cross-sectional rank
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)

    # 6. Composite Factor Synthesis
    # Combine all components using ZSCORE for equal contribution
    # Include illiquidity to introduce distinct market-structure alpha
    raw_factor = ZSCORE(pv_corr) + 0.5 * ZSCORE(overnight_gap) + ZSCORE(vol_adj_mom) + 0.8 * ZSCORE(RANK(illiquidity))

    # 7. Smoothing via DECAYLINEAR(40)
    # Slower decay significantly reduces churn and turnover regularizer impact
    return DECAYLINEAR(raw_factor, 40)