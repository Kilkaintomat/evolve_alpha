from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for wide-format operations across the cross-section
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    vol = panel["volume"].unstack("secid")

    # 1. Precise Idiosyncratic Return Isolation
    # Using a 100-bar window for beta and shifting by 1 to prevent lookahead
    # Addresses [residualization_optimization] for tighter target alignment
    beta = REGBETA(ret, mkt_ret, 100)
    idio_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 2. Adaptive Channel Logic (RSV)
    # 30-bar window (~3 days) captures local mean-reversion state
    win_fast = 30
    rsv = (c - TS_MIN(lo, win_fast)) / (TS_MAX(h, win_fast) - TS_MIN(lo, win_fast) + 1e-12)
    
    # 3. Idiosyncratic Momentum (Velocity)
    # Captures the trend of the market-neutral component over the last day
    idio_velocity = DELTA(EMA(idio_ret, 10), 10)

    # 4. Volume-Price Conviction Filter
    # High correlation between price moves and turnover suggests high-conviction trends
    # Addresses [interaction_refinement] by providing a non-linear scaling gate
    pv_conviction = CORR(c, turn, 40)
    
    # 5. Composite Signal Synthesis
    # Combining reversal (RSV) and momentum (Velocity) after ZSCORE normalization
    # Using SIGNEDPOWER(1.2) to modestly amplify tails while preserving directionality
    state_comp = ZSCORE(rsv - 0.5)
    mom_comp = ZSCORE(idio_velocity)
    
    # Multiplying instead of adding to reduce linear style correlation
    # LOG(2 + pv_conviction) provides a smooth conviction multiplier
    combined_signal = (state_comp + mom_comp) * LOG(2.0 + pv_conviction)

    # 6. Style-Robust Volatility Normalization
    # Using ZSCORE of volatility to penalize high-noise stocks more dynamically
    # Addresses [volatility_normalization] by making the penalty cross-sectionally relative
    vol_penalty = ZSCORE(TS_STD(idio_ret, 60))
    scaled_signal = SIGNEDPOWER(combined_signal, 1.2) / (2.0 + vol_penalty)

    # 7. Final Responsive Smoothing
    # Using DECAYLINEAR(2) to maximize responsiveness to the 10-bar horizon
    # Addresses [autocorrelation_bottleneck] by reducing rank-lag persistence
    return DECAYLINEAR(RANK(scaled_signal), 2)