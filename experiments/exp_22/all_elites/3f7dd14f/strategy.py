from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, IMIN, EMA, TS_STD, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Prepare base price and volume components
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt = panel["mkt_ret"].unstack("secid")

    # 2. Market-neutralization: residualize daily returns using 252-bar rolling beta
    # This ensures the alpha signal expresses stock-specific skill rather than market beta
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt

    # 3. Alpha mechanism: composite of range oscillation and liquidity pressure
    # Captured as price range scaled by intraday vwap-price deviation
    range_osc = (IMAX(h, 40) - IMIN(lo, 40))
    intraday_pressure = (c - vwap) / c
    
    # Create raw signal and normalize by 20-bar volatility to dampen noisy regimes
    vol = TS_STD(resid_ret, 20).replace(0.0, np.nan)
    raw_signal = (range_osc * intraday_pressure) / (vol + 1e-9)

    # 4. Smoothing and signal persistence optimization
    # Use 60-bar EMA to dramatically reduce turnover, targeting lower autocorr/churn
    smoothed_signal = EMA(raw_signal, 60)

    # 5. Final cross-sectional ranking ensures monotone signal dispersion
    return RANK(smoothed_signal)