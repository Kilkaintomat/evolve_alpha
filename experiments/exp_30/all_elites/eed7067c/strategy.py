from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for microstructure calculations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # VWAP-to-Close ratio captures intraday liquidity imbalances; higher values imply overbought
    # relative to the average execution price, often leading to mean reversion.
    vwap_ratio = vwap / c
    
    # Beta-neutralization: calculate trailing 250-bar beta and remove market component.
    # This forces the factor to capture stock-specific alpha rather than market beta.
    beta = REGBETA(ret, mkt_ret, 250)
    alpha_raw = vwap_ratio - (beta * mkt_ret)
    
    # Apply EMA to smooth signal and reduce turnover/trading costs.
    # A 10-bar window provides a balance between reactivity and stability.
    alpha_smooth = EMA(alpha_raw, 10)
    
    # Cross-sectional normalization: ZSCORE ensures stable rank-ordering each bar
    # and reduces impact of outliers in the cross-section.
    return ZSCORE(alpha_smooth)