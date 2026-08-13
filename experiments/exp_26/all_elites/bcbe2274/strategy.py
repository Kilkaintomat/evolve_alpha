from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, DECAYLINEAR, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for wide computations
    c = panel['close'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Beta-neutral residual return to isolate idiosyncratic alpha from market exposure
    # Using a 252-day window for robust beta estimation
    beta = REGBETA(ret, mkt, 252)
    resi = ret - beta.shift(1) * mkt

    # 2. Amihud illiquidity as a proxy for microstructure friction
    # High illiquidity often predicts higher future risk-adjusted returns due to compensation
    illiquidity = (resi.abs() / (val + 1e-9)).rolling(60).median()

    # 3. Abnormal volume to detect institutional flow conviction
    # Normalizing volume by 60d EMA highlights liquidity shocks
    avg_vol = EMA(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. Momentum trend: Idiosyncratic return trend over 60 days
    # Using a longer lookback to reduce sensitivity to transient price noise
    trend = resi.rolling(60).mean() / (resi.rolling(60).std() + 1e-9)

    # 5. Composite Alpha Construction
    # Blending micro-friction (illiquidity), conviction (abnormal vol), and trend
    # ZSCORE ensures each component is scale-neutral before aggregation
    raw_signal = ZSCORE(trend) * ZSCORE(1.0 / (illiquidity + 1e-9)) * ZSCORE(abnormal_vol)

    # 6. Apply long-memory decay to force signal stability and reduce churn
    # Reducing the annual turnover is critical to improve fitness net of costs
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Return cross-sectionally normalized signal for robust ranking
    return ZSCORE(smoothed_signal)