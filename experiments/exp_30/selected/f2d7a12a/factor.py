from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; ensure indices are aligned
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Beta-neutralization using a 120-bar window for stable risk capture
    # REGBETA provides a trailing estimate to separate idiosyncratic performance
    beta = REGBETA(ret, mkt, 120)
    resi_ret = ret - beta.shift(1) * mkt
    
    # 2. Volume-weighted price trend to capture liquidity-aware microstructure info
    # Using volume-weighted metrics reduces sensitivity to intraday price spikes
    volume_pressure = (vol / vol.rolling(60).mean()) - 1
    price_v_vwap = (close - vwap) / (close + 1e-9)
    raw_signal = RANK(resi_ret) - RANK(price_v_vwap * volume_pressure)
    
    # 3. Apply 120-bar DECAYLINEAR to enforce persistence and reduce churn
    # This addresses the high turnover regularizer noted in the lineage statistics
    smoothed_signal = DECAYLINEAR(raw_signal, 120)
    
    # 4. Final cross-sectional ranking to ensure neutrality and stable book exposure
    # ZSCORE keeps the factor distribution stable for the long-only book simulator
    return ZSCORE(smoothed_signal)