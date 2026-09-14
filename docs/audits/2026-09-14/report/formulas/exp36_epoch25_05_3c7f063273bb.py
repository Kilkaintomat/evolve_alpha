from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Data Extraction
    # Unstacking to enable cross-sectional RANK and ZSCORE operations
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")

    # 2. Dynamic Idiosyncratic Isolation
    # 60-bar window captures a more responsive beta than the 120-bar version
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Component A: Channel Position (State)
    # 20-bar window captures immediate mean-reversion exhaustion points
    win_fast = 20
    rsv = (c - TS_MIN(lo, win_fast)) / (TS_MAX(h, win_fast) - TS_MIN(lo, win_fast) + 1e-12)
    z_state = ZSCORE(rsv)

    # 4. Component B: Idiosyncratic Velocity (Trend)
    # SLOPE_T on residuals filters noise for a cleaner directional signal
    z_trend = ZSCORE(SLOPE_T(res_ret, 10))

    # 5. Component C: Liquidity-Weighted Value Anchor
    # Identifies valuation gaps relative to where the bulk of volume was traded
    # Using EMA for smoother anchor transition than TS_MEAN
    price_anchor = EMA(val, 20) / (EMA(vol, 20) + 1e-12)
    z_val = ZSCORE(LOG(price_anchor / (c + 1e-12)))

    # 6. Component D: Volume-Return Asymmetry (Skew Proxy)
    # Penalize high-volume down-moves (negative correlation of ABS(ret) and ret when vol is high)
    v_skew = CORR(ret, vol, 20)
    z_skew = ZSCORE(v_skew)

    # 7. Volatility-Adjusted Signal Synthesis
    # Scale each component by its own volatility to prevent dominance by noisier signals
    # Using a 60-bar window for stable volatility estimation
    p = 1.15
    # Component weighting: (State + Trend + Value) - Skew
    # Applying SIGNEDPOWER to amplify tail conviction before normalization
    s1 = SIGNEDPOWER(z_state, p) / (TS_STD(z_state, 60) + 0.1)
    s2 = SIGNEDPOWER(z_trend, p) / (TS_STD(z_trend, 60) + 0.1)
    s3 = SIGNEDPOWER(z_val, p) / (TS_STD(z_val, 60) + 0.1)
    s4 = SIGNEDPOWER(z_skew, p) / (TS_STD(z_skew, 60) + 0.1)
    
    sig_composite = s1 + s2 + s3 - 0.5 * s4

    # 8. Conviction Gating: Price-Volume Interaction
    # Measures if moves are supported by liquidity participation
    conviction = RANK(CORR(vwap, turn, 30))
    # Multiplicative gate to amplify high-conviction bars
    gated_signal = sig_composite * (1.0 + conviction)

    # 9. Adaptive Risk Dampening
    # Use TS_RANK of residual volatility to exit high-risk regimes relative to history
    vol_regime = TS_RANK(TS_STD(res_ret, 40), 250)
    # Non-linear damping for the top volatility decile
    dampened_signal = gated_signal / (1.2 + GREATER(vol_regime, 0.9) * vol_regime)

    # 10. Final Smoothing and Ranking
    # DECAYLINEAR(4) improves responsiveness over the previous 8-bar version
    return DECAYLINEAR(RANK(dampened_signal), 4)