from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, RANK, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Faster adaptive residualization (60-bar beta)
    beta = REGBETA(ret, mkt_ret, 60)
    alpha_ret = ret - beta.shift(1) * mkt_ret

    # 2. Intraday flow: VWAP pressure vs average
    pressure = (c / vwap) - 1
    
    # 3. Macro conditioning: Interaction with FX trend
    # Capture if stock alpha co-moves with USDRUB volatility
    macro_tilt = TS_CORR(alpha_ret.rolling(20).mean(), usdrub, 40)

    # 4. Abnormal volume: Non-linear damping
    rel_vol = vol / vol.rolling(60).mean()

    # 5. Composite alpha construction
    # Mix idiosyncratic returns with liquidity pressure and macro-tilt
    raw_signal = ZSCORE(alpha_ret.rolling(5).mean()) * ZSCORE(pressure.rolling(5).mean()) * ZSCORE(rel_vol) * macro_tilt

    # 6. Smoothing: Increase horizon to reduce churn
    smoothed_signal = EMA(raw_signal, 30)

    # Final cross-sectional ranking
    return RANK(smoothed_signal)