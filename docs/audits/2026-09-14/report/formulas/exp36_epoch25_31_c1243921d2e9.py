from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data into wide format (begin x secid) for cross-sectional operations
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 1. Market Neutralization
    # Reduced window to 100 bars (~10 days) to capture dynamic beta [parameter_mapping]
    # Shifting beta to ensure causal residual return calculation
    beta = REGBETA(ret, mkt_ret, 100)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 2. Liquidity-Weighted Price Anchor (Multi-Scale)
    # Compute a fair price based on trailing 20-bar (~2 day) flows for faster reaction
    win_anchor = 20
    smooth_val = EMA(val, win_anchor)
    smooth_vol = EMA(vol, win_anchor)
    price_anchor = smooth_val / (smooth_vol + 1e-12)
    # Deviation from liquidity-weighted fair value
    price_dev = ZSCORE(vwap - price_anchor)

    # 3. Monthly Stochastic Range Position (RSV)
    # Captures stock's position in its recent range; 60 bars (~6 days)
    win_rsv = 60
    rsv = (c - TS_MIN(lo, win_rsv)) / (TS_MAX(h, win_rsv) - TS_MIN(lo, win_rsv) + 1e-12)
    rsv_signal = ZSCORE(rsv - 0.5)

    # 4. Idiosyncratic Velocity and Skewness
    # Capture momentum of residuals over the last trading day (10 bars)
    idio_velocity = ZSCORE(DELTA(EMA(res_ret, 10), 10))
    # Capture tail risk (crash risk proxy) to avoid negative skewness [new_mechanism_search]
    tail_risk = ZSCORE(TS_SKEW(ret, 120))

    # 5. Volume-Price Conviction Gate
    # Use RANK of correlation to ensure stable cross-sectional weights [strategy_mutation]
    pv_conviction = RANK(CORR(vwap, vol, 40))

    # 6. Composite Signal Synthesis
    # Combine price deviation, range position, and momentum, then penalize tail risk
    # ZSCORE components independently before summation [feature_synthesis]
    combined_raw = (price_dev + rsv_signal + idio_velocity) - 0.5 * tail_risk
    
    # Amplify high-conviction signals using SIGNEDPOWER with directional preservation
    # Gate the signal by volume conviction to favor high-liquidity support [signal_amplification]
    gated_signal = SIGNEDPOWER(combined_raw, 1.5) * (1.0 + pv_conviction)

    # 7. Volatility Normalization
    # Use ZSCORE of volatility to prevent over-suppression of moderately volatile names [normalization_bias]
    vol_penalty = ZSCORE(TS_STD(res_ret, 60))
    norm_signal = gated_signal / (2.0 + vol_penalty)

    # 8. Final Smoothing and Ranking
    # EMA(3) provides better turnover/RankIC tradeoff for the hourly 10-bar horizon
    return EMA(RANK(norm_signal), 3)