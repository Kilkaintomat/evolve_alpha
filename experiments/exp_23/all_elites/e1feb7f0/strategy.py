from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_STD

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
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Gap Alpha (Overnight vs Intraday reversal)
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Sector-level lead-lag indicator (residual momentum)
    beta = REGBETA(ret, mkt, 40)
    resid_ret = ret - (beta.shift(1) * mkt)
    lead_lag = DECAYLINEAR(resid_ret, 20)

    # 3. Macro-regime filter: Interaction between USDRUB/Brent trends
    # Helps align signals with macro persistence
    macro_trend = (usdrub.rolling(60).mean() / usdrub.shift(60) + brent.rolling(60).mean() / brent.shift(60)) / 2.0

    # 4. Dynamic Liquidity Gate: Relative Amihud stability
    # Soften gate to 2.5 to allow for more consistent liquidity regime tracking
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(2.5 * (amihud_rel - 1.0)))

    # 5. Parkinson volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = EMA(parkinson, 20)

    # 6. Combined raw signal components
    # Weighted to emphasize micro-alpha and macro-regime interaction
    raw_signal = (0.3 * lead_lag + 0.4 * gap_alpha - 0.3 * vol_proxy) * liq_gate * macro_trend

    # 7. Final smoothing and ranking
    # Rank at the very end for better stability, 12-bar smoothing window for balance
    return RANK(DECAYLINEAR(raw_signal, 12))