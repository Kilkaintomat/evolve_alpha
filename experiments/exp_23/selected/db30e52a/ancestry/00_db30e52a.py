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
    # Utilizing a rolling beta to adjust for market-beta exposure; lagged to prevent look-ahead bias
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Parkinson Volatility: Measure of intraday dispersion
    # Intraday range captures structural noise better than return-based standard deviation
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
    
    # 4. Liquidity-Risk Premium: Normalize resid return by turnover and Parkinson range
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
    
    # 5. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 6. Composite signal: Multiplicative interaction between momentum and gap anomalies
    raw_signal = norm_resid * (1.0 + 0.5 * gap)

    # 7. Regime-Modulation: Bias signal by USDRUB trend, normalized by FX volatility
    # This dampens the impact during low-volatility currency regimes
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    fx_vol = TS_STD(usdrub.pct_change(), 252) + 1e-9
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))

    # 8. Smoothing: Extended 90-bar window to reduce turnover costs and improve persistence
    # Balancing signal responsiveness with informational decay to optimize RankICIR
    smoothed_signal = DECAYLINEAR(regime_modulated, 90)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(smoothed_signal)