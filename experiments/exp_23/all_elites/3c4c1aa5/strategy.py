from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_p = panel['close'].unstack('secid')
    prev_close = close_p.shift(1)

    # 1. Idiosyncratic Momentum: Isolate stock-specific skill using residual returns
    # 30-bar window aligns with decay to act as a responsive intermediate-term trend
    beta = REGBETA(ret, mkt_ret, 30)
    resid_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Overnight vs Intraday Diffusion
    # Captures structural gap anomalies distinct from momentum
    overnight_gap = (open_p / prev_close) - 1.0
    intraday_move = (close_p / open_p) - 1.0
    gap_anomaly = overnight_gap - intraday_move

    # 3. Liquidity-Risk Premium: Use turnover-adjusted idiosyncratic return
    # Focus on names that show strong residual performance relative to liquidity
    liq_risk = resid_ret / (turnover + 1e-6)
    
    # 4. Integrate signals with unified 30-day decay window for persistence
    # Combine momentum, liquidity risk, and gap anomalies
    signal = DECAYLINEAR(liq_risk + 0.5 * gap_anomaly, 30)
    
    # 5. Volatility normalization and final cross-sectional rank
    # Normalizing by rolling volatility prevents high-vol names from dominating
    vol_adj = TS_STD(ret, 30) + 1e-9
    final_signal = signal / vol_adj
    
    return ZSCORE(final_signal)