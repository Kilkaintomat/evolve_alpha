from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series analysis
    # adj_close for returns, raw prices for intraday dynamics, value for conviction
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    brent = panel["brent"].groupby(level="begin").first()
    
    # 1. Idiosyncratic Isolation with Brent Sensitivity
    # Isolate residuals relative to the market for cleaner alpha capture
    beta = REGBETA(ret, mkt_ret, 120)
    idio_ret = ret.sub(SHIFT(beta, 1).mul(mkt_ret, axis=0), axis=0)
    # Insight [new_mechanism_search]: MOEX stocks are sensitive to oil prices
    # Capture names that are decoupling or lagging the Brent move
    brent_corr = TS_CORR(idio_ret, brent, 60)
    idio_signal = ZSCORE(idio_ret - SHIFT(brent_corr, 1).mul(brent, axis=0))

    # 2. Refined Intraday Range Skew
    # Insight [price_divergence]: capture VWAP position relative to H/L range
    # A robust indicator of intraday exhaustion or thrust
    range_skew = (h + l - 2 * vwap) / (h - l + 1e-6)
    skew_signal = ZSCORE(EMA(range_skew, 10))

    # 3. Conviction-Weighted Gap Reversal
    # Overnight gaps normalized by 2-day volatility, scaled by recent liquidity surge
    gap_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    # Use rel_conviction to ensure gap isn't just low-volume noise
    rel_conviction = TS_MEAN(val, 10) / (TS_MEAN(val, 60) + 1e-6)
    gap_signal = ZSCORE((gap_ret / (vol_2d + 1e-6)) * rel_conviction)

    # 4. Composite Signal Synthesis
    # Combining idiosyncratic, intraday skew, and gap components
    # Non-linear power applied to emphasize tail conviction before smoothing
    combined = (0.5 * idio_signal) + (1.0 * skew_signal) + (1.5 * gap_signal)
    tail_conviction = SIGNEDPOWER(combined, 1.2)

    # 5. Optimized Smoothing for B2 Turnover
    # Insight [smoothing_over_regularization]: reduce window from 250 to 60
    # to capture hourly signal decay while keeping B2 churn manageable
    refined_alpha = SMA_CN(tail_conviction, 60, 2)

    # Final cross-sectional RANK to provide uniform signals for the B2 engine
    # Returns a wide DataFrame with begin index and secid columns
    return RANK(refined_alpha)