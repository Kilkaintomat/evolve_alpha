from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK

# Parkinson Volatility provides a range-based risk measure to replace TS_STD
# It allows for more granular idiosyncratic risk filtering per asset
def get_parkinson_vol(high, low, window=60):
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decomposition: Capture overnight vs intraday momentum components
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Gap behavior: Mismatch filter (sign disagreement) adds a reversal signal
    # If the market corrects the overnight move intraday, this captures mean reversion
    mismatch = np.sign(overnight) * np.sign(intraday)
    mismatch_factor = (mismatch < 0).astype(float)
    
    # 3. Volume-trend correlation: Identify conviction-driven moves
    conviction = CORR(intraday, v, 20)
    raw_mom = (intraday + overnight) * conviction * (1.0 + mismatch_factor)

    # 4. Liquidity conditioning using median Amihud ratio
    # Penalises high price-impact names to focus on liquid, actionable securities
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + RANK(amihud))

    # 5. Long-window decay smoothing (180-bar window)
    # Doubling the window to 180 bars reduces churn penalty and improves net pnl
    signal = DECAYLINEAR(raw_mom * liq_tilt, 180)
    
    # 6. Beta-neutralization using 60-day regression
    # Isolate idiosyncratic alpha component from market-linked risk
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 7. Volatility-relative scaling
    # Using Parkinson Volatility (range-based) to scale for idiosyncratic risk
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 252))
    final_alpha = neutral_alpha * vol_gate
    
    # Cross-sectional ZSCORE to ensure consistent ranking output
    return ZSCORE(final_alpha)