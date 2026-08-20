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

    # 2. Residual Momentum and Lead-Lag Interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 60)
    momentum = DECAYLINEAR(resid_ret, 60) * (1.0 + 0.8 * RANK(lead_lag))

    # 3. Continuous Liquidity Gate: Smoother tanh-based logic
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 0.5 * (1.0 + np.tanh(1.0 - amihud_rel))

    # 4. Composite Signal Construction: Reduced gap weight to favor momentum persistence
    # Pruned long-term reversal as it had low decay-adjusted signal contribution
    raw_signal = (0.7 * RANK(momentum) * liq_gate) + (0.3 * gap_alpha)

    # 5. Volatility Regime Gate: Parkinson-based volatility dampening
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + ZSCORE(parkinson.rolling(60).mean().fillna(method='ffill')))

    # 6. Final Ranking: EMA(10) smoothing to minimize churn in the long-only book
    return RANK(EMA(raw_signal * vol_gate, 10))