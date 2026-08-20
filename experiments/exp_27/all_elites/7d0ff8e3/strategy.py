from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction with alignment
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Microstructure: Intraday vs Overnight spread
    # Captures microstructure friction between information gaps and execution
    intraday = (close / open_p) - 1
    overnight = (open_p / close_prev) - 1
    micro_spread = intraday - overnight

    # 2. Institutional Flow: 15-day return-turnover correlation
    # Shortened window to 15 days to prioritize recent institutional activity
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    flow = ZSCORE(CORR(resid_ret, val, 15))

    # 3. VWAP Pressure: Intraday microstructure signal
    # Deviation from vwap captures price pressure relative to execution
    pressure = ZSCORE((close - vwap) / (close + 1e-9))

    # 4. Non-linear interaction: Pressure * Sign(Flow)
    # Captures regime-dependent price dynamics by conditioning pressure on institutional sentiment
    interaction = pressure * np.sign(flow)

    # 5. Composite Signal
    # Combining microstructure spread and interaction, gated by persistent liquidity
    liq_gate = turnover.rolling(120).median()
    raw_signal = (micro_spread + interaction) * ZSCORE(liq_gate)

    # 6. Temporal Smoothing: 20-bar decay
    # Reduced window to 20 to enhance signal responsiveness and align with churn targets
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Final ZSCORE transformation to preserve projection-space stability
    return ZSCORE(smoothed)