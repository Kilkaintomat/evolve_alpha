from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for per-security processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Parkinson range volatility
    # Captured as log(H/L)^2 to measure intraday intensity
    parkinson = np.log(h / (l + 1e-9)) ** 2
    # 2. Volatility-of-Volatility: Normalized range trend filter
    # Using 252 bars to identify structural regime shifts in volatility
    vol_trend = parkinson.rolling(252).mean()
    norm_vol = parkinson / (vol_trend + 1e-9)

    # 3. Liquidity: Amihud friction (Abs Return / Turnover)
    # Smoothed over 252 bars to ensure low-churn signal generation
    amihud = EMA(ret.abs() / (turnover + 1e-9), 252)

    # 4. Beta-mispricing: Lead-lag alpha component
    # Capture beta-interaction relative to market-wide volatility shocks
    beta_proxy = CORR(ret, SHIFT(mkt, 1), 60)

    # 5. Additive Signal Construction: ZSCORE each component
    # Additive combination avoids multiplicative noise amplification
    # We subtract the volatility-normalized Amihud to prefer liquid, stable names
    raw_signal = ZSCORE(beta_proxy) - ZSCORE(amihud) - ZSCORE(norm_vol)

    # 6. Final output: Rank to ensure stability for long-only book
    # RANK ensures robustness against outliers and stable cross-sectional weights
    return RANK(raw_signal)