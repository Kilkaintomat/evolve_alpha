from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series analysis
    # Using adj_close for returns and ruble value for conviction filtering
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    brent = panel["brent"].unstack("secid")
    dy = panel["div_yield"].unstack("secid")

    # 1. Triple-Factor Idiosyncratic Isolation
    # Regress returns against market and oil separately to find pure idiosyncratic moves
    # Insight [residualization_expansion]: Avoids nested regression redundancy
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 30), 1)
    brent_ret = DELTA(LOG(brent), 1)
    beta_brent = SHIFT(REGBETA(ret, brent_ret, 30), 1)
    
    # Subtract both market and oil exposure
    pure_idio_ret = ret.sub(beta_mkt.mul(mkt_ret, axis=0), axis=0).sub(beta_brent.mul(brent_ret, axis=0), axis=0)
    idio_signal = ZSCORE(TS_MEAN(pure_idio_ret, 10))

    # 2. Volume-Confirmed Intraday Skew Reversal
    # Focus on price exhaustion (skew) only when accompanied by liquidity surges
    # Insight [reversal_logic]: Use volume delta as a conviction multiplier
    range_buffer = 0.1 * TS_MEAN(h - l, 50)
    intra_skew = (h + l - 2 * vwap) / (h - l + range_buffer + 1e-8)
    vol_shock = ZSCORE(val / (TS_MEAN(val, 50) + 1e-6))
    skew_signal = ZSCORE(EMA(intra_skew * vol_shock, 10))

    # 3. Volatility-Normalized Overnight Gaps
    # Scaling gaps by trailing 2-day volatility to normalize across regimes
    # Insight [volatility_scaling]: improves rank consistency across varying market conditions
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    gap_signal = ZSCORE(overnight_ret / (vol_2d + 1e-6))

    # 4. Long-Term Value Anchor
    # Using a long-window dividend yield to provide a stable slow-moving anchor
    # Insight [value_anchor_tuning]: 2520 bars matches the full dividend cycle
    value_signal = ZSCORE(TS_MEAN(dy, 2520))

    # 5. Composite Alpha Synthesis
    # Weights adjusted to favor the high-IC gap signal while anchoring with value
    combined = (0.6 * idio_signal) + (0.8 * skew_signal) + (1.2 * gap_signal) + (0.3 * value_signal)

    # 6. Turnover-Aware Smoothing and Tail Polarization
    # SMA_CN window extended to 40 bars to reduce B2 churn penalty [turnover_regularization]
    # m=2 persistence maintains rank stability for the B2 decision engine
    smoothed_alpha = SMA_CN(combined, 40, 2)
    
    # Apply moderate SIGNEDPOWER to highlight tails for B2 tail membership selection
    # Applying before final ranking preserves the magnitude of conviction
    polarized_alpha = SIGNEDPOWER(ZSCORE(smoothed_alpha), 2.0)

    # Final cross-sectional ranking
    return RANK(polarized_alpha)