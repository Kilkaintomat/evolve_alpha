from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional analysis
    # adj_close for returns, raw prices for intraday thrust, volume for conviction
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    
    # 1. Robust Idiosyncratic Capture [beta_lag_refinement]
    # Using a 120-bar window for beta to balance stability and regime responsiveness
    # SHIFT(1) is critical to maintain causality in idiosyncratic return isolation
    beta = REGBETA(ret, mkt_ret, 120)
    idio_ret = ret.sub(SHIFT(beta, 1).mul(mkt_ret, axis=0), axis=0)
    # Short-term idiosyncratic momentum component
    idio_comp = ZSCORE(TS_MEAN(idio_ret, 10))
    
    # 2. Volatility-Adjusted Gap and Thrust [volatility_normalization]
    # Capture overnight/intraday gaps normalized by trailing 5-day volatility
    gap_ret = (o / SHIFT(c, 10)) - 1
    vol = TS_STD(ret, 50)
    gap_comp = ZSCORE(gap_ret / (vol + 1e-6))
    
    # Intraday thrust: where price settles relative to its high-low range
    # This is a bounded, stable alternative to Parent 1's volume division
    intra_thrust = (2 * c - h - l) / (h - l + 1e-6)
    thrust_comp = ZSCORE(intra_thrust)
    
    # 3. Liquidity Conviction [volatility_conviction_bias]
    # Identify bars with abnormal volume relative to their 1-week average
    rel_vol = v / (TS_MEAN(v, 50) + 1e-6)
    vol_comp = ZSCORE(rel_vol)
    
    # 4. Weighted Signal Synthesis [signal_weighting]
    # Assigning higher weight to gap and thrust for the 2-bar execution horizon
    # ZSCORE ensures components are on the same scale before summation
    combined_signal = (0.5 * idio_comp) + (1.5 * gap_comp) + (1.0 * thrust_comp) + (0.5 * vol_comp)
    
    # 5. Non-Linear Tail Exaggeration [non_linear_scaling]
    # SIGNEDPOWER(1.5) emphasizes high-conviction signals without the extreme tail risk of power 2
    conviction_signal = SIGNEDPOWER(combined_signal, 1.5)
    
    # 6. Aggressive Smoothing for Turnover Control [turnover_regularization]
    # SMA_CN with a 250-bar window (approx 1 trading month) to minimize B2 churn
    # This addresses the high turnover_ann observed in previous iterations
    smoothed_alpha = SMA_CN(conviction_signal, 250, 2)
    
    # Final cross-sectional RANK for uniform membership selection (Top 3 / Bottom 3)
    # RANK is the standard output for cross-sectional relative value factors
    return RANK(smoothed_alpha)