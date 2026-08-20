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

    # 3. Residual momentum with R^2 path quality filter to ensure trend consistency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Improved Liquidity gate: using Parkinson range volatility for better stress detection
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    # Combine Amihud with vol-proxy to suppress signals in stressed, illiquid conditions
    vol_stress = EMA(parkinson, 20)
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)) + ZSCORE(vol_stress).clip(0, None))

    # 5. Combined alpha construction
    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * gap_alpha - 0.4 * RANK(vp_corr)

    # 6. Final smoothing: EMA(20) balances responsiveness and rank stability to reduce turnover
    # Using a slightly longer window than the previous 12 to reduce churn (autocorr improvement)
    return RANK(EMA(raw_signal, 20))