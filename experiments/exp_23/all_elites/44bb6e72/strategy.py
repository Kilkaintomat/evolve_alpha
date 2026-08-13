from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    ovn_vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: scaled relative to 20-day mean
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum and Volume-Shock Lead-Lag Interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Capture lead-lag via correlation of returns with lagged volume change to exploit microstructure
    vol_delta = (ovn_vol / ovn_vol.shift(1)) - 1.0
    lead_lag = TS_CORR(resid_ret, vol_delta.shift(1), 60)
    momentum = DECAYLINEAR(resid_ret, 60) * (1.0 + 0.5 * RANK(lead_lag))

    # 3. Continuous Liquidity Gate: RANK-normalized Amihud to maintain dispersion
    amihud = (ret.abs() / (val + 1e-9))
    liq_gate = 1.0 - RANK(amihud.rolling(20).mean())

    # 4. Composite Signal Construction: Reducing weight of gap to emphasize persistent momentum
    raw_signal = (0.6 * RANK(momentum) * liq_gate) + (0.4 * gap_alpha)

    # 5. Volatility Regime Gate: Cross-sectional Parkinson volatility ranking
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 - RANK(parkinson.rolling(60).mean().fillna(method='ffill'))

    # 6. Final Ranking: EMA(15) smoothing to minimize churn in the long-only book
    return RANK(EMA(raw_signal * (0.5 + vol_gate), 15))