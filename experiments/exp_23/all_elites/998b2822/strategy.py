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
    resid_ret = ZSCORE(ret - (beta.shift(1) * mkt_ret)) # Normalize component
    
    # 2. Overnight Alpha: Capture gap information, Z-scored to prevent outlier dominance
    gap = ZSCORE(np.log(open_p / close.shift(1) + 1e-6))
    
    # 3. Microstructure Friction: Corwin-Schultz proxy (High/Low ratio)
    # Captures spread, a more robust liquidity measure than Parkinson alone
    h_l_ratio = (np.log(high / low + 1e-8))**2
    spread_proxy = ZSCORE(h_l_ratio.rolling(2).mean())
    
    # 4. Composite signal building: Additive/Multiplicative interaction of normalized signals
    raw_signal = resid_ret * (1.0 + 0.5 * gap) - 0.3 * spread_proxy

    # 5. Regime-Modulation: Bias signal by USDRUB trend, normalized by FX volatility
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))

    # 6. Smoothing: 60-bar window to reduce turnover costs and improve persistence
    smoothed_signal = DECAYLINEAR(regime_modulated, 60)
    
    # 7. Final Stage volatility normalization: Smooths performance across regimes
    # Addressing martin_recency issues by penalizing high-volatility regimes at the end
    final_signal = smoothed_signal / (TS_STD(smoothed_signal, 20) + 1e-9)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(final_signal)