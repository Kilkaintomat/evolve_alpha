from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. High-Precision Data Extraction
    # Unstacking to wide format (begin x secid) for cross-sectional operations
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # 2. Refined Idiosyncratic Isolation [parameter_tuning]
    # 80 bars (~8 days) captures beta shifts better than 120 bars in hourly MOEX data
    # SHIFT(1) is mandatory to ensure the residual at time t uses only past beta
    beta = REGBETA(ret, mkt_ret, 80)
    resid_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Alpha Component A: Liquidity-Weighted Value Deviation [scale_optimization]
    # Measures distance from a 30-bar VWAP anchor to detect relative mispricing
    # Unitless LOG ratio is more robust to price level differences than raw ruble values
    val_spread = ZSCORE(LOG(vwap / (EMA(vwap, 30) + 1e-12)))

    # 4. Alpha Component B: Stochastic State (Mean Reversion)
    # 20 bars captures the stock's position in its short-term channel
    win_cycle = 20
    rsv = (c - TS_MIN(lo, win_cycle)) / (TS_MAX(h, win_cycle) - TS_MIN(lo, win_cycle) + 1e-12)
    rsv_signal = ZSCORE(rsv - 0.5)

    # 5. Alpha Component C: Idiosyncratic Velocity (Momentum)
    # SLOPE_T on residuals captures the trend over the 10-bar target horizon
    idio_velocity = ZSCORE(SLOPE_T(resid_ret, 10))

    # 6. Tail-Risk Mitigation (Skewness)
    # Penalize negative skewness (crash risk) to avoid falling knives in MOEX liquidity
    skew_penalty = RANK(TS_SKEW(ret, 60))

    # 7. Multi-Component Synthesis
    # Combining Value (Reversion), State (Exhaustion), and Velocity (Idio Momentum)
    # Subtracting val_spread for mean-reversion, adding velocity for trend persistence
    combined_raw = -val_spread + rsv_signal + idio_velocity - 0.5 * skew_penalty
    
    # 8. Conviction Gating [interaction_refinement]
    # Weighting the signal by the correlation between volatility and turnover
    # High turnover during high volatility confirms 'smart money' conviction
    conviction = RANK(CORR(ABS(resid_ret), turnover, 20))
    gated_signal = ZSCORE(combined_raw) * (1.0 + conviction)

    # 9. Adaptive Volatility Normalization [normalization_bias]
    # Penalize high-volatility names using a 60-bar window for better regime adaptation
    # TS_RANK(250) was too slow; 60 bars reacts to immediate market stress
    vol_penalty = TS_RANK(TS_STD(resid_ret, 60), 60)
    norm_signal = gated_signal / (1.2 + vol_penalty)

    # 10. Final Smoothing and Ranking [smoothing_optimization]
    # Using DECAYLINEAR(4) to reduce turnover while staying responsive to 10-bar target
    # RANK ensures we return a proper cross-sectional factor
    return DECAYLINEAR(RANK(norm_signal), 4)