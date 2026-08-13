from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_SUM, REGBETA, TS_RANK, TS_MEAN

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatility provides a noise-reduced estimate of intraday price volatility
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional analysis
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Liquidity Constraint: Use 120-day mean turnover to identify stable liquid names
    # Clipping ensures we normalize execution costs across the cross-section
    adv120 = TS_MEAN(turnover, 120)
    liq_filter = (turnover / (adv120 + 1e-9)).clip(0.5, 1.5)

    # 2. Microstructure: Gap-mismatch reversal with institutional flow
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    # Discrepancy between overnight gap and intraday trend is a traditional reversion signal
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)
    
    # 3. Volume-weighted momentum: 40-day window provides a balance between lag and signal
    vol_momentum = TS_SUM(ret * v, 40) / (TS_SUM(v, 40) + 1e-9)
    raw_alpha = (intraday + gap_mismatch * 1.5) * vol_momentum * liq_filter

    # 4. Resilience: 126-day decay window (half-year) reduces signal churn
    signal = DECAYLINEAR(raw_alpha, 126)
    
    # 5. Robust Beta-neutralization: 65-day window for structural estimation
    # Longer window suppresses noise in beta estimation compared to 20-day versions
    beta = REGBETA(ret, mkt, 65)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Parkinson Volatility gating: Filter out high-noise regimes
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 60))
    final_alpha = neutral_alpha * vol_gate
    
    # Final cross-sectional normalization for stable execution in the beta-neutral book
    return RANK(final_alpha)