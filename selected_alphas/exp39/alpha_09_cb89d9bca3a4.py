from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series analysis
    # Using adj_close for returns and ruble value for conviction weighting
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    brent = panel["brent"].unstack("secid")

    # 1. Macro-Neutral Idiosyncratic Momentum
    # Calculate beta for market and brent separately to isolate specific risk [residualization_expansion]
    # Using 30-bar window to capture weekly regime shifts while maintaining stability
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 30), 1)
    brent_ret = DELTA(LOG(brent), 1)
    beta_brent = SHIFT(REGBETA(ret, brent_ret, 30), 1)
    
    # Subtract both market and brent components to get the triple-neutral residual
    pure_idio = ret - beta_mkt.mul(mkt_ret, axis=0) - beta_brent.mul(brent_ret, axis=0)
    idio_signal = ZSCORE(TS_MEAN(pure_idio, 10))

    # 2. Conviction-Weighted Overnight Gaps
    # Normalizing overnight gaps by trailing volatility to handle heteroskedasticity
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    # Weight by sustained ruble conviction ratio [strategy_mutation]
    # Uses 1-day mean over 1-week mean to filter for liquidity surges
    val_conviction = TS_MEAN(val, 10) / (TS_MEAN(val, 60) + 1e-6)
    gap_signal = ZSCORE((overnight_ret / (vol_2d + 1e-6)) * val_conviction)

    # 3. Scale-Invariant Intraday Reversal
    # Deviation of high-low geometric mean from VWAP captures overextension
    # SMA smoothing on the raw ratio reduces hourly noise before Z-scoring
    intra_div = ((h * l) ** 0.5) / vwap - 1.0
    skew_signal = ZSCORE(EMA(intra_div, 10))

    # 4. Composite Alpha Synthesis
    # Weights adjusted to prioritize the high-IC gap signal while keeping macro-neutrality
    combined = (0.6 * idio_signal) + (0.8 * skew_signal) + (1.2 * gap_signal)

    # 5. Tail Polarization and Regularized Smoothing
    # Apply SIGNEDPOWER before smoothing to highlight tails without inflating churn [non_linear_projection]
    polarized = SIGNEDPOWER(ZSCORE(combined), 1.5)
    
    # Using a 40-bar window for SMA_CN to combat high B2 turnover [turnover_regularization]
    # m=2 parameter provides recursive persistence for the decision engine
    refined_alpha = SMA_CN(polarized, 40, 2)

    # Final cross-sectional ranking to produce the decision factor
    return RANK(refined_alpha)