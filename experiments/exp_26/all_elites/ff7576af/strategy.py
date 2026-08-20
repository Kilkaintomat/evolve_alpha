from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Overnight vs Intraday Alpha Decomposition
    overnight_ret = (o / c_prev) - 1.0
    intraday_ret = (c / o) - 1.0

    # 2. Volume-Weighted Trend for Conviction
    # Capture persistence in high-conviction moves
    vw_trend = (ret * vol).rolling(20).mean() / (vol.rolling(20).mean() + 1e-9)

    # 3. Liquidity Scaling: Inverse median value
    # Normalizes across the universe to avoid capitalization bias
    liq_factor = 1.0 / (val.rolling(60).median() + 1e-6)
    
    # 4. Parkinson Volatility Gate for Regime Adaptation
    # High volatility suggests low-confidence regimes, dampen signal accordingly
    parkinson = (np.log(h / l)**2 / (4 * np.log(2.0))).rolling(20).mean()
    vol_gate = 1.0 / (1.0 + parkinson.rolling(60).std())

    # 5. Signal Generation
    # Reversal on overnight, trend following on intraday and volume
    raw_signal = (-0.5 * overnight_ret) + (0.3 * intraday_ret) + (0.2 * vw_trend)
    raw_signal = raw_signal * liq_factor * vol_gate

    # 6. Beta-Neutralization
    # Isolate idiosyncratic alpha component
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = raw_signal - (beta_val.shift(1) * mkt)

    # 7. Robust Smoothing
    # EMA helps manage turnover costs; span tuned for MOEX liquidity cycle
    smoothed = EMA(neutral_signal, span=60)

    # Final cross-sectional normalization for stability
    return RANK(ZSCORE(smoothed))