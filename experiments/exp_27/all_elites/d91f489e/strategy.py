from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives with alignment for cross-sectional operations
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    c_prev = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Intraday vs Overnight Return spread
    # Captures frictions in opening/closing auctions and institutional liquidity demand
    intraday = (c - o) / (o + 1e-9)
    overnight = (o - c_prev) / (c_prev + 1e-9)
    micro_friction = intraday - overnight

    # 2. Lead-Lag Interaction: Cross-sectional interaction with lagged market return
    # Capture how individual stocks respond to market-wide lead-lag shocks
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    lead_lag = resid_ret * mkt_ret.shift(1)

    # 3. Liquidity Gate
    # Filter using median turnover to ensure only liquid names contribute to the ranking
    liq_gate = RANK(turnover.rolling(60).median())

    # 4. Composite Signal Construction
    # Combining microstructure frictions with lead-lag alpha, weighted by institutional liquidity
    raw_signal = (micro_friction + lead_lag) * liq_gate

    # 5. Temporal Smoothing
    # 20-bar decay window to reduce autocorrelation and improve responsiveness to regime shifts
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Final ZSCORE transformation to maintain cross-sectional stability for the beta-neutral projection
    return ZSCORE(smoothed)