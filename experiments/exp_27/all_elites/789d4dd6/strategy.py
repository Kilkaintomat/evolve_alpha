from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price/volume data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    r = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized price-to-VWAP divergence
    # Captures liquidity pressure; EMA adds memory to stabilize turnover
    vwap_dev = EMA(c / vw - 1, 10)
    
    # 2. Volatility Range: Normalized Parkinson-style range to account for liquidity risk
    # Using range relative to trailing volatility to highlight anomalies
    vol_range = (h - l) / (TS_STD(c, 20) + 1e-6)
    
    # 3. Macro-Conditioned Tilt: Interact range with market return
    # Provides structural diversity away from standard momentum
    macro_tilt = vol_range * r.rolling(20).mean()
    
    # Combine components with ZSCORE to balance influence
    # ZSCORE forces cross-sectional relative performance
    factor = ZSCORE(vwap_dev) + ZSCORE(macro_tilt)
    
    # Final return of the ranked wide frame
    return factor