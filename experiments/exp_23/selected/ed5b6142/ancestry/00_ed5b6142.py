from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Decomposition of returns
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Residual Momentum Component
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 3. Dynamic Liquidity Gate: Rolling Percentile of Amihud Relative
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Dynamic gate using 252-bar rolling percentile to adapt to regime shifts
    threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = (amihud_rel < threshold).astype(float)

    # 4. Liquidity-Beta Interaction Effect
    # Interaction term captures idiosyncratic returns sensitive to liquidity shocks
    liq_beta = REGBETA(resid_ret, amihud_rel.mean(axis=1), 60)
    liquidity_interact = resid_ret * liq_beta.shift(1)

    # 5. Combined Signal with Liquidity and Gap Alpha
    # Combining momentum, gap mean-reversion, and idiosyncratic liquidity interaction
    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * RANK(gap_alpha) + 0.2 * RANK(liquidity_interact)

    # 6. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing (EMA 6) and cross-sectional normalization
    # Slightly increased smoothing to reduce turnover regularizer penalty
    return RANK(EMA(raw_signal * regime_gate, 6))