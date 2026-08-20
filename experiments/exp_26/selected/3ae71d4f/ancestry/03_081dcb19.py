from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, TS_SUM, REGBETA, TS_RANK

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatility provides a noise-reduced estimate of price volatility
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Component Alpha: Boost the gap-mismatch reversal signal
    # The reversal component is strengthened as per insight to improve RankIC
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)
    
    # 2. Liquidity-adjusted volume momentum
    # Replacing noisy TS_CORR with volume-weighted price momentum
    vol_momentum = TS_SUM(ret * v, 20) / (TS_SUM(v, 20) + 1e-9)
    raw_alpha = (intraday + gap_mismatch * 2.0) * vol_momentum

    # 3. Apply smoothing: 126-bar decay window to address excessive turnover
    # The longer window forces persistence and lowers the turnover penalty significantly
    signal = DECAYLINEAR(raw_alpha, 126)
    
    # 4. Beta-neutralization: Use a single robust 60-bar window
    # Simplifies the rigid 20/120-bar blend to reduce noise
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 5. Parkinson Volatility gating
    # Scale alpha by inverse volatility to prioritize stable, high-conviction signals
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 60))
    final_alpha = neutral_alpha * vol_gate
    
    # Final cross-sectional output normalized to rank
    return RANK(final_alpha)