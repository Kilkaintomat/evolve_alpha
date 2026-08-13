from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_SUM, REGBETA, TS_RANK, TS_MEAN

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
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Liquidity filter: dampen signal in illiquid stocks to reduce turnover costs
    adv120 = TS_MEAN(turnover, 120)
    liq_filter = (turnover / (adv120 + 1e-9)).clip(0.1, 2.0)

    # 2. Reversal logic: gap-mismatch reversal
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)
    
    # 3. Volume-weighted momentum
    vol_momentum = TS_SUM(ret * v, 20) / (TS_SUM(v, 20) + 1e-9)
    raw_alpha = (intraday + gap_mismatch * 2.0) * vol_momentum * liq_filter

    # 4. Persistence: 252-bar decay window for lower turnover
    signal = DECAYLINEAR(raw_alpha, 252)
    
    # 5. Adaptive Beta-neutralization: 20-bar window for responsiveness
    beta = REGBETA(ret, mkt, 20)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Parkinson Volatility gating
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 60))
    final_alpha = neutral_alpha * vol_gate
    
    # Final cross-sectional normalization
    return RANK(final_alpha)