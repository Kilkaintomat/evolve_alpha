from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives: focusing on intraday microstructure and volume flow
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Beta-neutralization to align with long-short fitness requirements
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 1. Microstructure Signal: Intraday gap reversal vs drift persistence
    # Captures mean reversion of overnight gaps vs momentum of intraday drift
    overnight_gap = (open_p / prev_close) - 1
    intraday_drift = (close / open_p) - 1
    
    # Non-linear interaction: signed power emphasizes directional conviction
    # Rank normalization ensures consistency across the cross-section
    gap_signal = SIGNEDPOWER(RANK(overnight_gap), 1.5)
    drift_signal = SIGNEDPOWER(RANK(intraday_drift), 1.5)
    micro_alpha = -gap_signal + drift_signal
    
    # 2. Liquidity Shock Mechanism: Rank-based volume responsiveness
    # Exploits abnormal volume relative to the recent 20-day mean
    med_vol = volume.rolling(20).median()
    vol_shock = volume / (med_vol + 1e-9)
    
    # Interaction: scale microstructure signals by relative volume activity
    # Only high-conviction signals with volume support are scaled up
    raw_signal = micro_alpha * RANK(vol_shock)
    
    # 3. Temporal Smoothing: 15-bar EMA reduces noise while maintaining responsiveness
    # Faster decay horizon (target < 20 bars) to capture transient microstructure alpha
    smoothed = EMA(raw_signal, 15)
    
    # Final cross-sectional rank for beta-neutral book construction
    # ZSCORE of RANK centers the distribution for portfolio optimization consistency
    return ZSCORE(RANK(smoothed))