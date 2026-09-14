from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking essential data into wide format (begin x secid)
    # This is required for cross-sectional operations like RANK and ZSCORE
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 1. Faster Idiosyncratic Return Isolation
    # Shortened window to 120 bars (~12 days) to capture dynamic beta shifts [regresi_window_tuning]
    # Lagging beta by 1 bar to strictly avoid lookahead bias
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 2. Liquidity-Weighted Price Anchor
    # Uses trailing 30-bar flows to find the 'fair' price center based on turnover concentration
    win_anchor = 30
    anchor_price = EMA(val, win_anchor) / (EMA(vol, win_anchor) + 1e-9)
    # Measure VWAP deviation from this anchor to capture relative valuation
    price_dev = ZSCORE(vwap - anchor_price)

    # 3. Stochastic Range Position (RSV)
    # 60-bar window (~1 week) provides a balance between Parent 1's slow and Parent 2's fast RSV
    win_rsv = 60
    rsv = (c - TS_MIN(lo, win_rsv)) / (TS_MAX(h, win_rsv) - TS_MIN(lo, win_rsv) + 1e-12)
    rsv_signal = ZSCORE(rsv)

    # 4. Idiosyncratic Velocity (Momentum)
    # SLOPE_T provides a more robust linear trend estimate than DELTA for hourly noise
    idio_velocity = ZSCORE(SLOPE_T(resid_ret, 10))

    # 5. Tail-Risk Mitigation (Skewness)
    # Captures asymmetric risk; stocks with negative skew are penalized to avoid crash risk [new_mechanism_search]
    skew_penalty = ZSCORE(TS_SKEW(ret, 120))

    # 6. Composite Signal Synthesis
    # Each component is ZSCOREd independently before summation to ensure balanced contribution [feature_synthesis]
    # We add state (price_dev, rsv) and trend (velocity), while subtracting the tail-risk proxy
    combined_raw = price_dev + rsv_signal + idio_velocity - 0.5 * skew_penalty

    # 7. Volume Conviction Gating
    # Use RANKed correlation to ensure price moves are supported by volume shocks
    pv_conviction = RANK(CORR(vwap, vol, 40))
    gated_signal = combined_raw * (1.0 + pv_conviction)

    # 8. Volatility Normalization
    # Linear dampening using ranked idiosyncratic volatility to keep the B2 book robust
    vol_penalty = RANK(TS_STD(resid_ret, 60))
    norm_signal = gated_signal / (1.5 + vol_penalty)

    # 9. Final Smoothing and Ranking
    # Reduced EMA span to 3 to improve decay horizon and responsiveness [parameter_mapping]
    # Final RANK produces the required deterministic cross-sectional signal
    return EMA(RANK(norm_signal), 3)