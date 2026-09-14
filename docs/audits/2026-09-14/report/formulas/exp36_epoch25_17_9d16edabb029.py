from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for wide-format operations
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 1. Faster Idiosyncratic Return Isolation
    # Addresses [window_tuning] and [residualization_optimization] by shortening lookback to 80 bars
    # This captures dynamic local beta shifts more effectively for hourly targets
    resid_ret = REGRESI(ret, mkt_ret, 80)

    # 2. Short-term Price Channel Position (RSV) on Adjusted Logic
    # Using 30 bars (~3 days) to capture the state of the price within the immediate horizon
    win_fast = 30
    rsv = (c - TS_MIN(lo, win_fast)) / (TS_MAX(h, win_fast) - TS_MIN(lo, win_fast) + 1e-12)
    
    # 3. Idiosyncratic Mean Reversion (New Mechanism)
    # Addresses [new_mechanism_search] by measuring current residual return relative to its recent mean
    # This captures the 'rubber band' effect of overextended idiosyncratic moves
    idio_spread = resid_ret - TS_MEAN(resid_ret, 20)

    # 4. Momentum Velocity of Residuals
    # Captures the trend of the market-neutral component
    idio_velocity = DELTA(EMA(resid_ret, 10), 10)

    # 5. Liquidity Conviction Gating
    # Addresses [interaction_refinement] by correlating returns with volume turnover
    # High correlation suggests volume-supported price moves
    pv_conviction = CORR(resid_ret, vol, 20)
    
    # 6. Composite Signal Synthesis
    # Combining state (RSV), mean-reversion (idio_spread), and momentum (idio_velocity)
    # Each component is ZSCOREd to ensure equal weighting before the conviction multiplier
    # We use SIGNEDPOWER(x, 1.5) to amplify tails without the excessive aggression of x^2
    state_comp = ZSCORE(rsv - 0.5)
    rev_comp = ZSCORE(idio_spread)
    mom_comp = ZSCORE(idio_velocity)
    
    # Aggregate signals and apply the non-linear volume conviction gate
    # LOG(2 + pv_conviction) provides a smooth scaling factor between ~0 and ~1.1
    raw_signal = (state_comp + rev_comp + mom_comp) * LOG(2.0 + pv_conviction)

    # 7. Style-Adjusted Normalization
    # Addresses [volatility_normalization] by using a soft-penalty on volatility
    # 1.5 constant parameterizes the strength of the volatility hedge to control style_max_corr
    vol_rank = RANK(TS_STD(ret, 50))
    scaled_signal = SIGNEDPOWER(raw_signal, 1.5) / (1.5 + vol_rank)

    # 8. Final Responsiveness Tuning
    # Addresses [autocorrelation_bottleneck] by using DECAYLINEAR(4)
    # This is more responsive than EMA(5) while still reducing high-frequency rank noise
    return DECAYLINEAR(RANK(scaled_signal), 4)