from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity costs
    # High-low ratio as a measure of bid-ask spread variations
    hl_ratio = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = EMA(hl_ratio, 10)

    # 2. Amihud Shock: Relative liquidity impact capturing institutional dry-ups
    # Using 60-day rolling mean to capture deviations from liquidity norms
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean().fillna(method='ffill'))

    # 3. Volatility Regime: Parkinson range volatility scaled by relative volume
    # Using volume-weighed volatility to capture actual trade-risk regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-9)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))

    # 4. Residual Momentum: Shortened window to capture more responsive trends
    # 60-day window is more responsive than 360-day trends in current market phase
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 5. Composite Alpha Signal
    # Additive model combining microstructure frictions and momentum, dampened by volatility regime
    raw_signal = (momentum - 0.5 * spread_proxy - 0.3 * amihud_shock)
    
    # 6. Apply responsive smoothing to balance churn and responsiveness
    # EMA 10 balances the information decay horizon with turnover constraints
    smoothed_signal = EMA(raw_signal * regime_gate, 10)

    # 7. Final cross-sectional normalization for ranking stability
    return ZSCORE(smoothed_signal)