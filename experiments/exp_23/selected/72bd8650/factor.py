from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    # Use turnover to weigh gap alpha by participation
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(val.rolling(20).mean()))

    # 2. Intraday-Overnight mean reversion: exploit liquidity provider behavior
    # Reversal of overnight gap relative to previous intraday performance
    reversal_alpha = ZSCORE(-1.0 * (overnight_ret - intraday_ret.shift(1)))

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Dynamic liquidity-beta penalty
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Long-term mean reversion factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Dynamic Macro regime modulator: Dampen sensitivity to USDRUB volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 40.0) # Adaptive sensitivity

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with microstructure and mean-reversion mechanics
    raw_signal = (RANK(momentum) * liq_gate) + 0.2 * gap_alpha + 0.2 * reversal_alpha + 0.1 * RANK(long_term_rev)

    # 8. Adaptive Regime adjustment using cross-sectional volatility
    vol_proxy = DECAYLINEAR(np.log(np.maximum(high / (low + 1e-9), 1.0001))**2, 60)
    regime_gate = 1.0 - RANK(vol_proxy * RANK(val))

    # 9. Final smoothing: Blend EMA reactivity with DECAYLINEAR persistence
    # EMA(10) increases reactivity while DECAYLINEAR(21) manages turnover
    smoothed = EMA(raw_signal * regime_gate * regime_mod, 10)
    return RANK(DECAYLINEAR(smoothed, 21))