from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, TS_MEAN, WMA_CN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic panel data
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Residualized Return: Capture idiosyncratic momentum
    # Using 252-day beta to adjust for market sensitivity
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Parkinson volatility: Intraday range proxy
    # Captures volatility better than simple returns; use as a path quality metric
    prk_vol = (np.log(h / l) ** 2).rolling(20).mean()
    
    # 3. Macro Regime: RUONIA trend to modulate signal sign
    # Captures interest rate regimes to help with performance consistency
    ruonia_trend = ruonia.diff(60)
    regime_mod = np.sign(ruonia_trend)

    # 4. Abnormal volume: Modified for lower churn
    # Reduced lookback to 40 days to improve responsiveness and reduce turnover
    vol_ma = TS_MEAN(v, 40)
    rel_vol = v / vol_ma.replace(0.0, np.nan)
    
    # 5. Volatility Scaling: Dampen high-risk regimes
    # Using TS_STD to scale signal intensity by local volatility
    vol_scale = 1.0 / (TS_STD(ret, 20).replace(0.0, np.nan) + 1e-9)

    # 6. Composite Alpha: Interaction of momentum, volume, and range volatility
    # Modulated by macro regime and scaled by volatility
    alpha_raw = (RANK(resid_ret) * RANK(rel_vol)) * regime_mod - RANK(prk_vol)
    conditioned_alpha = alpha_raw * vol_scale

    # 7. Temporal Stability: WMA smoothing for the ranking
    # WMA(20) offers better signal persistence and lower turnover than DECAYLINEAR
    return WMA_CN(RANK(conditioned_alpha), 20)