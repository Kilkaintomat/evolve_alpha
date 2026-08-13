from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional calculation
    # Using High and Low to calculate an intraday volatility proxy
    # Using volume and open-close gap to identify microstructure anomalies
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    o = panel["open"].unstack("secid")
    c = panel["adj_close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    
    # Calculate intraday range relative to price
    intraday_rng = (h - l) / (c + 1e-9)
    
    # Calculate overnight gap as a signal of overnight sentiment
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    
    # Combine microstructure volatility with liquidity-weighted gap
    # The goal is to capture stocks with high price movement relative to volume
    # which indicates liquidity consumption or microstructure friction.
    signal = (intraday_rng / (v.rolling(20).mean() + 1e-9)) + gap
    
    # Z-score preserves cross-sectional dispersion and removes market-wide bias
    # making the signal neutral to the overall index level.
    return ZSCORE(RANK(signal))