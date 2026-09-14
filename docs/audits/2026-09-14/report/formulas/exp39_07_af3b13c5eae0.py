from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional processing
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 1. Intraday Skew Reversal
    # Captured the position of VWAP relative to the high-low midpoint
    # A positive skew (VWAP near low) suggests support and potential reversal
    # Insight [price_divergence]: use skew (h+l-2*vwap) for better reversal signal
    intra_skew = (h + l - 2 * vwap) / (h - l + 1e-6)
    intra_signal = ZSCORE(EMA(intra_skew, 15))

    # 2. Idiosyncratic Overnight Momentum
    # Residualizing returns to remove market beta noise before measuring gap
    # SHIFT(1) ensures the beta estimation is causal
    beta = REGBETA(ret, mkt_ret, 120)
    idio_ret = ret.sub(SHIFT(beta, 1).mul(mkt_ret, axis=0), axis=0)
    
    # Normalized overnight gap weighted by recent idiosyncratic trend
    overnight_gap = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    norm_gap = ZSCORE(overnight_gap / (vol_2d + 1e-6))
    
    # 3. Volume-Price Conviction Coupling
    # Insight [new_mechanism]: price-volatility coupling using TS_CORR
    # High correlation between returns and volume indicates trend strength
    vp_coupling = TS_CORR(ret, vol, 25)
    
    # 4. Composite Signal Synthesis
    # Combining idiosyncratic gap momentum with intraday skew
    # Weighting the gap signal by volume conviction to filter noise
    gap_conviction = norm_gap * (1.0 + vp_coupling)
    composite = ZSCORE(gap_conviction) + 0.6 * intra_signal

    # 5. Strategic Tail Exaggeration
    # Using signed power to highlight top/bottom candidates for B2 tail selection
    conviction_signal = SIGNEDPOWER(composite, 1.25)

    # 6. Aggressive Churn Reduction
    # Insight [turnover_regularization]: increase SMA_CN window to stabilize membership
    # Using a 70-bar window (7 trading days) to ensure slow rank transitions
    refined_alpha = SMA_CN(conviction_signal, 70, 2)
    
    # Final cross-sectional normalization for B2 selection
    return RANK(refined_alpha)