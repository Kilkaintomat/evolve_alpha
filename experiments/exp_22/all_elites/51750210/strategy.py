from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, COVARIANCE, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction into wide format for efficient cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz friction (126d window for stability)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 126))

    # 2. Dynamic Volatility: Parkinson range scaling (126/252 ratio for regime stability)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 126) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126d window
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Lead-lag market interaction: Captures stocks that react slowly to market discovery
    # Uses COVARIANCE with lagged market returns to identify price-discovery delays
    lead_lag = RANK(COVARIANCE(ret, mkt_ret.shift(1), 20))

    # 5. Macro-Tilt: USDRUB trend to capture regime shifts
    usd_delta = RANK(usdrub / usdrub.shift(20) - 1.0)

    # 6. Composite Signal: Combining trend, macro, and microstructure factors
    # ZSCORE normalization is used here to prevent extreme outliers
    raw_signal = (0.4 * trend + 0.2 * lead_lag + 0.2 * usd_delta - 0.2 * cs_spread)
    scaled_signal = raw_signal / (ZSCORE(vol_term) + 1e-9)

    # 7. Smoothing signal: 10d DECAYLINEAR for improved reactivity compared to 20d
    return RANK(DECAYLINEAR(scaled_signal, 10))