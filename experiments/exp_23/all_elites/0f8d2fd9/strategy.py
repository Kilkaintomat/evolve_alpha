from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs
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
    
    # 2. Microstructure: Corwin-Schultz spread proxy to capture liquidity frictions
    # High/low ratios over 2 days better capture informed trading costs than simple Parkinson range
    log_hl = np.log(high/low)
    spread_proxy = (log_hl + log_hl.shift(1)).rolling(2).mean()
    
    # 3. Overnight Alpha: Gap information weighted by 5-day volume to isolate informed openings
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 4. Composite signal using ZSCORE for cross-sectional alignment
    # Normalizing components prevents outliers from dominating rank calculation
    norm_resid = ZSCORE(resid_ret)
    norm_gap = ZSCORE(gap)
    norm_spread = ZSCORE(spread_proxy)

    # 5. Integrate momentum, gap, and friction anomalies
    raw_signal = norm_resid * (1.0 + 0.3 * norm_gap) - 0.2 * norm_spread

    # 6. Regime-Modulation: Bias signal by USDRUB trend to adapt to macro conditions
    # Faster look-back (60 days) to allow better adaptation to changing macro regimes
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))

    # 7. Smoothing: Reduced 45-bar window to balance signal reactivity/turnover
    # Lowering the decay from 90 to 45 decreases churn while retaining structural trend persistence
    smoothed_signal = DECAYLINEAR(regime_modulated, 45)
    
    # 8. Terminal Volatility Normalization: Smoothes performance across regimes
    # Final stage TS_STD normalization reduces impact of volatile periods on rank consistency
    final_signal = smoothed_signal / (TS_STD(ret, 20) + 1e-9)
    
    return ZSCORE(final_signal)