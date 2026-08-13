from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Capture momentum exhaustion: Intraday range ratio and volume-price correlation
    intraday_range = (high - low) / (close + 1e-9)
    vol_price_corr = CORR(ret, val, 20)
    
    # 2. Gap Alpha: Normalized overnight vs intraday decomposition
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Residual Momentum with liquidity-beta coupling
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Continuous Amihud Liquidity Gate with decay smoothing
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 5. Combined Signal integration
    # Weight factors to prioritize momentum with exhaustion and friction penalties
    raw_signal = (RANK(momentum) * liq_gate) + 0.2 * RANK(gap_alpha) - 0.2 * RANK(intraday_range) + 0.1 * RANK(vol_price_corr)

    # 6. Volatility regime gate using Parkinson range volatility with logistic decay
    # Non-linear scaling avoids hard clips and preserves signal in moderate volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = EMA(parkinson, 60)
    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy) * 2.0))

    # 7. Final smoothing: Increased EMA to 20 to reduce turnover and align with structural regime shifts
    return RANK(EMA(raw_signal * regime_gate, 20))