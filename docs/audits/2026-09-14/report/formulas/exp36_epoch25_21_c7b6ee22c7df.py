from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Data Extraction
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 2. Dynamic Idiosyncratic Isolation
    # Shortening beta window to 100 bars (~10 days) to track faster regime shifts
    # Using REGRESI for cleaner residuals than manual subtraction
    res_ret = REGRESI(ret, mkt_ret, 100)
    
    # 3. Adaptive Channel Logic (RSV)
    # Shortened from 120 to 40 bars to address the [autocorrelation_bottleneck]
    # Captures where the stock sits relative to its recent idiosyncratic range
    win_fast = 40
    rsv = (c - TS_MIN(lo, win_fast)) / (TS_MAX(h, win_fast) - TS_MIN(lo, win_fast) + 1e-12)
    
    # 4. Liquidity Conviction Filter
    # Swapped raw price for returns in CORR to capture turnover-confirmed moves
    # SIGNEDPOWER(1.5) provides non-linear amplification of conviction
    conviction = SIGNEDPOWER(CORR(ret, turnover, 20), 1.5)

    # 5. Idiosyncratic Momentum (Velocity)
    # Focuses on acceleration of idiosyncratic returns rather than raw price
    # 10 bars (~1 day) ensures signal is reactive to hourly shifts
    idio_velocity = DELTA(EMA(res_ret, 5), 10)
    
    # 6. Composite Signal Synthesis
    # Combines state (RSV) and trend (Velocity) using ZSCORE for comparability
    # Weighted by (1 + conviction) to gate low-liquidity noise
    state_signal = ZSCORE(rsv - 0.5)
    trend_signal = ZSCORE(idio_velocity)
    raw_signal = (state_signal + trend_signal) * (1.0 + conviction)

    # 7. Refined Volatility Dampening
    # Replaced total return with residual return in the penalty to target IDIO risk
    # TS_RANK(120) provides a bounded [0, 1] penalty based on a 2-week volatility context
    vol_penalty = TS_RANK(TS_STD(res_ret, 40), 120)
    dampened_signal = raw_signal / (1.5 + vol_penalty)

    # 8. Final Smoothing and Ranking
    # EMA(2) is used to maintain responsiveness given the hourly execution grid
    # Smooths noise while preserving cross-sectional RankIC
    return RANK(EMA(dampened_signal, 2))