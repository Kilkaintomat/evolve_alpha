from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary daily primitives
    close = panel['close'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price-Volume Correlation (Conviction Proxy)
    # Measures institutional accumulation/distribution over a 60-day window
    price_ret = adj / adj.shift(1) - 1.0
    pv_corr = RANK(TS_CORR(price_ret, vol, 60))

    # 2. Overnight vs Intraday Volatility Structure
    # Parkinson range normalized by price to capture intraday noise vs overnight gap
    # This differentiates from momentum by identifying intraday inefficiency
    range_vol = np.log(high / low).rolling(20).mean()
    vol_structure = RANK(range_vol / (adj + 1e-9))

    # 3. Microstructure Friction: Amihud Illiquidity (30-day)
    # Shorter 30-day window to capture faster transitions in liquidity
    amihud = RANK((ret.abs() / (val + 1e-9)).rolling(30).median())

    # 4. Volatility-Adjusted Momentum
    # Normalize returns by 60d volatility to stabilize the signal
    mom = adj / adj.shift(20) - 1.0
    vol_adj_mom = RANK(mom / (TS_STD(mom, 60) + 1e-9))

    # 5. Composite signal synthesis via ranked components
    # Using rank-based ensembling prevents high-vol outliers from dominating the cross-section
    raw_signal = pv_corr + vol_structure + amihud + vol_adj_mom

    # 6. Apply strong decay-linear smoothing to force persistence
    # 60-day window significantly lowers churn and turnover costs
    return DECAYLINEAR(raw_signal, 60)