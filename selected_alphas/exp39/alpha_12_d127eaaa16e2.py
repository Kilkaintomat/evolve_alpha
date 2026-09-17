from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional processing
    # Using adj_close for returns and value for conviction
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    
    # 1. Scale-Invariant Intraday Divergence (Refinement of Parent 2)
    # Captures the deviation of the geometric mean of the range from VWAP
    # Insight [scale_invariance]: use ratio instead of subtraction to handle price dispersion
    intra_div = ((h * l) ** 0.5) / vwap - 1.0
    # Smooth with EMA to reduce the noise of hourly price spikes
    intra_signal = ZSCORE(EMA(intra_div, 10))

    # 2. Conviction-Weighted Overnight Momentum (Refinement of Parent 1)
    # Normalizing overnight gaps by trailing 2-day volatility
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    norm_gap = SIGNEDPOWER(overnight_ret / vol_2d.replace(0, np.nan), 0.5)
    
    # Weight the gap by sustained liquidity conviction
    # Insight [strategy_mutation]: Use 1-day vs 1-week ruble value ratio
    rel_conviction = TS_MEAN(val, 10) / TS_MEAN(val, 60)
    gap_signal = ZSCORE(norm_gap * rel_conviction)

    # 3. Composite Signal Synthesis
    # Insight [turnover_regularization]: additive combination of Z-scores
    # Combining intraday divergence (reversal-like) and overnight momentum
    composite = gap_signal + 0.5 * intra_signal

    # 4. Final Regularization and Smoothing
    # Using SMA_CN with a 30-bar window to balance RankIC and turnover penalty
    # Recursive smoothing is more effective at reducing B2 churn than simple decay
    # Insight [turnover_reduction]: Use SMA_CN for persistence
    refined_alpha = SMA_CN(composite, 30, 1)
    
    # Final cross-sectional normalization for B2 membership selection
    return RANK(refined_alpha)