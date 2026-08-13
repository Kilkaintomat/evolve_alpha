from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data fields for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price-Volume Divergence Gate: calculate correlation between returns and volume
    # Sustainable trends usually show positive price-volume correlation.
    ret = (adj_close / adj_close.shift(1)) - 1.0
    pv_corr = TS_CORR(ret, volume, 60)

    # 2. Liquidity-adjusted Momentum: filter returns by turnover to identify institutional flow
    # Use 60-day rolling median to ensure liquidity stability.
    liquidity_filter = turnover.rolling(60).median()
    liquidity_adj_mom = ret / (liquidity_filter + 1e-9)
    
    # Smooth over 60 bars to reduce churn (target autocorrelation >= 0.9)
    momentum = EMA(liquidity_adj_mom.rolling(60).mean(), span=60)

    # 3. Macro-Regime Alignment: use 20-day trend of USDRUB to gate momentum
    # Smoothed trend avoids hyper-sensitivity to daily FX noise.
    macro_gate = usdrub.pct_change(1).rolling(20).mean()

    # 4. Integrate components: combine divergence gate, momentum, and macro-filter
    # The pv_corr acts as a quality filter on top of the momentum signal.
    raw_signal = momentum * macro_gate * (1.0 + pv_corr)

    # 5. Final Volatility Scaling and Ranking
    # Normalize by std dev to dampen regimes of high volatility.
    vol_dampener = TS_STD(raw_signal, 60)
    final_factor = raw_signal / (vol_dampener + 1e-9)

    # Return bounded rank to stabilize cross-sectional distribution
    return RANK(ZSCORE(final_factor))