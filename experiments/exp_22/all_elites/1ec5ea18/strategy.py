from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum (63d for stability)
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = EMA(res_ret, 40)

    # 2. Microstructure Gap Anomaly (Overnight vs Intraday)
    # Using SIGNEDPOWER to isolate the intensity of the mean-reversion signal
    overnight = (o / c_prev - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = SIGNEDPOWER(overnight - intraday, 0.5)

    # 3. Parkinson Range Volatility Scalar (Intraday risk proxy)
    # Uses high/low range for faster volatility response than return-based std
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_scaler = EMA(park, 20) + 1e-9

    # 4. Composite construction with targeted weights
    # Balancing momentum (0.3) and gap anomaly (0.7) for microstructure alpha
    raw_signal = (0.3 * trend_signal + 0.7 * gap_anomaly) / vol_scaler

    # 5. Final RANK after 15d DECAYLINEAR to control churn
    # Reduced window from 30d to 15d to improve signal responsiveness
    return RANK(DECAYLINEAR(raw_signal, 15))