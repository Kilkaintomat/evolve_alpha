from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for consistent cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Corwin-Schultz proxy using intraday high/low ratio to capture microstructure spreads
    # Used as a liquidity friction proxy to replace Parkinson range
    spread_proxy = np.log(high / (low + 1e-6))**2
    spread_inv = 1.0 / (spread_proxy.rolling(20).mean() + 1e-6)
    
    # 3. Liquidity-Risk Premium: Normalize resid return by log turnover and spread proxy
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * spread_inv
    
    # 4. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 5. Regime-Modulation: Bias signal by USDRUB trend, scaled by FX volatility
    # This dampens the macro-tilt when FX is stable to reduce noise
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    usd_vol = TS_STD(usdrub / usdrub.shift(1) - 1.0, 252) + 1e-6
    regime_factor = 1.0 + (RANK(usd_trend) / (usd_vol * 100))
    
    # 6. Composite signal: Combine momentum, gap, and regime modulation
    # Multiplicative interaction reduces style correlation
    gap = np.log(open_p / close.shift(1) + 1e-6)
    raw_signal = norm_resid * (1.0 + 0.5 * gap) * regime_factor

    # 7. Smoothing: Use a 60-bar decay window to increase rank autocorrelation and lower costs
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(smoothed_signal)