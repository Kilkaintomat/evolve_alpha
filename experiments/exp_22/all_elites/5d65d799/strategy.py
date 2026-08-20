from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, EMA, ZSCORE, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for momentum and liquidity analysis
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = adj_c.pct_change(fill_method=None)
    usdrub = panel['usdrub'].unstack('secid')  # Exogenous context, shared across names
    
    # Calculate Amihud-style illiquidity proxy (absolute return per unit volume)
    # ZSCORE used to normalize impact across the cross-section
    amihud = ZSCORE(ret.abs() / (val + 1e-6))
    
    # 20-day momentum signal adjusted by liquidity to penalize noisy/illiquid spikes
    mom = EMA(ret, 20)
    liq_adj_mom = mom / (1.0 + EMA(amihud, 20))
    
    # Incorporate macro-conditioned tilt based on 60-day USDRUB trend sign
    # This captures regime-dependent momentum persistence in MOEX environment
    macro_trend = np.sign(usdrub - usdrub.shift(60))
    macro_tilt = liq_adj_mom * macro_trend
    
    # Smooth final factor with DECAYLINEAR(20) to balance responsiveness vs turnover
    # 20-day window reduces autocorrelation compared to the previous 40-day window
    factor = DECAYLINEAR(macro_tilt, 20)
    
    return factor