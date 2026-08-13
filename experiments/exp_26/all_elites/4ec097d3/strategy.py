from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK, TS_STD

# Parkinson Volatility provides a range-based risk measure for idiosyncratic risk filtering per asset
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
    mismatch_factor = (np.sign(overnight) * np.sign(intraday) < 0).astype(float)
    conviction = CORR(intraday, v, 20)
    raw_mom = (intraday + overnight) * conviction * (1.0 + mismatch_factor)

    # 3. Logistic Liquidity conditioning to replace binary rank penalty
    # Differentiates liquidity environments more granularly
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + 5.0 * amihud)

    # 4. Long-window decay smoothing (250-bar) to reduce signal churn
    signal = DECAYLINEAR(raw_mom * liq_tilt, 250)
    
    # 5. Beta-neutralization using 180-day window to match signal horizon
    beta = REGBETA(ret, mkt, 180)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Parkinson Volatility scaling (range-based)
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 252))
    
    # 7. Regime filter: Abstain during high market-stress periods
    # Reduces sensitivity to volatility regimes, improving consistency
    mkt_stress = TS_STD(mkt, 20)
    stress_gate = 1.0 / (1.0 + 10.0 * mkt_stress)
    
    final_alpha = neutral_alpha * vol_gate * stress_gate
    
    # Cross-sectional ZSCORE to ensure consistent ranking output
    return ZSCORE(final_alpha)