from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for cross-sectional operations
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")

    # Calculate daily price range intensity normalized by volume
    # High-Low range captures microstructure mean reversion potential
    raw_range = (h - l) / v

    # Volatility normalization: adjust signal strength by trailing 20-bar return volatility
    # This prevents high-vol noise from dominating the ranking
    vol_scale = TS_STD(ret, 20)
    
    # Apply 60-bar smoothing window to reduce signal churn/turnover (autocorr improvement)
    # SMA_CN window set to 60 to encourage persistence and lower trade costs
    factor = SMA_CN(raw_range / (vol_scale + 1e-9), 60, 2)

    return factor