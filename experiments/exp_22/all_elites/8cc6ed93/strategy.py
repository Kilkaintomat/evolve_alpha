from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for vectorised cross-sectional operations
    c = panel['close'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning Signal: FX-regime proxy
    # Capture short-term USDRUB trend direction to flip alpha conviction
    macro_reg = SIGN(usdrub.diff(20))

    # 2. Residual Trend Component: Beta-neutral momentum
    # Estimating beta with 60-day trailing window to remove market-correlated noise
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret

    # 3. Volume-Weighting for Conviction:
    # Normalize returns by relative turnover to isolate high-conviction movements
    adv = TS_MEAN(vol, 60)
    rel_vol = vol / adv.replace(0, 1e-9)
    
    # 4. Volatility Scaling (Risk-Adjusted Trend):
    # Divide by local volatility to ensure signal quality in high-variance regimes
    vol_scaler = TS_STD(res_ret, 60)
    trend_signal = RANK(EMA(res_ret * rel_vol, 40) / (vol_scaler + 1e-9))

    # 5. Composite Construction & Macro Tilt
    # Multiply by the macro regime sign to adapt to current market environment
    raw_signal = trend_signal * macro_reg

    # 6. Final Ranking: Aggregate into final alpha score
    return RANK(raw_signal)