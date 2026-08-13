from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SIGN, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to (begin x secid) for vectorization
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    v = panel['value'].unstack('secid')
    turnover_ratio = panel['turnover'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Amihud-style liquidity friction using normalized turnover ratio
    # Dividing by shares-outstanding normalized turnover prevents large-cap dominance
    amihud = r.abs() / (turnover_ratio + 1e-9)
    
    # 2. Macro conditioning: Lead-lag regime signal
    # Correlating USD trend with market returns to anticipate liquidity regime shifts
    usd_lagged_trend = TS_CORR(usd, mkt, 20)
    
    # 3. Combine: Liquidity friction modulated by macro regime sensitivity
    # We use the strength of the FX/Market correlation to scale the liquidity signal
    raw_signal = RANK(amihud) * usd_lagged_trend

    # 4. Smoothing: Increase decay to 60 days to reduce churn and turnover costs
    # 60-day decay window balances reactivity with the turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 5. Final output: Rank ensures the cross-sectional ordering required for long-only books
    # The ranking is signed to align with the negative-IC target documented in recent results
    return -1.0 * RANK(smoothed_signal)