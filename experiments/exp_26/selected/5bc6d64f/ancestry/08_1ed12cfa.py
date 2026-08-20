from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, DECAYLINEAR, ZSCORE, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data fields for vectorized cross-sectional operations
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Price-Volume Correlation: microstructure proxy for conviction
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, volume, 60)
    
    # 2. Volatility-scaled Overnight Gap Reversal
    # Scaling the gap by the Parkinson range volatility (high-low) to identify overreactions
    range_vol = (high - low).rolling(20).mean() + 1e-9
    overnight_gap = np.log(open_px / close.shift(1).replace(0, np.nan))
    gap_reversal = -1.0 * (overnight_gap / range_vol)
    
    # 3. Momentum Component
    # Normalize 20d return by volatility to stabilize cross-sectional rank
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)
    
    # 4. Macro-Regime Filter: FX trend
    # Trend of USDRUB to gate momentum exposure and capture systemic risk regimes
    fx_trend = (usdrub / usdrub.shift(20) - 1.0).rolling(20).mean()
    macro_gate = 1.0 + fx_trend
    
    # 5. Composite Factor Synthesis
    # ZSCORE ensures consistent contribution; combination targets momentum and reversal
    raw_factor = (ZSCORE(pv_corr) + ZSCORE(gap_reversal) + ZSCORE(vol_adj_mom)) * macro_gate
    
    # 6. Smoothing
    # Reduced DECAYLINEAR window (12) to improve responsiveness and reduce style crowding
    # while maintaining turnover control compared to raw signals
    return DECAYLINEAR(raw_factor, 12)