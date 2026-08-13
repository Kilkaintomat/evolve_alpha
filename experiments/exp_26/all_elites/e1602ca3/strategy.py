from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_SUM, REGBETA, TS_RANK, TS_MEAN

def get_vol_gate(h, l, window=60):
    # Parkinson Volatility provides a noise-reduced estimate of price volatility
    log_range = (np.log(h) - np.log(l)) ** 2
    p_vol = np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9
    # Power-gate volatility to aggressively dampen signals in high-noise regimes
    return 1.0 / (1.0 + TS_RANK(p_vol, 60).pow(2))

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Non-linear Liquidity filter: dampen noise in illiquid stocks
    # Using log-transformed turnover ratio to smooth execution friction penalty
    adv = TS_MEAN(turnover, 60)
    rel_liq = (turnover / (adv + 1e-9)).apply(np.log1p)
    liq_filter = rel_liq.clip(0.1, 1.5)

    # 2. Reversal logic: gap-mismatch reversal
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)
    
    # 3. Microstructure friction: Close vs VWAP divergence
    # Captures price exhaustion relative to daily volume-weighted average
    micro_rev = (c / (vwap + 1e-9)) - 1.0
    
    # 4. Volume-weighted momentum
    vol_momentum = TS_SUM(ret * v, 20) / (TS_SUM(v, 20) + 1e-9)
    
    # 5. Combined Alpha construction
    raw_alpha = (intraday + gap_mismatch * 1.5 - micro_rev) * vol_momentum * liq_filter

    # 6. Persistence: Extended 504-bar decay for reduced churn
    signal = DECAYLINEAR(raw_alpha, 504)
    
    # 7. Adaptive Beta-neutralization: 60-bar window for structural stability
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 8. Parkinson Volatility gating
    final_alpha = neutral_alpha * get_vol_gate(h, l, 60)
    
    # Final cross-sectional rank for stable long-short execution
    return RANK(final_alpha)