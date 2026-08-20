from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight Gap Component: Captures structural alpha less sensitive to intraday noise
    # Using gap = (Open_t / Close_{t-1}) - 1, smoothed to capture structural trends
    prev_close = close.shift(1)
    gap = (open_p / (prev_close + 1e-9)) - 1.0
    gap_signal = ZSCORE(DECAYLINEAR(gap, 60)) # Smoothing stabilizes the gap signal

    # 2. Residual Momentum: Idiosyncratic component extraction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 3. Macro-conditioning: Tilt residue by macro trends
    # Increased to 252-day window to reduce turnover and align with structural macro regimes
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    brent_trend = (brent / brent.shift(252)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + RANK(brent_trend))

    # 4. Microstructure: VWAP divergence as a mean-reverting signal
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    micro_signal = ZSCORE(vwap_div)

    # 5. Liquidity Constraint: Amihud proxy to penalize illiquid names
    amihud = (resid_ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_adj = RANK(-amihud)

    # 6. Composite signal integration
    # Combining momentum, overnight gaps, and mean-reversion with liquidity dampening
    raw_signal = (momentum + 0.5 * gap_signal - 0.3 * micro_signal) * liq_adj

    # 7. Final ranking to ensure cross-sectional stability
    return RANK(raw_signal)