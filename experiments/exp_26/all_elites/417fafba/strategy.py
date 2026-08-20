from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure (Intraday mean-reversion)
    # Captures price recovery relative to volume-weighted benchmark
    vwap_pressure = (c / (vwap + 1e-9)) - 1.0
    
    # 2. Intraday Drift (Session-long momentum)
    intra_drift = (c / o) - 1.0
    
    # 3. Overnight Gap: Information diffusion (scaled by relative volume)
    # Captures non-intraday price jumps that are often momentum-persistent
    gap = (o / c.shift(1)) - 1.0
    vol_rel = v / (TS_MEAN(v, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 4. Liquidity Normalization: Normalize by rolling 120-day turnover
    # Dampens signals in high-churn, low-liquidity spikes to stabilize the B2 book
    adv = TS_MEAN(turnover, 120)
    liq_norm = turnover / (adv + 1e-6)
    
    # 5. Signal Synthesis: Composite of microstructure and gap momentum
    # Using a 180-day decay to significantly reduce churn and improve persistence
    raw_alpha = (vwap_pressure * 0.3) + (intra_drift * 0.3) + (gap_signal * 0.4)
    smoothed_alpha = DECAYLINEAR(raw_alpha * liq_norm, 180)
    
    # 6. Beta-Neutralization: Remove systemic risk exposure
    # Standard 60-bar trailing beta is used to isolate idiosyncratic stock skill
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)
    
    # 7. Final cross-sectional normalization for stable projection
    return RANK(neutral_alpha)