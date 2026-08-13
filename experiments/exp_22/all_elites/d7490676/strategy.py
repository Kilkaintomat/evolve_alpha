from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, EMA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate returns and liquidity proxy
    ret = adj_c.pct_change(fill_method=None)
    amihud = ret.abs() / (val + 1e-6)
    
    # Normalize components using ZSCORE to reduce outlier influence
    # Momentum captures 20-day price trend
    # Amihud captures daily price impact per unit of volume
    mom_z = ZSCORE(EMA(ret, 20))
    liq_z = ZSCORE(EMA(amihud, 20))
    
    # Volatility scaling: dampen signal during high-volatility regimes
    vol_scale = TS_STD(ret, 20)
    
    # Macro-conditioned tilt: USDRUB 20-day trend captures regime-specific alpha
    # This helps condition momentum based on currency context
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1
    
    # Construct the factor: (Momentum / Liquidity) scaled by volatility and tilted by FX
    # Use 20-bar decay to speed up adaptation to regime shifts compared to 40-bar decay
    raw_factor = (mom_z / (liq_z + 1e-9)) / (vol_scale + 1e-9) * usdrub_trend
    
    return DECAYLINEAR(raw_factor, 20)