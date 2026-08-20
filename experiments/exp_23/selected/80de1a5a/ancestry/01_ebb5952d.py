from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean())
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Power-Transformed Lead-Lag interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Amplify the tail effects of the lag interaction to improve ICIR
    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(lagged_mkt_beta), 1.5))

    # 3. Microstructure and Abnormal Turnover
    # Reduced window to 8 bars to capture microstructure noise faster
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 4. Consolidated Regime Modulator with non-linear bounds
    # Capping the impact of vol spikes to prevent signal dropout
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    # Use a bounded vol_gate to stabilize the signal during stress
    vol_gate = 1.0 / (1.0 + np.minimum(fx_vol * 20 + DECAYLINEAR(parkinson, 60), 5.0))

    # 5. Combined Signal integration
    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover

    # 6. Final adaptive smoothing using 5-bar EMA for higher recency sensitivity
    return RANK(EMA(raw_signal * vol_gate, 5))