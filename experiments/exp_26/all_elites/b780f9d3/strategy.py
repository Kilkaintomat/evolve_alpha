from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatility provides a range-based risk measure to replace TS_STD;
    # this is robust to outliers and better captures intraday volatility regimes.
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations;
    # using adj_close for return calculations to ensure consistency with corporate events.
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decomposition: Capture overnight vs intraday momentum components.
    # Overnight gap captures information arriving while the market is closed;
    # we invert it to capture the common mean-reversion effect.
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Volume-trend correlation: Identify conviction-driven moves using intraday data.
    conviction = CORR(intraday, v, 20)
    # Combine overnight reversal and intraday trends, weighted by volume-based conviction.
    raw_mom = (intraday - overnight) * conviction

    # 3. Liquidity conditioning using median Amihud ratio.
    # Penalize high price-impact names to focus on liquid, actionable securities.
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + RANK(amihud))

    # 4. Long-window decay smoothing (252-bar window).
    # Increased to 252 bars to significantly reduce churn penalty and improve stability.
    signal = DECAYLINEAR(raw_mom * liq_tilt, 252)
    
    # 5. Beta-neutralization using 60-day regression.
    # Isolate idiosyncratic alpha component from market-linked risk.
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Volatility-relative scaling.
    # Using Parkinson Volatility (range-based) to scale for idiosyncratic risk.
    # Window reduced to 120 bars to adapt faster to local volatility regime changes.
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 120))
    final_alpha = neutral_alpha * vol_gate
    
    # Cross-sectional ZSCORE to ensure consistent ranking output for the B2 projection.
    return ZSCORE(final_alpha)