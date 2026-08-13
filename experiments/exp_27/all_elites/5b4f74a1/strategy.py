from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Intraday-Overnight Gap component
    # Captures mean-reversion tendencies from gap-open events
    gap = (open_p - close.shift(1)) / close.shift(1)
    
    # 2. Amihud liquidity-weighted flow
    # Captures accumulation intensity per ruble of impact
    amihud = ret.abs() / (value + 1e-6)
    vol_norm = vol / vol.rolling(60).mean()
    flow = np.sign(ret) * vol_norm / (amihud.rolling(20).mean() + 1e-9)
    
    # 3. Dynamic Macro Sensitivity
    # Rolling correlation between stock returns and FX changes captures persistent macro beta
    # Replace rigid binary shift with a continuous sensitivity measure
    fx_ret = usdrub.pct_change()
    macro_sensitivity = CORR(ret, fx_ret, 60)
    
    # 4. Composite Alpha Mechanism
    # Combine the flow-based accumulation signal with gap dynamics and macro sensitivity
    # The interaction captures regime-aware microstructure friction
    raw_signal = (flow * macro_sensitivity) - (gap * 0.5)
    
    # 5. Turnover-Optimal Scaling
    # Use a rolling z-score to keep the signal stable but responsive (avoids the 90-bar decay lag)
    final_factor = (raw_signal - raw_signal.rolling(60).mean()) / (raw_signal.rolling(60).std() + 1e-9)
    
    # Final cross-sectional ranking provides stable inputs for beta-neutral projection
    # RANK is robust to outliers and preserves the relative predictive information
    return RANK(final_factor)