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
    # Using a rolling beta to adjust for market-beta exposure throughout the period
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Parkinson Volatility: Measure of intraday dispersion
    # Higher intraday range indicates structural noise; using a 20-bar mean to stabilize the risk proxy
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
    
    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and Parkinson range
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
    
    # 5. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 6. Composite signal: Combine momentum and gap anomalies
    # Multiplicative interaction reduces style correlation
    raw_signal = norm_resid * (1.0 + 0.5 * gap)

    # 7. Regime-Modulation: Bias signal by recent USDRUB trend to capture currency-related risk premia
    # This helps the factor remain performant across changing FX regimes
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend))

    # 8. Smoothing: Shortened 30-bar decay window to increase responsiveness to market signals
    # Balances signal churn with informational decay, targeting higher Recency RankICIR
    smoothed_signal = DECAYLINEAR(regime_modulated, 30)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(smoothed_signal)