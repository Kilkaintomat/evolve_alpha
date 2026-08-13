from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_STD, TS_RANK

def get_parkinson_vol(high, low, window=60):
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Regime Filter: Market volatility gate to avoid trading in stressed markets
    mkt_vol_gate = (TS_STD(mkt, 20) < 0.03).astype(float)
    
    # 2. Decomposition: Capture overnight vs intraday momentum components
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 3. Mismatch logic: Reversal signal where market corrects overnight moves
    mismatch_factor = (np.sign(overnight) * np.sign(intraday) < 0).astype(float)
    conviction = CORR(intraday, v, 20)
    raw_mom = (intraday + overnight) * conviction * (1.0 + mismatch_factor)

    # 4. Logistic Amihud liquidity tilt to differentiate liquidity regimes non-linearly
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + np.exp(RANK(amihud) * 5 - 2.5))

    # 5. Long-window decay smoothing: bumped to 252 days to address churn
    signal = DECAYLINEAR(raw_mom * liq_tilt * mkt_vol_gate, 252)
    
    # 6. Beta-neutralization using 60-day regression
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 7. Volatility-relative scaling
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 252))
    final_alpha = neutral_alpha * vol_gate
    
    return ZSCORE(final_alpha)