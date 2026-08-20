from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Parkinson range volatility scaled by 252-day regime
    # Capture intraday range volatility normalized by long-term tail behavior
    parkinson = (np.log(h / l) ** 2) / (4 * np.log(2))
    regime_vol = parkinson.rolling(252).quantile(0.5)
    norm_vol = EMA(parkinson / (regime_vol + 1e-9), 126)

    # 2. Liquidity: Amihud-style friction measure (Absolute Return / Turnover)
    # Smoothed over 126 bars to ensure low-churn signal generation
    amihud = EMA(abs(ret) / (turnover + 1e-9), 126)

    # 3. Micro-Interaction: Lead-Lag alpha component
    # Capture beta-mispricing relative to market-wide volatility shocks
    lag_mkt_ret = SHIFT(mkt_ret, 1)
    beta_proxy = CORR(ret, lag_mkt_ret, 60)

    # 4. Construct Signal: Combine liquidity, micro-friction, and beta-mispricing
    # Normalize by the regime-adjusted volatility measure
    raw_signal = (amihud * beta_proxy) / (norm_vol + 1e-9)

    # 5. Final output as cross-sectional rank
    # RANK ensures robustness against outliers and maintains stable book weights
    return RANK(raw_signal)