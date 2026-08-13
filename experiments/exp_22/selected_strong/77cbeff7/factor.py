from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, EMA, ZSCORE, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # FX context
    
    # Daily returns for momentum base
    ret = adj_c.pct_change(fill_method=None)
    
    # 20-day momentum signal
    mom = EMA(ret, 20)
    
    # Amihud liquidity proxy
    amihud = ret.abs() / (val + 1e-6)
    
    # Normalize liquidity interaction using ZSCORE to handle outliers effectively
    liq_adj = ZSCORE(EMA(amihud, 20))
    
    # Volatility scaling: dampen signals during high-volatility regimes to improve Martin ratio
    vol_scale = TS_STD(ret, 20)
    
    # Macro-conditioned tilt: scale momentum by correlation of returns with USDRUB to capture currency-linked alpha
    # We use a 20-day window to maintain responsiveness without excessive noise
    macro_tilt = TS_STD(usdrub, 20)
    
    # Combine components: momentum / (liq_zscore * vol_scale) * macro_tilt
    # This creates a signal that is liquid-aware, vol-dampened, and regime-biased
    signal = (mom / (liq_adj.abs() * vol_scale + 1e-9)) * macro_tilt
    
    # Smooth with 20-day decay to balance signal responsiveness with turnover reduction
    # 20 days is chosen to allow for regime adaptation per insight [threshold_tuning]
    return DECAYLINEAR(signal, 20)