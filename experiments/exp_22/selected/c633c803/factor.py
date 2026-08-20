from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and turnover for liquidity-momentum interaction
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate daily returns
    ret = adj_c.pct_change(fill_method=None)
    
    # Calculate Amihud-style liquidity proxy: daily absolute return per ruble turnover
    amihud = ret.abs() / (val + 1e-6)
    
    # Calculate volatility scaling using 20-day trailing standard deviation
    # Dampens influence of high-volatility regimes
    vol_scale = TS_STD(ret, 20)
    
    # Create a 20-day momentum signal adjusted by liquidity and volatility
    # momentum / (liquidity * volatility) focuses on quality of returns
    mom = EMA(ret, 20)
    liq_adj_mom = mom / (EMA(amihud, 20) + 1e-9) / (vol_scale + 1e-9)
    
    # Add a macro-conditioned tilt using USDRUB returns to capture regime-specific alpha
    # This helps reduce style correlation by interacting with external macro drivers
    macro_tilt = usdrub.pct_change(fill_method=None).rolling(20).mean()
    factor_with_macro = liq_adj_mom + (liq_adj_mom * macro_tilt)
    
    # Apply DECAYLINEAR to smooth the factor with a 20-day horizon
    # 20-day window balances responsiveness and turnover reduction
    return DECAYLINEAR(factor_with_macro, 20)