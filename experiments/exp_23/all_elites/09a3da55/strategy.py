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
    
    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Corwin-Schultz Liquidity Proxy: Measure of microstructure spread
    # Using log-range as a proxy for the bid-ask spread to better identify liquidity risk
    spread_proxy = np.log((high / (low + 1e-8)))**2
    spread_inv = 1.0 / (spread_proxy.rolling(20).mean() + 1e-6)
    
    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and spread_inv
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * spread_inv
    
    # 5. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 6. Composite signal: Multiplicative interaction between momentum and gap anomalies
    raw_signal = norm_resid * (1.0 + 0.5 * gap)

    # 7. Regime-Modulation: Bias signal by recent USDRUB trend to capture currency-related risk premia
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend))

    # 8. Smoothing: Increased 60-bar decay window to reduce turnover and regularizer penalty
    smoothed_signal = DECAYLINEAR(regime_modulated, 60)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(smoothed_signal)