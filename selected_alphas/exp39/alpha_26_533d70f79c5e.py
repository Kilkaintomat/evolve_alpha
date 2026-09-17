from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series operations
    # adj_close for returns, vwap for fair value, and value for conviction
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    dy = panel["div_yield"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0] # Series for REGBETA/mul

    # 1. Stabilized Idiosyncratic Momentum [residualization_tuning]
    # Residualize stock returns over 250 bars (25 trading days) to isolate stock-specific alpha
    # Increased window from 120 to 250 to improve estimation stability and RankICIR
    beta = REGBETA(ret, mkt_ret, 250)
    idio_ret = ret.sub(SHIFT(beta, 1).mul(mkt_ret, axis=0), axis=0)
    # 20-bar mean idiosyncratic return normalized to the cross-section
    idio_comp = ZSCORE(TS_MEAN(idio_ret, 20))

    # 2. Volatility-Adjusted Intraday Divergence [price_divergence]
    # Captures the deviation of the geometric mean of the range from VWAP
    # Stabilized with a longer 40-bar EMA to filter hourly noise
    intra_div = ((h * l) ** 0.5) / (vwap + 1e-8) - 1.0
    intra_comp = ZSCORE(EMA(intra_div, 40))

    # 3. Value-Conviction Interaction [new_mechanism_search]
    # Multiply momentum signals by dividend yield to favor fundamentally backed moves
    # This interaction helps filter for reversals in high-yielding (undervalued) names
    value_anchor = ZSCORE(EMA(dy, 50))
    # Capture turnover conviction relative to its own history
    rel_val = val / (TS_MEAN(val, 60) + 1e-6)
    conviction = ZSCORE(rel_val * value_anchor)

    # 4. Composite Signal Synthesis
    # Combine idiosyncratic momentum, intraday reversal, and value conviction
    # Weights favor the proven idiosyncratic and intraday components
    composite = 1.0 * idio_comp + 1.0 * intra_comp + 0.4 * conviction

    # 5. Optimized Smoothing for Turnover Control [turnover_regularization]
    # Increased window to 120 bars (12 trading days) to aggressively reduce B2 turnover
    # Switched to m=1 to reduce recursive lag compared to Parent 1's m=2
    smoothed_signal = SMA_CN(composite, 120, 1)

    # 6. Post-Smoothing Conviction Scaling [nonlinear_scaling]
    # Apply SIGNEDPOWER(2.0) after smoothing to maximize conviction for the top/bottom 3 stocks
    # Squaring the signal increases the distance between tail candidates for the B2 book
    final_signal = SIGNEDPOWER(smoothed_signal, 2.0)

    # Final cross-sectional rank for B2 membership selection
    return RANK(final_signal)