from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking essential price, volume, and return fields for wide-format operations
    ac = panel["adj_close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # Window parameters: 50 bars (1 week) for medium-term dynamics,
    # and 150 bars for a more responsive beta than the parent's 250.
    w_short = 50
    w_beta = 150
    
    # 1. Idiosyncratic Return Calculation
    # Residualize stock returns against the market to isolate firm-specific strength.
    # Using SHIFT(1) on beta avoids look-ahead bias regarding concurrent market moves.
    beta = REGBETA(ret, mkt_ret, w_beta)
    resid_ret = ret.sub(SHIFT(beta, 1).mul(mkt_ret, axis=0), axis=0)
    
    # 2. Continuous Momentum and Volatility Adjustment
    # Replace binary up/dn with TS_RANK of residual returns to capture magnitude.
    # Divide by trailing volatility to favor stable idiosyncratic trends over spikes.
    idio_mom = TS_RANK(resid_ret, 10)
    vol = TS_STD(resid_ret, w_short)
    vol_adj_mom = idio_mom / (vol + 1e-6)
    
    # 3. Relative Volume Conviction
    # Identify abnormal liquidity participation relative to the stock's own history.
    # RANK() across the cross-section ensures the feature is scale-invariant.
    rel_vol = v / TS_MEAN(v, w_short)
    vol_conviction = RANK(rel_vol)
    
    # 4. Signal Synthesis
    # Interact the directional idiosyncratic move with volume conviction.
    # This targets bars where 'heavy' participation confirms the residual move.
    raw_conviction = vol_adj_mom * vol_conviction
    
    # 5. Two-Stage Smoothing for Turnover Control
    # First, use TS_MEAN to extract the persistent trend component.
    # Second, apply EMA(20) to stabilize the ranks for the B2 execution model.
    # This addresses the [turnover_regularization] insight which penalized the parent.
    trend_signal = TS_MEAN(raw_conviction, 20)
    smoothed_signal = EMA(trend_signal, 20)
    
    # Final cross-sectional RANK to provide a robust decision for B2 membership.
    return RANK(smoothed_signal)