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
    brent = panel['brent'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Overnight Alpha: Capture gap information, normalized to prevent outlier dominance
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Residual Volatility proxy to normalize signal strength
    # Using residual volatility prevents penalizing stocks for market-driven noise
    resid_vol = (resid_ret.rolling(60).std() + 1e-9)
    
    # 4. Macro-Modulation: Combine USDRUB and BRENT trends to capture currency and oil risk premia
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    oil_trend = (brent / brent.shift(252)) - 1.0
    regime_mod = 1.0 + RANK(usd_trend + oil_trend)

    # 5. Liquidity-Risk Premium: Normalize resid return by turnover and residual risk
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) / resid_vol

    # 6. Composite signal: Combine momentum and gap anomalies with macro-regime filtering
    raw_signal = (liq_risk * (1.0 + 0.5 * RANK(gap))) * regime_mod

    # 7. Smoothing: Increased 90-bar decay window to reduce turnover costs and stabilize factor
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional normalization provides stable ranking input
    return ZSCORE(smoothed_signal)