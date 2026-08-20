from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic risk: 252-day beta residualization (stable capture of non-market drivers)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Responsive Volatility: 20-day Parkinson Range estimator (high - low) 
    # Faster lookback (20d vs 60d) prevents risk-weighting lag in volatile regimes
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean().clip(0.0001, 1.0)

    # 3. Microstructure: Volume-weighted Amihud liquidity proxy
    # Using VWAP * Volume provides a more precise price-impact measure for ruble turnover
    amihud_vwap = (ret.abs() / (val + 1e-9))
    liq_penalty = ZSCORE(amihud_vwap.rolling(20).mean())

    # 4. Signal Synthesis: Combine Idiosyncratic returns with microstructure risk
    # Weight factors to emphasize residual skill over liquidity-driven price impact
    raw_signal = (0.7 * ZSCORE(idiosyncratic_ret) - 0.3 * liq_penalty) / (parkinson_vol + 1e-9)

    # 5. Adaptive Smoothing: Apply a signal stabilizer to reduce churn (signal_turnover_ann)
    # Using a 20-day lookback for smoothing to balance persistence with turnover costs
    smoothed_signal = raw_signal.ewm(span=20, adjust=False).mean()

    # Rank to yield consistent long-only cross-sectional signals
    return RANK(smoothed_signal)