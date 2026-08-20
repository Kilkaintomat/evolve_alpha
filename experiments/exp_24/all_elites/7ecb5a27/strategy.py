from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack pricing and macro components
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic risk: 252-day beta residualization
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Robust volatility: Garman-Klass estimator for higher signal precision
    # Uses open, close, high, low to improve upon Parkinson's noise sensitivity
    gk_vol = (0.5 * np.log(h / (l + 1e-9))**2 - (2 * np.log(2) - 1) * np.log(c / (o + 1e-9))**2)
    vol_smooth = gk_vol.rolling(60).mean().clip(0.0001, 1)

    # 3. Microstructure: Normalized Amihud liquidity penalty
    amihud = (ret.abs() / (value + 1e-9))
    liq_penalty = ZSCORE(amihud.rolling(60).mean())

    # 4. Macro regime: USDRUB trend mask to adapt to currency/risk environment
    # Trend is defined as 60-day momentum of FX rate
    fx_trend = (usdrub / usdrub.shift(60) - 1)
    regime_mask = np.tanh(fx_trend)

    # 5. Signal synthesis: Integrate idiosyncratic return with microstructure
    # Weight idiosyncratic return highly to target non-market drivers
    raw_signal = (0.6 * ZSCORE(idiosyncratic_ret) - 0.4 * liq_penalty) / (vol_smooth + 1e-9)
    
    # 6. Apply long-horizon smoothing to reduce annual turnover
    # 252-day window encourages persistent alpha over transient noise
    smoothed_signal = DECAYLINEAR(raw_signal, 252)

    # Apply regime mask and return rank for the long-only book
    return RANK(smoothed_signal * regime_mask)