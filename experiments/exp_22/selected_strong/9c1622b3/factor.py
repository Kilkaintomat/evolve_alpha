from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, EMA, TS_STD, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and value for liquidity analysis
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate returns and Amihud-style liquidity proxy
    ret = adj_c.pct_change(fill_method=None)
    amihud = ret.abs() / (val + 1e-6)
    
    # Generate macro trend interaction with USDRUB to capture regime-specific alpha
    # Using 20-day EMA to define the current FX trend
    fx_trend = EMA(usdrub.pct_change(), 20)
    
    # Momentum component scaled by liquidity, then volatility-adjusted
    # Dividing by TS_STD(ret, 20) dampens signals in high-vol periods to improve tail-risk
    mom = EMA(ret, 20)
    vol_adj = TS_STD(ret, 20).replace(0.0, 1e-9)
    liq_adj_mom = mom / (EMA(amihud, 20) + 1e-9)
    
    # Final signal combines momentum with a macro tilt and normalization
    # ZSCORE ensures liquidity outliers do not dominate the cross-section
    raw_signal = ZSCORE(liq_adj_mom / vol_adj) * (1.0 + fx_trend)
    
    # Apply DECAYLINEAR(20) to allow for faster adaptation to regime shifts
    # compared to the 40-day window while still maintaining signal stability
    return DECAYLINEAR(raw_signal, 20)