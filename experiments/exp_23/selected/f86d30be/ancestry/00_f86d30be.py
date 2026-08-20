from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with liquidity-beta interaction to penalize crowded names
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 3. Short-term panic-buying metric: Distance to 20-day low
    panic_rev = (close / TS_MIN(low, 20)) - 1.0

    # 4. Amihud Liquidity Gate: Linear rank-based penalty to preserve signal granularity
    amihud = (ret.abs() / (val + 1e-9))
    liq_gate = 1.0 - RANK(amihud.rolling(60).mean().fillna(method='ffill'))

    # 5. Dynamic regime gate: Parametrized by trailing 252-day factor volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    factor_vol = vol_proxy.rolling(252).std().fillna(method='ffill')
    regime_gate = 1.0 / (1.0 + factor_vol * 10)

    # 6. Combined Signal construction
    raw_signal = (RANK(momentum) * liq_gate) + (0.3 * gap_alpha) + (0.2 * RANK(panic_rev))

    # 7. Final smoothing: Increased to 42 bars to improve persistence and match observed decay horizon
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 42))