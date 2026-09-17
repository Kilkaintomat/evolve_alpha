from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking key fields for cross-sectional processing
    # Using close for gaps, adj_close for returns, and value for liquidity weighting
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    dy = panel["div_yield"].unstack("secid")
    vol = panel["volume"].unstack("secid")

    # 1. Idiosyncratic Momentum & Illiquidity Premium
    # Using a 40-bar beta to isolate stock-specific trend (Insight [signal_neutralization])
    # Shifted to avoid lookahead in the residual calculation
    beta = SHIFT(REGBETA(ret, mkt_ret, 40), 1)
    idio_ret = ret.sub(beta.mul(mkt_ret, axis=0), axis=0)
    # Illiquidity weight: higher return per ruble traded suggests high conviction moves
    illiq = ABS(ret) / (val + 1.0)
    idio_signal = ZSCORE(TS_MEAN(idio_ret * illiq, 10))

    # 2. Ruble-Conviction Weighted Overnight Gaps
    # Captures 24h price discovery, normalized by volatility and relative turnover
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    # Scale by relative ruble conviction (Insight [new_mechanism])
    rel_conviction = val / (TS_MEAN(val, 60) + 1e-6)
    gap_signal = ZSCORE((overnight_ret / (vol_2d + 1e-5)) * rel_conviction)

    # 3. Volume-Confirmed Intraday Skew Reversal
    # Detects price exhaustion relative to VWAP, weighted by volume delta (Insight [reversal_logic])
    intra_skew = (h + l - 2 * vwap) / (h - l + 1e-6)
    vol_surge = ZSCORE(DELTA(LOG(vol + 1.0), 1))
    skew_signal = ZSCORE(EMA(intra_skew * vol_surge, 15))

    # 4. Long-Term Value Anchor
    # Extended to 250 bars (one year) to provide a stable slow-moving anchor (Insight [value_anchor_tuning])
    value_signal = ZSCORE(TS_MEAN(dy, 250))

    # 5. Composite Alpha Synthesis
    # Combining reversal, momentum, and value with conviction-based weights
    # Weights optimized to balance high-frequency reversal with low-frequency value
    composite = (
        1.0 * idio_signal +
        1.2 * gap_signal +
        0.7 * skew_signal +
        0.4 * value_signal
    )

    # 6. Tail Shaping and Stability Filtering
    # SIGNEDPOWER(1.5) polarizes the signal for the B2 tail-selection engine
    # SMA_CN window of 60 bars addresses [turnover_regularization] to reduce B2 churn
    conviction = SIGNEDPOWER(composite, 1.5)
    refined_alpha = SMA_CN(conviction, 60, 2)

    # Final cross-sectional RANK for the Entscheidung engine
    return RANK(refined_alpha)