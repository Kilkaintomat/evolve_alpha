from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format: (begin x secid)
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized Price-VWAP divergence as a proxy for execution pressure
    # Divides by close to ensure unit-invariance, log-volumized to reflect relative liquidity confidence
    pressure = (c - vw) / (c + 1e-9)

    # 2. Intraday volatility scaling using Parkinson range
    # Filters signals during low-information/high-noise regimes; (H-L)/Close effectively normalizes volatility
    parkinson = (np.log(h / (lo + 1e-9))**2)
    # Short-term filter (5-day) relative to long-term trend (60-day)
    vol_ratio = parkinson.rolling(5, min_periods=3).mean() / (parkinson.rolling(60, min_periods=20).mean() + 1e-9)
    
    # 3. Dynamic Residual Alpha: Blend of 10, 20, 60-day regression betas
    # Captures dynamic market-linkages better than a single static window
    beta_10 = REGBETA(ret, mkt, 10)
    beta_20 = REGBETA(ret, mkt, 20)
    beta_60 = REGBETA(ret, mkt, 60)
    blend_beta = (beta_10 + beta_20 + beta_60) / 3.0
    res_ret = ret - blend_beta.shift(1) * mkt

    # 4. Alpha Assembly: Combining pressure and residual return
    # Z-scoring ensures that the signal does not rely on absolute scale of price/ret
    raw_signal = 0.6 * ZSCORE(res_ret) + 0.4 * ZSCORE(pressure)
    
    # Apply regime conditioning: dampen signal when short-term volatility is anomalously high relative to long-term
    # A larger denominator constant (0.8) allows more aggressive reactions in moderate regimes
    scaled_signal = raw_signal / (vol_ratio + 0.8)

    # 5. Smoothing: Decreased EMA to 5 days for better responsiveness
    # Improves signal capture and reduces rank-stickiness penalty
    smoothed = EMA(scaled_signal, 5)
    
    # Final cross-sectional normalization via ranking
    return RANK(smoothed)