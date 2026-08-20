from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Overnight gap alpha: captures mean-reversion in news-driven gaps
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Volume-Price correlation: captures liquidity-driven price pressure
    vp_corr = CORR(ret, vol, 20)

    # 3. Residual momentum with R^2 path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Softer Liquidity gate: prevents binary clipping of universe
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0))) # Reduced intensity from 5.0 to 3.0

    # 5. Combined alpha construction
    # Combining momentum, gap, and liquidity-sensitive price pressure
    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * gap_alpha - 0.4 * RANK(vp_corr)

    # 6. Robust Volatility Gate: using ZSCORE of vol to dampen noise during stress
    vol_proxy = ret.rolling(20).std()
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing: EMA(12) balances responsiveness and rank stability
    return RANK(EMA(raw_signal * regime_gate, 12))