from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, EMA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate returns and rolling volatility to dampen signals during high-volatility periods
    ret = adj_c.pct_change(fill_method=None)
    vol = TS_STD(ret, 20)
    
    # Amihud-style liquidity proxy: daily absolute return per ruble turnover
    # Normalize across the cross-section to handle illiquid stock outliers
    amihud = ZSCORE(ret.abs() / (val + 1e-6))
    
    # Momentum signal adjusted by liquidity and volatility
    # We divide by volatility to dampen signals during unstable market regimes
    mom = EMA(ret, 20)
    liq_adj_mom = mom / (amihud.abs() + 1e-9) / (vol + 1e-9)
    
    # Macro-conditioned tilt: scale momentum by the 20-day trend in USDRUB
    # This captures the currency-linked regime-specific alpha
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1
    factor = liq_adj_mom * usdrub_trend
    
    # Smooth the resulting factor to ensure persistent signals and lower turnover costs
    # 20-day window provides a balance between responsiveness and stability
    return DECAYLINEAR(factor, 20)