from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series operations
    # adj_close for returns, vwap for fair value, and value for liquidity conviction
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0] # Series for REGBETA/mul

    # 1. Robust Idiosyncratic Momentum [new_mechanism]
    # Residualize stock returns over 120 bars (12 trading days) to isolate stock-specific alpha
    # Shift(1) on beta ensures we use causal estimates for the current bar's residual
    beta = REGBETA(ret, mkt_ret, 120)
    idio_ret = ret.sub(SHIFT(beta, 1).mul(mkt_ret, axis=0), axis=0)
    # 10-bar mean idiosyncratic return Z-scored to normalize across the cross-section
    idio_comp = ZSCORE(TS_MEAN(idio_ret, 10))

    # 2. Scale-Invariant Intraday Divergence [price_divergence]
    # Captures the deviation of the geometric mean of the range from VWAP
    # Geometric mean is a robust proxy for the 'center' of the hour's trading
    intra_div = ((h * l) ** 0.5) / (vwap + 1e-6) - 1.0
    # Smooth with short EMA to reduce noise of hourly price spikes before Z-scoring
    intra_comp = ZSCORE(EMA(intra_div, 10))

    # 3. Liquidity-Price Coupling [new_mechanism]
    # Capture the correlation between returns and ruble turnover
    # Divergence here often signals exhaustion or hidden support
    val_ret_corr = TS_CORR(ret, val, 20)
    corr_comp = ZSCORE(val_ret_corr)

    # 4. Composite Signal Synthesis
    # Combine idiosyncratic momentum, intraday reversal, and liquidity coupling
    # Weights favor the more robust idiosyncratic and intraday components
    composite = 1.0 * idio_comp + 0.8 * intra_comp - 0.5 * corr_comp

    # 5. Advanced Turnover Suppression [turnover_regularization]
    # SMA_CN with a 70-bar window (7 trading days) provides strong recursive smoothing
    # This directly addresses the high B2 turnover observed in Parent 1
    smoothed_signal = SMA_CN(composite, 70, 2)

    # 6. Post-Smoothing Non-Linear Scaling [scaling_bias]
    # Apply SIGNEDPOWER(1.5) after smoothing to emphasize conviction in the tails
    # Doing this after smoothing prevents outliers from dominating the rolling window
    conviction_signal = SIGNEDPOWER(smoothed_signal, 1.5)

    # Final cross-sectional rank for B2 membership selection (Top 3 / Bottom 3)
    return RANK(conviction_signal)